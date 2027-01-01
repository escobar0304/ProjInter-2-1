"""Exportação dos meus resultados em CSV (US_C014): conteúdo, idioma, só dados do próprio,
resposta certa só sem tentativas por fazer e proteção contra fórmulas."""

import csv
import io

import pytest
from sqlalchemy import delete, select, update

from app.extensions import db
from app.models import (
    AnswerOption,
    AnswerOptionTranslation,
    Attempt,
    AttemptAnswer,
    ContentStatus,
    Enrollment,
    HealthArea,
    Question,
    Questionnaire,
    QuestionnaireTranslation,
    QuestionTranslation,
    ResourceType,
    TrainingResource,
    TrainingResourceTranslation,
    User,
)

URL = "/api/v1/users/me/results.csv"


def _user_id(client):
    return client.get("/api/v1/users/me").get_json()["id"]


@pytest.fixture
def course(app):
    """Recurso com um diagnóstico de 2 perguntas (2 tentativas). A segunda pergunta tem uma
    opção maliciosa, que começa por `=`."""
    with app.app_context():
        published = db.session.scalar(
            select(ContentStatus.id).where(ContentStatus.code == "published")
        )
        workshop = db.session.scalar(select(ResourceType.id).where(ResourceType.code == "workshop"))
        area = HealthArea(content_status_id=published)
        db.session.add(area)
        db.session.flush()
        resource = TrainingResource(
            health_area_id=area.id, resource_type_id=workshop, content_status_id=published
        )
        db.session.add(resource)
        db.session.flush()
        db.session.add_all(
            [
                TrainingResourceTranslation(
                    training_resource_id=resource.id, language_code="pt", name="Saúde do sono"
                ),
                TrainingResourceTranslation(
                    training_resource_id=resource.id, language_code="en", name="Sleep health"
                ),
            ]
        )
        questionnaire = Questionnaire(
            training_resource_id=resource.id,
            type="diagnostic",
            max_attempts=2,
            content_status_id=published,
        )
        db.session.add(questionnaire)
        db.session.flush()
        db.session.add(
            QuestionnaireTranslation(
                questionnaire_id=questionnaire.id, language_code="pt", title="Antes de começar"
            )
        )
        options = []
        texts = [
            ("Quantas horas?", [("Oito horas", True), ("Três horas", False)]),
            ("Fórmula?", [('=HYPERLINK("http://mau.invalid")', False), ("Não", True)]),
        ]
        for position, (statement, choices) in enumerate(texts, start=1):
            question = Question(questionnaire_id=questionnaire.id, position=position)
            db.session.add(question)
            db.session.flush()
            db.session.add(
                QuestionTranslation(
                    question_id=question.id, language_code="pt", statement=statement
                )
            )
            row = []
            for n, (text, correct) in enumerate(choices, start=1):
                option = AnswerOption(question_id=question.id, position=n, is_correct=correct)
                db.session.add(option)
                db.session.flush()
                db.session.add(
                    AnswerOptionTranslation(
                        answer_option_id=option.id, language_code="pt", text=text
                    )
                )
                row.append(option.id)
            options.append((question.id, row))
        db.session.commit()
        data = {
            "resource": resource.id,
            "area": area.id,
            "questionnaire": questionnaire.id,
            "options": options,
        }
    yield data
    with app.app_context():
        db.session.execute(delete(Attempt).where(Attempt.training_resource_id == data["resource"]))
        db.session.execute(
            delete(Enrollment).where(Enrollment.training_resource_id == data["resource"])
        )
        db.session.execute(delete(TrainingResource).where(TrainingResource.id == data["resource"]))
        db.session.execute(delete(HealthArea).where(HealthArea.id == data["area"]))
        db.session.commit()


def _attempt(app, course, user_id, number, choices, score):
    """Grava uma tentativa: `choices` diz o índice da opção escolhida em cada pergunta."""
    with app.app_context():
        enrollment = db.session.scalar(
            select(Enrollment).where(
                Enrollment.user_id == user_id,
                Enrollment.training_resource_id == course["resource"],
            )
        )
        if enrollment is None:
            enrollment = Enrollment(user_id=user_id, training_resource_id=course["resource"])
            db.session.add(enrollment)
            db.session.flush()
        attempt = Attempt(
            enrollment_id=enrollment.id,
            questionnaire_id=course["questionnaire"],
            training_resource_id=course["resource"],
            attempt_number=number,
            score=score,
        )
        db.session.add(attempt)
        db.session.flush()
        db.session.add_all(
            AttemptAnswer(attempt_id=attempt.id, question_id=q, answer_option_id=o[i])
            for (q, o), i in zip(course["options"], choices, strict=True)
        )
        db.session.commit()


def _rows(response, delimiter=";"):
    text = response.get_data(as_text=True)
    assert text.startswith("\ufeff")
    return list(csv.reader(io.StringIO(text[1:]), delimiter=delimiter))


def test_needs_a_session(client):
    assert client.get(URL).status_code == 401


def test_without_attempts_only_the_header(login_as):
    response = login_as("registered_user").get(URL)
    assert response.status_code == 200
    assert response.mimetype == "text/csv"
    assert response.headers["Cache-Control"] == "no-store"
    assert 'filename="os-meus-resultados.csv"' in response.headers["Content-Disposition"]
    assert _rows(response) == [
        [
            "Recurso",
            "Questionário",
            "Tentativa",
            "Classificação (%)",
            "Data (UTC)",
            "Pergunta",
            "Resposta",
            "Correta",
        ]
    ]


def test_one_row_per_answer_with_my_data_only(app, login_as, course):
    student = login_as("registered_user")
    other = login_as("registered_user")
    _attempt(app, course, _user_id(student), 1, [0, 0], "50.00")
    _attempt(app, course, _user_id(other), 1, [1, 1], "50.00")

    header, *rows = _rows(student.get(URL))
    assert len(rows) == 2
    first, second = rows
    assert first[:4] == ["Saúde do sono", "Antes de começar", "1", "50,00"]
    assert first[5:7] == ["Quantas horas?", "Oito horas"]
    # Ainda há uma tentativa: o CSV não diz que respostas estavam certas.
    assert first[7] == second[7] == ""
    # A opção maliciosa não é lida como fórmula.
    assert second[6] == '\'=HYPERLINK("http://mau.invalid")'
    assert len(first[4]) == len("2026-12-28 10:00")


def test_correct_answers_appear_when_no_attempts_are_left(app, login_as, course):
    student = login_as("registered_user")
    user_id = _user_id(student)
    _attempt(app, course, user_id, 1, [0, 0], "50.00")
    _attempt(app, course, user_id, 2, [1, 1], "50.00")

    _, *rows = _rows(student.get(URL))
    assert [(row[2], row[7]) for row in rows] == [
        ("1", "Sim"),
        ("1", "Não"),
        ("2", "Não"),
        ("2", "Sim"),
    ]


def test_english_user_gets_english_texts_and_commas(app, login_as, course):
    student = login_as("registered_user")
    user_id = _user_id(student)
    with app.app_context():
        db.session.execute(update(User).where(User.id == user_id).values(preferred_language="en"))
        db.session.commit()
    _attempt(app, course, user_id, 1, [0, 1], "100.00")

    response = student.get(URL)
    assert 'filename="my-results.csv"' in response.headers["Content-Disposition"]
    header, *rows = _rows(response, delimiter=",")
    assert header[0] == "Resource"
    # O recurso tem tradução; o questionário e as perguntas não, por isso vêm em português.
    assert rows[0][:4] == ["Sleep health", "Antes de começar", "1", "100.00"]
    assert rows[0][5] == "Quantas horas?"


@pytest.mark.parametrize("value", ["=1+1", "+1", "-1", "@SUM(A1)", "\tx", "\rx", "\nx"])
def test_formula_prefixes_are_neutralised(value):
    from app.exports.services import _safe

    assert _safe(value) == "'" + value
    assert _safe("Oito horas") == "Oito horas"
