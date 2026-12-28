"""Endpoints de pesquisa, inscrição e acesso ao conteúdo reservado."""

from flask import request
from flask_login import current_user, login_required

from app.enrollments import bp, files, schemas, services
from app.validation import parse_body


@bp.after_request
def prevent_private_caching(response):
    response.headers["Cache-Control"] = "private, no-store"
    response.vary.add("Cookie")
    return response


@bp.get("/resources")
def search_resources():
    filters = schemas.ResourceSearch.model_validate(request.args.to_dict())
    return services.search(filters).model_dump(mode="json")


@bp.get("/resources/<int:resource_id>")
def resource_detail(resource_id: int):
    language = schemas.LanguageQuery.model_validate(request.args.to_dict()).lang
    user_id = current_user.id if current_user.is_authenticated else None
    return services.detail(resource_id, user_id, language).model_dump(mode="json")


@bp.post("/resources/<int:resource_id>/enrollments")
@login_required
def enroll(resource_id: int):
    result, created = services.enroll(current_user.id, resource_id)
    return result.model_dump(mode="json"), 201 if created else 200


@bp.get("/users/me/enrollments")
@login_required
def my_enrollments():
    language = schemas.LanguageQuery.model_validate(request.args.to_dict()).lang
    return [item.model_dump(mode="json") for item in services.list_mine(current_user.id, language)]


@bp.post("/resources/<int:resource_id>/content")
@login_required
def open_content(resource_id: int):
    language = schemas.LanguageQuery.model_validate(request.args.to_dict()).lang
    return services.open_content(current_user.id, resource_id, language).model_dump(mode="json")


@bp.post("/resources/<int:resource_id>/levels/<int:level_id>/content")
@login_required
def open_level(resource_id: int, level_id: int):
    language = schemas.LanguageQuery.model_validate(request.args.to_dict()).lang
    payload = parse_body(schemas.LevelAccess)
    return services.open_level(
        current_user.id, resource_id, level_id, language, payload.completed
    ).model_dump(mode="json")


@bp.get("/resources/<int:resource_id>/materials/<int:material_id>/download")
@login_required
def download_material(resource_id: int, material_id: int):
    return files.deliver(
        services.material_path(current_user.id, resource_id, material_id), attachment=True
    )


@bp.get("/resources/<int:resource_id>/video")
@bp.get("/resources/<int:resource_id>/levels/<int:level_id>/video")
@login_required
def stream_recording(resource_id: int, level_id: int | None = None):
    return files.deliver(
        services.recording_path(current_user.id, resource_id, level_id), attachment=False
    )
