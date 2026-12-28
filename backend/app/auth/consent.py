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
- Eliminação (RF49, RNF43): 30 dias depois de uma revogação ou de uma recusa, sem um pedido
  novo, a conta e todos os dados do Minor são eliminados pelo comando diário
  `flask auth eliminar-dados`. Depois de revogar, o Guardian pode pedir a eliminação imediata
  no mesmo link.

Cada decisão fica em audit_events, com a data e hora (RF04, RNF34).
"""

from datetime import UTC, date, datetime, timedelta

from sqlalchemy import delete, func, select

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
# Dados guardados depois de uma revogação ou recusa, para o caso de haver um pedido novo
# (RF49; docs/seguranca/consentimento-direitos.md, secção 4). O estado da conta é o que a
# decisão lhe deu: se o Administrador a reativou, não se elimina.
RETENTION = timedelta(days=30)
WITHDRAWN = {"revoked": "suspended", "refused": "deactivated"}

ALREADY_DECIDED = (409, "consent_already_decided", "Este pedido já foi respondido.")
EXPIRED = (410, "consent_expired", "Este pedido expirou e já não pode ser respondido.")
NOT_ACTIVE = (409, "consent_not_active", "Esta autorização já não está ativa.")
NOT_REVOKED = (
    409,
    "consent_not_revoked",
    "Para eliminar os dados, retire primeiro a autorização.",
)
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


def erase(token: str) -> None:
    """RF49: depois de revogar, o Guardian pede a eliminação imediata dos dados do Minor."""
    consent = _by_token(ParentalConsent.revocation_token_hash, token, lock=True)
    _refresh(consent)
    user = _user(consent)
    if consent.status != "revoked" or _is_adult(user) or not _withdrawn(consent, user):
        db.session.commit()
        raise ApiError(*(ADULT if _is_adult(user) else NOT_REVOKED))
    _erase(user, consent, "guardian")
    db.session.commit()


def erase_expired(now: datetime | None = None) -> int:
    """Comando diário (RNF43): elimina os Minors com a autorização revogada ou recusada há mais
    de 30 dias e sem um pedido novo. Devolve quantas contas foram eliminadas."""
    cutoff = (now or datetime.now(UTC)) - RETENTION
    latest = select(func.max(ParentalConsent.id)).group_by(ParentalConsent.user_id)
    consents = db.session.scalars(
        select(ParentalConsent).where(
            ParentalConsent.id.in_(latest),
            ((ParentalConsent.status == "revoked") & (ParentalConsent.revoked_at <= cutoff))
            | ((ParentalConsent.status == "refused") & (ParentalConsent.decided_at <= cutoff)),
        )
    ).all()
    erased = 0
    for consent in consents:
        user = _user(consent)
        if _withdrawn(consent, user):
            _erase(user, consent, "system")
            erased += 1
    db.session.commit()
    return erased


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


def _withdrawn(consent: ParentalConsent, user: User) -> bool:
    """A conta continua no estado em que a revogação ou a recusa a deixou."""
    return user.account_status.code == WITHDRAWN.get(consent.status)


def _erase(user: User, consent: ParentalConsent, actor: str) -> None:
    """Elimina o User. A base de dados apaga em cascata os pedidos de consentimento, os tokens,
    as inscrições, as tentativas, os badges e os certificados. Fica só o registo de auditoria,
    sem dados pessoais (RNF34)."""
    _audit("consent.erase", consent, datetime.now(UTC), actor)
    db.session.execute(delete(User).where(User.id == user.id))
    db.session.expunge(user)


def _audit(action: str, consent: ParentalConsent, now: datetime, actor: str = "") -> None:
    db.session.add(
        AuditEvent(
            occurred_at=now,
            actor_type=actor or ("system" if action == "consent.majority" else "guardian"),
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
        erase_at=_erase_at(consent),
        language=document.language_code,
        document_version=document.version,
        document=document.content,
    )


def _erase_at(consent: ParentalConsent) -> datetime | None:
    """Quando os dados são eliminados, se não houver um pedido novo (RF49)."""
    withdrawn_at = {"revoked": consent.revoked_at, "refused": consent.decided_at}.get(
        consent.status
    )
    if withdrawn_at is None or not _withdrawn(consent, _user(consent)):
        return None
    return withdrawn_at + RETENTION
