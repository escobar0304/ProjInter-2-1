"""Endpoints do módulo attempts. Ver o docstring do módulo."""

from flask_login import current_user, login_required

from app.attempts import bp, services
from app.attempts.schemas import AttemptCreate
from app.validation import parse_body


@bp.post("/questionnaires/<int:questionnaire_id>/attempts")
@login_required
def submit_attempt(questionnaire_id: int):
    payload = parse_body(AttemptCreate)
    result = services.submit_attempt(current_user._get_current_object(), questionnaire_id, payload)
    return result.model_dump(mode="json"), 201


@bp.get("/questionnaires/<int:questionnaire_id>/attempts")
@login_required
def my_attempts(questionnaire_id: int):
    return services.my_attempts(current_user.id, questionnaire_id).model_dump(mode="json")
