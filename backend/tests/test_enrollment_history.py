"""Histórico das inscrições (US_C009): o estado e as classificações de
GET /users/me/enrollments são os das tentativas registadas, só do próprio aluno."""

import pytest
from sqlalchemy import delete, select, update

from app.extensions import db
from app.models import (
    AnswerOption,
    Attempt,
    ContentStatus,
    Enrollment,
    HealthArea,
    Question,
    Questionnaire,
    ResourceType,
    TrainingResource,
    TrainingResourceTranslation,
)

API = "/api/v1"
QUESTIONS = 3  # cada pergunta tem 2 opções; a correta é a primeira


def _status(code):
    return db.session.scalar(select(ContentStatus.id).where(ContentStatus.code == code))


def _questionnaire(resource_id, kind):
    """Questionário publicado, com 2 tentativas. Devolve as opções (certa, errada)."""
    questionnaire = Questionnaire(
        training_resource_id=resource_id,
        type=kind,
        max_attempts=2,
        content_status_id=_status("published"),
    )
    db.session.add(questionnaire)
    db.session.flush()
    questions = []
    for position in range(1, QUESTIONS + 1):
        question = Question(questionnaire_id=questionnaire.id, position=position)
        db.session.add(question)
        db.session.flush()
        options = [
            AnswerOption(question_id=question.id, position=n, is_correct=n == 1) for n in (1, 2)
        ]
        db.session.add_all(options)
        db.session.flush()
        questions.append((question.id, options[0].id, options[1].id))
    return {"id": questionnaire.id, "questions": questions}


@pytest.fixture
def courses(app):
    """Dois recursos publicados, sem níveis, cada um com um diagnóstico e um final."""
    data = []
    with app.app_context():
        published = _status("published")
        workshop = db.session.scalar(select(ResourceType.id).where(ResourceType.code == "workshop"))
        area = HealthArea(content_status_id=published)
        db.session.add(area)
        db.session.flush()
        for name in ("Saúde do sono", "Alimentação"):
            resource = TrainingResource(
                health_area_id=area.id,
                resource_type_id=workshop,
                content_status_id=published,
                translations=[TrainingResourceTranslation(language_code="pt", name=name)],
            )
            db.session.add(resource)
            db.session.flush()
            data.append(
                {
                    "resource": resource.id,
                    "diagnostic": _questionnaire(resource.id, "diagnostic"),
                    "final": _questionnaire(resource.id, "final"),
                }
            )
        area_id = area.id
        db.session.commit()
    yield data
    resource_ids = [course["resource"] for course in data]
    with app.app_context():
        db.session.execute(delete(Attempt).where(Attempt.training_resource_id.in_(resource_ids)))
        db.session.execute(
            delete(Enrollment).where(Enrollment.training_resource_id.in_(resource_ids))
        )
        db.session.execute(delete(TrainingResource).where(TrainingResource.id.in_(resource_ids)))
        db.session.execute(delete(HealthArea).where(HealthArea.id == area_id))
        db.session.commit()


def _post(client, path, **kwargs):
    response = client.post(f"{API}{path}", headers=client.csrf_headers, **kwargs)
    assert response.status_code in (200, 201), response.get_json()
    return response.get_json()


def _enroll(client, course):
    return _post(client, f"/resources/{course['resource']}/enrollments")


def _open_content(client, course):
    return _post(client, f"/resources/{course['resource']}/content")


def _submit(client, questionnaire, right, attempt_number=1):
    """Submete uma tentativa com as primeiras `right` respostas certas."""
    answers = [
        {"question_id": question, "answer_option_id": correct if index < right else wrong}
        for index, (question, correct, wrong) in enumerate(questionnaire["questions"])
    ]
    return _post(
        client,
        f"/questionnaires/{questionnaire['id']}/attempts",
        json={"attempt_number": attempt_number, "answers": answers},
    )


def _history(client):
    response = client.get(f"{API}/users/me/enrollments")
    assert response.status_code == 200
    return {item["training_resource_id"]: item for item in response.get_json()}


def _summary(client, course):
    item = _history(client)[course["resource"]]
    return item["status"], item["diagnostic_score"], item["final_score"]


def test_history_needs_a_session(client):
    assert client.get(f"{API}/users/me/enrollments").status_code == 401


def test_status_and_scores_follow_the_attempts(login_as, courses):
    student = login_as()
    course = courses[0]
    _enroll(student, course)
    assert _summary(student, course) == ("not_started", None, None)

    diagnostic = _submit(student, course["diagnostic"], right=1)
    assert diagnostic["score"] == "33.33"
    assert _summary(student, course) == ("in_progress", "33.33", None)

    _open_content(student, course)
    assert _summary(student, course) == ("in_progress", "33.33", None)

    final = _submit(student, course["final"], right=2)
    assert final["score"] == "66.67"
    assert _summary(student, course) == ("completed", "33.33", "66.67")
    assert _history(student)[course["resource"]]["completed_at"] is not None


def test_later_attempts_do_not_change_the_scores(login_as, courses):
    student = login_as()
    course = courses[0]
    _enroll(student, course)
    _submit(student, course["diagnostic"], right=0)
    _submit(student, course["diagnostic"], right=3, attempt_number=2)
    _open_content(student, course)
    _submit(student, course["final"], right=2)
    _submit(student, course["final"], right=3, attempt_number=2)
    # Zero é uma classificação: não se confunde com «ainda sem tentativas».
    assert _summary(student, course) == ("completed", "0.00", "66.67")


def test_each_enrollment_has_its_own_scores(login_as, courses):
    student = login_as()
    first, second = courses
    _enroll(student, first)
    _enroll(student, second)
    _submit(student, first["diagnostic"], right=1)
    _submit(student, second["diagnostic"], right=3)
    _open_content(student, second)
    _submit(student, second["final"], right=2)
    assert len(_history(student)) == 2
    assert _summary(student, first) == ("in_progress", "33.33", None)
    assert _summary(student, second) == ("completed", "100.00", "66.67")


def test_only_my_history(login_as, courses):
    student, other, newcomer = login_as(), login_as(), login_as()
    course, other_course = courses
    _enroll(student, course)
    _submit(student, course["diagnostic"], right=1)
    _enroll(other, course)
    _enroll(other, other_course)
    _submit(other, course["diagnostic"], right=3)
    assert list(_history(student)) == [course["resource"]]
    assert _summary(student, course) == ("in_progress", "33.33", None)
    assert _summary(other, course) == ("in_progress", "100.00", None)
    assert _history(newcomer) == {}


def test_archiving_keeps_the_scores(app, login_as, courses):
    student = login_as()
    course = courses[0]
    _enroll(student, course)
    _submit(student, course["diagnostic"], right=2)
    with app.app_context():
        archived = _status("archived")
        db.session.execute(
            update(Questionnaire)
            .where(Questionnaire.id == course["diagnostic"]["id"])
            .values(content_status_id=archived)
        )
        db.session.execute(
            update(TrainingResource)
            .where(TrainingResource.id == course["resource"])
            .values(content_status_id=archived)
        )
        db.session.commit()
    assert _summary(student, course) == ("in_progress", "66.67", None)
    item = _history(student)[course["resource"]]
    assert item["resource_name"] == "Saúde do sono"
    assert item["resource_available"] is False
