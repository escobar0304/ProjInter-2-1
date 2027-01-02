"""Parâmetros e respostas do catálogo e das inscrições."""

from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

from app import BIGINT_MAX
from app.content.schemas import LanguageCode, ResourceTypeCode


class LanguageQuery(BaseModel):
    lang: LanguageCode = "pt"


class ResourceSearch(LanguageQuery):
    q: Annotated[str, StringConstraints(strip_whitespace=True, max_length=150)] = ""
    health_area_id: Annotated[int, Field(ge=1, le=BIGINT_MAX)] | None = None
    type: ResourceTypeCode | None = None
    level: Annotated[int, Field(ge=1, le=32767)] | None = None
    page: Annotated[int, Field(ge=1, le=1_000_000)] = 1
    page_size: Annotated[int, Field(ge=1, le=100)] = 12


class ResourceSummary(BaseModel):
    id: int
    health_area_id: int
    type: ResourceTypeCode
    language: LanguageCode
    name: str
    description: str | None


class ResourcePage(BaseModel):
    items: list[ResourceSummary]
    page: int
    page_size: int
    total: int


class Enrollment(BaseModel):
    id: int
    training_resource_id: int
    status: Literal["not_started", "in_progress", "completed"]
    enrolled_at: datetime
    content_accessed_at: datetime | None
    completed_at: datetime | None


class MyEnrollment(Enrollment):
    resource_name: str | None
    resource_available: bool
    # Classificação da primeira tentativa de cada questionário (US_C009); None: sem tentativas.
    diagnostic_score: Decimal | None
    final_score: Decimal | None


class LevelSummary(BaseModel):
    id: int
    position: int
    title: str | None
    progress: int | None


class QuestionnaireSummary(BaseModel):
    id: int
    type: Literal["diagnostic", "final"]


class ResourceDetail(ResourceSummary):
    levels: list[LevelSummary]
    questionnaires: list[QuestionnaireSummary]
    enrollment: Enrollment | None
    blocked_reason: Literal["not_enrolled", "diagnostic_required"] | None


class Material(BaseModel):
    id: int
    title: str
    language: LanguageCode
    download_url: str


class Content(BaseModel):
    video_url: str | None
    materials: list[Material]


class LevelContent(Content):
    description: str | None
    progress: int


class LevelAccess(BaseModel):
    completed: Annotated[bool, Field(strict=True)] = False
