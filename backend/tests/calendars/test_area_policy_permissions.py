"""Role boundary for the calendar policy, without a database fixture."""

from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from backend.app.api.dependencies import get_current_user
from backend.app.api.routes.calendars import get_calendar_service
from backend.app.application.calendars.service import CalendarService
from backend.app.infrastructure.db.models.user import UserModel
from backend.app.infrastructure.db.session import get_db_session
from backend.app.main import create_app


def _client_for(role: str, *, superadmin: bool = False) -> tuple[TestClient, MagicMock]:
    now = datetime.now(UTC)
    user = UserModel(
        id="policy-user", email="policy@example.com", password_hash="hash",
        name="Policy User", role=role, is_superadmin=superadmin,
        permissions=["manage_calendars"], active=True,
        must_change_password=False, token_version=1,
        created_at=now, updated_at=now,
    )
    service = MagicMock(spec=CalendarService)
    service.list_calendars.return_value = []
    service.get_new_calendar_area_policy.return_value = "pista_disponible"
    app = create_app()
    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_calendar_service] = lambda: service
    app.dependency_overrides[get_db_session] = lambda: MagicMock()
    return TestClient(app), service


@pytest.mark.parametrize("role", ["admin", "encargado"])
def test_non_superadmin_cannot_read_or_change_policy_but_can_list_calendars(role):
    client, service = _client_for(role)

    assert client.get("/api/calendars").status_code == 200
    assert client.get("/api/calendars/area-policy").status_code == 403
    assert client.put(
        "/api/calendars/area-policy", json={"policy": "three_areas"},
    ).status_code == 403
    service.get_new_calendar_area_policy.assert_not_called()
    service.set_area_policy.assert_not_called()


def test_superadmin_can_read_and_change_policy():
    client, service = _client_for("admin", superadmin=True)

    assert client.get("/api/calendars/area-policy").json() == {
        "new_calendar_area_policy": "pista_disponible",
    }
    response = client.put(
        "/api/calendars/area-policy", json={"policy": "three_areas"},
    )
    assert response.status_code == 200
    service.set_area_policy.assert_called_once_with(
        actor_id="policy-user", policy="three_areas", calendar_id=None,
    )
