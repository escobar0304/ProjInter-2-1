"""Os modelos gravam e leem dados, e as regras do schema.sql chegam à aplicação."""

from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import (
    AccountStatus,
    AnswerOption,
    Attempt,
    AttemptAnswer,
    ContentStatus,
    Enrollment,
    HealthArea,
    HealthAreaTranslation,
    Question,
    Questionnaire,
    ResourceType,
    Role,
    SchoolYear,
    TrainingResource,
    User,
)


@pytest.fixture
def session(app):
    """Sessão numa transação que é desfeita no fim de cada teste."""
    with app.app_context():
        connection = db.engine.connect()
        transaction = connection.begin()
        db.session.configure(bind=connection)
        yield db.session
        db.session.remove()
        transaction.rollback()
        connection.close()


def _code(session, model, code):
    return session.scalar(select(model.id).where(model.code == code))


def _resource(session, title):
    published = _code(session, ContentStatus, "published")
    area = HealthArea(content_status_id=published)
    area.translations.append(HealthAreaTranslation(language_code="pt", title=title))
    session.add(area)
    session.flush()
    resource_type = session.scalar(select(ResourceType)) or ResourceType(code="workshop")
    session.add(resource_type)
    session.flush()
    resource = TrainingResource(
        health_area_id=area.id, resource_type_id=resource_type.id, content_status_id=published
    )
    session.add(resource)
    session.flush()
    questionnaire = Questionnaire(
        training_resource_id=resource.id, type="final", content_status_id=published
    )
    question = Question(position=1)
    question.options = [AnswerOption(position=1, is_correct=True), AnswerOption(position=2)]
    questionnaire.questions.append(question)
    session.add(questionnaire)
    session.flush()
    return resource, questionnaire


def _enrollment(session, resource):
    user = User(
        name="Ana",
        email="ana@exemplo.invalid",
        password_hash="hash",
        birth_date=date(2010, 5, 1),
        role_id=_code(session, Role, "registered_user"),
        account_status_id=_code(session, AccountStatus, "active"),
    )
    session.add(user)
    session.flush()
    enrollment = Enrollment(user_id=user.id, training_resource_id=resource.id)
    session.add(enrollment)
    session.flush()
    return enrollment


def test_attempt_with_answers(session):
    resource, questionnaire = _resource(session, "Alimentação")
    enrollment = _enrollment(session, resource)
    question = questionnaire.questions[0]

    attempt = Attempt(
        enrollment_id=enrollment.id,
        questionnaire_id=questionnaire.id,
        training_resource_id=resource.id,
        attempt_number=1,
        score=Decimal("100.00"),
    )
    attempt.answers.append(
        AttemptAnswer(question_id=question.id, answer_option_id=question.options[0].id)
    )
    session.add(attempt)
    session.flush()

    saved = session.get(Attempt, attempt.id)
    assert saved.score == Decimal("100.00")
    assert [answer.answer_option_id for answer in saved.answers] == [question.options[0].id]


def test_attempt_with_questionnaire_of_another_resource_is_rejected(session):
    resource, _ = _resource(session, "Alimentação")
    _, other_questionnaire = _resource(session, "Sono")
    enrollment = _enrollment(session, resource)

    session.add(
        Attempt(
            enrollment_id=enrollment.id,
            questionnaire_id=other_questionnaire.id,
            training_resource_id=resource.id,
            attempt_number=1,
            score=Decimal("50.00"),
        )
    )
    with pytest.raises(IntegrityError):
        session.flush()


def test_two_correct_options_are_rejected(session):
    _, questionnaire = _resource(session, "Alimentação")
    question = questionnaire.questions[0]
    question.options[1].is_correct = True
    with pytest.raises(IntegrityError):
        session.flush()


def test_attempt_keeps_the_school_year_of_the_submission(session):
    resource, questionnaire = _resource(session, "Alimentação")
    enrollment = _enrollment(session, resource)
    ninth = session.scalar(select(SchoolYear.id).where(SchoolYear.year == 9))
    attempt = Attempt(
        enrollment_id=enrollment.id,
        questionnaire_id=questionnaire.id,
        training_resource_id=resource.id,
        school_year_id=ninth,
        attempt_number=1,
        score=Decimal("70.00"),
    )
    session.add(attempt)
    session.flush()
    assert session.get(Attempt, attempt.id).school_year_id == ninth
