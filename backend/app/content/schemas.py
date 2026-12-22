"""Pedidos e respostas do módulo content (pydantic).

Os textos de cada conteúdo vêm por idioma, em "translations": o português é
obrigatório na criação e o inglês é opcional (RF31, RNF05). Num PATCH, só os campos
enviados mudam; numa tradução, null remove esse idioma (o português não se remove).
"""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, Field, StringConstraints, field_validator

LanguageCode = Literal["pt", "en"]
StatusCode = Literal["draft", "published", "archived"]
ResourceTypeCode = Literal["workshop", "webinar"]


def _check_url(value: str | None) -> str | None:
    """Endereço web (http/https) ou caminho de um ficheiro carregado na plataforma (/...)."""
    if value is None:
        return None
    if value.startswith(("https://", "http://", "/")) and not value.startswith("//"):
        return value
    raise ValueError("O endereço tem de começar por https://, http:// ou /.")


Url = Annotated[
    str | None,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=500),
    AfterValidator(_check_url),
]


def _text(max_length: int):
    return Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=max_length)
    ]


def _optional_text(max_length: int | None = None):
    return Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=max_length)]


class _Translations(BaseModel):
    """Base dos pedidos com textos por idioma.

    Na criação, o português tem de vir; numa alteração, pode faltar (não muda), mas não
    pode ser removido com null.
    """

    @field_validator("translations", check_fields=False)
    @classmethod
    def _portuguese_required(cls, translations):
        creating = not cls.__name__.endswith("Update")
        if translations is None:
            return translations
        if (creating and "pt" not in translations) or (
            "pt" in translations and translations["pt"] is None
        ):
            raise ValueError("O texto em português é obrigatório.")
        return translations


# --- Áreas de saúde --------------------------------------------------------------


class HealthAreaText(BaseModel):
    title: _text(150)
    subtitle: _optional_text(255) = None
    description: _optional_text() = None


class HealthAreaCreate(_Translations):
    status: StatusCode = "draft"
    icon_url: Url = None
    image_url: Url = None
    video_url: Url = None
    translations: dict[LanguageCode, HealthAreaText]


class HealthAreaUpdate(_Translations):
    status: StatusCode | None = None
    icon_url: Url = None
    image_url: Url = None
    video_url: Url = None
    translations: dict[LanguageCode, HealthAreaText | None] | None = None


class HealthArea(BaseModel):
    id: int
    status: StatusCode
    icon_url: str | None
    image_url: str | None
    video_url: str | None
    translations: dict[LanguageCode, HealthAreaText]
    resource_count: int
    created_at: datetime
    updated_at: datetime


# --- Categorias ------------------------------------------------------------------


class CategoryText(BaseModel):
    name: _text(80)


class CategoryCreate(_Translations):
    status: StatusCode = "draft"
    translations: dict[LanguageCode, CategoryText]


class CategoryUpdate(_Translations):
    status: StatusCode | None = None
    translations: dict[LanguageCode, CategoryText | None] | None = None


class Category(BaseModel):
    id: int
    status: StatusCode
    translations: dict[LanguageCode, CategoryText]
    publication_count: int


# --- Recursos formativos, Levels e materiais de apoio ----------------------------


class ResourceText(BaseModel):
    name: _text(150)
    description: _optional_text() = None


class LevelText(BaseModel):
    title: _text(150)
    description: _optional_text() = None


class LevelCreate(_Translations):
    position: int | None = Field(default=None, ge=1, le=100)
    status: StatusCode = "draft"
    video_url: Url = None
    translations: dict[LanguageCode, LevelText]


class LevelUpdate(_Translations):
    position: int | None = Field(default=None, ge=1, le=100)
    status: StatusCode | None = None
    video_url: Url = None
    translations: dict[LanguageCode, LevelText | None] | None = None


class Level(BaseModel):
    id: int
    position: int
    status: StatusCode
    video_url: str | None
    translations: dict[LanguageCode, LevelText]


class MaterialCreate(BaseModel):
    title: _text(150)
    file_url: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=500),
        AfterValidator(_check_url),
    ]
    language: LanguageCode = "pt"
    level_id: int | None = None


class Material(BaseModel):
    id: int
    title: str
    file_url: str
    language: LanguageCode
    level_id: int | None


class ResourceCreate(_Translations):
    health_area_id: int
    type: ResourceTypeCode
    status: StatusCode = "draft"
    video_url: Url = None
    image_url: Url = None
    badge_image_url: Url = None
    translations: dict[LanguageCode, ResourceText]


class ResourceUpdate(_Translations):
    health_area_id: int | None = None
    type: ResourceTypeCode | None = None
    status: StatusCode | None = None
    video_url: Url = None
    image_url: Url = None
    badge_image_url: Url = None
    translations: dict[LanguageCode, ResourceText | None] | None = None


class ResourceSummary(BaseModel):
    id: int
    health_area_id: int
    type: ResourceTypeCode
    status: StatusCode
    name: str
    level_count: int
    enrollment_count: int
    updated_at: datetime


class Resource(BaseModel):
    id: int
    health_area_id: int
    type: ResourceTypeCode
    status: StatusCode
    video_url: str | None
    image_url: str | None
    badge_image_url: str | None
    translations: dict[LanguageCode, ResourceText]
    levels: list[Level]
    materials: list[Material]
    enrollment_count: int
    created_at: datetime
    updated_at: datetime


class Removal(BaseModel):
    """Resposta de um DELETE: o conteúdo foi apagado ou, por estar em uso, arquivado."""

    id: int
    result: Literal["deleted", "archived"]


# --- Leitura pública ----------------------------------------------------------------


class PublicHealthArea(BaseModel):
    id: int
    language: LanguageCode
    title: str
    subtitle: str | None
    description: str | None
    icon_url: str | None
    image_url: str | None
    video_url: str | None


class PublicCategory(BaseModel):
    id: int
    language: LanguageCode
    name: str
