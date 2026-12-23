"""Questionários de diagnóstico e final no backoffice (US_C002): autorização, CRUD das
perguntas e opções, regras de publicação, bloqueio com tentativas, idiomas e auditoria."""

from decimal import Decimal
from threading import Thread

import pytest
from sqlalchemy import delete, func, select

from app.extensions import db
from app.models import (
    AnswerOption,
    Attempt,
    AttemptAnswer,
    AuditEvent,
    ContentStatus,
    Enrollment,
    HealthArea,
    Permission,
    Question,
    Questionnaire,
    ResourceType,
    Role,
    TrainingResource,
    TrainingResourceTranslation,
    User,
    role_permissions,
)

ADMIN = "/api/v1/admin"


@pytest.fixture
def resource_id(app):
    """Recurso em rascunho, apagado no fim com os questionários, inscrições e tentativas."""
    with app.app_context():
        draft = db.session.scalar(select(ContentStatus.id).where(ContentStatus.code == "draft"))
        workshop = db.session.scalar(select(ResourceType.id).where(ResourceType.code == "workshop"))
        area = HealthArea(content_status_id=draft)
        db.session.add(area)
        db.session.flush()
        resource = TrainingResource(
            health_area_id=area.id, resource_type_id=workshop, content_status_id=draft
        )
        resource.translations.append(
            TrainingResourceTranslation(language_code="pt", name="Dormir bem")
        )
        db.session.add(resource)
        db.session.commit()
        area_id, new_id = area.id, resource.id
    yield new_id
    with app.app_context():
        questionnaires = select(Questionnaire.id).where(
            Questionnaire.training_resource_id == new_id
        )
        # As tentativas saem primeiro: impedem que se apaguem as perguntas respondidas.
        db.session.execute(delete(Attempt).where(Attempt.questionnaire_id.in_(questionnaires)))
        db.session.execute(delete(Enrollment).where(Enrollment.training_resource_id == new_id))
        db.session.execute(delete(TrainingResource).where(TrainingResource.id == new_id))
        db.session.execute(delete(HealthArea).where(HealthArea.id == area_id))
        db.session.execute(
            delete(AuditEvent).where(AuditEvent.target_type.in_(("questionnaire", "question")))
        )
        db.session.commit()


@pytest.fixture
def manager(login_as):
    return login_as("manager")


def _send(client, method, path, body=None):
    return client.open(f"{ADMIN}{path}", method=method, json=body, headers=client.csrf_headers)


def _option(text, correct=False, **extra):
    return {"is_correct": correct, "translations": {"pt": {"text": text}}, **extra}


def _question_body(statement="Quantas horas deves dormir?", options=None):
    if options is None:
        options = [_option("Cinco"), _option("Oito", correct=True), _option("Doze")]
    return {"translations": {"pt": {"statement": statement}}, "options": options}


def _create(client, resource_id, questionnaire_type="diagnostic", **extra):
    body = {
        "type": questionnaire_type,
        "translations": {"pt": {"title": "O que já sabes sobre o sono"}},
        **extra,
    }
    response = _send(client, "POST", f"/resources/{resource_id}/questionnaires", body)
    assert response.status_code == 201, response.get_json()
    return response.get_json()


def _add_question(client, questionnaire_id, **body):
    response = _send(
        client, "POST", f"/questionnaires/{questionnaire_id}/questions", _question_body(**body)
    )
    assert response.status_code == 201, response.get_json()
    return response.get_json()


def _publish(client, questionnaire_id):
    return _send(client, "PATCH", f"/questionnaires/{questionnaire_id}", {"status": "published"})


def _add_attempt(questionnaire):
    """Tentativa do último User criado, com a primeira opção de cada pergunta (sem commit)."""
    enrollment = Enrollment(
        user_id=db.session.scalar(select(func.max(User.id))),
        training_resource_id=questionnaire["training_resource_id"],
    )
    db.session.add(enrollment)
    db.session.flush()
    attempt = Attempt(
        enrollment_id=enrollment.id,
        questionnaire_id=questionnaire["id"],
        training_resource_id=questionnaire["training_resource_id"],
        attempt_number=1,
        score=Decimal("0"),
    )
    attempt.answers = [
        AttemptAnswer(question_id=item["id"], answer_option_id=item["options"][0]["id"])
        for item in questionnaire["questions"]
    ]
    db.session.add(attempt)
    db.session.flush()


def _attempt(app, questionnaire):
    with app.app_context():
        _add_attempt(questionnaire)
        db.session.commit()


def _send_while_open(client, method, path, body):
    """Faz o pedido com a transação do teste ainda aberta e confirma que ele fica à espera.
    Depois grava a transação e devolve a resposta."""
    responses = []
    thread = Thread(target=lambda: responses.append(_send(client, method, path, body)))
    thread.start()
    thread.join(timeout=0.5)
    waiting = thread.is_alive()
    db.session.commit()
    thread.join(timeout=10)
    assert waiting, "o pedido não esperou pela outra transação"
    return responses[0]


def _statements(questionnaire):
    return [
        (item["position"], item["translations"]["pt"]["statement"])
        for item in questionnaire["questions"]
    ]


def _options(question):
    return [
        (item["position"], item["translations"]["pt"]["text"], item["is_correct"])
        for item in question["options"]
    ]


# --- Autorização ----------------------------------------------------------------------

ENDPOINTS = [
    ("GET", "/resources/{resource}/questionnaires"),
    ("POST", "/resources/{resource}/questionnaires"),
    ("GET", "/questionnaires/1"),
    ("PATCH", "/questionnaires/1"),
    ("DELETE", "/questionnaires/1"),
    ("POST", "/questionnaires/1/questions"),
    ("PATCH", "/questions/1"),
    ("DELETE", "/questions/1"),
]


def test_every_endpoint_requires_session(client, resource_id):
    client.get("/api/v1/health")
    client.csrf_headers = {"X-CSRFToken": client.get_cookie("csrf_token").value}
    for method, path in ENDPOINTS:
        response = _send(client, method, path.format(resource=resource_id), {})
        assert response.status_code == 401, (method, path)


def test_registered_user_is_forbidden_in_every_endpoint(login_as, resource_id):
    client = login_as("registered_user")
    for method, path in ENDPOINTS:
        response = _send(client, method, path.format(resource=resource_id), {})
        assert response.status_code == 403, (method, path)


def test_only_questionnaire_manage_gives_access(app, manager, resource_id):
    """As outras permissões do Manager, como content.manage, não chegam."""
    with app.app_context():
        link = {
            "role_id": db.session.scalar(select(Role.id).where(Role.code == "manager")),
            "permission_id": db.session.scalar(
                select(Permission.id).where(Permission.code == "questionnaire.manage")
            ),
        }
        db.session.execute(delete(role_permissions).filter_by(**link))
        db.session.commit()
    try:
        assert manager.get(f"{ADMIN}/resources/{resource_id}").status_code == 200
        for method, path in ENDPOINTS:
            response = _send(manager, method, path.format(resource=resource_id), {})
            assert response.status_code == 403, (method, path)
    finally:
        with app.app_context():
            db.session.execute(role_permissions.insert().values(**link))
            db.session.commit()


@pytest.mark.parametrize("role", ["manager", "administrator"])
def test_manager_and_administrator_can_manage(login_as, resource_id, role):
    client = login_as(role)
    response = client.get(f"{ADMIN}/resources/{resource_id}/questionnaires")
    assert response.status_code == 200
    assert response.get_json() == []
    _create(client, resource_id)


def test_changes_require_csrf_token(manager, resource_id):
    response = manager.post(f"{ADMIN}/resources/{resource_id}/questionnaires", json={})
    assert response.status_code == 400
    assert response.get_json()["code"] == "csrf_invalid"


# --- Questionários --------------------------------------------------------------------


def test_questionnaire_crud(manager, resource_id):
    created = _create(manager, resource_id)
    assert created["type"] == "diagnostic"
    assert created["status"] == "draft"
    assert created["max_attempts"] == 2
    assert created["questions"] == []
    assert created["attempt_count"] == 0

    final = _create(manager, resource_id, "final", max_attempts=1)
    listed = manager.get(f"{ADMIN}/resources/{resource_id}/questionnaires").get_json()
    assert [item["id"] for item in listed] == [created["id"], final["id"]]

    path = f"/questionnaires/{created['id']}"
    response = _send(
        manager,
        "PATCH",
        path,
        {"max_attempts": 3, "translations": {"pt": {"title": "Diagnóstico", "description": "Olá"}}},
    )
    assert response.status_code == 200
    updated = manager.get(f"{ADMIN}{path}").get_json()
    assert updated == response.get_json()
    assert updated["max_attempts"] == 3
    assert updated["translations"]["pt"] == {"title": "Diagnóstico", "description": "Olá"}

    response = _send(manager, "DELETE", path)
    assert response.get_json() == {"id": created["id"], "result": "deleted"}
    assert manager.get(f"{ADMIN}{path}").status_code == 404
    _create(manager, resource_id)  # o tipo volta a ficar livre


def test_delete_removes_questions_and_options(app, manager, resource_id):
    questionnaire = _create(manager, resource_id)
    questionnaire = _add_question(manager, questionnaire["id"])
    question = questionnaire["questions"][0]
    response = _send(manager, "DELETE", f"/questionnaires/{questionnaire['id']}")
    assert response.status_code == 200
    with app.app_context():
        assert db.session.get(Question, question["id"]) is None
        assert db.session.get(AnswerOption, question["options"][0]["id"]) is None


def test_only_one_questionnaire_of_each_type(manager, resource_id):
    _create(manager, resource_id)
    response = _send(
        manager,
        "POST",
        f"/resources/{resource_id}/questionnaires",
        {"type": "diagnostic", "translations": {"pt": {"title": "Outro"}}},
    )
    assert response.status_code == 409
    assert response.get_json()["code"] == "questionnaire_exists"
    assert response.get_json()["field"] == "type"


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({"translations": {"pt": {"title": "X"}}}, "type"),
        ({"type": "exam", "translations": {"pt": {"title": "X"}}}, "type"),
        ({"type": "final", "translations": {"en": {"title": "X"}}}, "translations"),
        ({"type": "final", "translations": {"pt": {"title": " "}}}, "translations.pt.title"),
        ({"type": "final", "translations": {"pt": {"title": "X" * 151}}}, "translations.pt.title"),
        ({"type": "final", "translations": {"pt": {"title": "X"}}, "max_attempts": 0}, "max_attem"),
        ({"type": "final", "translations": {"pt": {"title": "X"}}, "max_attempts": 11}, "max_att"),
        ({"type": "final", "translations": {"pt": {"title": "X"}}, "status": "x"}, "status"),
    ],
)
def test_questionnaire_validation(manager, resource_id, body, field):
    response = _send(manager, "POST", f"/resources/{resource_id}/questionnaires", body)
    assert response.status_code == 422
    assert response.get_json()["field"].startswith(field)


def test_simultaneous_creations_do_not_duplicate(app, manager, resource_id):
    with app.app_context():
        # Outra pessoa está a criar o mesmo questionário: bloqueou o recurso e ainda não gravou.
        resource = db.session.scalar(
            select(TrainingResource)
            .where(TrainingResource.id == resource_id)
            .with_for_update(key_share=True)
        )
        db.session.add(
            Questionnaire(
                training_resource_id=resource_id,
                type="diagnostic",
                content_status_id=resource.content_status_id,
            )
        )
        db.session.flush()
        response = _send_while_open(
            manager,
            "POST",
            f"/resources/{resource_id}/questionnaires",
            {"type": "diagnostic", "translations": {"pt": {"title": "X"}}},
        )
    assert response.status_code == 409
    assert response.get_json()["code"] == "questionnaire_exists"


def test_limits_also_apply_to_changes(manager, resource_id):
    questionnaire = _add_question(manager, _create(manager, resource_id)["id"])
    path = f"/questionnaires/{questionnaire['id']}"
    for value in (0, 11):
        response = _send(manager, "PATCH", path, {"max_attempts": value})
        assert response.status_code == 422, value
        assert response.get_json()["field"] == "max_attempts"
    response = _send(
        manager,
        "PATCH",
        f"/questions/{questionnaire['questions'][0]['id']}",
        {"options": [_option(str(number)) for number in range(11)]},
    )
    assert response.status_code == 422
    assert response.get_json()["field"] == "options"
    assert manager.get(f"{ADMIN}{path}").get_json() == questionnaire


def test_unknown_items_return_404(manager):
    body = {"type": "final", "translations": {"pt": {"title": "X"}}}
    assert _send(manager, "GET", "/resources/0/questionnaires").status_code == 404
    assert _send(manager, "POST", "/resources/0/questionnaires", body).status_code == 404
    for method in ("GET", "PATCH", "DELETE"):
        assert _send(manager, method, "/questionnaires/0", {}).status_code == 404
    response = _send(manager, "POST", "/questionnaires/0/questions", _question_body())
    assert response.status_code == 404
    for method in ("PATCH", "DELETE"):
        assert _send(manager, method, "/questions/0", {}).status_code == 404


# --- Perguntas e opções ----------------------------------------------------------------


def test_question_crud(manager, resource_id):
    questionnaire = _create(manager, resource_id)
    _add_question(manager, questionnaire["id"], statement="Primeira")
    questionnaire = _add_question(manager, questionnaire["id"], statement="Segunda")
    assert _statements(questionnaire) == [(1, "Primeira"), (2, "Segunda")]
    first, second = questionnaire["questions"]
    assert _options(first) == [(1, "Cinco", False), (2, "Oito", True), (3, "Doze", False)]

    response = _send(
        manager,
        "PATCH",
        f"/questions/{first['id']}",
        {"translations": {"pt": {"statement": "Corrigida"}}},
    )
    assert response.status_code == 200
    changed = response.get_json()["questions"]
    assert changed[0]["translations"]["pt"]["statement"] == "Corrigida"
    assert changed[0]["options"] == first["options"]  # sem "options", as opções não mudam
    assert changed[1] == second

    response = _send(manager, "DELETE", f"/questions/{first['id']}")
    assert response.status_code == 200
    assert _statements(response.get_json()) == [(1, "Segunda")]


def test_question_options_are_created_changed_reordered_and_removed(manager, resource_id):
    questionnaire = _add_question(manager, _create(manager, resource_id)["id"])
    question = questionnaire["questions"][0]
    five, eight, _twelve = question["options"]
    response = _send(
        manager,
        "PATCH",
        f"/questions/{question['id']}",
        {
            "options": [
                _option("Nove", correct=True),
                _option("Oito horas", id=eight["id"]),
                _option("Cinco", id=five["id"]),
            ]
        },
    )
    assert response.status_code == 200, response.get_json()
    updated = response.get_json()["questions"][0]
    assert _options(updated) == [(1, "Nove", True), (2, "Oito horas", False), (3, "Cinco", False)]
    assert [item["id"] for item in updated["options"]][1:] == [eight["id"], five["id"]]

    # A resposta correta passa para outra opção, com id menor ou maior do que o da anterior.
    for correct in (2, 0, 1):
        options = [
            _option(item["translations"]["pt"]["text"], correct=index == correct, id=item["id"])
            for index, item in enumerate(updated["options"])
        ]
        response = _send(manager, "PATCH", f"/questions/{question['id']}", {"options": options})
        assert response.status_code == 200
        updated = response.get_json()["questions"][0]
        assert [item["is_correct"] for item in updated["options"]].index(True) == correct


def test_questions_can_be_moved(manager, resource_id):
    questionnaire = _create(manager, resource_id)
    for statement in ("A", "B", "C"):
        questionnaire = _add_question(manager, questionnaire["id"], statement=statement)
    ids = {
        item["translations"]["pt"]["statement"]: item["id"] for item in questionnaire["questions"]
    }

    def move(statement, position):
        response = _send(manager, "PATCH", f"/questions/{ids[statement]}", {"position": position})
        assert response.status_code == 200
        return _statements(response.get_json())

    assert move("C", 1) == [(1, "C"), (2, "A"), (3, "B")]
    assert move("C", 2) == [(1, "A"), (2, "C"), (3, "B")]
    assert move("A", 10**20) == [(1, "C"), (2, "B"), (3, "A")]


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({"translations": {"en": {"statement": "X"}}}, "translations"),
        ({"translations": {"pt": {"statement": " "}}}, "translations.pt.statement"),
        (_question_body(options=[_option("A"), _option(" ")]), "options.1.translations.pt.text"),
        (_question_body(options=[_option("X" * 501)]), "options.0.translations.pt.text"),
        (_question_body(options=[{"translations": {"pt": None}}]), "options.0.translations"),
        (_question_body(options=[_option("A", True), _option("B", True)]), "options"),
        (_question_body(options=[_option(str(n)) for n in range(11)]), "options"),
        (_question_body(options=[_option("A", id=1)]), "options.0.id"),
    ],
)
def test_question_validation(manager, resource_id, body, field):
    questionnaire = _create(manager, resource_id)
    path = f"/questionnaires/{questionnaire['id']}"
    response = _send(manager, "POST", f"{path}/questions", body)
    assert response.status_code == 422
    assert response.get_json()["field"].startswith(field)
    assert manager.get(f"{ADMIN}{path}").get_json()["questions"] == []


def test_option_of_another_question_is_rejected(manager, resource_id):
    questionnaire = _create(manager, resource_id)
    _add_question(manager, questionnaire["id"])
    questionnaire = _add_question(manager, questionnaire["id"], statement="Outra")
    first, second = questionnaire["questions"]
    stolen, own = second["options"][0]["id"], first["options"][0]["id"]
    for ids in ([stolen], [own, own]):
        response = _send(
            manager,
            "PATCH",
            f"/questions/{first['id']}",
            {"options": [_option("X", id=item) for item in ids]},
        )
        assert response.status_code == 422
        assert response.get_json()["field"] == f"options.{len(ids) - 1}.id"
    assert manager.get(f"{ADMIN}/questionnaires/{questionnaire['id']}").get_json() == questionnaire


# --- Publicação -----------------------------------------------------------------------


def test_publish_requires_a_question(manager, resource_id):
    questionnaire = _create(manager, resource_id)
    assert [item["code"] for item in questionnaire["publish_issues"]] == ["no_questions"]
    response = _publish(manager, questionnaire["id"])
    assert response.status_code == 409
    assert response.get_json() == {
        "code": "no_questions",
        "message": "O questionário precisa de pelo menos uma pergunta.",
        "field": "questions",
    }
    response = _send(
        manager,
        "POST",
        f"/resources/{resource_id}/questionnaires",
        {"type": "final", "status": "published", "translations": {"pt": {"title": "X"}}},
    )
    assert response.status_code == 409
    assert response.get_json()["code"] == "no_questions"


@pytest.mark.parametrize(
    ("options", "code"),
    [
        ([], "too_few_options"),
        ([_option("Única", correct=True)], "too_few_options"),
        ([_option("A"), _option("B")], "no_correct_option"),
    ],
)
def test_publish_requires_valid_questions(manager, resource_id, options, code):
    questionnaire = _create(manager, resource_id)
    _add_question(manager, questionnaire["id"])
    questionnaire = _add_question(manager, questionnaire["id"], options=options)
    [issue] = questionnaire["publish_issues"]
    assert issue["code"] == code
    assert issue["question_id"] == questionnaire["questions"][1]["id"]

    response = _publish(manager, questionnaire["id"])
    assert response.status_code == 409
    error = response.get_json()
    assert error["code"] == code
    assert error["field"] == "questions.1.options"
    assert "pergunta 2" in error["message"]
    status = manager.get(f"{ADMIN}/questionnaires/{questionnaire['id']}").get_json()["status"]
    assert status == "draft"


def test_archived_questionnaire_must_be_valid_to_publish(manager, resource_id):
    questionnaire = _create(manager, resource_id)
    path = f"/questionnaires/{questionnaire['id']}"
    assert _send(manager, "PATCH", path, {"status": "archived"}).status_code == 200
    response = _publish(manager, questionnaire["id"])
    assert response.status_code == 409
    assert response.get_json()["code"] == "no_questions"
    assert manager.get(f"{ADMIN}{path}").get_json()["status"] == "archived"


def test_publish_archive_and_reopen(manager, resource_id):
    questionnaire = _add_question(manager, _create(manager, resource_id)["id"])
    assert questionnaire["publish_issues"] == []
    for status in ("published", "archived", "draft", "published"):
        response = _send(
            manager, "PATCH", f"/questionnaires/{questionnaire['id']}", {"status": status}
        )
        assert response.status_code == 200
        assert response.get_json()["status"] == status


def test_published_questionnaire_can_change_but_not_become_invalid(manager, resource_id):
    questionnaire = _add_question(manager, _create(manager, resource_id)["id"])
    questionnaire = _publish(manager, questionnaire["id"]).get_json()
    question = questionnaire["questions"][0]
    path = f"/questions/{question['id']}"

    response = _send(
        manager, "PATCH", path, {"translations": {"pt": {"statement": "Quantas horas?"}}}
    )
    assert response.status_code == 200
    before = response.get_json()

    rejected = [
        _send(manager, "PATCH", path, {"options": [_option("A", correct=True)]}),
        _send(manager, "PATCH", path, {"options": [_option("A"), _option("B")]}),
        _send(manager, "DELETE", path),
        _send(
            manager,
            "POST",
            f"/questionnaires/{questionnaire['id']}/questions",
            _question_body(options=[]),
        ),
    ]
    assert [item.status_code for item in rejected] == [409] * 4
    assert [item.get_json()["code"] for item in rejected] == [
        "too_few_options",
        "no_correct_option",
        "no_questions",
        "too_few_options",
    ]
    # Nada do que foi recusado ficou gravado.
    after = manager.get(f"{ADMIN}/questionnaires/{questionnaire['id']}").get_json()
    assert after == before


# --- Questionários com tentativas ------------------------------------------------------


@pytest.fixture
def answered(app, manager, resource_id):
    questionnaire = _create(manager, resource_id)
    _add_question(manager, questionnaire["id"], statement="Primeira")
    _add_question(manager, questionnaire["id"], statement="Segunda")
    questionnaire = _publish(manager, questionnaire["id"]).get_json()
    _attempt(app, questionnaire)
    return manager.get(f"{ADMIN}/questionnaires/{questionnaire['id']}").get_json()


def test_questions_with_attempts_are_locked(manager, answered):
    assert answered["attempt_count"] == 1
    path = f"/questions/{answered['questions'][0]['id']}"
    options = [
        _option(item["translations"]["pt"]["text"], correct=index == 0, id=item["id"])
        for index, item in enumerate(answered["questions"][0]["options"])
    ]
    changes = [
        ("PATCH", path, {"options": options}),  # outra resposta correta
        ("PATCH", path, {"options": []}),
        ("PATCH", path, {"options": options[::-1]}),  # outra ordem
        ("PATCH", path, {"options": [*options, _option("Nova")]}),
        ("PATCH", path, {"position": 2}),
        ("DELETE", path, None),
        ("POST", f"/questionnaires/{answered['id']}/questions", _question_body()),
    ]
    # O bloqueio não depende do estado do questionário.
    for status in ("published", "draft", "archived"):
        _send(manager, "PATCH", f"/questionnaires/{answered['id']}", {"status": status})
        for method, target, body in changes:
            response = _send(manager, method, target, body)
            assert response.status_code == 409, (status, method, body)
            assert response.get_json()["code"] == "questionnaire_has_attempts"
    after = manager.get(f"{ADMIN}/questionnaires/{answered['id']}").get_json()
    assert after["questions"] == answered["questions"]


def test_change_waits_for_an_attempt_being_saved(app, manager, resource_id):
    questionnaire = _create(manager, resource_id)
    questionnaire = _add_question(manager, questionnaire["id"])
    question = questionnaire["questions"][0]
    options = [
        _option(item["translations"]["pt"]["text"], correct=index == 0, id=item["id"])
        for index, item in enumerate(question["options"])
    ]
    with app.app_context():
        _add_attempt(questionnaire)
        response = _send_while_open(
            manager, "PATCH", f"/questions/{question['id']}", {"options": options}
        )
    assert response.status_code == 409
    assert response.get_json()["code"] == "questionnaire_has_attempts"
    after = manager.get(f"{ADMIN}/questionnaires/{questionnaire['id']}").get_json()
    assert after["questions"] == questionnaire["questions"]


def test_questionnaire_with_attempts_is_not_deleted_but_can_be_archived(manager, answered):
    path = f"/questionnaires/{answered['id']}"
    response = _send(manager, "DELETE", path)
    assert response.status_code == 409
    assert response.get_json()["code"] == "questionnaire_has_attempts"
    assert "Arquiva-o" in response.get_json()["message"]

    response = _send(manager, "PATCH", path, {"status": "archived"})
    assert response.status_code == 200
    assert response.get_json()["status"] == "archived"
    assert response.get_json()["attempt_count"] == 1


def test_texts_and_max_attempts_stay_editable_with_attempts(manager, answered):
    response = _send(
        manager,
        "PATCH",
        f"/questionnaires/{answered['id']}",
        {"max_attempts": 1, "translations": {"pt": {"title": "Sono"}, "en": {"title": "Sleep"}}},
    )
    assert response.status_code == 200
    updated = response.get_json()
    assert updated["max_attempts"] == 1
    assert updated["translations"]["en"]["title"] == "Sleep"
    assert updated["questions"] == answered["questions"]


def _same_options(question, **texts):
    """As opções da pergunta, iguais (id e correta), com os textos dados por posição."""
    return [
        _option(
            texts.get(f"o{index}", item["translations"]["pt"]["text"]),
            correct=item["is_correct"],
            id=item["id"],
        )
        for index, item in enumerate(question["options"])
    ]


def test_texts_can_be_fixed_with_attempts(app, manager, answered):
    question = answered["questions"][0]
    response = _send(
        manager,
        "PATCH",
        f"/questions/{question['id']}",
        {
            "position": question["position"],
            "translations": {
                "pt": {"statement": "Primeira, sem gralha"},
                "en": {"statement": "First"},
            },
            "options": _same_options(question, o0="Cinco horas"),
        },
    )
    assert response.status_code == 200
    fixed = response.get_json()["questions"][0]
    assert fixed["translations"]["pt"]["statement"] == "Primeira, sem gralha"
    assert fixed["translations"]["en"]["statement"] == "First"
    assert fixed["options"][0]["translations"]["pt"]["text"] == "Cinco horas"
    # Os ids, a ordem e a resposta correta não mudaram.
    assert [(o["id"], o["position"], o["is_correct"]) for o in fixed["options"]] == [
        (o["id"], o["position"], o["is_correct"]) for o in question["options"]
    ]
    with app.app_context():
        actions = db.session.scalars(
            select(AuditEvent.action).where(
                AuditEvent.target_type == "question", AuditEvent.target_id == question["id"]
            )
        ).all()
        assert "question.text_fix" in actions


def test_text_fix_with_attempts_keeps_the_portuguese_text(manager, answered):
    question = answered["questions"][0]
    response = _send(
        manager, "PATCH", f"/questions/{question['id']}", {"translations": {"pt": None}}
    )
    assert response.status_code == 422


def test_attempts_only_lock_their_questionnaire(manager, answered):
    final = _create(manager, answered["training_resource_id"], "final")
    assert final["attempt_count"] == 0
    final = _add_question(manager, final["id"])
    response = _send(manager, "DELETE", f"/questions/{final['questions'][0]['id']}")
    assert response.status_code == 200


# --- Português e inglês ----------------------------------------------------------------


def test_texts_in_portuguese_and_english(manager, resource_id):
    questionnaire = _create(
        manager,
        resource_id,
        translations={"pt": {"title": "  Sono  "}, "en": {"title": "Sleep", "description": "Hi"}},
    )
    assert questionnaire["translations"]["pt"]["title"] == "Sono"
    assert questionnaire["translations"]["en"] == {"title": "Sleep", "description": "Hi"}

    option = {"translations": {"pt": {"text": "Oito"}, "en": {"text": "Eight"}}, "is_correct": True}
    response = _send(
        manager,
        "POST",
        f"/questionnaires/{questionnaire['id']}/questions",
        {
            "translations": {"pt": {"statement": "Quantas?"}, "en": {"statement": "How many?"}},
            "options": [option, {"translations": {"pt": {"text": "Cinco"}, "en": None}}],
        },
    )
    assert response.status_code == 201
    question = response.get_json()["questions"][0]
    assert question["translations"]["en"]["statement"] == "How many?"
    assert question["options"][0]["translations"]["en"]["text"] == "Eight"
    assert set(question["options"][1]["translations"]) == {"pt"}

    # null remove o inglês; um idioma que não vem no pedido não muda.
    kept, changed = question["options"]
    response = _send(
        manager,
        "PATCH",
        f"/questions/{question['id']}",
        {
            "translations": {"en": None},
            "options": [
                _option("Oito", correct=True, id=kept["id"]),
                {"id": changed["id"], "translations": {"pt": {"text": "5"}, "en": {"text": "5"}}},
            ],
        },
    )
    question = response.get_json()["questions"][0]
    assert set(question["translations"]) == {"pt"}
    assert question["options"][0]["translations"]["en"]["text"] == "Eight"
    assert question["options"][1]["translations"]["en"]["text"] == "5"


def test_portuguese_text_cannot_be_removed(manager, resource_id):
    questionnaire = _add_question(manager, _create(manager, resource_id)["id"])
    for path in (
        f"/questionnaires/{questionnaire['id']}",
        f"/questions/{questionnaire['questions'][0]['id']}",
    ):
        response = _send(manager, "PATCH", path, {"translations": {"pt": None}})
        assert response.status_code == 422
        assert response.get_json()["field"] == "translations"


# --- Auditoria -------------------------------------------------------------------------


def test_changes_are_audited(app, manager, resource_id):
    questionnaire = _add_question(manager, _create(manager, resource_id)["id"])
    path = f"/questionnaires/{questionnaire['id']}"
    question_id = questionnaire["questions"][0]["id"]
    _send(manager, "PATCH", f"/questions/{question_id}", {"position": 1})
    _send(manager, "PATCH", path, {"max_attempts": 1})
    for status in ("published", "archived", "draft"):
        _send(manager, "PATCH", path, {"status": status})
    _send(manager, "DELETE", f"/questions/{question_id}")
    _publish(manager, questionnaire["id"])  # recusado: não fica registado
    _send(manager, "DELETE", path)

    with app.app_context():
        events = db.session.scalars(select(AuditEvent).order_by(AuditEvent.id)).all()
        events = [
            event
            for event in events
            if (event.target_type, event.target_id)
            in {("questionnaire", questionnaire["id"]), ("question", question_id)}
        ]
        assert all(event.actor_user_id is not None for event in events)
        assert [event.action for event in events] == [
            "questionnaire.create",
            "question.create",
            "question.update",
            "questionnaire.update",
            "questionnaire.publish",
            "questionnaire.archive",
            "questionnaire.unpublish",
            "question.delete",
            "questionnaire.delete",
        ]
