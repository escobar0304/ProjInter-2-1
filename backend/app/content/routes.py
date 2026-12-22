"""Endpoints do módulo content. Ver o docstring do módulo.

Backoffice (/api/v1/admin, permissão content.manage):

    GET/POST          /health-areas            GET/PATCH/DELETE /health-areas/<id>
    GET/POST          /categories              GET/PATCH/DELETE /categories/<id>
    GET/POST          /resources               GET/PATCH/DELETE /resources/<id>
    POST              /resources/<id>/levels   PATCH/DELETE     /levels/<id>
    POST              /resources/<id>/materials DELETE          /materials/<id>

Leitura pública (/api/v1): GET /health-areas, /health-areas/<id> e /categories,
com ?lang=pt|en (português por omissão).
"""

from typing import get_args

from flask import request

from app.content import admin_bp, bp, schemas, services
from app.errors import ApiError
from app.security.permissions import permission_required
from app.validation import parse_body

MANAGE = "content.manage"


def _choice(name: str, allowed: tuple[str, ...]) -> str | None:
    value = request.args.get(name) or None
    if value is not None and value not in allowed:
        raise ApiError(422, "validation_error", "Há dados inválidos no pedido.", field=name)
    return value


def _status_filter() -> str | None:
    return _choice("status", get_args(schemas.StatusCode))


def _language() -> str:
    return _choice("lang", get_args(schemas.LanguageCode)) or services.DEFAULT_LANGUAGE


def _dump(result):
    if isinstance(result, list):
        return [item.model_dump(mode="json") for item in result]
    return result.model_dump(mode="json")


# --- Áreas de saúde --------------------------------------------------------------


@admin_bp.get("/health-areas")
@permission_required(MANAGE)
def list_health_areas():
    return _dump(services.list_health_areas(_status_filter()))


@admin_bp.post("/health-areas")
@permission_required(MANAGE)
def create_health_area():
    return _dump(services.create_health_area(parse_body(schemas.HealthAreaCreate))), 201


@admin_bp.get("/health-areas/<int:area_id>")
@permission_required(MANAGE)
def get_health_area(area_id: int):
    return _dump(services.get_health_area(area_id))


@admin_bp.patch("/health-areas/<int:area_id>")
@permission_required(MANAGE)
def update_health_area(area_id: int):
    return _dump(services.update_health_area(area_id, parse_body(schemas.HealthAreaUpdate)))


@admin_bp.delete("/health-areas/<int:area_id>")
@permission_required(MANAGE)
def remove_health_area(area_id: int):
    return _dump(services.remove_health_area(area_id))


# --- Categorias ----------------------------------------------------------------------


@admin_bp.get("/categories")
@permission_required(MANAGE)
def list_categories():
    return _dump(services.list_categories(_status_filter()))


@admin_bp.post("/categories")
@permission_required(MANAGE)
def create_category():
    return _dump(services.create_category(parse_body(schemas.CategoryCreate))), 201


@admin_bp.get("/categories/<int:category_id>")
@permission_required(MANAGE)
def get_category(category_id: int):
    return _dump(services.get_category(category_id))


@admin_bp.patch("/categories/<int:category_id>")
@permission_required(MANAGE)
def update_category(category_id: int):
    return _dump(services.update_category(category_id, parse_body(schemas.CategoryUpdate)))


@admin_bp.delete("/categories/<int:category_id>")
@permission_required(MANAGE)
def remove_category(category_id: int):
    return _dump(services.remove_category(category_id))


# --- Recursos formativos -------------------------------------------------------------


@admin_bp.get("/resources")
@permission_required(MANAGE)
def list_resources():
    area = request.args.get("health_area_id")
    if area is not None and not area.isdigit():
        raise ApiError(
            422, "validation_error", "Há dados inválidos no pedido.", field="health_area_id"
        )
    return _dump(
        services.list_resources(
            status=_status_filter(),
            health_area_id=int(area) if area else None,
            resource_type=_choice("type", get_args(schemas.ResourceTypeCode)),
            search=(request.args.get("q") or "").strip()[:100] or None,
        )
    )


@admin_bp.post("/resources")
@permission_required(MANAGE)
def create_resource():
    return _dump(services.create_resource(parse_body(schemas.ResourceCreate))), 201


@admin_bp.get("/resources/<int:resource_id>")
@permission_required(MANAGE)
def get_resource(resource_id: int):
    return _dump(services.get_resource(resource_id))


@admin_bp.patch("/resources/<int:resource_id>")
@permission_required(MANAGE)
def update_resource(resource_id: int):
    return _dump(services.update_resource(resource_id, parse_body(schemas.ResourceUpdate)))


@admin_bp.delete("/resources/<int:resource_id>")
@permission_required(MANAGE)
def remove_resource(resource_id: int):
    return _dump(services.remove_resource(resource_id))


# --- Levels e materiais de apoio ------------------------------------------------------


@admin_bp.post("/resources/<int:resource_id>/levels")
@permission_required(MANAGE)
def create_level(resource_id: int):
    return _dump(services.create_level(resource_id, parse_body(schemas.LevelCreate))), 201


@admin_bp.patch("/levels/<int:level_id>")
@permission_required(MANAGE)
def update_level(level_id: int):
    return _dump(services.update_level(level_id, parse_body(schemas.LevelUpdate)))


@admin_bp.delete("/levels/<int:level_id>")
@permission_required(MANAGE)
def remove_level(level_id: int):
    return _dump(services.remove_level(level_id))


@admin_bp.post("/resources/<int:resource_id>/materials")
@permission_required(MANAGE)
def create_material(resource_id: int):
    return _dump(services.create_material(resource_id, parse_body(schemas.MaterialCreate))), 201


@admin_bp.delete("/materials/<int:material_id>")
@permission_required(MANAGE)
def remove_material(material_id: int):
    return _dump(services.remove_material(material_id))


# --- Leitura pública ----------------------------------------------------------------


@bp.get("/health-areas")
def public_health_areas():
    return _dump(services.public_health_areas(_language()))


@bp.get("/health-areas/<int:area_id>")
def public_health_area(area_id: int):
    return _dump(services.public_health_area(area_id, _language()))


@bp.get("/categories")
def public_categories():
    return _dump(services.public_categories(_language()))
