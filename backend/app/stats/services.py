"""Regras de negócio do módulo stats."""

from sqlalchemy import func, select

from app.extensions import db
from app.models import ContentStatus, Enrollment, TrainingResource
from app.stats.schemas import ResourceStats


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
