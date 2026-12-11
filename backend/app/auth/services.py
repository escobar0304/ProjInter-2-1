"""Regras de negócio do módulo auth.

Registo e verificação do email (US_B010), segundo o fluxo de docs/bpmn/registo-utilizador.md:
- a conta é criada em pending_verification, com a palavra-passe só em hash (RNF23);
- o link de verificação vale 24 horas e o pedido de consentimento 7 dias (P1);
- um Minor (menos de 18 anos no dia do registo, D02) indica o email do Guardian, que tem
  de ser diferente do seu (P7); o pedido de consentimento é criado com a conta;
- a conta só fica active com o email verificado e, se for de um Minor, o consentimento aceite.

Início de sessão (US_B011):
- só as contas ativas entram; o motivo de uma conta não ativa só é dado com a palavra-passe certa;
- limite de tentativas falhadas por conta e IP, por IP e atraso entre falhas seguidas (RNF29);
- cada tentativa fica no registo de auditoria, sem a palavra-passe (RNF34);
- a sessão é renovada no início de sessão e expira ao fim de 12 horas (RNF33).
"""

import hashlib
from datetime import UTC, date, datetime, timedelta
from typing import NoReturn

from flask import session
from flask_login import login_user, logout_user
from sqlalchemy import exists, func, select
from sqlalchemy.exc import IntegrityError

from app.auth.schemas import RegisterRequest, RegisterResponse
from app.email import send_email
from app.errors import ApiError
from app.extensions import db
from app.models import (
    AccountStatus,
    AuditEvent,
    Gender,
    LegalDocument,
    ParentalConsent,
    Role,
    SchoolYear,
    User,
    UserToken,
)
from app.security.passwords import hash_password, needs_rehash, verify_password
from app.security.tokens import generate_token, hash_token

# --- Registo (US_B010) ---------------------------------------------------------------

ADULT_AGE = 18  # D02
EMAIL_VERIFICATION = "email_verification"
VERIFICATION_TOKEN_TTL = timedelta(hours=24)  # P1
CONSENT_REQUEST_TTL = timedelta(days=7)  # P1
DEFAULT_LANGUAGE = "pt"

EMAIL_IN_USE = (409, "email_in_use", "Este email já está registado.")
INVALID_TOKEN = (400, "invalid_token", "O link não é válido ou já expirou.")


def register(data: RegisterRequest) -> RegisterResponse:
    """UC01 a UC03: cria a conta, o token de verificação e, para um Minor, o pedido de
    consentimento, numa só transação. Os emails só saem depois de a conta estar gravada."""
    now = datetime.now(UTC)
    minor = age_on(data.birth_date, date.today()) < ADULT_AGE
    guardian_email = data.guardian_email if minor else None
    if minor:
        _check_guardian_email(data.email, guardian_email)

    if db.session.scalar(select(exists().where(func.lower(User.email) == data.email))):
        raise ApiError(*EMAIL_IN_USE, field="email")

    user = User(
        name=data.name,
        email=data.email,
        password_hash=hash_password(data.password),
        birth_date=data.birth_date,
        gender_id=_id_by(Gender.id, Gender.name, data.gender) if data.gender else None,
        school_year_id=_id_by(SchoolYear.id, SchoolYear.year, data.school_year),
        preferred_language=data.preferred_language,
        role_id=_id_by(Role.id, Role.code, "registered_user"),
        account_status_id=_status_id("pending_verification"),
        status_changed_at=now,
        privacy_accepted_at=now,
        privacy_policy_id=_latest_legal_document("privacy_policy", data.preferred_language).id,
    )
    db.session.add(user)
    db.session.flush()

    verification_token, verification_hash = generate_token()
    db.session.add(
        UserToken(
            user_id=user.id,
            purpose=EMAIL_VERIFICATION,
            token_hash=verification_hash,
            created_at=now,
            expires_at=now + VERIFICATION_TOKEN_TTL,
        )
    )

    consent_token = None
    if minor:
        consent_token, consent_hash = generate_token()
        db.session.add(
            ParentalConsent(
                user_id=user.id,
                guardian_email=guardian_email,
                consent_document_id=_latest_legal_document(
                    "parental_consent", data.preferred_language
                ).id,
                token_hash=consent_hash,
                status="pending",
                requested_at=now,
                expires_at=now + CONSENT_REQUEST_TTL,
            )
        )

    try:
        db.session.commit()
    except IntegrityError as error:
        # Dois registos com o mesmo email ao mesmo tempo: o segundo falha no UNIQUE.
        db.session.rollback()
        if getattr(error.orig.diag, "constraint_name", None) == "users_email_key":
            raise ApiError(*EMAIL_IN_USE, field="email") from error
        raise

    _send_verification_email(user, verification_token)
    if consent_token:
        _send_consent_request(user, guardian_email, consent_token)

    return RegisterResponse(
        email=user.email,
        account_status="pending_verification",
        is_minor=minor,
        guardian_email=guardian_email,
    )


def verify_email(token: str) -> str:
    """UC04: regista a Email Verification e devolve o novo estado da conta.

    O link serve uma só vez, dentro do prazo, e só para uma conta em pending_verification.
    Um Minor fica em pending_consent até o Guardian aceitar (UC05).
    """
    now = datetime.now(UTC)
    user_token = db.session.scalar(
        select(UserToken)
        .where(
            UserToken.token_hash == hash_token(token),
            UserToken.purpose == EMAIL_VERIFICATION,
            UserToken.used_at.is_(None),
            UserToken.expires_at > now,
        )
        .with_for_update()
    )
    user = db.session.get(User, user_token.user_id) if user_token else None
    if user is None or user.account_status.code != "pending_verification":
        raise ApiError(*INVALID_TOKEN)

    # Minor é quem tem pedido de consentimento, criado no registo (D02 à data do registo).
    consents = select(ParentalConsent).where(ParentalConsent.user_id == user.id)
    minor = db.session.scalar(select(consents.exists()))
    accepted = db.session.scalar(
        select(consents.where(ParentalConsent.status == "accepted").exists())
    )
    status = "pending_consent" if minor and not accepted else "active"

    user_token.used_at = now
    user.email_verified_at = now
    user.account_status_id = _status_id(status)
    user.status_changed_at = now
    user.updated_at = now
    db.session.commit()
    return status


def age_on(birth_date: date, today: date) -> int:
    """Idade em anos completos num dia."""
    before_birthday = (today.month, today.day) < (birth_date.month, birth_date.day)
    return today.year - birth_date.year - before_birthday


def _check_guardian_email(email: str, guardian_email: str | None) -> None:
    """RF03 e P7: o Minor indica o email do Guardian, diferente do seu."""
    if guardian_email is None:
        raise ApiError(
            422,
            "guardian_email_required",
            "Indica o email do encarregado de educação.",
            field="guardian_email",
        )
    if guardian_email == email:
        raise ApiError(
            422,
            "validation_error",
            "O email do encarregado de educação tem de ser diferente do teu.",
            field="guardian_email",
        )


def _id_by(id_column, column, value) -> int | None:
    return db.session.scalar(select(id_column).where(column == value))


def _status_id(code: str) -> int:
    return _id_by(AccountStatus.id, AccountStatus.code, code)


def _latest_legal_document(kind: str, language: str) -> LegalDocument:
    """Versão mais recente do texto no idioma do User, ou em português se não houver (RNF35)."""
    for code in dict.fromkeys([language, DEFAULT_LANGUAGE]):
        document = db.session.scalar(
            select(LegalDocument)
            .where(LegalDocument.kind == kind, LegalDocument.language_code == code)
            .order_by(LegalDocument.published_at.desc(), LegalDocument.id.desc())
            .limit(1)
        )
        if document:
            return document
    raise RuntimeError(f"Não há nenhuma versão publicada de legal_documents '{kind}'.")


def _send_verification_email(user: User, token: str) -> None:
    send_email(
        user.email,
        "Confirma o teu email",
        f"Olá, {user.name}!\n"
        "Para ativares a tua conta, abre este link nas próximas 24 horas:\n"
        f"/verificar-email?token={token}",
    )


def _send_consent_request(user: User, guardian_email: str, token: str) -> None:
    send_email(
        guardian_email,
        "Pedido de autorização para a conta de um menor",
        f"{user.name} criou uma conta na Plataforma de Literacia em Saúde e indicou este "
        "email como o do encarregado de educação.\n"
        "Para ler a informação e autorizar ou recusar, abra este link nos próximos 7 dias:\n"
        f"/consentimento?token={token}",
    )


# --- Início de sessão (US_B011) -------------------------------------------------------

LOGIN_ACTION = "auth.login"
FAILED_LOGIN = "invalid_credentials"

# RNF29
ACCOUNT_IP_LIMIT = 5
IP_LIMIT = 20
WINDOW = timedelta(minutes=15)
LOCK_TIME = timedelta(minutes=15)
MAX_DELAY_SECONDS = 30

# RNF33. A inatividade (30 minutos) é a PERMANENT_SESSION_LIFETIME da configuração.
SESSION_MAX_AGE = timedelta(hours=12)

# Mensagens no mesmo registo que o frontend (src/lib/auth-codes.ts e src/mocks/auth/).
INVALID_CREDENTIALS = (401, FAILED_LOGIN, "Email ou palavra-passe incorretos.")
INACTIVE_ACCOUNTS = {
    "pending_verification": (
        403,
        "email_not_verified",
        "A tua conta ainda não está ativa: falta confirmares o teu email.",
    ),
    "pending_consent": (
        403,
        "consent_pending",
        "A tua conta ainda não está ativa: falta a autorização do encarregado de educação.",
    ),
    "suspended": (403, "account_suspended", "A tua conta está suspensa."),
    "deactivated": (403, "account_deactivated", "A tua conta foi desativada."),
}

_dummy_hash: str | None = None


def email_key(email: str) -> str:
    """Identifica a conta no registo de auditoria sem guardar o email escrito."""
    return hashlib.sha256(email.encode()).hexdigest()


def log_in(email: str, password: str, ip: str) -> User:
    now = datetime.now(UTC)
    email = email.strip().lower()
    key = email_key(email)
    user = db.session.scalar(select(User).where(func.lower(User.email) == email))

    retry_after = _retry_after(key, ip, now)
    if retry_after:
        _record(user, key, ip, now, reason="too_many_attempts")
        minutes = -(-retry_after // 60)
        wait = f"{minutes} minuto{'s' if minutes > 1 else ''}" if retry_after > 60 else "um pouco"
        raise ApiError(
            429,
            "too_many_attempts",
            f"Demasiadas tentativas. Espera {wait} e tenta novamente.",
            headers={"Retry-After": str(retry_after)},
        )

    if user is None:
        # Mesmo tempo de resposta com e sem conta, para não revelar se o email existe.
        verify_password(_get_dummy_hash(), password)
        _fail(None, key, ip, now, INVALID_CREDENTIALS)
    if not verify_password(user.password_hash, password):
        _fail(user, key, ip, now, INVALID_CREDENTIALS)

    inactive = INACTIVE_ACCOUNTS.get(user.account_status.code)
    if inactive:
        _fail(user, key, ip, now, inactive)

    if needs_rehash(user.password_hash):
        user.password_hash = hash_password(password)
    user.last_login_at = now
    _record(user, key, ip, now, reason=None)

    # Sessão nova (RNF33): nada da sessão anterior passa para a autenticada.
    session.clear()
    login_user(user)
    session.permanent = True
    session["login_at"] = now.timestamp()
    session["session_version"] = user.session_version
    return user


def log_out() -> None:
    logout_user()
    session.clear()


def load_session_user(user_id: str) -> User | None:
    """User da sessão, em cada pedido (ADR-0003).

    A sessão deixa de valer se passaram 12 horas desde o início de sessão, se a conta
    deixou de estar ativa ou se a palavra-passe mudou (session_version, RNF33).
    """
    login_at = session.get("login_at")
    expired = (
        login_at is None
        or datetime.now(UTC) - datetime.fromtimestamp(login_at, UTC) > SESSION_MAX_AGE
    )
    user = None if expired else db.session.get(User, int(user_id))
    if (
        user is None
        or user.account_status.code != "active"
        or session.get("session_version") != user.session_version
    ):
        session.clear()
        return None
    return user


def _fail(
    user: User | None, key: str, ip: str, now: datetime, error: tuple[int, str, str]
) -> NoReturn:
    status, code, message = error
    _record(user, key, ip, now, reason=code)
    raise ApiError(status, code, message)


def _record(user: User | None, key: str, ip: str, now: datetime, reason: str | None) -> None:
    """Regista a tentativa (RNF34) e grava logo, mesmo que o pedido acabe em erro."""
    details = {"ip": ip, "email_key": key}
    if reason:
        details["reason"] = reason
    db.session.add(
        AuditEvent(
            occurred_at=now,
            actor_type="user",
            # O autor só é conhecido quando a palavra-passe está certa.
            actor_user_id=user.id if user and reason is None else None,
            action=LOGIN_ACTION,
            target_type="user" if user else None,
            target_id=user.id if user else None,
            succeeded=reason is None,
            details=details,
        )
    )
    db.session.commit()


def _retry_after(key: str, ip: str, now: datetime) -> int:
    """Segundos até poder tentar de novo, ou 0 se a tentativa pode seguir (RNF29)."""
    by_ip = AuditEvent.details["ip"].astext == ip
    by_account = AuditEvent.details["email_key"].astext == key
    waits = [
        _lock_remaining([by_ip, by_account], ACCOUNT_IP_LIMIT, now),
        _lock_remaining([by_ip], IP_LIMIT, now),
        _delay_remaining(by_account, now),
    ]
    return max(waits)


def _failed_logins(*conditions) -> tuple:
    return (
        AuditEvent.action == LOGIN_ACTION,
        AuditEvent.details["reason"].astext == FAILED_LOGIN,
        *conditions,
    )


def _lock_remaining(conditions: list, limit: int, now: datetime) -> int:
    """Bloqueio de LOCK_TIME a contar da falha que atingiu o limite dentro de WINDOW.

    Enquanto o bloqueio dura, as tentativas são recusadas antes de verificar a
    palavra-passe e não contam como falhas, por isso a última falha é a que bloqueou.
    """
    last = db.session.scalar(
        select(func.max(AuditEvent.occurred_at)).where(
            *_failed_logins(*conditions), AuditEvent.occurred_at > now - LOCK_TIME
        )
    )
    if last is None:
        return 0
    recent = db.session.scalar(
        select(func.count())
        .select_from(AuditEvent)
        .where(*_failed_logins(*conditions), AuditEvent.occurred_at > last - WINDOW)
    )
    if recent < limit:
        return 0
    return _seconds(last + LOCK_TIME - now)


def _delay_remaining(by_account, now: datetime) -> int:
    """Falhas seguidas na mesma conta, de qualquer IP: 1, 2, 4... até 30 segundos."""
    last_success = db.session.scalar(
        select(func.max(AuditEvent.occurred_at)).where(
            AuditEvent.action == LOGIN_ACTION, AuditEvent.succeeded.is_(True), by_account
        )
    )
    since = [AuditEvent.occurred_at > last_success] if last_success else []
    count, last = db.session.execute(
        select(func.count(), func.max(AuditEvent.occurred_at)).where(
            *_failed_logins(by_account, *since)
        )
    ).one()
    if not count:
        return 0
    delay = timedelta(seconds=min(2 ** (count - 1), MAX_DELAY_SECONDS))
    return _seconds(last + delay - now)


def _seconds(delta: timedelta) -> int:
    seconds = delta.total_seconds()
    return max(0, int(-(-seconds // 1)))


def _get_dummy_hash() -> str:
    global _dummy_hash
    if _dummy_hash is None:
        _dummy_hash = hash_password("palavra-passe-que-nao-existe")
    return _dummy_hash
