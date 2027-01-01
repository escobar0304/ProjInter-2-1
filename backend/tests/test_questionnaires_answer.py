"""Leitura de um questionário pelo aluno (US_C004): sessão, estado publicado, ordem, idiomas
e, sobretudo, nenhuma indicação de qual é a opção correta (T27 do STRIDE)."""

import pytest
from sqlalchemy import delete, select, update

from app.extensions import db
from app.models import (
    AnswerOption,
    AnswerOptionTranslation,
    Attempt,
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
)

API = "/api/v1"


def _status(code):
    return db.session.scalar(select(ContentStatus.id).where(ContentStatus.code == code))


def _questionnaire(resource_id, kind):
    """Duas perguntas com três opções, em que a segunda é a correta. São gravadas pela ordem
    inversa das posições, para a ordem da resposta não depender da ordem dos ids."""
    questionnaire = Questionnaire(
        training_resource_id=resource_id, type=kind, content_status_id=_status("published")
    )
    questionnaire.translations = [
        QuestionnaireTranslation(language_code="pt", title=f"Título {kind}", description="Lê bem."),
        QuestionnaireTranslation(language_code="en", title=f"Title {kind}"),
    ]
    db.session.add(questionnaire)
    db.session.flush()
    for position in (2, 1):
        question = Question(questionnaire_id=questionnaire.id, position=position)
        question.translations = [
            QuestionTranslation(language_code="pt", statement=f"Pergunta {position}")
        ]
        if position == 1:  # a segunda pergunta só existe em português
            question.translations.append(
                QuestionTranslation(language_code="en", statement="Question 1")
            )
        db.session.add(question)
        db.session.flush()
        for n in (3, 2, 1):
            option = AnswerOption(question_id=question.id, position=n, is_correct=n == 2)
            option.translations = [
                AnswerOptionTranslation(language_code="pt", text=f"Opção {position}.{n}")
            ]
            db.session.add(option)
            db.session.flush()
    return questionnaire.id


@pytest.fixture
def course(app):
    """Recurso publicado com um diagnóstico e um final publicados, apagado no fim."""
    with app.app_context():
        published = _status("published")
        area = HealthArea(content_status_id=published)
        db.session.add(area)
        db.session.flush()
        resource = TrainingResource(
            health_area_id=area.id,
            resource_type_id=db.session.scalar(
                select(ResourceType.id).where(ResourceType.code == "workshop")
            ),
            content_status_id=published,
        )
        resource.translations = [TrainingResourceTranslation(language_code="pt", name="Dormir bem")]
        db.session.add(resource)
        db.session.flush()
        data = {
            "area": area.id,
            "resource": resource.id,
            "diagnostic": _questionnaire(resource.id, "diagnostic"),
            "final": _questionnaire(resource.id, "final"),
        }
        db.session.commit()
    yield data
    with app.app_context():
        resource_id = data["resource"]
        db.session.execute(delete(Attempt).where(Attempt.training_resource_id == resource_id))
        db.session.execute(delete(Enrollment).where(Enrollment.training_resource_id == resource_id))
        db.session.execute(delete(TrainingResource).where(TrainingResource.id == resource_id))
        db.session.execute(delete(HealthArea).where(HealthArea.id == data["area"]))
        db.session.commit()


@pytest.fixture
def student(login_as):
    return login_as("registered_user")


def _get(client, questionnaire_id):
    return client.get(f"{API}/questionnaires/{questionnaire_id}")


def _set_status(app, model, item_id, code):
    with app.app_context():
        db.session.execute(
            update(model).where(model.id == item_id).values(content_status_id=_status(code))
        )
        db.session.commit()


# --- Acesso ----------------------------------------------------------------------------------


def test_needs_a_session(client, course):
    response = _get(client, course["diagnostic"])
    assert response.status_code == 401
    assert response.get_json()["code"] == "unauthorized"


@pytest.mark.parametrize("status", ["draft", "archived"])
@pytest.mark.parametrize("what", ["questionnaire", "resource"])
def test_only_published_questionnaires_of_published_resources(app, student, course, what, status):
    if what == "questionnaire":
        _set_status(app, Questionnaire, course["diagnostic"], status)
    else:
        _set_status(app, TrainingResource, course["resource"], status)
    response = _get(student, course["diagnostic"])
    assert response.status_code == 404
    assert response.get_json()["code"] == "not_found"


def test_a_manager_does_not_read_drafts_here(app, login_as, course):
    # Os rascunhos leem-se no backoffice (US_C002).
    _set_status(app, Questionnaire, course["diagnostic"], "draft")
    assert _get(login_as("manager"), course["diagnostic"]).status_code == 404


@pytest.mark.parametrize("questionnaire_id", [0, 2**62, 2**70, "abc"])
def test_unknown_questionnaire_does_not_exist(student, questionnaire_id):
    assert _get(student, questionnaire_id).status_code == 404


# --- Conteúdo --------------------------------------------------------------------------------


def test_questions_and_options_come_in_order_and_in_both_languages(student, course):
    response = _get(student, course["diagnostic"])
    assert response.status_code == 200
    body = response.get_json()
    assert (body["id"], body["type"], body["max_attempts"]) == (
        course["diagnostic"],
        "diagnostic",
        2,
    )
    assert body["resource"] == {
        "id": course["resource"],
        "translations": {"pt": {"name": "Dormir bem"}},
    }
    assert body["translations"] == {
        "pt": {"title": "Título diagnostic", "description": "Lê bem."},
        "en": {"title": "Title diagnostic", "description": None},
    }
    first, second = body["questions"]
    assert first["translations"] == {
        "pt": {"statement": "Pergunta 1"},
        "en": {"statement": "Question 1"},
    }
    # Sem tradução em inglês, só vem o português: a página mostra-o.
    assert second["translations"] == {"pt": {"statement": "Pergunta 2"}}
    assert [question["position"] for question in body["questions"]] == [1, 2]
    for question in body["questions"]:
        assert [option["position"] for option in question["options"]] == [1, 2, 3]
        assert [option["translations"]["pt"]["text"] for option in question["options"]] == [
            f"Opção {question['position']}.{n}" for n in (1, 2, 3)
        ]


def test_the_final_says_which_diagnostic_comes_first(app, student, course):
    assert _get(student, course["final"]).get_json()["diagnostic_id"] == course["diagnostic"]
    # Um diagnóstico por publicar não se pode responder: não há para onde ligar.
    _set_status(app, Questionnaire, course["diagnostic"], "archived")
    assert _get(student, course["final"]).get_json()["diagnostic_id"] is None


# --- A opção correta nunca sai da API ----------------------------------------------------------


def _keys(value):
    """Todas as chaves de uma resposta em JSON, a qualquer profundidade."""
    if isinstance(value, dict):
        return set(value).union(*(_keys(item) for item in value.values()))
    if isinstance(value, list):
        return set().union(*(_keys(item) for item in value))
    return set()


@pytest.mark.parametrize("role", ["registered_user", "manager", "administrator"])
@pytest.mark.parametrize("kind", ["diagnostic", "final"])
def test_the_correct_option_is_never_sent(login_as, course, kind, role):
    response = _get(login_as(role), course[kind])
    assert response.status_code == 200
    assert "correct" not in response.get_data(as_text=True)
    # Lista fechada: um campo novo na resposta obriga a rever este teste.
    assert _keys(response.get_json()) == {
        *("id", "type", "max_attempts", "resource", "diagnostic_id", "translations", "questions"),
        *("position", "options", "pt", "en", "name", "title", "description", "statement", "text"),
    }


def test_changing_the_correct_option_does_not_change_the_answer(app, student, course):
    """Nenhum campo depende da opção correta, nem a ordem das opções."""
    before = _get(student, course["diagnostic"]).get_json()
    with app.app_context():
        options = select(AnswerOption.id).join(Question)
        options = options.where(Question.questionnaire_id == course["diagnostic"])
        for position, correct in ((2, False), (3, True)):
            db.session.execute(
                update(AnswerOption)
                .where(AnswerOption.id.in_(options), AnswerOption.position == position)
                .values(is_correct=correct)
            )
        db.session.commit()
    assert _get(student, course["diagnostic"]).get_json() == before


# --- Com a submissão (US_C005) -------------------------------------------------------------------


def test_the_questions_received_can_be_answered(app, student, course):
    """O percurso da página: ler as perguntas, submeter e voltar a pedir as tentativas."""
    user_id = student.get(f"{API}/users/me").get_json()["id"]
    with app.app_context():
        db.session.add(Enrollment(user_id=user_id, training_resource_id=course["resource"]))
        db.session.commit()
    questions = _get(student, course["diagnostic"]).get_json()["questions"]
    url = f"{API}/questionnaires/{course['diagnostic']}/attempts"
    submitted = student.post(
        url,
        json={
            "attempt_number": 1,
            "answers": [
                # Acerta na primeira pergunta (opção 2) e falha a segunda (opção 1).
                {"question_id": question["id"], "answer_option_id": question["options"][n]["id"]}
                for question, n in zip(questions, (1, 0), strict=True)
            ],
        },
        headers=student.csrf_headers,
    )
    assert submitted.status_code == 201, submitted.get_json()
    result = submitted.get_json()
    assert (result["score"], result["correct"], result["total"]) == ("50.00", 1, 2)
    mine = student.get(url)
    assert mine.get_json()["attempts_left"] == 1
    # Depois de submeter, com uma tentativa por fazer, a correção continua a não sair.
    for response in (submitted, mine, _get(student, course["diagnostic"])):
        assert "is_correct" not in response.get_data(as_text=True)
