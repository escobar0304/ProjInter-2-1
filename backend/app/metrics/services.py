"""Leitura das primeiras tentativas e cálculo das métricas. Ver o docstring do módulo."""

from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import aliased

from app.extensions import db
from app.metrics import calculations, schemas
from app.models import (
    Attempt,
    Enrollment,
    HealthArea,
    Questionnaire,
    SchoolYear,
    TrainingResource,
    User,
)


@dataclass(frozen=True)
class _Row:
    enrollment_id: int
    user_id: int
    resource_id: int
    health_area_id: int
    status: str
    pre: Decimal | None
    post: Decimal | None
    school_year: int | None


def _first(column, questionnaire_type: str):
    """Valor da primeira tentativa (attempt_number = 1) de um tipo, para cada inscrição."""
    return (
        select(column)
        .join(Questionnaire, Questionnaire.id == Attempt.questionnaire_id)
        .where(
            Attempt.enrollment_id == Enrollment.id,
            Attempt.attempt_number == 1,
            Questionnaire.type == questionnaire_type,
        )
        .correlate(Enrollment)
        .scalar_subquery()
    )


def _rows(**filters) -> list[_Row]:
    """Uma linha por inscrição, com o pré e o pós (ou None).

    O ano de escolaridade é o que ficou gravado na tentativa (attempts.school_year_id), o do
    primeiro diagnóstico ou, sem ele, o do primeiro final: assim, o resultado não muda quando o
    User passa de ano (modelo relacional v1.2). Sem tentativas, é o ano atual do User.
    """
    year = aliased(SchoolYear)
    attempt_year = func.coalesce(
        _first(Attempt.school_year_id, "diagnostic"),
        _first(Attempt.school_year_id, "final"),
        User.school_year_id,
    )
    query = (
        select(
            Enrollment.id,
            Enrollment.user_id,
            Enrollment.training_resource_id,
            TrainingResource.health_area_id,
            Enrollment.status,
            _first(Attempt.score, "diagnostic"),
            _first(Attempt.score, "final"),
            select(year.year).where(year.id == attempt_year).scalar_subquery(),
        )
        .join(TrainingResource, TrainingResource.id == Enrollment.training_resource_id)
        .join(User, User.id == Enrollment.user_id)
        .order_by(Enrollment.enrolled_at.desc(), Enrollment.id.desc())
    )
    if filters.get("user_id") is not None:
        query = query.where(Enrollment.user_id == filters["user_id"])
    if filters.get("training_resource_id") is not None:
        query = query.where(Enrollment.training_resource_id == filters["training_resource_id"])
    if filters.get("health_area_id") is not None:
        query = query.where(TrainingResource.health_area_id == filters["health_area_id"])
    rows = [_Row(*row) for row in db.session.execute(query)]
    if filters.get("school_year") is not None:
        rows = [row for row in rows if row.school_year == filters["school_year"]]
    return rows


def _names(model, ids: set[int], language: str, field: str) -> dict[int, str | None]:
    """Nome de cada recurso ou área na língua pedida, ou em português se não houver."""
    if not ids:
        return {}
    names = {}
    for item in db.session.scalars(select(model).where(model.id.in_(ids))):
        by_language = {t.language_code: t for t in item.translations}
        translation = by_language.get(language) or by_language.get("pt")
        names[item.id] = getattr(translation, field) if translation else None
    return names


def my_learning(user_id: int, language: str) -> list[schemas.MyLearning]:
    """As inscrições do próprio aluno, da mais recente para a mais antiga (US_C007)."""
    rows = _rows(user_id=user_id)
    names = _names(TrainingResource, {row.resource_id for row in rows}, language, "name")
    return [
        schemas.MyLearning(
            enrollment_id=row.enrollment_id,
            training_resource_id=row.resource_id,
            resource_name=names.get(row.resource_id),
            status=row.status,
            pre_score=row.pre,
            post_score=row.post,
            absolute_gain=calculations.absolute_gain(row.pre, row.post),
            normalized_gain=calculations.normalized_gain(row.pre, row.post),
        )
        for row in rows
    ]


def _summary(summary: calculations.Summary | None) -> schemas.Summary | None:
    if summary is None:
        return None
    return schemas.Summary(
        n=summary.n,
        mean=summary.mean,
        median=summary.median,
        stddev=summary.stddev,
        minimum=summary.minimum,
        maximum=summary.maximum,
    )


def learning_stats(query: schemas.LearningQuery) -> schemas.LearningStats:
    """Estatísticas por grupo, com as contagens de inscrições, pares e Users (US_C010)."""
    rows = _rows(
        training_resource_id=query.training_resource_id,
        health_area_id=query.health_area_id,
        school_year=query.school_year,
    )
    key_of: Callable[[_Row], int | None] = {
        "resource": lambda row: row.resource_id,
        "health_area": lambda row: row.health_area_id,
        "school_year": lambda row: row.school_year,
    }[query.group_by]
    groups: dict[int | None, list[_Row]] = defaultdict(list)
    for row in rows:
        groups[key_of(row)].append(row)

    if query.group_by == "resource":
        names = _names(TrainingResource, set(groups), query.lang, "name")
    elif query.group_by == "health_area":
        names = _names(HealthArea, set(groups), query.lang, "title")
    else:
        names = {}

    def key(value: int | None) -> schemas.GroupKey:
        if query.group_by == "school_year":
            return schemas.GroupKey(year=value)
        return schemas.GroupKey(id=value, name=names.get(value))

    result = []
    # Por ordem do identificador ou do ano; o grupo «não indicado» (None) fica no fim.
    for value in sorted(groups, key=lambda v: (v is None, v or 0)):
        summary = calculations.summarize(
            calculations.Observation(user_id=row.user_id, pre=row.pre, post=row.post)
            for row in groups[value]
        )
        result.append(
            schemas.Group(
                key=key(value),
                enrollments=summary.enrollments,
                users=summary.users,
                complete_pairs=summary.complete_pairs,
                normalized_gains=summary.normalized_gains,
                suppressed=summary.suppressed,
                pre=_summary(summary.pre),
                post=_summary(summary.post),
                absolute_gain=_summary(summary.absolute_gain),
                normalized_gain=_summary(summary.normalized_gain),
            )
        )
    return schemas.LearningStats(
        group_by=query.group_by, min_users=calculations.MIN_GROUP_USERS, groups=result
    )
