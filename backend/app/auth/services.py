"""Regras de negócio do módulo auth.

Início de sessão (US_B011):
- só as contas ativas entram; o motivo de uma conta não ativa só é dado com a palavra-passe certa;
- limite de tentativas falhadas por conta e IP, por IP e atraso entre falhas seguidas (RNF29);
- cada tentativa fica no registo de auditoria, sem a palavra-passe (RNF34);
- a sessão é renovada no início de sessão e expira ao fim de 12 horas (RNF33).
"""

import hashlib
from datetime import UTC, datetime, timedelta
from typing import NoReturn

from flask import session
from flask_login import login_user, logout_user
from sqlalchemy import func, select

from app.errors import ApiError
from app.extensions import db
from app.models import AuditEvent, User
from app.security.passwords import hash_password, needs_rehash, verify_password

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
