"""Endpoints do módulo metrics. Ver o docstring do módulo."""

from flask import request
from flask_login import current_user, login_required

from app.metrics import bp, schemas, services
from app.security.permissions import permission_required


@bp.after_request
def prevent_private_caching(response):
    response.headers["Cache-Control"] = "private, no-store"
    response.vary.add("Cookie")
    return response


@bp.get("/users/me/learning")
@login_required
def my_learning():
    language = schemas.LanguageQuery.model_validate(request.args.to_dict()).lang
    items = services.my_learning(current_user.id, language)
    return [item.model_dump(mode="json") for item in items]


@bp.get("/stats/learning")
@permission_required("indicator.view")
def learning_stats():
    query = schemas.LearningQuery.model_validate(request.args.to_dict())
    return services.learning_stats(query).model_dump(mode="json")
