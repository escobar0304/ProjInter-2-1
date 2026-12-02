"""Biblioteca virtual: categorias, publicações, notícias, atividades e destaques da semana.

Conteúdo público (US_B007). Só o conteúdo publicado chega ao frontoffice; essa
seleção e a escolha do idioma fazem-se na API (ADR-0005).
"""

from datetime import date, datetime

from sqlalchemy import BigInteger, ForeignKey, SmallInteger, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    content_status_id: Mapped[int] = mapped_column(SmallInteger, ForeignKey("content_statuses.id"))

    translations: Mapped[list["CategoryTranslation"]] = relationship()


class CategoryTranslation(Base):
    __tablename__ = "category_translations"

    category_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("categories.id", ondelete="CASCADE"), primary_key=True
    )
    language_code: Mapped[str] = mapped_column(
        String(5), ForeignKey("languages.code"), primary_key=True
    )
    name: Mapped[str] = mapped_column(String(80))


class Publication(Base):
    __tablename__ = "publications"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    health_area_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("health_areas.id"))
    category_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("categories.id"))
    author: Mapped[str] = mapped_column(String(150))
    url: Mapped[str] = mapped_column(String(500))
    content_status_id: Mapped[int] = mapped_column(SmallInteger, ForeignKey("content_statuses.id"))
    created_at: Mapped[datetime] = mapped_column(server_default=text("now()"))
    updated_at: Mapped[datetime] = mapped_column(server_default=text("now()"))

    translations: Mapped[list["PublicationTranslation"]] = relationship()


class PublicationTranslation(Base):
    __tablename__ = "publication_translations"

    publication_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("publications.id", ondelete="CASCADE"), primary_key=True
    )
    language_code: Mapped[str] = mapped_column(
        String(5), ForeignKey("languages.code"), primary_key=True
    )
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text)


class NewsItem(Base):
    __tablename__ = "news_items"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    health_area_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("health_areas.id"))
    author: Mapped[str] = mapped_column(String(150))
    news_date: Mapped[date]
    image_url: Mapped[str | None] = mapped_column(String(500))
    content_status_id: Mapped[int] = mapped_column(SmallInteger, ForeignKey("content_statuses.id"))
    created_at: Mapped[datetime] = mapped_column(server_default=text("now()"))
    updated_at: Mapped[datetime] = mapped_column(server_default=text("now()"))

    translations: Mapped[list["NewsItemTranslation"]] = relationship()


class NewsItemTranslation(Base):
    __tablename__ = "news_item_translations"

    news_item_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("news_items.id", ondelete="CASCADE"), primary_key=True
    )
    language_code: Mapped[str] = mapped_column(
        String(5), ForeignKey("languages.code"), primary_key=True
    )
    title: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text)


class Activity(Base):
    __tablename__ = "activities"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    health_area_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("health_areas.id"))
    starts_at: Mapped[datetime]
    url: Mapped[str | None] = mapped_column(String(500))
    content_status_id: Mapped[int] = mapped_column(SmallInteger, ForeignKey("content_statuses.id"))
    created_at: Mapped[datetime] = mapped_column(server_default=text("now()"))
    updated_at: Mapped[datetime] = mapped_column(server_default=text("now()"))

    translations: Mapped[list["ActivityTranslation"]] = relationship()


class ActivityTranslation(Base):
    __tablename__ = "activity_translations"

    activity_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("activities.id", ondelete="CASCADE"), primary_key=True
    )
    language_code: Mapped[str] = mapped_column(
        String(5), ForeignKey("languages.code"), primary_key=True
    )
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text)


class WeeklyHighlight(Base):
    """Destaque da semana: aponta para exatamente um conteúdo (CHECK no schema.sql)."""

    __tablename__ = "weekly_highlights"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    start_date: Mapped[date]
    end_date: Mapped[date]
    position: Mapped[int] = mapped_column(SmallInteger, server_default=text("1"))
    training_resource_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("training_resources.id", ondelete="CASCADE")
    )
    publication_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("publications.id", ondelete="CASCADE")
    )
    news_item_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("news_items.id", ondelete="CASCADE")
    )
    activity_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("activities.id", ondelete="CASCADE")
    )
    created_by: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(server_default=text("now()"))
