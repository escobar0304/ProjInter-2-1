"""Recuperação da palavra-passe (US_C019; UC08; RF06, RNF32, RNF41).

- O pedido tem sempre a mesma resposta, exista ou não a conta (RNF32).
- Limite de pedidos por email e por IP numa hora (RNF41); cada pedido fica em audit_events,
  com o email só em hash.
- O link vale 1 hora e serve uma vez; a base de dados guarda só o hash do token. Um pedido
  novo invalida os links anteriores.
- A palavra-passe nova termina as outras sessões (session_version, RNF33) e o User recebe
  um aviso por email.
"""

from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, func, select

from app.auth import emails
from app.auth.services import INVALID_TOKEN, email_key
from app.errors import ApiError
from app.extensions import db
from app.models import AuditEvent, User, UserToken
from app.security.passwords import hash_password
from app.security.tokens import generate_token, hash_token

PASSWORD_RESET = "password_reset"
RESET_TOKEN_TTL = timedelta(hours=1)
REQUEST_ACTION = "auth.password_reset_request"
RESET_ACTION = "auth.password_reset"

# RNF41
EMAIL_LIMIT = 3
IP_LIMIT = 10
WINDOW = timedelta(hours=1)

REQUEST_MESSAGE = (
    "Se existir uma conta ativa com este email, vais receber um link para definir uma nova "
    "palavra-passe. O link vale 1 hora."
)
TOO_MANY = (
    429,
    "too_many_attempts",
    "Já pediste vários links. Espera um pouco e tenta novamente.",
)


def request_reset(email: str, ip: str) -> str:
    """Cria o link e envia-o, se a conta existir e estiver ativa. Devolve a mensagem comum."""
    now = datetime.now(UTC)
    key = email_key(email)
    if _recent_requests(AuditEvent.details["email_key"].astext == key, now) >= EMAIL_LIMIT or (
        _recent_requests(AuditEvent.details["ip"].astext == ip, now) >= IP_LIMIT
    ):
        raise ApiError(*TOO_MANY, headers={"Retry-After": str(int(WINDOW.total_seconds()))})

    db.session.add(
        AuditEvent(
            occurred_at=now,
            actor_type="user",
            action=REQUEST_ACTION,
            details={"ip": ip, "email_key": key},
        )
    )
    user = db.session.scalar(select(User).where(func.lower(User.email) == email))
    token = None
    if user is not None and user.account_status.code == "active":
        _delete_reset_tokens(user.id)
        token, token_hash = generate_token()
        db.session.add(
            UserToken(
                user_id=user.id,
                purpose=PASSWORD_RESET,
                token_hash=token_hash,
                created_at=now,
                expires_at=now + RESET_TOKEN_TTL,
            )
        )
    db.session.commit()

    if token:
        emails.send("password_reset", user, path=f"/recuperar-palavra-passe/nova?token={token}")
    return REQUEST_MESSAGE


def reset_password(token: str, password: str) -> None:
    """Define a palavra-passe nova com o link do email, uma só vez e dentro do prazo."""
    now = datetime.now(UTC)
    user_token = db.session.scalar(
        select(UserToken)
        .where(
            UserToken.token_hash == hash_token(token),
            UserToken.purpose == PASSWORD_RESET,
            UserToken.used_at.is_(None),
            UserToken.expires_at > now,
        )
        .with_for_update()
    )
    user = db.session.get(User, user_token.user_id) if user_token else None
    if user is None or user.account_status.code != "active":
        raise ApiError(*INVALID_TOKEN)

    user_token.used_at = now
    user.password_hash = hash_password(password)
    user.session_version += 1
    user.updated_at = now
    db.session.execute(
        delete(UserToken).where(
            UserToken.user_id == user.id,
            UserToken.purpose == PASSWORD_RESET,
            UserToken.id != user_token.id,
        )
    )
    db.session.add(
        AuditEvent(
            occurred_at=now,
            actor_type="user",
            actor_user_id=user.id,
            action=RESET_ACTION,
            target_type="user",
            target_id=user.id,
        )
    )
    db.session.commit()
    emails.send("password_changed", user, path="/recuperar-palavra-passe")


def _recent_requests(condition, now: datetime) -> int:
    return db.session.scalar(
        select(func.count())
        .select_from(AuditEvent)
        .where(
            AuditEvent.action == REQUEST_ACTION,
            AuditEvent.occurred_at > now - WINDOW,
            condition,
        )
    )


def _delete_reset_tokens(user_id: int) -> None:
    db.session.execute(
        delete(UserToken).where(UserToken.user_id == user_id, UserToken.purpose == PASSWORD_RESET)
    )
