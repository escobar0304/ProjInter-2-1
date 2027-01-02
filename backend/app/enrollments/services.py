"""Pesquisa, inscrição, autorização e progresso nos recursos formativos."""

from datetime import UTC, datetime

from sqlalchemy import and_, func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import selectinload

from app import API_PREFIX
from app.enrollments import files, schemas
from app.errors import ApiError
from app.extensions import db
from app.models import (
    Attempt,
    ContentStatus,
    Enrollment,
    HealthArea,
    Level,
    LevelProgress,
    Questionnaire,
    ResourceType,
    SupportMaterial,
    TrainingResource,
    TrainingResourceTranslation,
)

BLOCKED = {
    "not_enrolled": "Inscreve-te no recurso para aceder ao conteúdo.",
    "diagnostic_required": "Responde primeiro ao questionário de diagnóstico.",
}


def _published_id() -> int:
    return db.session.scalar(select(ContentStatus.id).where(ContentStatus.code == "published"))


def _published_resources(published: int):
    return (
        select(TrainingResource, ResourceType.code)
        .join(ResourceType)
        .join(HealthArea)
        .where(
            TrainingResource.content_status_id == published,
            HealthArea.content_status_id == published,
        )
    )


def _resource(resource_id: int, published: int) -> tuple[TrainingResource, str]:
    result = db.session.execute(
        _published_resources(published).where(TrainingResource.id == resource_id)
    ).one_or_none()
    if result is None:
        raise ApiError(404, "not_found", "O recurso não existe.")
    return result[0], result[1]


def _translation(translations: list, language: str):
    by_language = {translation.language_code: translation for translation in translations}
    return by_language.get(language) or by_language.get("pt")


def _summary(resource: TrainingResource, resource_type: str, language: str):
    translation = _translation(resource.translations, language)
    if translation is None:
        raise ApiError(404, "not_found", "O recurso não existe.")
    return schemas.ResourceSummary(
        id=resource.id,
        health_area_id=resource.health_area_id,
        type=resource_type,
        language=translation.language_code,
        name=translation.name,
        description=translation.description,
    )


def search(filters: schemas.ResourceSearch) -> schemas.ResourcePage:
    published = _published_id()
    query = _published_resources(published).where(
        TrainingResource.translations.any(
            TrainingResourceTranslation.language_code.in_({filters.lang, "pt"})
        )
    )
    if filters.q:
        translation = TrainingResourceTranslation
        query = query.where(
            TrainingResource.translations.any(
                and_(
                    translation.language_code.in_(("pt", "en")),
                    or_(
                        translation.name.icontains(filters.q, autoescape=True),
                        translation.description.icontains(filters.q, autoescape=True),
                    ),
                )
            )
        )
    if filters.health_area_id is not None:
        query = query.where(TrainingResource.health_area_id == filters.health_area_id)
    if filters.type is not None:
        query = query.where(ResourceType.code == filters.type)
    if filters.level is not None:
        query = query.where(
            TrainingResource.levels.any(
                (Level.position == filters.level) & (Level.content_status_id == published)
            )
        )
    total = db.session.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.session.execute(
        query.options(selectinload(TrainingResource.translations))
        .order_by(TrainingResource.id.desc())
        .offset((filters.page - 1) * filters.page_size)
        .limit(filters.page_size)
    )
    return schemas.ResourcePage(
        items=[_summary(resource, code, filters.lang) for resource, code in rows],
        page=filters.page,
        page_size=filters.page_size,
        total=total,
    )


def _enrollment(user_id: int, resource_id: int, *, lock: bool = False) -> Enrollment | None:
    query = select(Enrollment).where(
        Enrollment.user_id == user_id, Enrollment.training_resource_id == resource_id
    )
    if lock:
        query = query.with_for_update()
    return db.session.scalar(query)


def _questionnaires(resource_id: int, published: int):
    return select(Questionnaire).where(
        Questionnaire.training_resource_id == resource_id,
        Questionnaire.content_status_id == published,
    )


def _blocked_reason(enrollment: Enrollment | None, published: int):
    if enrollment is None:
        return "not_enrolled"
    diagnostic_id = db.session.scalar(
        _questionnaires(enrollment.training_resource_id, published)
        .with_only_columns(Questionnaire.id)
        .where(Questionnaire.type == "diagnostic")
    )
    if diagnostic_id is not None:
        submitted = db.session.scalar(
            select(Attempt.id)
            .where(
                Attempt.enrollment_id == enrollment.id, Attempt.questionnaire_id == diagnostic_id
            )
            .limit(1)
        )
        if submitted is None:
            return "diagnostic_required"
    return None


def _require_access(user_id: int, resource_id: int, published: int, *, lock: bool = False):
    enrollment = _enrollment(user_id, resource_id, lock=lock)
    reason = _blocked_reason(enrollment, published)
    if reason is not None:
        raise ApiError(403, reason, BLOCKED[reason])
    return enrollment


def _levels(resource_id: int, published: int):
    return select(Level).where(
        Level.training_resource_id == resource_id, Level.content_status_id == published
    )


def _level(resource_id: int, level_id: int, published: int) -> Level:
    level = db.session.scalar(_levels(resource_id, published).where(Level.id == level_id))
    if level is None:
        raise ApiError(404, "not_found", "O nível não existe.")
    return level


def detail(resource_id: int, user_id: int | None, language: str) -> schemas.ResourceDetail:
    published = _published_id()
    resource, resource_type = _resource(resource_id, published)
    enrollment = _enrollment(user_id, resource_id) if user_id is not None else None
    progress_by_level = {}
    if enrollment is not None:
        progress_by_level = dict(
            db.session.execute(
                select(LevelProgress.level_id, LevelProgress.progress).where(
                    LevelProgress.enrollment_id == enrollment.id
                )
            ).all()
        )
    levels = []
    for level in db.session.scalars(
        _levels(resource_id, published)
        .options(selectinload(Level.translations))
        .order_by(Level.position)
    ):
        translation = _translation(level.translations, language)
        levels.append(
            schemas.LevelSummary(
                id=level.id,
                position=level.position,
                title=translation.title if translation else None,
                progress=progress_by_level.get(level.id),
            )
        )
    questionnaires = db.session.scalars(
        _questionnaires(resource_id, published).order_by(Questionnaire.type)
    )
    return schemas.ResourceDetail(
        **_summary(resource, resource_type, language).model_dump(),
        levels=levels,
        questionnaires=[
            schemas.QuestionnaireSummary(id=item.id, type=item.type) for item in questionnaires
        ],
        enrollment=schemas.Enrollment.model_validate(enrollment, from_attributes=True)
        if enrollment is not None
        else None,
        blocked_reason=_blocked_reason(enrollment, published),
    )


def enroll(user_id: int, resource_id: int) -> tuple[schemas.Enrollment, bool]:
    _resource(resource_id, _published_id())
    query = (
        insert(Enrollment)
        .values(user_id=user_id, training_resource_id=resource_id)
        .on_conflict_do_nothing(index_elements=["user_id", "training_resource_id"])
        .returning(Enrollment)
    )
    enrollment = db.session.scalar(query)
    created = enrollment is not None
    if not created:
        enrollment = _enrollment(user_id, resource_id)
    result = schemas.Enrollment.model_validate(enrollment, from_attributes=True)
    db.session.commit()
    return result, created


def _first_score(questionnaire_type: str):
    """Classificação da primeira tentativa, a que conta para a evolução (US_C009).

    Não depende do estado do questionário: arquivá-lo não apaga o histórico do aluno.
    """
    return (
        select(Attempt.score)
        .join(Questionnaire, Questionnaire.id == Attempt.questionnaire_id)
        .where(
            Attempt.enrollment_id == Enrollment.id,
            Attempt.attempt_number == 1,
            Questionnaire.type == questionnaire_type,
        )
        .correlate(Enrollment)
        .scalar_subquery()
    )


def list_mine(user_id: int, language: str) -> list[schemas.MyEnrollment]:
    published = _published_id()
    query = (
        select(
            Enrollment,
            TrainingResource,
            HealthArea.content_status_id,
            _first_score("diagnostic"),
            _first_score("final"),
        )
        .join_from(Enrollment, TrainingResource)
        .join_from(TrainingResource, HealthArea)
        .where(Enrollment.user_id == user_id)
        .options(selectinload(TrainingResource.translations))
        .order_by(Enrollment.enrolled_at.desc(), Enrollment.id.desc())
    )
    result = []
    for enrollment, resource, area_status, diagnostic, final in db.session.execute(query):
        translation = _translation(resource.translations, language)
        result.append(
            schemas.MyEnrollment(
                **schemas.Enrollment.model_validate(enrollment, from_attributes=True).model_dump(),
                resource_name=translation.name if translation else None,
                resource_available=(
                    area_status == resource.content_status_id == published
                    and translation is not None
                ),
                diagnostic_score=diagnostic,
                final_score=final,
            )
        )
    return result


def _content(resource_id: int, language: str, recording: str | None, level_id: int | None = None):
    base_url = f"{API_PREFIX}/resources/{resource_id}"
    video_url = None
    if files.video_path(recording):
        video_url = (
            f"{base_url}/video" if level_id is None else f"{base_url}/levels/{level_id}/video"
        )
    query = select(SupportMaterial).where(
        SupportMaterial.training_resource_id == resource_id,
        SupportMaterial.level_id == level_id,
        SupportMaterial.language_code.in_({language, "pt"}),
    )
    materials = [
        schemas.Material(
            id=material.id,
            title=material.title,
            language=material.language_code,
            download_url=f"{base_url}/materials/{material.id}/download",
        )
        for material in db.session.scalars(query.order_by(SupportMaterial.id))
        if files.stored_path(material.file_url)
    ]
    return schemas.Content(video_url=video_url, materials=materials)


def open_content(user_id: int, resource_id: int, language: str) -> schemas.Content:
    published = _published_id()
    resource, _ = _resource(resource_id, published)
    enrollment = _require_access(user_id, resource_id, published, lock=True)
    if enrollment.content_accessed_at is None and not db.session.scalar(
        select(_levels(resource_id, published).exists())
    ):
        enrollment.content_accessed_at = datetime.now(UTC)
    if enrollment.status == "not_started":
        enrollment.status = "in_progress"
    result = _content(resource_id, language, resource.video_url)
    db.session.commit()
    return result


def open_level(
    user_id: int, resource_id: int, level_id: int, language: str, completed: bool
) -> schemas.LevelContent:
    published = _published_id()
    _resource(resource_id, published)
    enrollment = _require_access(user_id, resource_id, published, lock=True)
    level = _level(resource_id, level_id, published)
    progress = db.session.get(LevelProgress, (enrollment.id, level.id))
    if progress is None:
        progress = LevelProgress(enrollment_id=enrollment.id, level_id=level.id, progress=0)
        db.session.add(progress)
    if completed and progress.progress != 100:
        progress.progress = 100
        progress.updated_at = datetime.now(UTC)
    if enrollment.status == "not_started":
        enrollment.status = "in_progress"
    translation = _translation(level.translations, language)
    result = schemas.LevelContent(
        **_content(resource_id, language, level.video_url, level_id).model_dump(),
        description=translation.description if translation else None,
        progress=progress.progress,
    )
    db.session.commit()
    return result


def material_path(user_id: int, resource_id: int, material_id: int) -> str | None:
    published = _published_id()
    _resource(resource_id, published)
    _require_access(user_id, resource_id, published)
    material = db.session.get(SupportMaterial, material_id)
    if material is None or material.training_resource_id != resource_id:
        raise ApiError(404, "not_found", "O material não existe.")
    if material.level_id is not None:
        _level(resource_id, material.level_id, published)
    return files.stored_path(material.file_url)


def recording_path(user_id: int, resource_id: int, level_id: int | None = None) -> str | None:
    published = _published_id()
    resource, _ = _resource(resource_id, published)
    _require_access(user_id, resource_id, published)
    recording = resource if level_id is None else _level(resource_id, level_id, published)
    return files.video_path(recording.video_url)
