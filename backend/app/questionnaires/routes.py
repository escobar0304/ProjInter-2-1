"""Endpoints do módulo questionnaires. Ver o docstring do módulo."""

from flask_login import login_required

from app.questionnaires import admin_bp, bp, schemas, services
from app.security.permissions import permission_required
from app.validation import parse_body

MANAGE = "questionnaire.manage"


@admin_bp.get("/resources/<int:resource_id>/questionnaires")
@permission_required(MANAGE)
def list_questionnaires(resource_id: int):
    return [item.model_dump(mode="json") for item in services.list_questionnaires(resource_id)]


@admin_bp.post("/resources/<int:resource_id>/questionnaires")
@permission_required(MANAGE)
def create_questionnaire(resource_id: int):
    payload = parse_body(schemas.QuestionnaireCreate)
    return services.create_questionnaire(resource_id, payload).model_dump(mode="json"), 201


@admin_bp.get("/questionnaires/<int:questionnaire_id>")
@permission_required(MANAGE)
def get_questionnaire(questionnaire_id: int):
    return services.get_questionnaire(questionnaire_id).model_dump(mode="json")


@admin_bp.patch("/questionnaires/<int:questionnaire_id>")
@permission_required(MANAGE)
def update_questionnaire(questionnaire_id: int):
    payload = parse_body(schemas.QuestionnaireUpdate)
    return services.update_questionnaire(questionnaire_id, payload).model_dump(mode="json")


@admin_bp.delete("/questionnaires/<int:questionnaire_id>")
@permission_required(MANAGE)
def remove_questionnaire(questionnaire_id: int):
    return services.remove_questionnaire(questionnaire_id).model_dump(mode="json")


@admin_bp.post("/questionnaires/<int:questionnaire_id>/questions")
@permission_required(MANAGE)
def create_question(questionnaire_id: int):
    payload = parse_body(schemas.QuestionCreate)
    return services.create_question(questionnaire_id, payload).model_dump(mode="json"), 201


@admin_bp.patch("/questions/<int:question_id>")
@permission_required(MANAGE)
def update_question(question_id: int):
    payload = parse_body(schemas.QuestionUpdate)
    return services.update_question(question_id, payload).model_dump(mode="json")


@admin_bp.delete("/questions/<int:question_id>")
@permission_required(MANAGE)
def remove_question(question_id: int):
    return services.remove_question(question_id).model_dump(mode="json")


# --- Leitura pelo aluno (US_C004) -------------------------------------------------------


@bp.get("/questionnaires/<int:questionnaire_id>")
@login_required
def questionnaire_to_answer(questionnaire_id: int):
    return services.questionnaire_to_answer(questionnaire_id).model_dump(mode="json")
