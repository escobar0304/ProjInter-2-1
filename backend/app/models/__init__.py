"""Modelos SQLAlchemy, um ficheiro por área do modelo relacional.

- account.py: conta e acesso;
- content.py: estado de publicação dos conteúdos;
- training.py: formação e questionários;
- library.py: biblioteca virtual.

Todos mapeiam tabelas do database/schema.sql (ADR-0007).
"""

from app.models.account import (
    AccountStatus,
    AuditEvent,
    Gender,
    Language,
    LegalDocument,
    ParentalConsent,
    Permission,
    Role,
    SchoolYear,
    User,
    UserToken,
    role_permissions,
)
from app.models.base import Base
from app.models.content import ContentStatus
from app.models.library import (
    Activity,
    ActivityTranslation,
    Category,
    CategoryTranslation,
    NewsItem,
    NewsItemTranslation,
    Publication,
    PublicationTranslation,
    WeeklyHighlight,
)
from app.models.training import (
    AnswerOption,
    AnswerOptionTranslation,
    Attempt,
    AttemptAnswer,
    Badge,
    Certificate,
    Enrollment,
    HealthArea,
    HealthAreaTranslation,
    Level,
    LevelProgress,
    LevelTranslation,
    Question,
    Questionnaire,
    QuestionnaireTranslation,
    QuestionTranslation,
    ResourceType,
    SupportMaterial,
    TrainingResource,
    TrainingResourceTranslation,
)

__all__ = [
    "AccountStatus",
    "Activity",
    "ActivityTranslation",
    "AnswerOption",
    "AnswerOptionTranslation",
    "Attempt",
    "AttemptAnswer",
    "AuditEvent",
    "Badge",
    "Base",
    "Category",
    "CategoryTranslation",
    "Certificate",
    "ContentStatus",
    "Enrollment",
    "Gender",
    "HealthArea",
    "HealthAreaTranslation",
    "Language",
    "LegalDocument",
    "Level",
    "LevelProgress",
    "LevelTranslation",
    "NewsItem",
    "NewsItemTranslation",
    "ParentalConsent",
    "Permission",
    "Publication",
    "PublicationTranslation",
    "Question",
    "QuestionTranslation",
    "Questionnaire",
    "QuestionnaireTranslation",
    "ResourceType",
    "Role",
    "SchoolYear",
    "SupportMaterial",
    "TrainingResource",
    "TrainingResourceTranslation",
    "User",
    "UserToken",
    "WeeklyHighlight",
    "role_permissions",
]
