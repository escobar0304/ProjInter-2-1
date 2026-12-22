"""Regras de negócio da gestão das contas pelo Administrator.

- O Administrator vê os dados de conta (nome, email, data de nascimento, ano, Role, estado
  e datas), nunca o hash da palavra-passe nem os tokens (matriz de permissões, secção 4).
- RF47: não altera a própria conta e fica sempre pelo menos um Administrator ativo. As
  contas de Administrator ativas ficam bloqueadas (FOR UPDATE) durante a verificação, para
  dois Administrators não se retirarem o acesso um ao outro ao mesmo tempo.
- Estados (RF35): o Administrator escolhe entre active, suspended e deactivated. Os
  estados pendentes resultam do registo e do consentimento. Só fica ativa uma conta com o
  email confirmado e, se for de um Minor, com a autorização aceite.
- Uma conta que deixa de estar ativa perde a sessão no pedido seguinte (load_session_user)
  e a session_version muda, para essa sessão não voltar a valer se a conta for reativada.
- RF48: se a data de nascimento corrigida fizer do User um Minor sem autorização, é
  enviado um pedido ao Guardian e uma conta ativa passa a pending_consent. Se fizer dele
  adulto, aplica-se a maioridade (D12).
- Cada alteração fica no registo de auditoria (RNF34), sem a data de nascimento.
"""

from datetime import UTC, date, datetime

from sqlalchemy import func, or_, select
from sqlalchemy.orm import selectinload

from app.accounts import schemas
from app.auth import consent
from app.auth.services import ADULT_AGE, _status_id, age_on
from app.errors import ApiError
from app.extensions import db
from app.models import AccountStatus, AuditEvent, ParentalConsent, Role, User

NOT_FOUND = (404, "user_not_found", "Esta conta não existe.")
OWN_ACCOUNT = (409, "own_account", "Não podes alterar a tua própria conta.")
LAST_ADMINISTRATOR = (
    409,
    "last_administrator",
    "Tem de ficar pelo menos um Administrador ativo.",
)
EMAIL_NOT_VERIFIED = (
    409,
    "email_not_verified",
    "Esta conta ainda não tem o email confirmado, por isso não pode ficar ativa.",
)
CONSENT_REQUIRED = (
    409,
    "consent_required",
    "Esta conta é de um menor sem autorização do encarregado de educação, por isso não "
    "pode ficar ativa.",
)
GUARDIAN_EMAIL_REQUIRED = (
    422,
    "guardian_email_required",
    "Com esta data, o aluno é menor: indica o email do encarregado de educação.",
)
GUARDIAN_EMAIL_SAME = (
    422,
    "validation_error",
    "O email do encarregado de educação tem de ser diferente do email do aluno.",
)
INVALID_BIRTH_DATE = (422, "validation_error", "Indica uma data de nascimento válida.")


# --- Lista ------------------------------------------------------------------------------


def list_accounts(
    search: str | None, role: str | None, status: str | None, page: int
) -> schemas.AccountPage:
    query = select(User).join(User.role).join(User.account_status)
    if search:
        pattern = f"%{search}%"
        query = query.where(or_(User.name.ilike(pattern), User.email.ilike(pattern)))
    if role:
        query = query.where(Role.code == role)
    if status:
        query = query.where(AccountStatus.code == status)

    total = db.session.scalar(select(func.count()).select_from(query.subquery()))
    users = db.session.scalars(
        query.options(selectinload(User.school_year))
        .order_by(User.created_at.desc(), User.id.desc())
        .offset((page - 1) * schemas.PAGE_SIZE)
        .limit(schemas.PAGE_SIZE)
    ).all()
    consents = _latest_consents([user.id for user in users])
    return schemas.AccountPage(
        items=[_account_out(user, consents.get(user.id)) for user in users],
        total=total,
        page=page,
        page_size=schemas.PAGE_SIZE,
    )


def _latest_consents(user_ids: list[int]) -> dict[int, str]:
    """Estado do pedido de consentimento mais recente de cada User."""
    if not user_ids:
        return {}
    ranked = (
        select(
            ParentalConsent.user_id,
            ParentalConsent.status,
            func.row_number()
            .over(
                partition_by=ParentalConsent.user_id,
                order_by=(ParentalConsent.requested_at.desc(), ParentalConsent.id.desc()),
            )
            .label("position"),
        )
        .where(ParentalConsent.user_id.in_(user_ids))
        .subquery()
    )
    rows = db.session.execute(
        select(ranked.c.user_id, ranked.c.status).where(ranked.c.position == 1)
    )
    return {user_id: status for user_id, status in rows}


def _account_out(user: User, consent_status: str | None) -> schemas.Account:
    return schemas.Account(
        id=user.id,
        name=user.name,
        email=user.email,
        role=user.role.code,
        status=user.account_status.code,
        birth_date=user.birth_date,
        is_minor=_is_minor(user),
        school_year=user.school_year.year if user.school_year else None,
        email_verified=user.email_verified_at is not None,
        consent_status=consent_status,
        created_at=user.created_at,
        last_login_at=user.last_login_at,
        status_changed_at=user.status_changed_at,
    )


def _is_minor(user: User) -> bool:
    return age_on(user.birth_date, date.today()) < ADULT_AGE


# --- Alterações -------------------------------------------------------------------------


def update_account(actor: User, user_id: int, payload: schemas.AccountUpdate) -> schemas.Account:
    """Aplica a data de nascimento, o Role e o estado, por esta ordem, numa só transação."""
    user = db.session.scalar(select(User).where(User.id == user_id).with_for_update())
    if user is None:
        raise ApiError(*NOT_FOUND)
    if user.id == actor.id:
        raise ApiError(*OWN_ACCOUNT)

    now = datetime.now(UTC)
    consent_email = None
    if payload.birth_date is not None and payload.birth_date != user.birth_date:
        consent_email = _change_birth_date(actor, user, payload, now)
    if payload.role is not None and payload.role != user.role.code:
        _change_role(actor, user, payload.role, now)
    if payload.status is not None and payload.status != user.account_status.code:
        _change_status(actor, user, payload.status, now)

    db.session.commit()
    if consent_email:
        consent.send_request(user, *consent_email)
    return _account_out(user, _latest_consents([user.id]).get(user.id))


def _change_role(actor: User, user: User, role: str, now: datetime) -> None:
    """RF33: cada User tem um só Role. A mudança vale logo, no pedido seguinte do User."""
    previous = user.role.code
    if previous == "administrator" and user.account_status.code == "active":
        _keep_one_administrator(user)
    user.role_id = db.session.scalar(select(Role.id).where(Role.code == role))
    user.updated_at = now
    db.session.flush()
    db.session.refresh(user, ["role"])
    _audit(actor, "user.role_change", user, now, {"from": previous, "to": role})


def _change_status(actor: User, user: User, status: str, now: datetime) -> None:
    """RF35. Uma conta só fica ativa com o email confirmado e, se for de um Minor, com a
    autorização aceite (RF04): o Administrator não substitui o Guardian."""
    previous = user.account_status.code
    if status == "active":
        if user.email_verified_at is None:
            raise ApiError(*EMAIL_NOT_VERIFIED)
        open_consent = consent.open_consent(user)
        if _is_minor(user) and (open_consent is None or open_consent.status != "accepted"):
            raise ApiError(*CONSENT_REQUIRED)
    elif previous == "active":
        if user.role.code == "administrator":
            _keep_one_administrator(user)
        user.session_version += 1
    _set_status(user, status, now)
    _audit(actor, "user.status_change", user, now, {"from": previous, "to": status})


def _change_birth_date(
    actor: User, user: User, payload: schemas.AccountUpdate, now: datetime
) -> tuple[str, str] | None:
    """RF48. Devolve (email do Guardian, token) se for preciso enviar um pedido novo."""
    birth_date = payload.birth_date
    assert birth_date is not None
    if birth_date > date.today() or birth_date.year < 1900:
        raise ApiError(*INVALID_BIRTH_DATE, field="birth_date")

    user.birth_date = birth_date
    user.updated_at = now
    request = None
    if not _is_minor(user):
        consent.apply_majority(user)
    elif consent.open_consent(user) is None:
        guardian_email = payload.guardian_email
        if guardian_email is None:
            raise ApiError(*GUARDIAN_EMAIL_REQUIRED, field="guardian_email")
        if guardian_email == user.email:
            raise ApiError(*GUARDIAN_EMAIL_SAME, field="guardian_email")
        request = (guardian_email, consent.create_request(user, guardian_email, now))
        if user.account_status.code == "active":
            user.session_version += 1
            _set_status(user, "pending_consent", now)
    _audit(
        actor,
        "user.birth_date_change",
        user,
        now,
        {"is_minor": _is_minor(user), "consent_requested": request is not None},
    )
    return request


def _keep_one_administrator(user: User) -> None:
    """RF47: depois da alteração, tem de ficar pelo menos um Administrator ativo."""
    active_admins = db.session.scalars(
        select(User.id)
        .join(User.role)
        .join(User.account_status)
        .where(Role.code == "administrator", AccountStatus.code == "active")
        .with_for_update(of=User)
    ).all()
    if not set(active_admins) - {user.id}:
        raise ApiError(*LAST_ADMINISTRATOR)


def _set_status(user: User, code: str, now: datetime) -> None:
    user.account_status_id = _status_id(code)
    user.status_changed_at = now
    user.updated_at = now
    db.session.flush()
    db.session.refresh(user, ["account_status"])


def _audit(actor: User, action: str, user: User, now: datetime, details: dict) -> None:
    db.session.add(
        AuditEvent(
            occurred_at=now,
            actor_type="user",
            actor_user_id=actor.id,
            action=action,
            target_type="user",
            target_id=user.id,
            details=details,
        )
    )
