"""Início e fim de sessão (US_B011): ADR-0003, RNF29, RNF33 e RNF34."""

from datetime import UTC, date, datetime, timedelta

import pytest
from argon2 import PasswordHasher
from sqlalchemy import delete, select

from app import create_app
from app.auth.services import LOGIN_ACTION, email_key
from app.extensions import db
from app.models import AccountStatus, AuditEvent, Role, User
from app.security.passwords import hash_password

PASSWORD = "Literacia2026"
PASSWORD_HASH = hash_password(PASSWORD)
IP = "203.0.113.10"
OTHER_IP = "203.0.113.20"


@pytest.fixture(autouse=True)
def clean_tables(app):
    yield
    with app.app_context():
        db.session.execute(delete(AuditEvent))
        db.session.execute(delete(User))
        db.session.commit()


@pytest.fixture
def make_user(app):
    def make(email="ana@exemplo.invalid", status="active", role="registered_user", **fields):
        with app.app_context():
            user = User(
                name="Ana Silva",
                email=email,
                password_hash=fields.pop("password_hash", PASSWORD_HASH),
                birth_date=date(2008, 5, 1),
                role_id=db.session.scalar(select(Role.id).where(Role.code == role)),
                account_status_id=_status_id(status),
                **fields,
            )
            db.session.add(user)
            db.session.commit()
            return user.id

    return make


def _status_id(code):
    return db.session.scalar(select(AccountStatus.id).where(AccountStatus.code == code))


def _client(app, ip=IP):
    client = app.test_client()
    client.environ_base["REMOTE_ADDR"] = ip
    client.get("/api/v1/health")
    return client


def _csrf(client):
    return {"X-CSRFToken": client.get_cookie("csrf_token").value}


def _login(client, email="ana@exemplo.invalid", password=PASSWORD):
    return client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}, headers=_csrf(client)
    )


def _logins(app):
    with app.app_context():
        return db.session.scalars(
            select(AuditEvent).where(AuditEvent.action == LOGIN_ACTION).order_by(AuditEvent.id)
        ).all()


def _add_failures(app, count, ago, email="ana@exemplo.invalid", ip=IP):
    """Falhas antigas no registo de auditoria, a última `ago` antes de agora."""
    now = datetime.now(UTC)
    with app.app_context():
        for i in range(count):
            db.session.add(
                AuditEvent(
                    occurred_at=now - ago - timedelta(seconds=10 * (count - 1 - i)),
                    actor_type="user",
                    action=LOGIN_ACTION,
                    succeeded=False,
                    details={
                        "ip": ip,
                        "email_key": email_key(email),
                        "reason": "invalid_credentials",
                    },
                )
            )
        db.session.commit()


# --- Início de sessão -------------------------------------------------------------


def test_login_returns_session_user_and_me_works(app, make_user):
    user_id = make_user(role="manager")
    client = _client(app)

    response = _login(client, email="  ANA@exemplo.invalid ")

    assert response.status_code == 200
    assert response.get_json() == {
        "user": {
            "id": user_id,
            "name": "Ana Silva",
            "email": "ana@exemplo.invalid",
            "role": "manager",
            "preferred_language": "pt",
        }
    }
    cookie = client.get_cookie("session")
    assert cookie is not None and cookie.http_only and cookie.expires is not None
    me = client.get("/api/v1/auth/me")
    assert me.status_code == 200
    assert me.get_json()["user"]["id"] == user_id

    with app.app_context():
        assert db.session.get(User, user_id).last_login_at is not None
    [event] = _logins(app)
    assert event.succeeded and event.actor_user_id == user_id and event.target_id == user_id
    assert event.details == {"ip": IP, "email_key": email_key("ana@exemplo.invalid")}


def test_wrong_password_and_unknown_email_get_the_same_answer(app, make_user):
    user_id = make_user()

    wrong = _login(_client(app), password="errada123")
    unknown = _login(_client(app, OTHER_IP), email="ninguem@exemplo.invalid")

    assert wrong.status_code == unknown.status_code == 401
    assert wrong.get_json() == unknown.get_json()
    assert wrong.get_json()["code"] == "invalid_credentials"
    events = _logins(app)
    assert [e.succeeded for e in events] == [False, False]
    assert [e.target_id for e in events] == [user_id, None]
    assert all(e.actor_user_id is None for e in events)
    # Nada do que foi escrito fica no registo: nem a palavra-passe, nem o email.
    assert "errada123" not in str(events[0].details)
    assert "ninguem" not in str(events[1].details)


@pytest.mark.parametrize(
    ("status", "code"),
    [
        ("pending_verification", "email_not_verified"),
        ("pending_consent", "consent_pending"),
        ("suspended", "account_suspended"),
        ("deactivated", "account_deactivated"),
    ],
)
def test_inactive_account_reason_only_with_right_password(app, make_user, status, code):
    make_user(status=status)

    right = _login(_client(app))
    wrong = _login(_client(app, OTHER_IP), password="errada123")

    assert right.status_code == 403
    assert right.get_json()["code"] == code
    assert wrong.get_json()["code"] == "invalid_credentials"
    assert _client(app).get("/api/v1/auth/me").status_code == 401


def test_login_requires_csrf_token(app, make_user):
    make_user()
    client = _client(app)

    response = client.post(
        "/api/v1/auth/login", json={"email": "ana@exemplo.invalid", "password": PASSWORD}
    )

    assert response.status_code == 400
    assert response.get_json()["code"] == "csrf_invalid"


def test_login_validates_body(app):
    client = _client(app)

    response = client.post("/api/v1/auth/login", json={"email": ""}, headers=_csrf(client))

    assert response.status_code == 422
    assert response.get_json()["code"] == "validation_error"


def test_old_password_hash_is_upgraded(app, make_user):
    weak_hash = PasswordHasher(time_cost=1, memory_cost=8192).hash(PASSWORD)
    user_id = make_user(password_hash=weak_hash)

    assert _login(_client(app)).status_code == 200

    with app.app_context():
        assert db.session.get(User, user_id).password_hash != weak_hash


# --- Sessão --------------------------------------------------------------------


def test_me_without_session_is_401(app):
    response = _client(app).get("/api/v1/auth/me")

    assert response.status_code == 401
    assert response.get_json()["code"] == "unauthorized"


def test_logout_ends_session(app, make_user):
    make_user()
    client = _client(app)
    _login(client)

    response = client.post("/api/v1/auth/logout", headers=_csrf(client))

    assert response.status_code == 204
    assert client.get("/api/v1/auth/me").status_code == 401
    # Sem sessão, terminar a sessão continua a responder 204.
    assert client.post("/api/v1/auth/logout", headers=_csrf(client)).status_code == 204


def test_login_starts_a_new_session(app, make_user):
    make_user()
    client = _client(app)
    with client.session_transaction() as session:
        session["from_before_login"] = True

    _login(client)

    with client.session_transaction() as session:
        assert "from_before_login" not in session
        assert session.permanent


def test_suspended_account_loses_access_on_next_request(app, make_user):
    user_id = make_user()
    client = _client(app)
    _login(client)

    with app.app_context():
        db.session.get(User, user_id).account_status_id = _status_id("suspended")
        db.session.commit()

    assert client.get("/api/v1/auth/me").status_code == 401


def test_password_change_ends_other_sessions(app, make_user):
    user_id = make_user()
    client = _client(app)
    _login(client)

    with app.app_context():
        db.session.get(User, user_id).session_version += 1
        db.session.commit()

    assert client.get("/api/v1/auth/me").status_code == 401


def test_session_expires_after_12_hours(app, make_user):
    make_user()
    client = _client(app)
    _login(client)
    with client.session_transaction() as session:
        session["login_at"] = (datetime.now(UTC) - timedelta(hours=12, minutes=1)).timestamp()

    assert client.get("/api/v1/auth/me").status_code == 401


def test_idle_timeout_is_30_minutes(app):
    assert app.config["PERMANENT_SESSION_LIFETIME"] == timedelta(minutes=30)
    assert app.config["SESSION_REFRESH_EACH_REQUEST"]


# --- Limite de tentativas (RNF29) -----------------------------------------------------


def test_five_failures_lock_the_account_for_that_ip(app, make_user):
    make_user()
    _add_failures(app, 5, ago=timedelta(minutes=5))

    locked = _login(_client(app))

    assert locked.status_code == 429
    assert locked.get_json()["code"] == "too_many_attempts"
    assert 9 * 60 < int(locked.headers["Retry-After"]) <= 10 * 60
    assert "10 minutos" in locked.get_json()["message"]
    # Noutro IP a conta continua a funcionar.
    assert _login(_client(app, OTHER_IP)).status_code == 200


def test_lock_ends_after_15_minutes(app, make_user):
    make_user()
    _add_failures(app, 5, ago=timedelta(minutes=16))

    assert _login(_client(app)).status_code == 200


def test_four_failures_do_not_lock(app, make_user):
    make_user()
    _add_failures(app, 4, ago=timedelta(minutes=1))

    assert _login(_client(app)).status_code == 200


def test_twenty_failures_lock_the_ip_for_any_account(app, make_user):
    make_user()
    for i in range(20):
        _add_failures(app, 1, ago=timedelta(minutes=2), email=f"outro{i}@exemplo.invalid")

    assert _login(_client(app)).status_code == 429
    assert _login(_client(app, OTHER_IP)).status_code == 200


def test_failures_on_one_account_delay_the_next_attempt(app, make_user):
    make_user()

    first = _login(_client(app), password="errada123")
    second = _login(_client(app, OTHER_IP))

    assert first.status_code == 401
    assert second.status_code == 429
    assert second.headers["Retry-After"] == "1"
    assert "um pouco" in second.get_json()["message"]


def test_delay_grows_and_is_capped(app, make_user):
    make_user()
    # 8 falhas seguidas de vários IPs: 2^7 = 128 s, limitado a 30 s.
    for i in range(8):
        _add_failures(app, 1, ago=timedelta(seconds=5), ip=f"198.51.100.{i}")

    response = _login(_client(app))

    assert response.status_code == 429
    assert 24 <= int(response.headers["Retry-After"]) <= 25


def test_success_resets_the_delay(app, make_user):
    make_user()
    _add_failures(app, 3, ago=timedelta(minutes=2))
    assert _login(_client(app, OTHER_IP)).status_code == 200

    # Depois do sucesso, uma falha nova só atrasa 1 segundo, e não 8.
    _login(_client(app, OTHER_IP), password="errada123")
    response = _login(_client(app, OTHER_IP))
    assert response.headers["Retry-After"] == "1"


def test_rejected_attempts_are_recorded_but_do_not_count(app, make_user):
    make_user()
    _add_failures(app, 5, ago=timedelta(minutes=1))

    for _ in range(3):
        _login(_client(app))

    reasons = [e.details.get("reason") for e in _logins(app)]
    assert reasons.count("too_many_attempts") == 3
    assert reasons.count("invalid_credentials") == 5


def test_client_ip_comes_from_proxy_only_when_trusted(app, make_user):
    proxied = create_app(
        "testing",
        {"SQLALCHEMY_DATABASE_URI": app.config["SQLALCHEMY_DATABASE_URI"], "TRUSTED_PROXIES": 1},
    )
    make_user()
    client = _client(proxied, ip="172.18.0.5")
    client.post(
        "/api/v1/auth/login",
        json={"email": "ana@exemplo.invalid", "password": PASSWORD},
        headers={**_csrf(client), "X-Forwarded-For": IP},
    )

    assert _logins(proxied)[0].details["ip"] == IP
    with proxied.app_context():
        db.engine.dispose()
