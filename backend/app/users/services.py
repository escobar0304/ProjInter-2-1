"""Regras de negócio do módulo users."""

from datetime import UTC, datetime

from sqlalchemy import func, select

from app.errors import ApiError
from app.extensions import db
from app.models import Enrollment, Gender, SchoolYear, User
from app.users.schemas import Profile, ProfileUpdate, UserStats

# Campos que não podem ficar vazios quando vêm no pedido.
REQUIRED = {"name", "school_year", "preferred_language"}


def get_user_stats(user_id: int) -> UserStats:
    """Conta conclusões por inscrição, independentemente do Score."""
    if db.session.get(User, user_id) is None:
        raise ApiError(404, "not_found", "O utilizador pedido não existe.")
    at = db.session.scalar(select(func.now()))
    completed = db.session.scalar(
        select(func.count(Enrollment.id)).where(
            Enrollment.user_id == user_id,
            Enrollment.enrolled_at <= at,
            Enrollment.completed_at <= at,
        )
    )
    return UserStats(at=at, user_id=user_id, completed_resources=completed)


def get_profile(user: User) -> Profile:
    gender = db.session.get(Gender, user.gender_id) if user.gender_id else None
    return Profile(
        id=user.id,
        name=user.name,
        email=user.email,
        birth_date=user.birth_date,
        school_year=user.school_year.year if user.school_year else None,
        gender=gender.name if gender else None,
        preferred_language=user.preferred_language,
        photo_url=user.photo_url,
        role=user.role.code,
    )


def update_profile(user: User, changes: ProfileUpdate) -> Profile:
    """Altera só os campos enviados (RNF36: sempre o User da sessão, nunca outro)."""
    sent = changes.model_fields_set
    for field in sorted(sent & REQUIRED):
        if getattr(changes, field) is None:
            raise ApiError(422, "validation_error", "Este campo é obrigatório.", field=field)

    if "name" in sent:
        user.name = changes.name
    if "school_year" in sent:
        user.school_year_id = db.session.scalar(
            select(SchoolYear.id).where(SchoolYear.year == changes.school_year)
        )
    if "gender" in sent:
        user.gender_id = (
            db.session.scalar(select(Gender.id).where(Gender.name == changes.gender))
            if changes.gender
            else None
        )
    if "preferred_language" in sent:
        user.preferred_language = changes.preferred_language

    if db.session.is_modified(user):
        user.updated_at = datetime.now(UTC)
    db.session.commit()
    return get_profile(user)
