"""Verificação das permissões de cada Role (RNF24) e a fixture login_as."""

import pytest

from app.security.permissions import permission_required


@pytest.fixture
def app_with_route(app):
    @app.get("/api/v1/test-indicators")
    @permission_required("indicator.view")
    def indicators():
        return {"ok": True}

    return app


def test_without_session_is_401(app_with_route):
    response = app_with_route.test_client().get("/api/v1/test-indicators")

    assert response.status_code == 401
    assert response.get_json()["code"] == "unauthorized"


def test_role_without_permission_is_403(app_with_route, login_as):
    response = login_as("registered_user").get("/api/v1/test-indicators")

    assert response.status_code == 403
    assert response.get_json()["code"] == "forbidden"


@pytest.mark.parametrize("role", ["manager", "administrator"])
def test_role_with_permission_is_allowed(app_with_route, login_as, role):
    assert login_as(role).get("/api/v1/test-indicators").status_code == 200


def test_login_as_gives_a_session_for_unsafe_requests(login_as):
    client = login_as("manager")

    assert client.get("/api/v1/auth/me").get_json()["user"]["role"] == "manager"
    assert client.post("/api/v1/auth/logout", headers=client.csrf_headers).status_code == 204
