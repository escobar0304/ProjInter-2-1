"""Perfil do User da sessão (US_B012): RNF36, RNF37 e RF48."""

from datetime import date

import pytest

from app.extensions import db
from app.models import User


def _user(app, client):
    user_id = client.get("/api/v1/auth/me").get_json()["user"]["id"]
    with app.app_context():
        user = db.session.get(User, user_id)
        db.session.expunge(user)
        return user


def test_get_profile(login_as):
    client = login_as("registered_user", email="ana@teste.invalid")

    response = client.get("/api/v1/users/me")

    assert response.status_code == 200
    profile = response.get_json()
    assert profile["email"] == "ana@teste.invalid"
    assert profile["birth_date"] == "2008-05-01"
    assert profile["role"] == "registered_user"
    assert profile["school_year"] is None and profile["gender"] is None
    # Nunca devolve o hash da palavra-passe, tokens nem o estado da conta (RNF37).
    assert set(profile) == {
        "id",
        "name",
        "email",
        "birth_date",
        "school_year",
        "gender",
        "preferred_language",
        "photo_url",
        "role",
    }


def test_without_session_is_401(client):
    client.get("/api/v1/health")
    csrf = {"X-CSRFToken": client.get_cookie("csrf_token").value}

    assert client.get("/api/v1/users/me").status_code == 401
    patch = client.patch("/api/v1/users/me", json={"name": "X"}, headers=csrf)
    assert patch.status_code == 401
    assert patch.get_json()["code"] == "unauthorized"


def test_update_allowed_fields(app, login_as):
    client = login_as()

    response = client.patch(
        "/api/v1/users/me",
        json={
            "name": "  Ana Martins ",
            "school_year": 11,
            "gender": "female",
            "preferred_language": "en",
        },
        headers=client.csrf_headers,
    )

    assert response.status_code == 200
    profile = response.get_json()
    assert profile["name"] == "Ana Martins"
    assert profile["school_year"] == 11
    assert profile["gender"] == "female"
    assert profile["preferred_language"] == "en"
    assert client.get("/api/v1/users/me").get_json() == profile


def test_only_sent_fields_change(login_as):
    client = login_as()
    client.patch(
        "/api/v1/users/me",
        json={"school_year": 9, "gender": "male"},
        headers=client.csrf_headers,
    )

    profile = client.patch(
        "/api/v1/users/me", json={"gender": None}, headers=client.csrf_headers
    ).get_json()

    assert profile["school_year"] == 9
    assert profile["gender"] is None


def test_forbidden_fields_are_ignored(app, login_as):
    client = login_as()
    before = _user(app, client)

    response = client.patch(
        "/api/v1/users/me",
        json={
            "name": "Novo Nome",
            "birth_date": "2000-01-01",
            "email": "outro@teste.invalid",
            "role": "administrator",
            "role_id": 3,
            "account_status_id": 4,
            "password_hash": "x",
            "id": 999,
        },
        headers=client.csrf_headers,
    )

    assert response.status_code == 200
    after = _user(app, client)
    assert after.name == "Novo Nome"
    assert after.birth_date == before.birth_date == date(2008, 5, 1)
    assert after.email == before.email
    assert after.role_id == before.role_id
    assert after.account_status_id == before.account_status_id
    assert after.password_hash == before.password_hash


def test_only_changes_the_session_user(app, login_as):
    other = login_as(email="outro@teste.invalid")
    client = login_as()

    client.patch("/api/v1/users/me", json={"name": "Mudei"}, headers=client.csrf_headers)

    assert other.get("/api/v1/users/me").get_json()["name"] != "Mudei"


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({"name": "   "}, "name"),
        ({"name": "x" * 101}, "name"),
        ({"name": None}, "name"),
        ({"school_year": 6}, "school_year"),
        ({"school_year": None}, "school_year"),
        ({"gender": "unknown"}, "gender"),
        ({"preferred_language": "fr"}, "preferred_language"),
    ],
)
def test_invalid_values_are_rejected_by_field(app, login_as, body, field):
    client = login_as()
    before = _user(app, client)

    response = client.patch("/api/v1/users/me", json=body, headers=client.csrf_headers)

    assert response.status_code == 422
    assert response.get_json()["code"] == "validation_error"
    assert response.get_json()["field"] == field
    assert _user(app, client).name == before.name


def test_update_requires_csrf(login_as):
    client = login_as()

    response = client.patch("/api/v1/users/me", json={"name": "Sem token"})

    assert response.status_code == 400
    assert response.get_json()["code"] == "csrf_invalid"


def test_updated_at_changes_only_with_changes(app, login_as):
    client = login_as()
    before = _user(app, client).updated_at

    client.patch("/api/v1/users/me", json={}, headers=client.csrf_headers)
    assert _user(app, client).updated_at == before

    client.patch("/api/v1/users/me", json={"name": "Outro"}, headers=client.csrf_headers)
    assert _user(app, client).updated_at > before


def test_other_users_are_not_reachable(login_as):
    """Não há /users/<id> para o User: só o próprio perfil é acessível (RNF36)."""
    client = login_as()

    assert client.get("/api/v1/users/1").status_code == 404
