"""The Telegram switch must never turn a suppressed notice into a late send."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest
from fastapi import HTTPException

from backend.app.api.routes.feature_flags import get_feature_flags
from backend.app.application.confirmations.service import (
    ConfirmationRequestError,
    ConfirmationRequestService,
)
from backend.app.application.notifications.providers import FakeProvider
from backend.app.application.notifications.service import NotificationService
from backend.app.application.notifications.triggers import NotificationTriggers
from backend.app.application.scheduler import jobs
from backend.app.core.config import settings
from backend.app.infrastructure.db.models.confirmations import ConfirmationRequestModel
from backend.app.infrastructure.db.models.doctors import DoctorModel
from backend.app.infrastructure.repositories.notifications import NotificationRepository


def test_notice_created_while_disabled_never_sends_after_reactivation(
    db_session, monkeypatch
) -> None:
    assert settings.feature_telegram_communications is True
    monkeypatch.setattr(settings, "feature_telegram_communications", False)
    provider = FakeProvider()
    service = NotificationService(NotificationRepository(db_session), provider)

    event = service.queue(
        notification_type="initial_assignment",
        idempotency_key="disabled:assignment:1",
        recipient_doctor_id=None,
        recipient_phone="123456789",
        payload={"message": "Turno antiguo"},
    )

    assert event.status == "suppressed"
    monkeypatch.setattr(settings, "feature_telegram_communications", True)
    assert service.process_pending()["sent"] == 0
    assert provider.sent == []


def test_disabling_suppresses_existing_notice_and_its_confirmation(
    db_session, monkeypatch
) -> None:
    monkeypatch.setattr(settings, "feature_telegram_communications", True)
    provider = FakeProvider()
    service = NotificationService(NotificationRepository(db_session), provider)
    now = datetime.now(UTC)
    doctor = DoctorModel(
        id=str(uuid4()), name="Dr. Prueba", normalized_name="dr. prueba",
        sex="male", whatsapp_phone="8091234567", created_at=now, updated_at=now,
    )
    db_session.add(doctor)
    db_session.flush()
    event = service.queue(
        notification_type="initial_assignment",
        idempotency_key="existing:assignment:1",
        recipient_doctor_id=doctor.id,
        recipient_phone="123456789",
        payload={"message": "Turno antiguo"},
        scheduled_for=now + timedelta(days=1),
    )
    confirmation = ConfirmationRequestModel(
        id=str(uuid4()), confirmation_type="service", status="pending",
        idempotency_key="existing:confirmation:1", response_token="token-1",
        doctor_id=doctor.id, notification_id=event.id,
        due_at=now + timedelta(days=2), created_at=now, updated_at=now,
    )
    db_session.add(confirmation)
    db_session.commit()

    monkeypatch.setattr(settings, "feature_telegram_communications", False)
    service.process_pending()
    db_session.refresh(event)
    db_session.refresh(confirmation)
    assert event.status == "suppressed"
    assert confirmation.status == "suppressed"

    monkeypatch.setattr(settings, "feature_telegram_communications", True)
    service.process_pending()
    assert provider.sent == []


def test_calendar_approval_does_not_create_notice_or_confirmation_when_disabled(
    monkeypatch,
) -> None:
    monkeypatch.setattr(settings, "feature_telegram_communications", False)
    notices = MagicMock()
    confirmations = MagicMock()
    doctor_repo = MagicMock()
    doctor_repo.session = None
    doctor_repo.get_by_id.return_value = SimpleNamespace(telegram_chat_id="123")
    triggers = NotificationTriggers(notices, doctor_repo, confirmations)
    assignment = SimpleNamespace(
        id="a1", doctor_id="d1", service_date=datetime.now(UTC).date(),
        service_area_id="area1", service_start_at=datetime.now(UTC),
    )

    assert triggers.on_calendar_approved(actor_id="admin", assignments=[assignment]) == 0
    notices.queue.assert_not_called()
    confirmations.create_request.assert_not_called()


def test_mission_confirmation_does_not_create_notice_when_disabled(monkeypatch) -> None:
    monkeypatch.setattr(settings, "feature_telegram_communications", False)
    notices = MagicMock()
    confirmations = MagicMock()
    doctor_repo = MagicMock()
    doctor_repo.get_by_id.return_value = SimpleNamespace(telegram_chat_id="123")
    triggers = NotificationTriggers(notices, doctor_repo, confirmations)
    mission = SimpleNamespace(
        id="m1", mission_date=datetime.now(UTC).date(), location="Base Sur",
        description="Misión", mission_start_at=datetime.now(UTC),
    )
    participant = SimpleNamespace(doctor_id="d1")

    assert triggers.on_mission_confirmed(
        actor_id="admin", mission=mission, participants=[participant],
        encargado_phone=None,
    ) == 0
    notices.queue.assert_not_called()
    confirmations.create_request.assert_not_called()


def test_disabled_assignment_edit_skips_notification_lookup(monkeypatch) -> None:
    monkeypatch.setattr(settings, "feature_telegram_communications", False)
    notices = MagicMock()
    doctor_repo = MagicMock()
    doctor_repo.session.get.side_effect = RuntimeError("notification catalog lookup")
    triggers = NotificationTriggers(notices, doctor_repo)
    assignment = SimpleNamespace(
        id="a1", doctor_id="d1", service_date=datetime.now(UTC).date(),
        service_area_id="area1", service_start_at=datetime.now(UTC),
    )

    assert triggers.on_calendar_assignment_updated_after_approval(
        actor_id="admin", assignment=assignment, service_area_name="Emergencia"
    ) == 0
    doctor_repo.get_by_id.assert_not_called()
    notices.queue.assert_not_called()


def test_telegram_only_jobs_do_not_create_work_when_disabled(monkeypatch) -> None:
    monkeypatch.setattr(settings, "feature_telegram_communications", False)
    with patch(
        "backend.app.infrastructure.db.session.SessionLocal",
        side_effect=AssertionError("DB opened"),
    ):
        assert jobs.send_pre_service_reminders() == {"reminders_sent": 0}
        assert jobs.check_unconfirmed_escalamiento() == {"escalations": 0}
        assert jobs.process_overdue_confirmations() == {"expired": 0, "alerts_created": 0}


def test_manual_overdue_processing_does_not_expire_suspended_confirmations(
    monkeypatch,
) -> None:
    monkeypatch.setattr(settings, "feature_telegram_communications", False)
    repo = MagicMock()
    service = ConfirmationRequestService(repo)
    assert service.process_overdue() == {"expired": 0, "alerts_created": 0}
    repo.list_overdue.assert_not_called()


def test_feature_flags_hide_telegram_when_master_switch_is_off(monkeypatch) -> None:
    monkeypatch.setattr(settings, "feature_telegram_communications", False)
    monkeypatch.setattr(settings, "feature_telegram", True)
    assert get_feature_flags()["telegram"] is False


def test_reconciliation_previews_before_suppressing_pending_notices(
    db_session, monkeypatch
) -> None:
    from scripts.reconcile_telegram_communications import reconcile

    monkeypatch.setattr(settings, "feature_telegram_communications", True)
    service = NotificationService(NotificationRepository(db_session), FakeProvider())
    old = service.queue(
        notification_type="initial_assignment",
        idempotency_key="old:pending:1",
        recipient_doctor_id=None,
        recipient_phone="12345",
        payload={"message": "Antiguo"},
    )
    sent = service.queue(
        notification_type="initial_assignment",
        idempotency_key="old:sent:1",
        recipient_doctor_id=None,
        recipient_phone="12345",
        payload={"message": "Ya enviado"},
    )
    sent.status = "sent"
    db_session.commit()

    monkeypatch.setattr(settings, "feature_telegram_communications", False)
    preview = reconcile(db_session, apply=False)
    db_session.refresh(old)
    assert preview["notices"] == 1
    assert old.status == "pending"

    applied = reconcile(db_session, apply=True)
    db_session.refresh(old)
    db_session.refresh(sent)
    assert applied == preview
    assert old.status == "suppressed"
    assert sent.status == "sent"
    assert reconcile(db_session, apply=True)["notices"] == 0


def test_test_notify_cannot_enqueue_while_telegram_is_disabled(monkeypatch) -> None:
    from backend.app.api.routes.webhooks import test_notify

    monkeypatch.setattr(settings, "feature_telegram_communications", False)
    monkeypatch.setattr(settings, "app_env", "staging")
    monkeypatch.setattr(settings, "webhook_test_secret", "test-secret")
    session = MagicMock()
    request = SimpleNamespace(client=SimpleNamespace(host="127.0.0.1"))

    with pytest.raises(HTTPException) as exc:
        test_notify(request, secret="test-secret", session=session)
    assert exc.value.status_code == 503
    session.add.assert_not_called()


def test_suppressed_confirmation_cannot_be_answered_from_an_old_link() -> None:
    repo = MagicMock()
    repo.get_by_response_token.return_value = SimpleNamespace(
        id="confirmation-1", confirmation_type="service",
        status="suppressed", doctor_id="doctor-1",
    )

    with pytest.raises(ConfirmationRequestError) as exc:
        ConfirmationRequestService(repo).mark_confirmed_by_token(
            "old-token", response_channel="public_link"
        )

    assert exc.value.code == "confirmation_suppressed"
    repo.mark_response.assert_not_called()
