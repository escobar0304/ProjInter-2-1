"""Regras da versão 1.2 do schema: textos legais, sessões, auditoria e ano na tentativa."""

from datetime import date, timedelta

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import (
    AccountStatus,
    AuditEvent,
    LegalDocument,
    ParentalConsent,
    Role,
    User,
)


@pytest.fixture
def session(app):
    """Sessão numa transação que é desfeita no fim de cada teste."""
    with app.app_context():
        connection = db.engine.connect()
        transaction = connection.begin()
        db.session.configure(bind=connection)
        yield db.session
        db.session.remove()
        transaction.rollback()
        connection.close()


def _user(session, **extra):
    user = User(
        name="Rui",
        email="rui@exemplo.invalid",
        password_hash="hash",
        birth_date=date(2011, 3, 2),
        role_id=session.scalar(select(Role.id).where(Role.code == "registered_user")),
        account_status_id=session.scalar(
            select(AccountStatus.id).where(AccountStatus.code == "pending_consent")
        ),
        **extra,
    )
    session.add(user)
    session.flush()
    return user


def _document(session, kind, version="1.0"):
    document = LegalDocument(kind=kind, version=version, language_code="pt", content="Texto.")
    session.add(document)
    session.flush()
    return document


def test_new_user_starts_with_session_version_1(session):
    user = _user(session)
    session.refresh(user)
    assert user.session_version == 1


def test_privacy_policy_version_requires_acceptance_date(session):
    policy = _document(session, "privacy_policy")
    with pytest.raises(IntegrityError):
        _user(session, privacy_policy_id=policy.id)


def test_consent_keeps_the_text_shown_to_the_guardian(session):
    user = _user(session)
    text = _document(session, "parental_consent")
    consent = ParentalConsent(
        user_id=user.id,
        guardian_email="mae@exemplo.invalid",
        consent_document_id=text.id,
        token_hash="hash-do-token",
        expires_at=func.now() + timedelta(days=7),
    )
    session.add(consent)
    session.flush()
    assert consent.consent_document_id == text.id


def test_same_legal_version_cannot_be_published_twice(session):
    _document(session, "privacy_policy", "2.0")
    with pytest.raises(IntegrityError):
        _document(session, "privacy_policy", "2.0")


def test_audit_event_from_the_guardian_has_no_user(session):
    user = _user(session)
    session.add(
        AuditEvent(
            actor_type="guardian",
            action="consent.decided",
            target_type="parental_consents",
            target_id=1,
            details={"status": "accepted"},
        )
    )
    session.flush()

    session.add(AuditEvent(actor_type="guardian", actor_user_id=user.id, action="consent.decided"))
    with pytest.raises(IntegrityError):
        session.flush()
