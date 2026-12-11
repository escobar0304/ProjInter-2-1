"""Registo e verificação do email (US_B010): docs/bpmn/registo-utilizador.md, RNF23 e RNF37."""

import logging
from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import delete, select

from app.auth.services import age_on
from app.extensions import db
from app.models import AuditEvent, LegalDocument, ParentalConsent, User, UserToken
from app.security.passwords import verify_password
from app.security.tokens import generate_token

PASSWORD = "Literacia2026"
TODAY = date.today()
ADULT_BIRTH = date(TODAY.year - 20, 1, 1).isoformat()
MINOR_BIRTH = date(TODAY.year - 14, 1, 1).isoformat()


@pytest.fixture(autouse=True)
def legal_documents(app):
    """O schema não cria textos legais: cada teste publica uma versão de cada um."""
    with app.app_context():
        documents = [
            LegalDocument(kind=kind, version="teste", language_code="pt", content="Texto.")
            for kind in ("privacy_policy", "parental_consent")
        ]
        db.session.add_all(documents)
        db.session.commit()
        ids = {document.kind: document.id for document in documents}
    yield ids
    # Apagar os Users apaga também os tokens e os pedidos de consentimento (ON DELETE CASCADE).
    with app.app_context():
        db.session.execute(delete(AuditEvent))
        db.session.execute(delete(User))
        db.session.execute(delete(LegalDocument))
        db.session.commit()


def _client(app):
    client = app.test_client()
    client.get("/api/v1/health")
    return client


def _csrf(client):
    return {"X-CSRFToken": client.get_cookie("csrf_token").value}


def _body(**fields):
    body = {
        "name": "Ana Silva",
        "email": "ana@exemplo.invalid",
        "password": PASSWORD,
        "birth_date": ADULT_BIRTH,
        "school_year": 12,
        "gender": "female",
        "preferred_language": "pt",
        "guardian_email": None,
        "privacy_accepted": True,
    }
    return body | fields


def _register(client, **fields):
    return client.post("/api/v1/auth/register", json=_body(**fields), headers=_csrf(client))


def _verify(client, token):
    return client.post("/api/v1/auth/verify-email", json={"token": token}, headers=_csrf(client))


def _user(app, email="ana@exemplo.invalid"):
    with app.app_context():
        user = db.session.scalar(select(User).where(User.email == email))
        db.session.expunge_all()
        return user


def _rows(app, model, user_id):
    with app.app_context():
        rows = db.session.scalars(select(model).where(model.user_id == user_id)).all()
        db.session.expunge_all()
        return rows


def _status(app, email="ana@exemplo.invalid"):
    with app.app_context():
        return db.session.scalar(select(User).where(User.email == email)).account_status.code


def _logged_link(caplog, path):
    """Token do link escrito no log pelo serviço de email simulado."""
    for record in caplog.records:
        message = record.getMessage()
        if f"{path}?token=" in message:
            return message.split(f"{path}?token=")[1].split()[0]
    raise AssertionError(f"Nenhum email com o link {path}.")


# --- Registo ---------------------------------------------------------------------


def test_adult_registration(app, legal_documents, caplog):
    caplog.set_level(logging.INFO)
    before = datetime.now(UTC)

    response = _register(_client(app), guardian_email="ignorado@exemplo.invalid")

    assert response.status_code == 201
    assert response.get_json() == {
        "email": "ana@exemplo.invalid",
        "account_status": "pending_verification",
        "is_minor": False,
        "guardian_email": None,
    }
    user = _user(app)
    assert _status(app) == "pending_verification"
    assert user.password_hash.startswith("$argon2id$")
    assert PASSWORD not in user.password_hash
    assert verify_password(user.password_hash, PASSWORD)
    assert user.privacy_accepted_at >= before
    assert user.privacy_policy_id == legal_documents["privacy_policy"]
    assert user.email_verified_at is None

    [token] = _rows(app, UserToken, user.id)
    assert token.purpose == "email_verification" and token.used_at is None
    assert token.expires_at - token.created_at == timedelta(hours=24)
    assert _rows(app, ParentalConsent, user.id) == []

    # O email simulado vai para o log, com o link, e nunca com a palavra-passe.
    assert _logged_link(caplog, "/verificar-email")
    assert PASSWORD not in caplog.text


def test_minor_registration_creates_pending_consent(app, legal_documents, caplog):
    caplog.set_level(logging.INFO)

    response = _register(
        _client(app),
        birth_date=MINOR_BIRTH,
        school_year=9,
        guardian_email=" Mae.Silva@Exemplo.invalid ",
    )

    assert response.status_code == 201
    assert response.get_json() == {
        "email": "ana@exemplo.invalid",
        "account_status": "pending_verification",
        "is_minor": True,
        "guardian_email": "mae.silva@exemplo.invalid",
    }
    user = _user(app)
    [consent] = _rows(app, ParentalConsent, user.id)
    assert consent.status == "pending"
    assert consent.guardian_email == "mae.silva@exemplo.invalid"
    assert consent.consent_document_id == legal_documents["parental_consent"]
    assert consent.expires_at - consent.requested_at == timedelta(days=7)
    assert consent.decided_at is None
    assert _logged_link(caplog, "/consentimento")
    assert len(_rows(app, UserToken, user.id)) == 1


def test_age_counts_complete_years():
    birth = date(2008, 12, 11)

    assert age_on(birth, date(2026, 12, 10)) == 17
    assert age_on(birth, date(2026, 12, 11)) == 18
    assert age_on(date(2008, 2, 29), date(2026, 2, 28)) == 17
    assert age_on(date(2008, 2, 29), date(2026, 3, 1)) == 18


def test_profile_fields_are_stored(app):
    _register(_client(app), name="  Ana Silva  ", email=" ANA@Exemplo.Invalid ", gender=None)

    user = _user(app)
    assert user.name == "Ana Silva"
    assert user.email == "ana@exemplo.invalid"
    assert user.gender_id is None
    assert user.preferred_language == "pt"
    with app.app_context():
        user = db.session.get(User, user.id)
        assert user.school_year.year == 12
        assert user.role.code == "registered_user"


def test_privacy_policy_in_the_chosen_language(app, legal_documents):
    with app.app_context():
        english = LegalDocument(
            kind="privacy_policy", version="teste", language_code="en", content="Text."
        )
        db.session.add(english)
        db.session.commit()
        english_id = english.id

    _register(_client(app), preferred_language="en")
    _register(_client(app), email="bruno@exemplo.invalid", preferred_language="pt")

    assert _user(app).privacy_policy_id == english_id
    pt_user = _user(app, "bruno@exemplo.invalid")
    assert pt_user.privacy_policy_id == legal_documents["privacy_policy"]


def test_english_user_gets_portuguese_text_when_there_is_no_english_one(app, legal_documents):
    _register(_client(app), preferred_language="en")

    assert _user(app).privacy_policy_id == legal_documents["privacy_policy"]


def test_repeated_email_ignores_case(app):
    _register(_client(app))

    response = _register(_client(app), email="ANA@exemplo.invalid")

    assert response.status_code == 409
    assert response.get_json() == {
        "code": "email_in_use",
        "message": "Este email já está registado.",
        "field": "email",
    }


def test_minor_without_guardian_email(app):
    response = _register(_client(app), birth_date=MINOR_BIRTH)

    assert response.status_code == 422
    assert response.get_json() == {
        "code": "guardian_email_required",
        "message": "Indica o email do encarregado de educação.",
        "field": "guardian_email",
    }
    assert _user(app) is None


def test_guardian_email_must_differ_from_users(app):
    response = _register(_client(app), birth_date=MINOR_BIRTH, guardian_email="ANA@exemplo.invalid")

    assert response.status_code == 422
    assert response.get_json()["field"] == "guardian_email"
    assert _user(app) is None


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("name", "   "),
        ("email", "ana@exemplo"),
        ("password", "curta1"),
        ("password", "sonumerosnao"),
        ("password", "12345678"),
        ("password", "a1" * 65),
        ("birth_date", (TODAY + timedelta(days=1)).isoformat()),
        ("birth_date", "1899-12-31"),
        ("birth_date", "2010-02-31"),
        ("school_year", 6),
        ("school_year", 13),
        ("gender", "desconhecido"),
        ("preferred_language", "fr"),
        ("guardian_email", "mae@"),
        ("privacy_accepted", False),
    ],
)
def test_invalid_fields_are_rejected(app, field, value):
    response = _register(_client(app), **{field: value})

    assert response.status_code == 422
    assert response.get_json()["code"] == "validation_error"
    assert response.get_json()["field"] == field
    assert _user(app) is None


@pytest.mark.parametrize("field", ["name", "email", "password", "birth_date", "privacy_accepted"])
def test_missing_fields_are_rejected(app, field):
    client = _client(app)
    body = _body()
    del body[field]

    response = client.post("/api/v1/auth/register", json=body, headers=_csrf(client))

    assert response.status_code == 422
    assert response.get_json()["field"] == field


def test_extra_fields_are_ignored(app):
    response = _register(
        _client(app), role="administrator", account_status="active", email_verified_at="2026-01-01"
    )

    assert response.status_code == 201
    assert _status(app) == "pending_verification"
    with app.app_context():
        user = db.session.scalar(select(User).where(User.email == "ana@exemplo.invalid"))
        assert user.role.code == "registered_user"
        assert user.email_verified_at is None


def test_register_requires_csrf_token(app):
    response = _client(app).post("/api/v1/auth/register", json=_body())

    assert response.status_code == 400
    assert response.get_json()["code"] == "csrf_invalid"
    assert _user(app) is None


# --- Verificação do email -------------------------------------------------------------


def test_adult_is_active_after_verification_and_can_log_in(app, caplog):
    caplog.set_level(logging.INFO)
    client = _client(app)
    _register(client)

    response = _verify(client, _logged_link(caplog, "/verificar-email"))

    assert response.status_code == 200
    assert response.get_json() == {"account_status": "active"}
    user = _user(app)
    assert user.email_verified_at is not None
    assert user.status_changed_at == user.email_verified_at
    [token] = _rows(app, UserToken, user.id)
    assert token.used_at is not None

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "ana@exemplo.invalid", "password": PASSWORD},
        headers=_csrf(client),
    )
    assert login.status_code == 200


def test_minor_waits_for_consent_after_verification(app, caplog):
    caplog.set_level(logging.INFO)
    client = _client(app)
    _register(client, birth_date=MINOR_BIRTH, guardian_email="mae@exemplo.invalid")

    response = _verify(client, _logged_link(caplog, "/verificar-email"))

    assert response.status_code == 200
    assert response.get_json() == {"account_status": "pending_consent"}
    assert _status(app) == "pending_consent"


def test_minor_with_accepted_consent_is_active_after_verification(app, caplog):
    caplog.set_level(logging.INFO)
    client = _client(app)
    _register(client, birth_date=MINOR_BIRTH, guardian_email="mae@exemplo.invalid")
    # O Guardian aceitou antes de o Minor verificar o email (UC05, fora desta US).
    with app.app_context():
        consent = db.session.scalar(select(ParentalConsent))
        consent.status = "accepted"
        consent.decided_at = datetime.now(UTC)
        consent.revocation_token_hash = generate_token()[1]
        db.session.commit()

    response = _verify(client, _logged_link(caplog, "/verificar-email"))

    assert response.get_json() == {"account_status": "active"}
    assert _status(app) == "active"


def test_used_token_is_rejected(app, caplog):
    caplog.set_level(logging.INFO)
    client = _client(app)
    _register(client)
    token = _logged_link(caplog, "/verificar-email")
    _verify(client, token)

    response = _verify(client, token)

    assert response.status_code == 400
    assert response.get_json() == {
        "code": "invalid_token",
        "message": "O link não é válido ou já expirou.",
        "field": None,
    }


def test_expired_token_is_rejected(app, caplog):
    caplog.set_level(logging.INFO)
    client = _client(app)
    _register(client)
    with app.app_context():
        token = db.session.scalar(select(UserToken))
        token.created_at = datetime.now(UTC) - timedelta(hours=25)
        token.expires_at = datetime.now(UTC) - timedelta(hours=1)
        db.session.commit()

    response = _verify(client, _logged_link(caplog, "/verificar-email"))

    assert response.status_code == 400
    assert response.get_json()["code"] == "invalid_token"
    assert _status(app) == "pending_verification"


def test_unknown_token_is_rejected(app):
    client = _client(app)

    response = _verify(client, "inventado")

    assert response.status_code == 400
    assert response.get_json()["code"] == "invalid_token"


def test_verify_email_requires_csrf_token(app):
    response = _client(app).post("/api/v1/auth/verify-email", json={"token": "inventado"})

    assert response.status_code == 400
    assert response.get_json()["code"] == "csrf_invalid"
