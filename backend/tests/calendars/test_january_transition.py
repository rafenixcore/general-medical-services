"""January transition keeps the former schedule visible as a historical version."""

from datetime import UTC, date, datetime
from uuid import uuid4

import pytest

from backend.app.application.calendars.errors import CalendarServiceError
from backend.app.application.calendars.service import CalendarService
from backend.app.application.calendars.assignment_service import AssignmentService
from backend.app.application.reports.report_service import ReportService
from backend.app.infrastructure.db.models.calendars import CalendarAssignmentModel
from backend.app.infrastructure.db.models.catalogs import ServiceAreaModel
from backend.app.infrastructure.db.models.doctors import DoctorModel
from backend.app.infrastructure.repositories.calendars import CalendarRepository
from backend.app.infrastructure.repositories.availability import AvailabilityRepository
from backend.app.infrastructure.repositories.doctors import DoctorRepository
from backend.app.infrastructure.repositories.notifications import NotificationRepository


def test_january_transition_archives_assignments_and_opens_empty_two_area_version(db_session):
    repo = CalendarRepository(db_session)
    service = CalendarService(repo)
    calendar = service.create_calendar(actor_id="manager", year=2027, month=1, notes=None)
    original = repo.get_latest_version(calendar.id)
    now = datetime.now(UTC)
    area = ServiceAreaModel(
        id=str(uuid4()), code="emergencia", display_name="Emergencia",
        active=True, required_for_daily_coverage=True, load_weight=2,
        created_at=now, updated_at=now,
    )
    pista = ServiceAreaModel(
        id=str(uuid4()), code="pista", display_name="Pista",
        active=True, required_for_daily_coverage=True, load_weight=1,
        created_at=now, updated_at=now,
    )
    disponible = ServiceAreaModel(
        id=str(uuid4()), code="disponible", display_name="Disponible",
        active=True, required_for_daily_coverage=True, load_weight=1,
        created_at=now, updated_at=now,
    )
    doctor = DoctorModel(
        id=str(uuid4()), name="Médico histórico", normalized_name="medico historico",
        sex="male", whatsapp_phone="", created_at=now, updated_at=now,
    )
    db_session.add_all([area, pista, disponible, doctor])
    db_session.flush()
    assignment = CalendarAssignmentModel(
        id=str(uuid4()), calendar_version_id=original.id,
        service_date=date(2027, 1, 8), service_area_id=area.id,
        doctor_id=doctor.id, assignment_source="manual", created_at=now,
    )
    repo.add_assignment(assignment)

    active = service.transition_january_to_two_areas(
        actor_id="manager", calendar_id=calendar.id,
    )

    db_session.refresh(original)
    assert calendar.area_policy == "pista_disponible"
    assert service.get_new_calendar_area_policy() == "pista_disponible"
    assert original.status == "archived"
    assert original.area_policy == "three_areas"
    assert [a.id for a in repo.list_assignments(original.id)] == [assignment.id]
    assert repo.list_assignments_in_date_range(date(2027, 1, 8), date(2027, 1, 8)) == []
    assert repo.delete_assignments_for_doctor_in_active_calendars(doctor.id)[0] == 0
    assert repo.delete_assignments_for_doctor_in_range(doctor.id, date(2027, 1, 1))[0] == 0
    assert [a.id for a in repo.list_assignments(original.id)] == [assignment.id]

    reports = ReportService(repo, NotificationRepository(db_session), DoctorRepository(db_session))
    historical = reports.build_full_calendar_by_id(calendar.id, version_id=original.id)
    operational = reports.build_full_calendar_by_id(calendar.id)
    assert historical["area_codes"] == ["emergencia", "pista", "disponible"]
    assert historical["summary"]["total_services"] == 1
    assert operational["summary"]["total_services"] == 0
    assert operational["area_codes"] == ["pista", "disponible"]
    assert active.id != original.id
    assert active.version_number == 2
    assert active.status == "draft"
    assert active.area_policy == "pista_disponible"
    assert repo.list_assignments(active.id) == []
    assert len(repo.list_weeks_by_version(active.id)) == 4
    assert {w.calendar_version_id for w in repo.list_weeks(calendar.id)} == {active.id}

    assignments = AssignmentService(
        repo, DoctorRepository(db_session), AvailabilityRepository(db_session),
    )
    with pytest.raises(CalendarServiceError) as exc:
        assignments.remove_assignment(actor_id="manager", assignment_id=assignment.id)
    assert exc.value.code == "version_is_approved"
    assert [a.id for a in repo.list_assignments(original.id)] == [assignment.id]

    with pytest.raises(CalendarServiceError) as exc:
        service.approve_week(actor_id="manager", week_id=repo.list_weeks_by_version(original.id)[0].id)
    assert exc.value.code == "week_locked"
    with pytest.raises(CalendarServiceError) as exc:
        service.approve_version(actor_id="manager", calendar_id=calendar.id, version_number=1, notes=None)
    assert exc.value.code == "version_is_approved"

    with pytest.raises(CalendarServiceError):
        service.transition_january_to_two_areas(actor_id="manager", calendar_id=calendar.id)
