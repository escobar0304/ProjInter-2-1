"""Recuperação da palavra-passe (US_C019): UC08, RF06, RNF32 e RNF41."""

import logging
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import delete, select, update

from app.auth.recovery import REQUEST_MESSAGE
from app.extensions import db
from app.models import AccountStatus, AuditEvent, User, UserToken

NEW_PASSWORD = "NovaSenha2027"


@pytest.fixture(autouse=True)
def caplog_info(caplog):
    caplog.set_level(logging.INFO)
    return caplog


@pytest.fixture(autouse=True)
def clean_audit(app):
    yield
    with app.app_context():
        db.session.execute(delete(AuditEvent))
        db.session.commit()


def _post(client, path, body):
    headers = {"X-CSRFToken": client.get_cookie("csrf_token").value}
    return client.post(f"/api/v1/auth{path}", json=body, headers=headers)


def _client(app):
    client = app.test_client()
    client.get("/api/v1/health")
    return client


def _reset_links(caplog):
    path = "/recuperar-palavra-passe/nova?token="
    return [
        r.getMessage().split(path)[1].split()[0] for r in caplog.records if path in r.getMessage()
    ]


def _request(client, email):
    return _post(client, "/password-reset", {"email": email})


def test_same_answer_with_and_without_account(app, login_as, caplog_info):
    user_client = login_as("registered_user", email="joana@teste.invalid")
    client = _client(app)

    existing = _request(client, "Joana@Teste.invalid")
    missing = _request(client, "ninguem@teste.invalid")
    assert existing.status_code == missing.status_code == 202
    assert existing.get_json() == missing.get_json() == {"message": REQUEST_MESSAGE}
    assert len(_reset_links(caplog_info)) == 1
    assert user_client.get("/api/v1/auth/me").status_code == 200


def test_reset_changes_the_password_and_ends_other_sessions(app, login_as, caplog_info):
    user_client = login_as("registered_user", email="joana@teste.invalid")
    client = _client(app)
    _request(client, "joana@teste.invalid")
    token = _reset_links(caplog_info)[-1]

    response = _post(client, "/password-reset/confirm", {"token": token, "password": NEW_PASSWORD})
    assert response.status_code == 204
    assert user_client.get("/api/v1/auth/me").status_code == 401

    login = _post(client, "/login", {"email": "joana@teste.invalid", "password": NEW_PASSWORD})
    assert login.status_code == 200
    assert any("palavra-passe foi alterada" in r.getMessage() for r in caplog_info.records)
    assert NEW_PASSWORD not in caplog_info.text

    with app.app_context():
        stored = db.session.scalars(select(UserToken.token_hash)).all()
        assert token not in stored


def test_link_works_only_once(app, login_as, caplog_info):
    login_as("registered_user", email="joana@teste.invalid")
    client = _client(app)
    _request(client, "joana@teste.invalid")
    token = _reset_links(caplog_info)[-1]

    body = {"token": token, "password": NEW_PASSWORD}
    assert _post(client, "/password-reset/confirm", body).status_code == 204
    second = _post(client, "/password-reset/confirm", body | {"password": "OutraSenha2028"})
    assert second.status_code == 400
    assert second.get_json()["code"] == "invalid_token"


def test_expired_link_is_rejected(app, login_as, caplog_info):
    login_as("registered_user", email="joana@teste.invalid")
    client = _client(app)
    _request(client, "joana@teste.invalid")
    with app.app_context():
        db.session.execute(
            update(UserToken).values(
                created_at=datetime.now(UTC) - timedelta(hours=2),
                expires_at=datetime.now(UTC) - timedelta(hours=1),
            )
        )
        db.session.commit()

    response = _post(
        client,
        "/password-reset/confirm",
        {"token": _reset_links(caplog_info)[-1], "password": NEW_PASSWORD},
    )
    assert response.status_code == 400


def test_new_request_invalidates_the_previous_link(app, login_as, caplog_info):
    login_as("registered_user", email="joana@teste.invalid")
    client = _client(app)
    _request(client, "joana@teste.invalid")
    _request(client, "joana@teste.invalid")
    first, second = _reset_links(caplog_info)

    body = {"password": NEW_PASSWORD}
    assert _post(client, "/password-reset/confirm", body | {"token": first}).status_code == 400
    assert _post(client, "/password-reset/confirm", body | {"token": second}).status_code == 204


def test_new_password_follows_the_rules(app, login_as, caplog_info):
    login_as("registered_user", email="joana@teste.invalid")
    client = _client(app)
    _request(client, "joana@teste.invalid")
    response = _post(
        client,
        "/password-reset/confirm",
        {"token": _reset_links(caplog_info)[-1], "password": "sonumerosnao"},
    )
    assert response.status_code == 422
    assert response.get_json()["field"] == "password"


def test_inactive_account_gets_no_link(app, login_as, caplog_info):
    login_as("registered_user", email="joana@teste.invalid")
    with app.app_context():
        user = db.session.scalar(select(User).where(User.email == "joana@teste.invalid"))
        user.account_status_id = db.session.scalar(
            select(AccountStatus.id).where(AccountStatus.code == "suspended")
        )
        db.session.commit()
    assert _request(_client(app), "joana@teste.invalid").status_code == 202
    assert _reset_links(caplog_info) == []


def test_requests_are_limited_per_email(app):
    client = _client(app)
    for _ in range(3):
        assert _request(client, "alguem@teste.invalid").status_code == 202
    response = _request(client, "alguem@teste.invalid")
    assert response.status_code == 429
    assert response.headers["Retry-After"]
    # Outro email, do mesmo IP, ainda pode pedir.
    assert _request(client, "outra@teste.invalid").status_code == 202


def test_requests_are_limited_per_ip(app):
    client = _client(app)
    for number in range(10):
        assert _request(client, f"pessoa{number}@teste.invalid").status_code == 202
    assert _request(client, "mais.uma@teste.invalid").status_code == 429
