"""Parâmetros e respostas das métricas de aprendizagem.

As classificações e os ganhos são Decimal: no JSON chegam como texto ("45.00", "0.7500"),
como a classificação das tentativas (US_C005).
"""

from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from app import BIGINT_MAX
from app.content.schemas import LanguageCode

Id = Annotated[int, Field(ge=1, le=BIGINT_MAX)]


class LanguageQuery(BaseModel):
    lang: LanguageCode = "pt"


class LearningQuery(LanguageQuery):
    group_by: Literal["resource", "health_area", "school_year"] = "resource"
    training_resource_id: Id | None = None
    health_area_id: Id | None = None
    school_year: Annotated[int, Field(ge=7, le=12)] | None = None


class MyLearning(BaseModel):
    """Uma inscrição do próprio aluno (US_C007)."""

    enrollment_id: int
    training_resource_id: int
    resource_name: str | None
    status: Literal["not_started", "in_progress", "completed"]
    pre_score: Decimal | None
    post_score: Decimal | None
    absolute_gain: Decimal | None
    normalized_gain: Decimal | None


class Summary(BaseModel):
    n: int
    mean: Decimal | None
    median: Decimal | None
    stddev: Decimal | None
    minimum: Decimal | None
    maximum: Decimal | None


class GroupKey(BaseModel):
    """O grupo: um recurso ou uma área (id e nome) ou um ano (year; None é «não indicado»)."""

    id: int | None = None
    name: str | None = None
    year: int | None = None


class Group(BaseModel):
    key: GroupKey
    enrollments: int
    users: int
    complete_pairs: int
    normalized_gains: int
    # Menos de min_users Users: só as contagens, sem valores (RNF45).
    suppressed: bool
    pre: Summary | None
    post: Summary | None
    absolute_gain: Summary | None
    normalized_gain: Summary | None


class LearningStats(BaseModel):
    group_by: Literal["resource", "health_area", "school_year"]
    min_users: int
    groups: list[Group]
