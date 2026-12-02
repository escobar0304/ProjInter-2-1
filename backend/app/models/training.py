"""Formação e questionários: áreas de saúde, recursos, Levels, inscrições, questionários,
tentativas, respostas, badges e certificados.

As regras que a base de dados garante (CHECK, índices únicos parciais, chaves compostas)
estão no schema.sql. As chaves estrangeiras compostas de attempts e attempt_answers
repetem-se aqui para o SQLAlchemy conhecer as ligações.
"""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    ForeignKey,
    ForeignKeyConstraint,
    Numeric,
    SmallInteger,
    String,
    Text,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class HealthArea(Base):
    __tablename__ = "health_areas"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    icon_url: Mapped[str | None] = mapped_column(String(500))
    image_url: Mapped[str | None] = mapped_column(String(500))
    video_url: Mapped[str | None] = mapped_column(String(500))
    content_status_id: Mapped[int] = mapped_column(SmallInteger, ForeignKey("content_statuses.id"))
    created_at: Mapped[datetime] = mapped_column(server_default=text("now()"))
    updated_at: Mapped[datetime] = mapped_column(server_default=text("now()"))

    translations: Mapped[list["HealthAreaTranslation"]] = relationship()


class HealthAreaTranslation(Base):
    __tablename__ = "health_area_translations"

    health_area_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("health_areas.id", ondelete="CASCADE"), primary_key=True
    )
    language_code: Mapped[str] = mapped_column(
        String(5), ForeignKey("languages.code"), primary_key=True
    )
    title: Mapped[str] = mapped_column(String(150))
    subtitle: Mapped[str | None] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text)


class ResourceType(Base):
    """workshop, webinar."""

    __tablename__ = "resource_types"

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    code: Mapped[str] = mapped_column(String(30), unique=True)


class TrainingResource(Base):
    __tablename__ = "training_resources"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    health_area_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("health_areas.id"))
    resource_type_id: Mapped[int] = mapped_column(SmallInteger, ForeignKey("resource_types.id"))
    content_status_id: Mapped[int] = mapped_column(SmallInteger, ForeignKey("content_statuses.id"))
    video_url: Mapped[str | None] = mapped_column(String(500))
    image_url: Mapped[str | None] = mapped_column(String(500))
    badge_image_url: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(server_default=text("now()"))
    updated_at: Mapped[datetime] = mapped_column(server_default=text("now()"))

    translations: Mapped[list["TrainingResourceTranslation"]] = relationship()
    levels: Mapped[list["Level"]] = relationship(order_by="Level.position")


class TrainingResourceTranslation(Base):
    __tablename__ = "training_resource_translations"

    training_resource_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("training_resources.id", ondelete="CASCADE"), primary_key=True
    )
    language_code: Mapped[str] = mapped_column(
        String(5), ForeignKey("languages.code"), primary_key=True
    )
    name: Mapped[str] = mapped_column(String(150))
    description: Mapped[str | None] = mapped_column(Text)


class Level(Base):
    __tablename__ = "levels"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    training_resource_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("training_resources.id", ondelete="CASCADE")
    )
    position: Mapped[int] = mapped_column(SmallInteger)
    video_url: Mapped[str | None] = mapped_column(String(500))
    content_status_id: Mapped[int] = mapped_column(SmallInteger, ForeignKey("content_statuses.id"))

    translations: Mapped[list["LevelTranslation"]] = relationship()


class LevelTranslation(Base):
    __tablename__ = "level_translations"

    level_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("levels.id", ondelete="CASCADE"), primary_key=True
    )
    language_code: Mapped[str] = mapped_column(
        String(5), ForeignKey("languages.code"), primary_key=True
    )
    title: Mapped[str] = mapped_column(String(150))
    description: Mapped[str | None] = mapped_column(Text)


class SupportMaterial(Base):
    __tablename__ = "support_materials"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    training_resource_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("training_resources.id", ondelete="CASCADE")
    )
    level_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("levels.id", ondelete="CASCADE")
    )
    language_code: Mapped[str] = mapped_column(String(5), ForeignKey("languages.code"))
    title: Mapped[str] = mapped_column(String(150))
    file_url: Mapped[str] = mapped_column(String(500))


class Enrollment(Base):
    __tablename__ = "enrollments"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"))
    training_resource_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("training_resources.id")
    )
    status: Mapped[str] = mapped_column(String(20), server_default=text("'not_started'"))
    is_favorite: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    enrolled_at: Mapped[datetime] = mapped_column(server_default=text("now()"))
    content_accessed_at: Mapped[datetime | None]
    completed_at: Mapped[datetime | None]


class LevelProgress(Base):
    __tablename__ = "level_progress"

    enrollment_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("enrollments.id", ondelete="CASCADE"), primary_key=True
    )
    level_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("levels.id", ondelete="CASCADE"), primary_key=True
    )
    progress: Mapped[int] = mapped_column(SmallInteger, server_default=text("0"))
    updated_at: Mapped[datetime] = mapped_column(server_default=text("now()"))


class Questionnaire(Base):
    """Diagnostic ou Final de um Training Resource."""

    __tablename__ = "questionnaires"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    training_resource_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("training_resources.id", ondelete="CASCADE")
    )
    type: Mapped[str] = mapped_column(String(20))
    max_attempts: Mapped[int] = mapped_column(SmallInteger, server_default=text("2"))
    content_status_id: Mapped[int] = mapped_column(SmallInteger, ForeignKey("content_statuses.id"))

    translations: Mapped[list["QuestionnaireTranslation"]] = relationship()
    questions: Mapped[list["Question"]] = relationship(order_by="Question.position")


class QuestionnaireTranslation(Base):
    __tablename__ = "questionnaire_translations"

    questionnaire_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("questionnaires.id", ondelete="CASCADE"), primary_key=True
    )
    language_code: Mapped[str] = mapped_column(
        String(5), ForeignKey("languages.code"), primary_key=True
    )
    title: Mapped[str] = mapped_column(String(150))
    description: Mapped[str | None] = mapped_column(Text)


class Question(Base):
    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    questionnaire_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("questionnaires.id", ondelete="CASCADE")
    )
    position: Mapped[int] = mapped_column(SmallInteger)

    translations: Mapped[list["QuestionTranslation"]] = relationship()
    options: Mapped[list["AnswerOption"]] = relationship(order_by="AnswerOption.position")


class QuestionTranslation(Base):
    __tablename__ = "question_translations"

    question_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("questions.id", ondelete="CASCADE"), primary_key=True
    )
    language_code: Mapped[str] = mapped_column(
        String(5), ForeignKey("languages.code"), primary_key=True
    )
    statement: Mapped[str] = mapped_column(Text)


class AnswerOption(Base):
    __tablename__ = "answer_options"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    question_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("questions.id", ondelete="CASCADE")
    )
    position: Mapped[int] = mapped_column(SmallInteger)
    is_correct: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))

    translations: Mapped[list["AnswerOptionTranslation"]] = relationship()


class AnswerOptionTranslation(Base):
    __tablename__ = "answer_option_translations"

    answer_option_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("answer_options.id", ondelete="CASCADE"), primary_key=True
    )
    language_code: Mapped[str] = mapped_column(
        String(5), ForeignKey("languages.code"), primary_key=True
    )
    text: Mapped[str] = mapped_column(String(500))


class Attempt(Base):
    """Uma submissão de um questionário. Guarda o recurso para as chaves compostas
    impedirem uma tentativa com um questionário de outro recurso."""

    __tablename__ = "attempts"
    __table_args__ = (
        ForeignKeyConstraint(
            ["enrollment_id", "training_resource_id"],
            ["enrollments.id", "enrollments.training_resource_id"],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["questionnaire_id", "training_resource_id"],
            ["questionnaires.id", "questionnaires.training_resource_id"],
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    enrollment_id: Mapped[int] = mapped_column(BigInteger)
    questionnaire_id: Mapped[int] = mapped_column(BigInteger)
    training_resource_id: Mapped[int] = mapped_column(BigInteger)
    # Ano de escolaridade do User no momento da submissão (métricas por ano, RF39).
    school_year_id: Mapped[int | None] = mapped_column(SmallInteger, ForeignKey("school_years.id"))
    attempt_number: Mapped[int] = mapped_column(SmallInteger)
    score: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    submitted_at: Mapped[datetime] = mapped_column(server_default=text("now()"))

    answers: Mapped[list["AttemptAnswer"]] = relationship()


class AttemptAnswer(Base):
    """A opção escolhida em cada pergunta de uma tentativa (RF40)."""

    __tablename__ = "attempt_answers"
    __table_args__ = (
        ForeignKeyConstraint(
            ["answer_option_id", "question_id"],
            ["answer_options.id", "answer_options.question_id"],
        ),
    )

    attempt_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("attempts.id", ondelete="CASCADE"), primary_key=True
    )
    question_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("questions.id"), primary_key=True
    )
    answer_option_id: Mapped[int] = mapped_column(BigInteger)


class Badge(Base):
    """Um por inscrição: atribuído na primeira tentativa final com 85% ou mais (RF23)."""

    __tablename__ = "badges"

    enrollment_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("enrollments.id", ondelete="CASCADE"), primary_key=True
    )
    attempt_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("attempts.id"), unique=True)
    awarded_at: Mapped[datetime] = mapped_column(server_default=text("now()"))


class Certificate(Base):
    __tablename__ = "certificates"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    enrollment_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("enrollments.id", ondelete="CASCADE"), unique=True
    )
    attempt_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("attempts.id"), unique=True)
    verification_code: Mapped[str] = mapped_column(String(40), unique=True)
    issued_at: Mapped[datetime] = mapped_column(server_default=text("now()"))
