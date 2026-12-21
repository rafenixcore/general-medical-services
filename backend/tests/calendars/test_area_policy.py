"""A calendar keeps its area policy when the policy for new calendars changes."""

import pytest
from datetime import UTC, date, datetime
from uuid import uuid4
from sqlalchemy import select

from backend.app.application.audit.service import AuditService
from backend.app.application.calendars.errors import CalendarServiceError
from backend.app.application.calendars.service import CalendarService
from backend.app.infrastructure.db.models.audit import AuditEventModel
from backend.app.infrastructure.db.models.calendars import UnresolvedGapModel
from backend.app.infrastructure.db.models.catalogs import ServiceAreaModel
from backend.app.infrastructure.repositories.audit import AuditRepository
from backend.app.infrastructure.repositories.calendars import CalendarRepository
from backend.app.schemas.calendars import CalendarRead


def test_switch_applies_to_selected_empty_draft_and_future_calendars_only(db_session):
    service = CalendarService(CalendarRepository(db_session))
    december = service.create_calendar(actor_id="manager", year=2026, month=12, notes=None)
    january = service.create_calendar(actor_id="manager", year=2027, month=1, notes=None)

    service.set_area_policy(
        actor_id="manager",
        policy="pista_disponible",
        calendar_id=january.id,
    )
    february = service.create_calendar(actor_id="manager", year=2027, month=2, notes=None)

    assert december.area_policy == "three_areas"
    assert january.area_policy == "pista_disponible"
    assert february.area_policy == "pista_disponible"


def test_switch_refuses_to_change_approved_calendar_and_future_default(db_session):
    service = CalendarService(CalendarRepository(db_session))
    january = service.create_calendar(actor_id="manager", year=2027, month=1, notes=None)
    january.status = "approved"
    db_session.flush()

    with pytest.raises(CalendarServiceError) as exc:
        service.set_area_policy(
            actor_id="manager",
            policy="pista_disponible",
            calendar_id=january.id,
        )

    assert exc.value.code == "calendar_policy_locked"
    february = service.create_calendar(actor_id="manager", year=2027, month=2, notes=None)
    assert february.area_policy == "three_areas"


def test_switch_records_actor_and_both_policy_changes(db_session):
    service = CalendarService(
        CalendarRepository(db_session), audit=AuditService(AuditRepository(db_session))
    )
    january = service.create_calendar(actor_id="manager", year=2027, month=1, notes=None)

    service.set_area_policy(
        actor_id="manager", policy="pista_disponible", calendar_id=january.id,
    )

    events = list(db_session.scalars(select(AuditEventModel)))
    assert {(e.action_type, e.entity_id, e.actor_id) for e in events} >= {
        ("new_calendar_area_policy_changed", "new_calendar_area_policy", "manager"),
        ("calendar_area_policy_changed", january.id, "manager"),
    }
    assert january.area_policy_changed_by == "manager"
    assert january.area_policy_changed_at is not None


def test_calendar_read_exposes_persisted_area_policy(db_session):
    service = CalendarService(CalendarRepository(db_session))
    calendar = service.create_calendar(actor_id="manager", year=2027, month=1, notes=None)
    service.set_area_policy(
        actor_id="manager", policy="pista_disponible", calendar_id=calendar.id,
    )

    assert CalendarRead.model_validate(calendar).area_policy == "pista_disponible"


def test_switch_refuses_draft_with_existing_gaps(db_session):
    repo = CalendarRepository(db_session)
    service = CalendarService(repo)
    calendar = service.create_calendar(actor_id="manager", year=2027, month=1, notes=None)
    version = repo.get_latest_version(calendar.id)
    area = ServiceAreaModel(
        id=str(uuid4()), code="emergencia", display_name="Emergencia",
        active=True, required_for_daily_coverage=True, load_weight=2,
        created_at=datetime.now(UTC), updated_at=datetime.now(UTC),
    )
    db_session.add(area)
    db_session.flush()
    db_session.add(UnresolvedGapModel(
        id=str(uuid4()), calendar_version_id=version.id, service_date=date(2027, 1, 4),
        service_area_id=area.id, reason_code="no_doctor", created_at=datetime.now(UTC),
    ))
    db_session.flush()

    with pytest.raises(CalendarServiceError) as exc:
        service.set_area_policy(
            actor_id="manager", policy="pista_disponible", calendar_id=calendar.id,
        )

    assert exc.value.code == "calendar_policy_locked"
    assert calendar.area_policy == "three_areas"


def test_switch_keeps_new_pre_january_calendar_historical(db_session):
    service = CalendarService(CalendarRepository(db_session))
    service.set_area_policy(actor_id="manager", policy="pista_disponible")

    december = service.create_calendar(actor_id="manager", year=2026, month=12, notes=None)
    january = service.create_calendar(actor_id="manager", year=2027, month=1, notes=None)

    assert december.area_policy == "three_areas"
    assert january.area_policy == "pista_disponible"


def test_switch_refuses_two_area_policy_for_pre_january_draft(db_session):
    service = CalendarService(CalendarRepository(db_session))
    december = service.create_calendar(actor_id="manager", year=2026, month=12, notes=None)

    with pytest.raises(CalendarServiceError) as exc:
        service.set_area_policy(
            actor_id="manager", policy="pista_disponible", calendar_id=december.id,
        )

    assert exc.value.code == "area_policy_period_too_early"
    assert service.get_new_calendar_area_policy() == "three_areas"
