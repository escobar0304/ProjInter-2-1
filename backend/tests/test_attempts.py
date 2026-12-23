"""Submissão e correção dos questionários (US_C005): ordem do recurso, máximo de
tentativas, validação das respostas, registo na base de dados e conclusão do recurso."""

from datetime import UTC, datetime
from threading import Thread

import pytest
from sqlalchemy import delete, select, update

from app.extensions import db
from app.models import (
    AnswerOption,
    Attempt,
    AttemptAnswer,
    ContentStatus,
    Enrollment,
    HealthArea,
    Level,
    LevelProgress,
    Question,
    Questionnaire,
    ResourceType,
    SchoolYear,
    TrainingResource,
    User,
)

API = "/api/v1"
QUESTIONS = 3  # cada pergunta tem 3 opções; a correta é a segunda


def _status(code):
    return db.session.scalar(select(ContentStatus.id).where(ContentStatus.code == code))


def _questionnaire(resource_id, kind, max_attempts=2, status="published"):
    questionnaire = Questionnaire(
        training_resource_id=resource_id,
        type=kind,
        max_attempts=max_attempts,
        content_status_id=_status(status),
    )
    db.session.add(questionnaire)
    db.session.flush()
    questions = []
    for position in range(1, QUESTIONS + 1):
        question = Question(questionnaire_id=questionnaire.id, position=position)
        db.session.add(question)
        db.session.flush()
        options = [
            AnswerOption(question_id=question.id, position=n, is_correct=n == 2) for n in (1, 2, 3)
        ]
        db.session.add_all(options)
        db.session.flush()
        questions.append({"id": question.id, "options": [option.id for option in options]})
    return {"id": questionnaire.id, "questions": questions}


@pytest.fixture
def course(app):
    """Recurso publicado com um diagnóstico e um final publicados, sem níveis.
    No fim, apaga as tentativas, as inscrições e o recurso."""
    with app.app_context():
        published = _status("published")
        workshop = db.session.scalar(select(ResourceType.id).where(ResourceType.code == "workshop"))
        area = HealthArea(content_status_id=published)
        db.session.add(area)
        db.session.flush()
        resource = TrainingResource(
            health_area_id=area.id, resource_type_id=workshop, content_status_id=published
        )
        db.session.add(resource)
        db.session.flush()
        data = {
            "resource": resource.id,
            "area": area.id,
            "diagnostic": _questionnaire(resource.id, "diagnostic"),
            "final": _questionnaire(resource.id, "final"),
        }
        db.session.commit()
    yield data
    with app.app_context():
        db.session.execute(delete(Attempt).where(Attempt.training_resource_id == data["resource"]))
        db.session.execute(
            delete(Enrollment).where(Enrollment.training_resource_id == data["resource"])
        )
        db.session.execute(delete(TrainingResource).where(TrainingResource.id == data["resource"]))
        db.session.execute(delete(HealthArea).where(HealthArea.id == data["area"]))
        db.session.commit()


@pytest.fixture
def student(app, login_as):
    """Aluno com sessão iniciada, no 9.º ano."""
    client = login_as("registered_user")
    client.user_id = client.get(f"{API}/users/me").get_json()["id"]
    with app.app_context():
        ninth = db.session.scalar(select(SchoolYear.id).where(SchoolYear.year == 9))
        db.session.execute(
            update(User).where(User.id == client.user_id).values(school_year_id=ninth)
        )
        db.session.commit()
        client.school_year_id = ninth
    return client


def _enroll(app, client, course, content_seen=True):
    with app.app_context():
        enrollment = Enrollment(
            user_id=client.user_id,
            training_resource_id=course["resource"],
            content_accessed_at=datetime.now(UTC) if content_seen else None,
        )
        db.session.add(enrollment)
        db.session.commit()
        return enrollment.id


def _answers(questionnaire, right=QUESTIONS):
    """Responde às perguntas: as primeiras `right` certas e as outras erradas."""
    return [
        {
            "question_id": question["id"],
            "answer_option_id": question["options"][1 if index < right else 0],
        }
        for index, question in enumerate(questionnaire["questions"])
    ]


def _submit(client, questionnaire, answers=None, attempt_number=1):
    return client.post(
        f"{API}/questionnaires/{questionnaire['id']}/attempts",
        json={
            "attempt_number": attempt_number,
            "answers": _answers(questionnaire) if answers is None else answers,
        },
        headers=client.csrf_headers,
    )


def _saved(app, course):
    with app.app_context():
        attempts = db.session.scalars(
            select(Attempt).where(Attempt.training_resource_id == course["resource"])
        ).all()
        answers = db.session.scalars(
            select(AttemptAnswer).where(AttemptAnswer.attempt_id.in_([a.id for a in attempts]))
        ).all()
        return len(attempts), len(answers)


def _enrollment(app, enrollment_id):
    with app.app_context():
        return db.session.get(Enrollment, enrollment_id)


# --- Autorização e existência --------------------------------------------------------------


def test_needs_a_session(client, course):
    response = client.post(f"{API}/questionnaires/{course['diagnostic']['id']}/attempts", json={})
    assert response.status_code in (400, 401)  # sem sessão nem token CSRF
    assert (
        client.get(f"{API}/questionnaires/{course['diagnostic']['id']}/attempts").status_code == 401
    )


def test_not_enrolled_is_refused_and_nothing_is_saved(app, student, course):
    response = _submit(student, course["diagnostic"])
    assert response.status_code == 409
    assert response.get_json()["code"] == "not_enrolled"
    assert _saved(app, course) == (0, 0)


@pytest.mark.parametrize("what", ["questionnaire", "resource"])
def test_draft_questionnaire_or_resource_does_not_exist(app, student, course, what):
    _enroll(app, student, course)
    with app.app_context():
        if what == "questionnaire":
            target = update(Questionnaire).where(Questionnaire.id == course["diagnostic"]["id"])
        else:
            target = update(TrainingResource).where(TrainingResource.id == course["resource"])
        db.session.execute(target.values(content_status_id=_status("draft")))
        db.session.commit()
    assert _submit(student, course["diagnostic"]).status_code == 404
    assert (
        student.get(f"{API}/questionnaires/{course['diagnostic']['id']}/attempts").status_code
        == 404
    )
    assert student.get(f"{API}/questionnaires/{2**62}/attempts").status_code == 404


# --- Correção e registo ----------------------------------------------------------------------


@pytest.mark.parametrize(("right", "score"), [(0, "0.00"), (3, "100.00"), (2, "66.67")])
def test_diagnostic_is_graded_and_saved(app, student, course, right, score):
    enrollment_id = _enroll(app, student, course, content_seen=False)
    response = _submit(student, course["diagnostic"], _answers(course["diagnostic"], right))
    assert response.status_code == 201, response.get_json()
    result = response.get_json()
    assert result["score"] == score
    assert (result["correct"], result["total"]) == (right, QUESTIONS)
    assert (result["attempt_number"], result["attempts_left"]) == (1, 1)
    assert result["type"] == "diagnostic"
    assert result["resource_completed"] is False
    # O resultado não diz que respostas estavam certas.
    assert "is_correct" not in str(result)
    assert _saved(app, course) == (1, QUESTIONS)
    with app.app_context():
        attempt = db.session.scalar(select(Attempt).where(Attempt.id == result["id"]))
        assert str(attempt.score) == score
        assert attempt.school_year_id == student.school_year_id
        assert attempt.submitted_at is not None
    enrollment = _enrollment(app, enrollment_id)
    assert (enrollment.status, enrollment.completed_at) == ("in_progress", None)


def test_final_completes_the_resource_whatever_the_score(app, student, course):
    enrollment_id = _enroll(app, student, course)
    assert _submit(student, course["diagnostic"]).status_code == 201
    response = _submit(student, course["final"], _answers(course["final"], 0))
    assert response.status_code == 201
    assert response.get_json()["resource_completed"] is True
    enrollment = _enrollment(app, enrollment_id)
    assert enrollment.status == "completed"
    completed_at = enrollment.completed_at
    assert completed_at is not None

    # A segunda tentativa do final não muda a data de conclusão.
    assert _submit(student, course["final"], attempt_number=2).status_code == 201
    assert _enrollment(app, enrollment_id).completed_at == completed_at


# --- Ordem do recurso --------------------------------------------------------------------------


def test_final_needs_the_diagnostic_first(app, student, course):
    _enroll(app, student, course)
    response = _submit(student, course["final"])
    assert response.status_code == 409
    assert response.get_json()["code"] == "diagnostic_required"
    assert _saved(app, course) == (0, 0)


def test_final_needs_the_content_seen(app, student, course):
    _enroll(app, student, course, content_seen=False)
    assert _submit(student, course["diagnostic"]).status_code == 201
    response = _submit(student, course["final"])
    assert response.status_code == 409
    assert response.get_json()["code"] == "content_required"
    assert _saved(app, course) == (1, QUESTIONS)


def test_with_levels_the_final_needs_every_published_level_finished(app, student, course):
    enrollment_id = _enroll(app, student, course, content_seen=False)
    with app.app_context():
        levels = [
            Level(training_resource_id=course["resource"], position=n, content_status_id=status)
            for n, status in (
                (1, _status("published")),
                (2, _status("published")),
                (3, _status("draft")),
            )
        ]
        db.session.add_all(levels)
        db.session.flush()
        db.session.add_all(
            [
                LevelProgress(enrollment_id=enrollment_id, level_id=levels[0].id, progress=100),
                LevelProgress(enrollment_id=enrollment_id, level_id=levels[1].id, progress=60),
            ]
        )
        db.session.commit()
        second = levels[1].id
    assert _submit(student, course["diagnostic"]).status_code == 201
    assert _submit(student, course["final"]).get_json()["code"] == "content_required"

    with app.app_context():
        db.session.execute(
            update(LevelProgress)
            .where(LevelProgress.enrollment_id == enrollment_id, LevelProgress.level_id == second)
            .values(progress=100)
        )
        db.session.commit()
    # O nível em rascunho não conta.
    assert _submit(student, course["final"]).status_code == 201


def test_without_a_published_diagnostic_the_final_only_needs_the_content(app, student, course):
    _enroll(app, student, course)
    with app.app_context():
        db.session.execute(
            update(Questionnaire)
            .where(Questionnaire.id == course["diagnostic"]["id"])
            .values(content_status_id=_status("archived"))
        )
        db.session.commit()
    assert _submit(student, course["final"]).status_code == 201


# --- Máximo de tentativas e submissões repetidas -------------------------------------------


def test_no_more_attempts_than_the_maximum(app, student, course):
    _enroll(app, student, course)
    assert _submit(student, course["diagnostic"], attempt_number=1).status_code == 201
    second = _submit(student, course["diagnostic"], attempt_number=2)
    assert second.status_code == 201
    assert second.get_json()["attempts_left"] == 0
    third = _submit(student, course["diagnostic"], attempt_number=3)
    assert third.status_code == 409
    assert third.get_json()["code"] == "no_attempts_left"
    assert _saved(app, course) == (2, 2 * QUESTIONS)


def test_repeated_submission_is_refused_without_saving(app, student, course):
    _enroll(app, student, course)
    assert _submit(student, course["diagnostic"]).status_code == 201
    again = _submit(student, course["diagnostic"], attempt_number=1)  # duplo clique
    assert again.status_code == 409
    body = again.get_json()
    assert (body["code"], body["field"]) == ("attempt_conflict", "attempt_number")
    assert _saved(app, course) == (1, QUESTIONS)


def test_simultaneous_submissions_save_only_one(app, student, course):
    _enroll(app, student, course)
    statuses = []

    def send():
        statuses.append(_submit(student, course["diagnostic"]).status_code)

    threads = [Thread(target=send) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sorted(statuses) == [201, 409]
    assert _saved(app, course) == (1, QUESTIONS)


# --- Respostas inválidas ---------------------------------------------------------------------


def test_invalid_answers_are_refused_without_saving(app, student, course):
    _enroll(app, student, course)
    diagnostic = course["diagnostic"]
    good = _answers(diagnostic)
    other = course["final"]["questions"][0]
    cases = [
        (good[:-1], "answers"),  # falta uma pergunta
        (good + [good[0]], f"answers.{QUESTIONS}.question_id"),  # pergunta repetida
        (
            good[:-1] + [{"question_id": other["id"], "answer_option_id": other["options"][1]}],
            f"answers.{QUESTIONS - 1}.question_id",
        ),  # pergunta de outro questionário
        (
            [{**good[0], "answer_option_id": diagnostic["questions"][1]["options"][1]}] + good[1:],
            "answers.0.answer_option_id",
        ),  # opção de outra pergunta
        ([], "answers"),
    ]
    for answers, field in cases:
        response = _submit(student, diagnostic, answers)
        assert response.status_code == 422, (field, response.get_json())
        assert response.get_json()["field"] == field
    response = student.post(
        f"{API}/questionnaires/{diagnostic['id']}/attempts",
        json={"answers": good},
        headers=student.csrf_headers,
    )
    assert response.get_json()["field"] == "attempt_number"
    assert _saved(app, course) == (0, 0)


# --- As minhas tentativas --------------------------------------------------------------------


def test_my_attempts_say_what_is_missing(app, student, course):
    def mine(kind):
        response = student.get(f"{API}/questionnaires/{course[kind]['id']}/attempts")
        assert response.status_code == 200
        return response.get_json()

    assert mine("diagnostic")["blocked_reason"] == "not_enrolled"
    enrollment_id = _enroll(app, student, course, content_seen=False)
    assert mine("diagnostic")["blocked_reason"] is None
    assert mine("final")["blocked_reason"] == "diagnostic_required"

    _submit(student, course["diagnostic"], _answers(course["diagnostic"], 1))
    diagnostic = mine("diagnostic")
    assert diagnostic["max_attempts"] == 2
    assert diagnostic["attempts_left"] == 1
    assert [(a["attempt_number"], a["score"]) for a in diagnostic["attempts"]] == [(1, "33.33")]
    assert mine("final")["blocked_reason"] == "content_required"

    with app.app_context():
        db.session.execute(
            update(Enrollment)
            .where(Enrollment.id == enrollment_id)
            .values(content_accessed_at=datetime.now(UTC))
        )
        db.session.commit()
    assert mine("final")["blocked_reason"] is None

    _submit(student, course["diagnostic"], attempt_number=2)
    assert mine("diagnostic")["blocked_reason"] == "no_attempts_left"


def test_attempts_of_other_students_are_not_mixed(app, login_as, student, course):
    _enroll(app, student, course)
    _submit(student, course["diagnostic"])
    other = login_as("registered_user")
    response = other.get(f"{API}/questionnaires/{course['diagnostic']['id']}/attempts")
    assert response.get_json()["attempts"] == []
    assert response.get_json()["blocked_reason"] == "not_enrolled"
