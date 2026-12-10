"""Conta e acesso: tabelas de referência, Roles, Users, tokens, consentimento parental,
textos legais e registo de auditoria.

Os nomes seguem o glossário (docs/uml/glossario.md) e o dicionário de dados
(docs/base-de-dados/dicionario-dados.md). As restrições (CHECK, índices) estão
no schema.sql e não se repetem aqui.
"""

from datetime import date, datetime
from typing import Any

from flask_login import UserMixin
from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    ForeignKey,
    Integer,
    SmallInteger,
    String,
    Table,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

role_permissions = Table(
    "role_permissions",
    Base.metadata,
    Column("role_id", SmallInteger, ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
    Column(
        "permission_id",
        SmallInteger,
        ForeignKey("permissions.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class Language(Base):
    __tablename__ = "languages"

    code: Mapped[str] = mapped_column(String(5), primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True)


class Gender(Base):
    __tablename__ = "genders"

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    name: Mapped[str] = mapped_column(String(30), unique=True)


class SchoolYear(Base):
    __tablename__ = "school_years"

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    year: Mapped[int] = mapped_column(SmallInteger, unique=True)


class AccountStatus(Base):
    """pending_verification, pending_consent, active, suspended, deactivated (RF35)."""

    __tablename__ = "account_statuses"

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    code: Mapped[str] = mapped_column(String(30), unique=True)


class Permission(Base):
    __tablename__ = "permissions"

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    code: Mapped[str] = mapped_column(String(50), unique=True)
    description: Mapped[str] = mapped_column(String(255))


class Role(Base):
    """registered_user, manager, administrator (RF33)."""

    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    code: Mapped[str] = mapped_column(String(30), unique=True)
    name: Mapped[str] = mapped_column(String(50))

    permissions: Mapped[list[Permission]] = relationship(secondary=role_permissions)


class LegalDocument(Base):
    """Versão da política de privacidade ou do texto do pedido de consentimento (RNF35).

    Uma versão publicada não se altera: um texto novo é uma versão nova.
    """

    __tablename__ = "legal_documents"

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    kind: Mapped[str] = mapped_column(String(30))
    version: Mapped[str] = mapped_column(String(20))
    language_code: Mapped[str] = mapped_column(String(5), ForeignKey("languages.code"))
    content: Mapped[str] = mapped_column(Text)
    published_at: Mapped[datetime] = mapped_column(server_default=text("now()"))


class User(UserMixin, Base):
    """O UserMixin liga o User à sessão do Flask-Login; o estado da conta é verificado
    em cada pedido em app/auth/services.py (ADR-0003)."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    birth_date: Mapped[date]
    gender_id: Mapped[int | None] = mapped_column(SmallInteger, ForeignKey("genders.id"))
    school_year_id: Mapped[int | None] = mapped_column(SmallInteger, ForeignKey("school_years.id"))
    photo_url: Mapped[str | None] = mapped_column(String(500))
    preferred_language: Mapped[str] = mapped_column(
        String(5), ForeignKey("languages.code"), server_default=text("'pt'")
    )
    role_id: Mapped[int] = mapped_column(SmallInteger, ForeignKey("roles.id"))
    account_status_id: Mapped[int] = mapped_column(SmallInteger, ForeignKey("account_statuses.id"))
    status_changed_at: Mapped[datetime] = mapped_column(server_default=text("now()"))
    privacy_accepted_at: Mapped[datetime | None]
    privacy_policy_id: Mapped[int | None] = mapped_column(
        SmallInteger, ForeignKey("legal_documents.id")
    )
    email_verified_at: Mapped[datetime | None]
    last_login_at: Mapped[datetime | None]
    # Incrementa-se ao alterar a palavra-passe, para terminar as outras sessões (RNF33).
    session_version: Mapped[int] = mapped_column(Integer, server_default=text("1"))
    created_at: Mapped[datetime] = mapped_column(server_default=text("now()"))
    updated_at: Mapped[datetime] = mapped_column(server_default=text("now()"))

    role: Mapped[Role] = relationship()
    account_status: Mapped[AccountStatus] = relationship()
    school_year: Mapped[SchoolYear | None] = relationship()


class UserToken(Base):
    """Links de uso único: verificação do email (RF02) e recuperação da palavra-passe (RF06)."""

    __tablename__ = "user_tokens"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"))
    purpose: Mapped[str] = mapped_column(String(30))
    token_hash: Mapped[str] = mapped_column(String(255), unique=True)
    created_at: Mapped[datetime] = mapped_column(server_default=text("now()"))
    expires_at: Mapped[datetime]
    used_at: Mapped[datetime | None]


class ParentalConsent(Base):
    """Pedido de consentimento ao Guardian de um Minor (RF03, RF04, RF45)."""

    __tablename__ = "parental_consents"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"))
    guardian_email: Mapped[str] = mapped_column(String(254))
    consent_document_id: Mapped[int] = mapped_column(SmallInteger, ForeignKey("legal_documents.id"))
    token_hash: Mapped[str] = mapped_column(String(255), unique=True)
    revocation_token_hash: Mapped[str | None] = mapped_column(String(255), unique=True)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'pending'"))
    requested_at: Mapped[datetime] = mapped_column(server_default=text("now()"))
    expires_at: Mapped[datetime]
    decided_at: Mapped[datetime | None]
    revoked_at: Mapped[datetime | None]


class AuditEvent(Base):
    """Registo de auditoria das ações sensíveis (RNF34).

    Nunca guarda palavras-passe, tokens nem respostas. Só o Administrator o lê.
    """

    __tablename__ = "audit_events"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    occurred_at: Mapped[datetime] = mapped_column(server_default=text("now()"))
    actor_type: Mapped[str] = mapped_column(String(20))
    actor_user_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="SET NULL")
    )
    action: Mapped[str] = mapped_column(String(50))
    target_type: Mapped[str | None] = mapped_column(String(50))
    target_id: Mapped[int | None] = mapped_column(BigInteger)
    succeeded: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
    details: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
