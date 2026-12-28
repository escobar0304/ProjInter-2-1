"""Consentimento parental (US_C019): UC05, UC06, RF04, RF45, RF49 e D12 (maioridade)."""

import logging
from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import delete, select, update

from app import create_app
from app.auth.consent import RETENTION, apply_majority_to_all, erase_expired
from app.auth.services import _status_id
from app.extensions import db
from app.models import AuditEvent, LegalDocument, ParentalConsent, User

PASSWORD = "Literacia2026"
TODAY = date.today()
MINOR_BIRTH = date(TODAY.year - 14, 1, 1).isoformat()
MINOR = "rita@exemplo.invalid"
GUARDIAN = "mae.rita@exemplo.invalid"


@pytest.fixture(autouse=True)
def legal_documents(app):
    with app.app_context():
        db.session.add_all(
            LegalDocument(kind=kind, version="v1", language_code="pt", content="Texto legal.")
            for kind in ("privacy_policy", "parental_consent")
        )
        db.session.commit()
    yield
    with app.app_context():
        db.session.execute(delete(AuditEvent))
        db.session.execute(delete(User))
        db.session.execute(delete(LegalDocument))
        db.session.commit()


@pytest.fixture
def caplog_info(caplog):
    caplog.set_level(logging.INFO)
    return caplog


def _client(app):
    client = app.test_client()
    client.get("/api/v1/health")
    return client


def _post(client, path, body):
    headers = {"X-CSRFToken": client.get_cookie("csrf_token").value}
    return client.post(f"/api/v1/auth{path}", json=body, headers=headers)


def _link(caplog, path):
    """Token do último email com este link (o serviço de email escreve no log nos testes)."""
    tokens = [
        record.getMessage().split(f"{path}?token=")[1].split()[0]
        for record in caplog.records
        if f"{path}?token=" in record.getMessage()
    ]
    assert tokens, f"Nenhum email com o link {path}."
    return tokens[-1]


def _emails_to(caplog, address):
    return [
        r.getMessage()
        for r in caplog.records
        if f"Email simulado para {address} " in r.getMessage()
    ]


def _status(app, email=MINOR):
    with app.app_context():
        return db.session.scalar(select(User).where(User.email == email)).account_status.code


def _consent(app):
    with app.app_context():
        consent = db.session.scalar(select(ParentalConsent))
        db.session.expunge(consent)
        return consent


def _register_minor(app, caplog, verify=True):
    """Minor registado (e com o email confirmado): fica à espera do consentimento."""
    client = _client(app)
    response = _post(
        client,
        "/register",
        {
            "name": "Rita Sousa",
            "email": MINOR,
            "password": PASSWORD,
            "birth_date": MINOR_BIRTH,
            "school_year": 9,
            "preferred_language": "pt",
            "guardian_email": GUARDIAN,
            "privacy_accepted": True,
        },
    )
    assert response.status_code == 201
    if verify:
        token = _link(caplog, "/verificar-email")
        assert _post(client, "/verify-email", {"token": token}).status_code == 200
    return client, _link(caplog, "/consentimento")


def _login(client, email=MINOR):
    return _post(client, "/login", {"email": email, "password": PASSWORD})


def _make_adult(app, email=MINOR):
    with app.app_context():
        db.session.execute(
            update(User)
            .where(User.email == email)
            .values(birth_date=date(TODAY.year - 18, 1, 1) - timedelta(days=1))
        )
        db.session.commit()


# --- Pedido e decisão (UC05) --------------------------------------------------------


def test_lookup_shows_the_request_and_the_legal_text(app, caplog_info):
    client, token = _register_minor(app, caplog_info)
    response = _post(client, "/consent/lookup", {"token": token})
    assert response.status_code == 200
    body = response.get_json()
    assert body["status"] == "pending"
    assert body["minor_name"] == "Rita Sousa"
    assert body["guardian_email"] == GUARDIAN
    assert body["document"] == "Texto legal."
    assert body["document_version"] == "v1"


def test_unknown_token_is_rejected(app):
    client = _client(app)
    for path in ("/consent/lookup", "/consent/revocation/lookup", "/consent/revoke"):
        response = _post(client, path, {"token": "nao-existe"})
        assert response.status_code == 400
        assert response.get_json()["code"] == "invalid_token"


def test_accept_activates_the_account_and_sends_the_revocation_link(app, caplog_info):
    client, token = _register_minor(app, caplog_info)
    assert _login(client).get_json()["code"] == "consent_pending"

    response = _post(client, "/consent/decide", {"token": token, "decision": "accept"})
    assert response.status_code == 200
    assert response.get_json()["status"] == "accepted"
    assert response.get_json()["decided_at"]
    assert _status(app) == "active"
    assert _link(caplog_info, "/consentimento/revogar")
    assert _login(client).status_code == 200

    with app.app_context():
        event = db.session.scalar(select(AuditEvent).where(AuditEvent.action == "consent.accept"))
        assert event.actor_type == "guardian"


def test_accept_before_email_verification_waits_for_the_email(app, caplog_info):
    client, token = _register_minor(app, caplog_info, verify=False)
    _post(client, "/consent/decide", {"token": token, "decision": "accept"})
    assert _status(app) == "pending_verification"

    _post(client, "/verify-email", {"token": _link(caplog_info, "/verificar-email")})
    assert _status(app) == "active"


def test_refuse_deactivates_the_account(app, caplog_info):
    client, token = _register_minor(app, caplog_info)
    response = _post(client, "/consent/decide", {"token": token, "decision": "refuse"})
    assert response.get_json()["status"] == "refused"
    assert _status(app) == "deactivated"
    assert _login(client).status_code == 403
    assert not any("/consentimento/revogar" in r.getMessage() for r in caplog_info.records)


def test_decision_is_taken_only_once(app, caplog_info):
    client, token = _register_minor(app, caplog_info)
    _post(client, "/consent/decide", {"token": token, "decision": "accept"})
    response = _post(client, "/consent/decide", {"token": token, "decision": "refuse"})
    assert response.status_code == 409
    assert response.get_json()["code"] == "consent_already_decided"
    assert _status(app) == "active"


def test_expired_request_cannot_be_answered(app, caplog_info):
    client, token = _register_minor(app, caplog_info)
    with app.app_context():
        db.session.execute(
            update(ParentalConsent).values(
                requested_at=datetime.now(UTC) - timedelta(days=8),
                expires_at=datetime.now(UTC) - timedelta(days=1),
            )
        )
        db.session.commit()

    assert _post(client, "/consent/lookup", {"token": token}).get_json()["status"] == "expired"
    response = _post(client, "/consent/decide", {"token": token, "decision": "accept"})
    assert response.status_code == 410
    assert response.get_json()["code"] == "consent_expired"
    assert _status(app) == "pending_consent"


def test_decision_must_be_accept_or_refuse(app, caplog_info):
    client, token = _register_minor(app, caplog_info)
    response = _post(client, "/consent/decide", {"token": token, "decision": "talvez"})
    assert response.status_code == 422
    assert response.get_json()["field"] == "decision"


# --- Revogação (UC06, RF45) ---------------------------------------------------------


def _accepted(app, caplog):
    client, token = _register_minor(app, caplog)
    _post(client, "/consent/decide", {"token": token, "decision": "accept"})
    return client, _link(caplog, "/consentimento/revogar")


def test_revoke_suspends_the_account_and_ends_the_session(app, caplog_info):
    client, revocation = _accepted(app, caplog_info)
    assert _login(client).status_code == 200

    guardian = _client(app)
    lookup = _post(guardian, "/consent/revocation/lookup", {"token": revocation})
    assert lookup.get_json()["status"] == "accepted"

    response = _post(guardian, "/consent/revoke", {"token": revocation})
    assert response.status_code == 200
    assert response.get_json()["status"] == "revoked"
    assert response.get_json()["revoked_at"]
    assert _status(app) == "suspended"
    assert client.get("/api/v1/auth/me").status_code == 401
    assert _emails_to(caplog_info, MINOR)[-1].count("suspensa")


def test_revocation_link_works_only_once(app, caplog_info):
    client, revocation = _accepted(app, caplog_info)
    _post(client, "/consent/revoke", {"token": revocation})
    response = _post(client, "/consent/revoke", {"token": revocation})
    assert response.status_code == 409
    assert response.get_json()["code"] == "consent_not_active"


def test_request_link_does_not_revoke(app, caplog_info):
    client, _ = _accepted(app, caplog_info)
    token = _link(caplog_info, "/consentimento")
    response = _post(client, "/consent/revoke", {"token": token})
    assert response.status_code == 400


# --- Maioridade (D12) ---------------------------------------------------------------


def test_at_18_the_revocation_link_stops_working(app, caplog_info):
    client, revocation = _accepted(app, caplog_info)
    _make_adult(app)

    lookup = _post(client, "/consent/revocation/lookup", {"token": revocation})
    assert lookup.get_json()["status"] == "expired"
    response = _post(client, "/consent/revoke", {"token": revocation})
    assert response.status_code == 409
    assert response.get_json()["code"] == "user_is_adult"
    assert _status(app) == "active"
    assert _emails_to(caplog_info, GUARDIAN)[-1].count("18 anos")
    assert _emails_to(caplog_info, MINOR)[-1].count("18 anos")


def test_at_18_a_pending_account_is_activated_at_login(app, caplog_info):
    client, _ = _register_minor(app, caplog_info)
    _make_adult(app)

    assert _login(client).status_code == 200
    assert _status(app) == "active"
    assert _consent(app).status == "expired"
    # O Guardian nunca autorizou: não recebe o aviso da maioridade.
    assert len(_emails_to(caplog_info, GUARDIAN)) == 1


def test_daily_command_applies_majority(app, caplog_info):
    _accepted(app, caplog_info)
    with app.app_context():
        assert apply_majority_to_all() == 0
    _make_adult(app)
    with app.app_context():
        assert apply_majority_to_all() == 1
        assert apply_majority_to_all() == 0
        assert (
            db.session.scalar(
                select(AuditEvent).where(AuditEvent.action == "consent.majority")
            ).actor_type
            == "system"
        )

    result = create_app(
        "testing", {"SQLALCHEMY_DATABASE_URI": app.config["SQLALCHEMY_DATABASE_URI"]}
    )
    output = result.test_cli_runner().invoke(args=["auth", "maioridade"]).output
    assert "Contas atualizadas: 0" in output


# --- Eliminação dos dados (RF49, RNF43) ---------------------------------------------


def _minor_exists(app):
    with app.app_context():
        return db.session.scalar(select(User).where(User.email == MINOR)) is not None


def _days_later(days):
    return datetime.now(UTC) + timedelta(days=days)


def _erase_events(app):
    with app.app_context():
        return [
            (event.actor_type, event.details)
            for event in db.session.scalars(
                select(AuditEvent).where(AuditEvent.action == "consent.erase")
            )
        ]


def test_revoked_data_is_erased_after_30_days(app, caplog_info):
    client, revocation = _accepted(app, caplog_info)
    _post(client, "/consent/revoke", {"token": revocation})
    lookup = _post(client, "/consent/revocation/lookup", {"token": revocation}).get_json()
    revoked_at = datetime.fromisoformat(lookup["revoked_at"])
    assert datetime.fromisoformat(lookup["erase_at"]) == revoked_at + RETENTION
    user_id = _consent(app).user_id

    with app.app_context():
        assert erase_expired(_days_later(29)) == 0
    assert _minor_exists(app)
    with app.app_context():
        assert erase_expired(_days_later(31)) == 1
        assert erase_expired(_days_later(31)) == 0
        assert db.session.scalar(select(ParentalConsent)) is None
    assert not _minor_exists(app)
    # O registo de auditoria fica, só com o id.
    assert _erase_events(app) == [("system", {"user_id": user_id})]
    response = _post(client, "/consent/revocation/lookup", {"token": revocation})
    assert response.status_code == 400


def test_refused_data_is_erased_after_30_days(app, caplog_info):
    client, token = _register_minor(app, caplog_info)
    _post(client, "/consent/decide", {"token": token, "decision": "refuse"})
    assert _post(client, "/consent/lookup", {"token": token}).get_json()["erase_at"]
    with app.app_context():
        assert erase_expired(_days_later(31)) == 1
    assert not _minor_exists(app)


def test_a_new_request_or_a_reactivated_account_is_not_erased(app, caplog_info):
    client, revocation = _accepted(app, caplog_info)
    _post(client, "/consent/revoke", {"token": revocation})
    # O Administrador reativou a conta (US_C011): já não está suspensa.
    with app.app_context():
        user = db.session.scalar(select(User).where(User.email == MINOR))
        user.account_status_id = _status_id("active")
        db.session.commit()
    lookup = _post(client, "/consent/revocation/lookup", {"token": revocation}).get_json()
    assert lookup["erase_at"] is None
    with app.app_context():
        assert erase_expired(_days_later(31)) == 0
    assert _minor_exists(app)


def test_accepted_or_pending_consent_is_never_erased(app, caplog_info):
    _accepted(app, caplog_info)
    with app.app_context():
        assert erase_expired(_days_later(365)) == 0
    assert _minor_exists(app)


def test_guardian_can_erase_right_after_revoking(app, caplog_info):
    client, revocation = _accepted(app, caplog_info)
    # Antes de revogar, não pode.
    response = _post(client, "/consent/erase", {"token": revocation})
    assert response.status_code == 409
    assert response.get_json()["code"] == "consent_not_revoked"
    assert _minor_exists(app)

    _post(client, "/consent/revoke", {"token": revocation})
    assert _post(client, "/consent/erase", {"token": revocation}).status_code == 204
    assert not _minor_exists(app)
    assert [actor for actor, _ in _erase_events(app)] == ["guardian"]
    # O link deixa de existir.
    assert _post(client, "/consent/erase", {"token": revocation}).status_code == 400


def test_guardian_cannot_erase_after_18(app, caplog_info):
    client, revocation = _accepted(app, caplog_info)
    _post(client, "/consent/revoke", {"token": revocation})
    _make_adult(app)
    response = _post(client, "/consent/erase", {"token": revocation})
    assert response.status_code == 409
    assert response.get_json()["code"] == "user_is_adult"
    assert _minor_exists(app)


def test_request_link_cannot_erase(app, caplog_info):
    client, token = _register_minor(app, caplog_info)
    assert _post(client, "/consent/erase", {"token": token}).status_code == 400


def test_daily_erase_command(app):
    result = create_app(
        "testing", {"SQLALCHEMY_DATABASE_URI": app.config["SQLALCHEMY_DATABASE_URI"]}
    )
    output = result.test_cli_runner().invoke(args=["auth", "eliminar-dados"]).output
    assert "Contas eliminadas: 0" in output
