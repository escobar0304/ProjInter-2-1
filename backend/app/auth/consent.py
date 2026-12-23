"""Consentimento parental (US_C019; UC05, UC06; RF03, RF04, RF45).

O Guardian não tem conta (D11): decide através dos links que recebe por email.
- O link do pedido (7 dias, P1) mostra o texto legal e permite aceitar ou recusar uma vez.
- Aceitar ativa a conta do Minor (se o email já estiver verificado) e envia ao Guardian o
  link de revogação. Recusar desativa a conta.
- Revogar suspende a conta (RF45). O link de revogação deixa de funcionar quando o Minor
  faz 18 anos.
- Maioridade (D12): aos 18 anos (D02) a conta deixa de depender do consentimento. O pedido
  aberto passa a expired e o User e o Guardian são avisados. Aplica-se no início de
  sessão, nos links do Guardian e no comando diário `flask auth maioridade`.

Cada decisão fica em audit_events, com a data e hora (RF04, RNF34).
"""

from datetime import UTC, date, datetime

from sqlalchemy import select

from app.auth import emails
from app.auth.schemas import ConsentDetails
from app.auth.services import (
    ADULT_AGE,
    CONSENT_REQUEST_TTL,
    INVALID_TOKEN,
    _latest_legal_document,
    _send_consent_request,
    _status_id,
    age_on,
)
from app.errors import ApiError
from app.extensions import db
from app.models import AuditEvent, LegalDocument, ParentalConsent, User
from app.security.tokens import generate_token, hash_token

OPEN = ("pending", "accepted")

ALREADY_DECIDED = (409, "consent_already_decided", "Este pedido já foi respondido.")
EXPIRED = (410, "consent_expired", "Este pedido expirou e já não pode ser respondido.")
NOT_ACTIVE = (409, "consent_not_active", "Esta autorização já não está ativa.")
ADULT = (
    409,
    "user_is_adult",
    "O aluno já fez 18 anos: a conta deixou de depender da autorização.",
)


def details(token: str) -> ConsentDetails:
    """UC05: o pedido que o Guardian vai ler, com o estado atual."""
    consent = _by_token(ParentalConsent.token_hash, token)
    _refresh(consent)
    db.session.commit()
    return _details(consent)


def decide(token: str, accept: bool) -> ConsentDetails:
    """UC05: o Guardian aceita ou recusa. A decisão só se toma uma vez."""
    now = datetime.now(UTC)
    consent = _by_token(ParentalConsent.token_hash, token, lock=True)
    _refresh(consent, now)
    if consent.status == "expired":
        db.session.commit()
        raise ApiError(*(ADULT if _is_adult(_user(consent)) else EXPIRED))
    if consent.status != "pending":
        raise ApiError(*ALREADY_DECIDED)

    user = _user(consent)
    consent.decided_at = now
    revocation_token = None
    if accept:
        revocation_token, consent.revocation_token_hash = generate_token()
        consent.status = "accepted"
        if user.account_status.code == "pending_consent":
            _set_status(user, "active", now)
    else:
        consent.status = "refused"
        if user.account_status.code in ("pending_verification", "pending_consent"):
            _set_status(user, "deactivated", now)
    _audit("consent.accept" if accept else "consent.refuse", consent, now)
    db.session.commit()

    if revocation_token:
        emails.send(
            "consent_accepted",
            user,
            to=consent.guardian_email,
            path=f"/consentimento/revogar?token={revocation_token}",
        )
    return _details(consent)


def revocation_details(token: str) -> ConsentDetails:
    """UC06: a autorização que o Guardian pode retirar."""
    consent = _by_token(ParentalConsent.revocation_token_hash, token)
    _refresh(consent)
    db.session.commit()
    return _details(consent)


def revoke(token: str) -> ConsentDetails:
    """UC06, RF45: retirar a autorização suspende a conta do Minor."""
    now = datetime.now(UTC)
    consent = _by_token(ParentalConsent.revocation_token_hash, token, lock=True)
    _refresh(consent, now)
    if consent.status != "accepted":
        db.session.commit()
        raise ApiError(*(ADULT if consent.status == "expired" else NOT_ACTIVE))

    user = _user(consent)
    consent.status = "revoked"
    consent.revoked_at = now
    _set_status(user, "suspended", now)
    _audit("consent.revoke", consent, now)
    db.session.commit()
    emails.send("consent_revoked", user)
    return _details(consent)


def open_consent(user: User) -> ParentalConsent | None:
    """O pedido pendente ou aceite do User, se houver (só pode haver um)."""
    return db.session.scalar(
        select(ParentalConsent).where(
            ParentalConsent.user_id == user.id, ParentalConsent.status.in_(OPEN)
        )
    )


def create_request(user: User, guardian_email: str, now: datetime) -> str:
    """Novo pedido de consentimento (RF48: o Administrator corrigiu a data de nascimento).

    Quem chama faz o commit e, depois, envia o email com send_request.
    """
    token, token_hash = generate_token()
    db.session.add(
        ParentalConsent(
            user_id=user.id,
            guardian_email=guardian_email,
            consent_document_id=_latest_legal_document(
                "parental_consent", user.preferred_language
            ).id,
            token_hash=token_hash,
            status="pending",
            requested_at=now,
            expires_at=now + CONSENT_REQUEST_TTL,
        )
    )
    return token


def send_request(user: User, guardian_email: str, token: str) -> None:
    _send_consent_request(user, guardian_email, token)


def apply_majority(user: User, today: date | None = None) -> bool:
    """D12: aos 18 anos, o pedido aberto deixa de ter efeito. Devolve True se mudou algo.

    Quem chama faz o commit. Os avisos por email só saem se a autorização estava aceite.
    """
    if age_on(user.birth_date, today or date.today()) < ADULT_AGE:
        return False
    consent = open_consent(user)
    if consent is None:
        return False

    now = datetime.now(UTC)
    was_accepted = consent.status == "accepted"
    consent.status = "expired"
    if user.account_status.code == "pending_consent":
        _set_status(user, "active", now)
    _audit("consent.majority", consent, now)
    if was_accepted:
        emails.send("majority_user", user)
        emails.send("majority_guardian", user, to=consent.guardian_email)
    return True


def apply_majority_to_all(today: date | None = None) -> int:
    """Comando diário: aplica a maioridade a todos os Users com um pedido aberto."""
    users = db.session.scalars(
        select(User)
        .join(ParentalConsent, ParentalConsent.user_id == User.id)
        .where(ParentalConsent.status.in_(OPEN))
    ).all()
    changed = sum(apply_majority(user, today) for user in users)
    db.session.commit()
    return changed


# --- Auxiliares -----------------------------------------------------------------------


def _by_token(column, token: str, lock: bool = False) -> ParentalConsent:
    query = select(ParentalConsent).where(column == hash_token(token))
    if lock:
        query = query.with_for_update()
    consent = db.session.scalar(query)
    if consent is None:
        raise ApiError(*INVALID_TOKEN)
    return consent


def _refresh(consent: ParentalConsent, now: datetime | None = None) -> None:
    """Põe o pedido em dia: maioridade (D12) e prazo de 7 dias (P1)."""
    now = now or datetime.now(UTC)
    apply_majority(_user(consent))
    if consent.status == "pending" and consent.expires_at <= now:
        consent.status = "expired"


def _user(consent: ParentalConsent) -> User:
    return db.session.get(User, consent.user_id)


def _is_adult(user: User) -> bool:
    return age_on(user.birth_date, date.today()) >= ADULT_AGE


def _set_status(user: User, code: str, now: datetime) -> None:
    user.account_status_id = _status_id(code)
    user.status_changed_at = now
    user.updated_at = now
    # O relacionamento é lido logo a seguir (mensagens, testes): recarrega-o.
    db.session.flush()
    db.session.refresh(user, ["account_status"])


def _audit(action: str, consent: ParentalConsent, now: datetime) -> None:
    db.session.add(
        AuditEvent(
            occurred_at=now,
            actor_type="system" if action == "consent.majority" else "guardian",
            action=action,
            target_type="parental_consent",
            target_id=consent.id,
            details={"user_id": consent.user_id},
        )
    )


def _details(consent: ParentalConsent) -> ConsentDetails:
    document = db.session.get(LegalDocument, consent.consent_document_id)
    return ConsentDetails(
        status=consent.status,
        minor_name=_user(consent).name,
        guardian_email=consent.guardian_email,
        requested_at=consent.requested_at,
        expires_at=consent.expires_at,
        decided_at=consent.decided_at,
        revoked_at=consent.revoked_at,
        language=document.language_code,
        document_version=document.version,
        document=document.content,
    )
