"""Regras de negócio do módulo stats."""

from datetime import timedelta

from sqlalchemy import func, select

from app.extensions import db
from app.models import ContentStatus, Enrollment, TrainingResource, User
from app.stats.schemas import ResourceStats, UserTotals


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


def get_resource_stats() -> ResourceStats:
    """Contagens no mesmo instante de referência da BD (US_B014)."""
    at = db.session.scalar(select(func.now()))
    resources = (
        select(func.count(TrainingResource.id))
        .join(ContentStatus, ContentStatus.id == TrainingResource.content_status_id)
        .where(ContentStatus.code == "published", TrainingResource.created_at <= at)
        .scalar_subquery()
    )
    enrollments = (
        select(func.count(Enrollment.id)).where(Enrollment.enrolled_at <= at).scalar_subquery()
    )
    published, enrolled = db.session.execute(select(resources, enrollments)).one()
    return ResourceStats(at=at, published_resources=published, enrollments=enrolled)
