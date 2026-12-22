"""Regras de negócio do módulo content.

- Os conteúdos têm três estados (RF30): rascunho, publicado e arquivado. Só os
  publicados chegam ao frontoffice.
- Um recurso só é publicado se a sua área de saúde estiver publicada.
- Remover um conteúdo em uso não apaga o histórico: um recurso com inscrições, uma
  área de saúde com recursos ou notícias, ou uma categoria com publicações passa a
  arquivado. Os restantes são apagados, com os textos, Levels e materiais.
- Cada alteração fica no registo de auditoria, com quem a fez (RNF34).
"""

from collections.abc import Iterable
from datetime import UTC, datetime
from typing import Any

from flask_login import current_user
from pydantic import BaseModel
from sqlalchemy import delete, func, select

from app.content import schemas
from app.errors import ApiError
from app.extensions import db
from app.models import (
    Activity,
    AuditEvent,
    Category,
    CategoryTranslation,
    ContentStatus,
    Enrollment,
    HealthArea,
    HealthAreaTranslation,
    Level,
    LevelTranslation,
    NewsItem,
    Publication,
    ResourceType,
    SupportMaterial,
    TrainingResource,
    TrainingResourceTranslation,
)

DEFAULT_LANGUAGE = "pt"


# --- Auxiliares -----------------------------------------------------------------------


def _status_ids() -> dict[str, int]:
    return dict(db.session.execute(select(ContentStatus.code, ContentStatus.id)).all())


def _status_codes() -> dict[int, str]:
    return {status_id: code for code, status_id in _status_ids().items()}


def _type_ids() -> dict[str, int]:
    return dict(db.session.execute(select(ResourceType.code, ResourceType.id)).all())


def _get_or_404(model: type, item_id: int, message: str):
    item = db.session.get(model, item_id)
    if item is None:
        raise ApiError(404, "not_found", message)
    return item


def _sent(payload: BaseModel, field: str) -> bool:
    """True se o campo veio no pedido (num PATCH, os campos em falta não mudam)."""
    return field in payload.model_fields_set


def _apply_fields(item: Any, payload: BaseModel, fields: Iterable[str]) -> None:
    for field in fields:
        if _sent(payload, field):
            setattr(item, field, getattr(payload, field))


def _apply_translations(
    translations: list,
    model: type,
    key: dict[str, int],
    values: dict[str, BaseModel | None] | None,
) -> None:
    """Cria, altera ou remove (valor null) a tradução de cada idioma enviado."""
    if values is None:
        return
    current = {translation.language_code: translation for translation in translations}
    for language, value in values.items():
        existing = current.get(language)
        if value is None:
            if existing is not None:
                translations.remove(existing)
                db.session.delete(existing)
            continue
        if existing is None:
            existing = model(language_code=language, **key)
            translations.append(existing)
        for field, text in value.model_dump().items():
            setattr(existing, field, text)


def _texts(translations: list, schema: type[BaseModel]) -> dict[str, BaseModel]:
    return {
        translation.language_code: schema.model_validate(translation, from_attributes=True)
        for translation in translations
    }


def _pick(translations: list, language: str):
    """Tradução no idioma pedido, ou em português se não houver."""
    by_language = {translation.language_code: translation for translation in translations}
    return by_language.get(language) or by_language.get(DEFAULT_LANGUAGE)


def _audit(action: str, target_type: str, target_id: int, details: dict | None = None) -> None:
    db.session.add(
        AuditEvent(
            actor_type="user",
            actor_user_id=current_user.id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            details=details,
        )
    )


def _touch(item: Any) -> None:
    item.updated_at = datetime.now(UTC)


def _count(column, *conditions) -> int:
    return db.session.scalar(select(func.count()).select_from(column.table).where(*conditions))


# --- Áreas de saúde ----------------------------------------------------------------


def _health_area_out(area: HealthArea, codes: dict[int, str]) -> schemas.HealthArea:
    return schemas.HealthArea(
        id=area.id,
        status=codes[area.content_status_id],
        icon_url=area.icon_url,
        image_url=area.image_url,
        video_url=area.video_url,
        translations=_texts(area.translations, schemas.HealthAreaText),
        resource_count=_count(TrainingResource.id, TrainingResource.health_area_id == area.id),
        created_at=area.created_at,
        updated_at=area.updated_at,
    )


def list_health_areas(status: str | None = None) -> list[schemas.HealthArea]:
    ids = _status_ids()
    query = select(HealthArea).order_by(HealthArea.id)
    if status:
        query = query.where(HealthArea.content_status_id == ids[status])
    codes = _status_codes()
    return [_health_area_out(area, codes) for area in db.session.scalars(query)]


def get_health_area(area_id: int) -> schemas.HealthArea:
    area = _get_or_404(HealthArea, area_id, "A área de saúde não existe.")
    return _health_area_out(area, _status_codes())


def create_health_area(payload: schemas.HealthAreaCreate) -> schemas.HealthArea:
    area = HealthArea(
        content_status_id=_status_ids()[payload.status],
        icon_url=payload.icon_url,
        image_url=payload.image_url,
        video_url=payload.video_url,
    )
    db.session.add(area)
    db.session.flush()
    _apply_translations(
        area.translations, HealthAreaTranslation, {"health_area_id": area.id}, payload.translations
    )
    _audit("content.create", "health_area", area.id)
    db.session.commit()
    return get_health_area(area.id)


def update_health_area(area_id: int, payload: schemas.HealthAreaUpdate) -> schemas.HealthArea:
    area = _get_or_404(HealthArea, area_id, "A área de saúde não existe.")
    _apply_fields(area, payload, ("icon_url", "image_url", "video_url"))
    if payload.status:
        area.content_status_id = _status_ids()[payload.status]
    _apply_translations(
        area.translations, HealthAreaTranslation, {"health_area_id": area.id}, payload.translations
    )
    _touch(area)
    _audit("content.update", "health_area", area.id, {"fields": sorted(payload.model_fields_set)})
    db.session.commit()
    return get_health_area(area.id)


def remove_health_area(area_id: int) -> schemas.Removal:
    area = _get_or_404(HealthArea, area_id, "A área de saúde não existe.")
    in_use = any(
        _count(model.id, model.health_area_id == area.id)
        for model in (TrainingResource, Publication, NewsItem, Activity)
    )
    return _remove(area, "health_area", in_use)


# --- Categorias ----------------------------------------------------------------------


def _category_out(category: Category, codes: dict[int, str]) -> schemas.Category:
    return schemas.Category(
        id=category.id,
        status=codes[category.content_status_id],
        translations=_texts(category.translations, schemas.CategoryText),
        publication_count=_count(Publication.id, Publication.category_id == category.id),
    )


def list_categories(status: str | None = None) -> list[schemas.Category]:
    query = select(Category).order_by(Category.id)
    if status:
        query = query.where(Category.content_status_id == _status_ids()[status])
    codes = _status_codes()
    return [_category_out(category, codes) for category in db.session.scalars(query)]


def get_category(category_id: int) -> schemas.Category:
    category = _get_or_404(Category, category_id, "A categoria não existe.")
    return _category_out(category, _status_codes())


def create_category(payload: schemas.CategoryCreate) -> schemas.Category:
    category = Category(content_status_id=_status_ids()[payload.status])
    db.session.add(category)
    db.session.flush()
    _apply_translations(
        category.translations,
        CategoryTranslation,
        {"category_id": category.id},
        payload.translations,
    )
    _audit("content.create", "category", category.id)
    db.session.commit()
    return get_category(category.id)


def update_category(category_id: int, payload: schemas.CategoryUpdate) -> schemas.Category:
    category = _get_or_404(Category, category_id, "A categoria não existe.")
    if payload.status:
        category.content_status_id = _status_ids()[payload.status]
    _apply_translations(
        category.translations,
        CategoryTranslation,
        {"category_id": category.id},
        payload.translations,
    )
    _audit("content.update", "category", category.id, {"fields": sorted(payload.model_fields_set)})
    db.session.commit()
    return get_category(category.id)


def remove_category(category_id: int) -> schemas.Removal:
    category = _get_or_404(Category, category_id, "A categoria não existe.")
    in_use = bool(_count(Publication.id, Publication.category_id == category.id))
    return _remove(category, "category", in_use)


# --- Recursos formativos -------------------------------------------------------------


def _check_publishable(resource: TrainingResource, ids: dict[str, int]) -> None:
    """Um recurso publicado tem de estar numa área de saúde publicada."""
    if resource.content_status_id != ids["published"]:
        return
    area = _get_or_404(HealthArea, resource.health_area_id, "A área de saúde não existe.")
    if area.content_status_id != ids["published"]:
        raise ApiError(
            409,
            "health_area_not_published",
            "Publique primeiro a área de saúde deste recurso.",
            field="status",
        )


def _resource_out(resource: TrainingResource) -> schemas.Resource:
    codes = _status_codes()
    types = {type_id: code for code, type_id in _type_ids().items()}
    materials = db.session.scalars(
        select(SupportMaterial)
        .where(SupportMaterial.training_resource_id == resource.id)
        .order_by(SupportMaterial.id)
    )
    return schemas.Resource(
        id=resource.id,
        health_area_id=resource.health_area_id,
        type=types[resource.resource_type_id],
        status=codes[resource.content_status_id],
        video_url=resource.video_url,
        image_url=resource.image_url,
        badge_image_url=resource.badge_image_url,
        translations=_texts(resource.translations, schemas.ResourceText),
        levels=[_level_out(level, codes) for level in resource.levels],
        materials=[
            schemas.Material(
                id=material.id,
                title=material.title,
                file_url=material.file_url,
                language=material.language_code,
                level_id=material.level_id,
            )
            for material in materials
        ],
        enrollment_count=_count(Enrollment.id, Enrollment.training_resource_id == resource.id),
        created_at=resource.created_at,
        updated_at=resource.updated_at,
    )


def list_resources(
    status: str | None = None,
    health_area_id: int | None = None,
    resource_type: str | None = None,
    search: str | None = None,
) -> list[schemas.ResourceSummary]:
    ids, types = _status_ids(), _type_ids()
    enrollments = (
        select(func.count(Enrollment.id))
        .where(Enrollment.training_resource_id == TrainingResource.id)
        .scalar_subquery()
    )
    levels = (
        select(func.count(Level.id))
        .where(Level.training_resource_id == TrainingResource.id)
        .scalar_subquery()
    )
    name = (
        select(TrainingResourceTranslation.name)
        .where(
            TrainingResourceTranslation.training_resource_id == TrainingResource.id,
            TrainingResourceTranslation.language_code == DEFAULT_LANGUAGE,
        )
        .scalar_subquery()
    )
    query = select(TrainingResource, name, levels, enrollments).order_by(
        TrainingResource.updated_at.desc(), TrainingResource.id.desc()
    )
    if status:
        query = query.where(TrainingResource.content_status_id == ids[status])
    if health_area_id:
        query = query.where(TrainingResource.health_area_id == health_area_id)
    if resource_type:
        query = query.where(TrainingResource.resource_type_id == types[resource_type])
    if search:
        pattern = f"%{search.strip()}%"
        query = query.where(
            select(TrainingResourceTranslation.training_resource_id)
            .where(
                TrainingResourceTranslation.training_resource_id == TrainingResource.id,
                TrainingResourceTranslation.name.ilike(pattern),
            )
            .exists()
        )
    codes = {status_id: code for code, status_id in ids.items()}
    type_codes = {type_id: code for code, type_id in types.items()}
    return [
        schemas.ResourceSummary(
            id=resource.id,
            health_area_id=resource.health_area_id,
            type=type_codes[resource.resource_type_id],
            status=codes[resource.content_status_id],
            name=resource_name or "",
            level_count=level_count,
            enrollment_count=enrollment_count,
            updated_at=resource.updated_at,
        )
        for resource, resource_name, level_count, enrollment_count in db.session.execute(query)
    ]


def get_resource(resource_id: int) -> schemas.Resource:
    resource = _get_or_404(TrainingResource, resource_id, "O recurso não existe.")
    return _resource_out(resource)


def create_resource(payload: schemas.ResourceCreate) -> schemas.Resource:
    ids = _status_ids()
    _get_or_404(HealthArea, payload.health_area_id, "A área de saúde não existe.")
    resource = TrainingResource(
        health_area_id=payload.health_area_id,
        resource_type_id=_type_ids()[payload.type],
        content_status_id=ids[payload.status],
        video_url=payload.video_url,
        image_url=payload.image_url,
        badge_image_url=payload.badge_image_url,
    )
    _check_publishable(resource, ids)
    db.session.add(resource)
    db.session.flush()
    _apply_translations(
        resource.translations,
        TrainingResourceTranslation,
        {"training_resource_id": resource.id},
        payload.translations,
    )
    _audit("content.create", "training_resource", resource.id)
    db.session.commit()
    return get_resource(resource.id)


def update_resource(resource_id: int, payload: schemas.ResourceUpdate) -> schemas.Resource:
    ids = _status_ids()
    resource = _get_or_404(TrainingResource, resource_id, "O recurso não existe.")
    if payload.health_area_id:
        _get_or_404(HealthArea, payload.health_area_id, "A área de saúde não existe.")
        resource.health_area_id = payload.health_area_id
    if payload.type:
        resource.resource_type_id = _type_ids()[payload.type]
    if payload.status:
        resource.content_status_id = ids[payload.status]
    _apply_fields(resource, payload, ("video_url", "image_url", "badge_image_url"))
    _check_publishable(resource, ids)
    _apply_translations(
        resource.translations,
        TrainingResourceTranslation,
        {"training_resource_id": resource.id},
        payload.translations,
    )
    _touch(resource)
    _audit(
        "content.update",
        "training_resource",
        resource.id,
        {"fields": sorted(payload.model_fields_set)},
    )
    db.session.commit()
    return get_resource(resource.id)


def remove_resource(resource_id: int) -> schemas.Removal:
    resource = _get_or_404(TrainingResource, resource_id, "O recurso não existe.")
    in_use = bool(_count(Enrollment.id, Enrollment.training_resource_id == resource.id))
    return _remove(resource, "training_resource", in_use)


def _remove(item: Any, target_type: str, in_use: bool) -> schemas.Removal:
    item_id = item.id
    if in_use:
        item.content_status_id = _status_ids()["archived"]
        if hasattr(item, "updated_at"):
            _touch(item)
        _audit("content.archive", target_type, item_id, {"reason": "in_use"})
        result = "archived"
    else:
        # Apagado na base de dados, que remove os textos, Levels e materiais (ON DELETE CASCADE).
        db.session.expunge(item)
        db.session.execute(delete(type(item)).where(type(item).id == item_id))
        _audit("content.delete", target_type, item_id)
        result = "deleted"
    db.session.commit()
    return schemas.Removal(id=item_id, result=result)


# --- Levels -----------------------------------------------------------------------------


def _level_out(level: Level, codes: dict[int, str]) -> schemas.Level:
    return schemas.Level(
        id=level.id,
        position=level.position,
        status=codes[level.content_status_id],
        video_url=level.video_url,
        translations=_texts(level.translations, schemas.LevelText),
    )


def _check_position(resource_id: int, position: int, level_id: int | None = None) -> None:
    taken = db.session.scalar(
        select(Level.id).where(
            Level.training_resource_id == resource_id,
            Level.position == position,
            Level.id != (level_id or 0),
        )
    )
    if taken:
        raise ApiError(409, "position_taken", "Já existe um nível nesta posição.", field="position")


def create_level(resource_id: int, payload: schemas.LevelCreate) -> schemas.Resource:
    resource = _get_or_404(TrainingResource, resource_id, "O recurso não existe.")
    position = payload.position
    if position is None:
        last = db.session.scalar(
            select(func.max(Level.position)).where(Level.training_resource_id == resource.id)
        )
        position = (last or 0) + 1
    _check_position(resource.id, position)
    level = Level(
        training_resource_id=resource.id,
        position=position,
        video_url=payload.video_url,
        content_status_id=_status_ids()[payload.status],
    )
    db.session.add(level)
    db.session.flush()
    _apply_translations(
        level.translations, LevelTranslation, {"level_id": level.id}, payload.translations
    )
    _touch(resource)
    _audit("content.create", "level", level.id, {"training_resource_id": resource.id})
    db.session.commit()
    db.session.refresh(resource)
    return get_resource(resource.id)


def update_level(level_id: int, payload: schemas.LevelUpdate) -> schemas.Resource:
    level = _get_or_404(Level, level_id, "O nível não existe.")
    if payload.position is not None:
        _check_position(level.training_resource_id, payload.position, level.id)
        level.position = payload.position
    if payload.status:
        level.content_status_id = _status_ids()[payload.status]
    _apply_fields(level, payload, ("video_url",))
    _apply_translations(
        level.translations, LevelTranslation, {"level_id": level.id}, payload.translations
    )
    resource = db.session.get(TrainingResource, level.training_resource_id)
    _touch(resource)
    _audit("content.update", "level", level.id, {"fields": sorted(payload.model_fields_set)})
    db.session.commit()
    db.session.refresh(resource)
    return get_resource(resource.id)


def remove_level(level_id: int) -> schemas.Resource:
    level = _get_or_404(Level, level_id, "O nível não existe.")
    resource = db.session.get(TrainingResource, level.training_resource_id)
    if _count(Enrollment.id, Enrollment.training_resource_id == resource.id):
        raise ApiError(
            409,
            "resource_in_use",
            "O recurso já tem inscrições: arquive o nível em vez de o remover.",
        )
    db.session.expunge(level)
    db.session.execute(delete(Level).where(Level.id == level_id))
    _touch(resource)
    _audit("content.delete", "level", level_id, {"training_resource_id": resource.id})
    db.session.commit()
    db.session.refresh(resource)
    return get_resource(resource.id)


# --- Materiais de apoio -----------------------------------------------------------------


def create_material(resource_id: int, payload: schemas.MaterialCreate) -> schemas.Resource:
    resource = _get_or_404(TrainingResource, resource_id, "O recurso não existe.")
    if payload.level_id is not None:
        level = db.session.get(Level, payload.level_id)
        if level is None or level.training_resource_id != resource.id:
            raise ApiError(
                422, "validation_error", "O nível não pertence a este recurso.", field="level_id"
            )
    material = SupportMaterial(
        training_resource_id=resource.id,
        level_id=payload.level_id,
        language_code=payload.language,
        title=payload.title,
        file_url=payload.file_url,
    )
    db.session.add(material)
    db.session.flush()
    _touch(resource)
    _audit("content.create", "support_material", material.id, {"training_resource_id": resource.id})
    db.session.commit()
    return get_resource(resource.id)


def remove_material(material_id: int) -> schemas.Resource:
    material = _get_or_404(SupportMaterial, material_id, "O material não existe.")
    resource = db.session.get(TrainingResource, material.training_resource_id)
    db.session.delete(material)
    _touch(resource)
    _audit("content.delete", "support_material", material_id, {"training_resource_id": resource.id})
    db.session.commit()
    return get_resource(resource.id)


# --- Leitura pública --------------------------------------------------------------------


def public_health_areas(language: str) -> list[schemas.PublicHealthArea]:
    query = (
        select(HealthArea)
        .where(HealthArea.content_status_id == _status_ids()["published"])
        .order_by(HealthArea.id)
    )
    areas = (_public_area(area, language) for area in db.session.scalars(query))
    return [area for area in areas if area is not None]


def public_health_area(area_id: int, language: str) -> schemas.PublicHealthArea:
    area = db.session.get(HealthArea, area_id)
    result = None
    if area is not None and area.content_status_id == _status_ids()["published"]:
        result = _public_area(area, language)
    if result is None:
        raise ApiError(404, "not_found", "A área de saúde não existe.")
    return result


def _public_area(area: HealthArea, language: str) -> schemas.PublicHealthArea | None:
    text = _pick(area.translations, language)
    if text is None:  # sem texto em nenhum idioma, não se mostra
        return None
    return schemas.PublicHealthArea(
        id=area.id,
        language=text.language_code,
        title=text.title,
        subtitle=text.subtitle,
        description=text.description,
        icon_url=area.icon_url,
        image_url=area.image_url,
        video_url=area.video_url,
    )


def public_categories(language: str) -> list[schemas.PublicCategory]:
    query = (
        select(Category)
        .where(Category.content_status_id == _status_ids()["published"])
        .order_by(Category.id)
    )
    result = []
    for category in db.session.scalars(query):
        text = _pick(category.translations, language)
        if text is None:
            continue
        result.append(
            schemas.PublicCategory(id=category.id, language=text.language_code, name=text.name)
        )
    return result
