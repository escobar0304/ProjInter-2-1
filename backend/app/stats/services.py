"""Regras de negócio do módulo stats."""

from datetime import timedelta

from sqlalchemy import func, select

from app.extensions import db
from app.models import User
from app.stats.schemas import UserTotals


def get_user_totals() -> UserTotals:
    """Atividade por login nos últimos 30 dias, com limites inclusivos (D06)."""
    at = db.session.scalar(select(func.now()))
    registered, active = db.session.execute(
        select(
            func.count(User.id),
            func.count(User.id).filter(User.last_login_at.between(at - timedelta(days=30), at)),
        ).where(User.created_at <= at)
    ).one()
    return UserTotals(at=at, registered_users=registered, active_users=active)
