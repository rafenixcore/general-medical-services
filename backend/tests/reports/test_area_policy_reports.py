"""Reports follow the persisted area policy of each calendar."""

from datetime import date
from io import BytesIO
from types import SimpleNamespace as Row
from unittest.mock import MagicMock

import pytest

from backend.app.application.reports.report_service import ReportService


@pytest.fixture
def fixture():
    calendars = MagicMock()
    doctors = MagicMock()
    service = ReportService(calendar_repo=calendars, notification_repo=MagicMock(), doctor_repo=doctors)
    areas = [
        Row(id="e", code="emergencia", display_name="Emergencia"),
        Row(id="p", code="pista", display_name="Pista"),
        Row(id="d", code="disponible", display_name="Disponible"),
    ]
    calendars.list_service_areas.return_value = areas
    calendars.get_latest_version.return_value = Row(id="v")
    doctors.list_all.return_value = [Row(id="doctor", name="Doctor", rank_id=None, whatsapp_phone="")]
    doctors.list_with_filters.return_value = [Row(id="doctor", name="Doctor", rank=None, sex=None, department=None)]
    return service, calendars, doctors


def _assignment(area, day=4):
    return Row(service_area_id=area, doctor_id="doctor", service_date=date(2027, 1, day), assignment_source="manual")


def test_monthly_grid_uses_two_area_policy(fixture):
    service, calendars, _ = fixture
    calendars.get_calendar_by_period.side_effect = lambda y, m: Row(id="jan", year=y, month=m, area_policy="pista_disponible") if (y, m) == (2027, 1) else None
    calendars.list_assignments.return_value = [_assignment("e"), _assignment("p")]

    grid = service.build_full_calendar(year=2027, month=1)

    assert grid["area_codes"] == ["pista", "disponible"]
    assert grid["summary"]["total_services"] == 1
    assert grid["summary"]["gaps"] == 61
    assert "Emergencia" not in grid["rows"][3]["cells"]


def test_weekly_export_omits_emergency_for_two_area_calendar(fixture):
    service, calendars, _ = fixture
    calendars.get_calendar_by_period.return_value = Row(id="jan", year=2027, month=1, area_policy="pista_disponible")
    calendars.list_assignments.return_value = [_assignment("e"), _assignment("p")]
    service.generate_weekly_schedule_pdf = MagicMock(return_value=b"pdf")

    service.build_weekly_schedule(year=2027, month=1)

    rows = service.generate_weekly_schedule_pdf.call_args.args[0]
    assert [item["location"] for item in rows[0]["assignments"]] == ["Pista"]


def test_excel_export_omits_emergency_for_two_area_calendar(fixture):
    from openpyxl import load_workbook

    service, calendars, _ = fixture
    calendars.get_calendar_by_id.return_value = Row(id="jan", year=2027, month=1, area_policy="pista_disponible")
    calendars.list_assignments.return_value = [_assignment("e"), _assignment("p")]

    workbook = load_workbook(BytesIO(service.generate_calendar_excel("jan")))

    assert list(workbook.active.values)[1:] == [("2027-01-04", "p", "doctor", "manual")]


def test_coverage_counts_only_areas_of_each_calendar(fixture):
    service, calendars, _ = fixture
    calendars.get_calendar_by_period.side_effect = lambda y, m: Row(id=f"{y}-{m}", area_policy="three_areas" if m == 12 else "pista_disponible")
    calendars.list_assignments.return_value = []

    result = service.generate_coverage(year_start=2026, month_start=12, year_end=2027, month_end=1)

    by_area = {row["area_name"]: row for row in result["by_area"]}
    assert by_area["Emergencia"]["days_uncovered"] == 31
    assert by_area["Pista"]["days_uncovered"] == 62
    assert result["total_gaps"] == 155


def test_workload_excludes_emergency_and_declares_two_areas(fixture):
    service, calendars, _ = fixture
    calendars.get_calendar_by_period.return_value = Row(id="jan", area_policy="pista_disponible")
    calendars.list_assignments.return_value = [_assignment("e"), _assignment("p")]

    result = service.generate_workload(year=2027, month=1)

    assert result["area_codes"] == ["pista", "disponible"]
    assert result["total_services"] == 1
    assert result["entries"][0]["pista"] == 1
    assert "emergencia" not in result["entries"][0]
