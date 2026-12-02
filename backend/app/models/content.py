"""Estado de publicação partilhado por todos os conteúdos (RF30)."""

from sqlalchemy import SmallInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class ContentStatus(Base):
    """draft, published, archived."""

    __tablename__ = "content_statuses"

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    code: Mapped[str] = mapped_column(String(30), unique=True)
