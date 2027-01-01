"""Pedidos e respostas do módulo auth (pydantic).

Só os campos previstos entram (RNF37): os campos a mais num pedido são ignorados.
"""

import re
from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, Field, StringConstraints, field_validator

from app.models import User

# A mesma expressão do z.email() do frontend (zod), para os dois aceitarem os mesmos emails.
EMAIL_PATTERN = (
    r"^(?:[A-Za-z0-9_'+\-]+\.)*[A-Za-z0-9_'+\-]*[A-Za-z0-9_+-]"
    r"@(?:[A-Za-z0-9][A-Za-z0-9\-]*\.)+[A-Za-z]{2,}$"
)


def _normalize_email(value: object) -> object:
    return value.strip().lower() if isinstance(value, str) else value


# Email em minúsculas e sem espaços, como o frontend o envia.
Email = Annotated[
    str, BeforeValidator(_normalize_email), Field(max_length=254, pattern=EMAIL_PATTERN)
]
GenderCode = Literal["female", "male", "other", "prefer_not_to_say"]
LanguageCode = Literal["pt", "en"]


def check_password(value: str) -> str:
    """Pelo menos uma letra e um número, como no formulário de registo."""
    if not any(char.isalpha() for char in value) or not re.search(r"[0-9]", value):
        raise ValueError("A palavra-passe precisa de pelo menos uma letra e um número.")
    return value


class RegisterRequest(BaseModel):
    """Corpo de POST /api/v1/auth/register (registerRequestSchema em src/lib/auth.ts).

    O Role e o estado da conta nunca vêm do pedido. As regras que dependem de mais do que
    um campo (email do Guardian de um Minor, P7) ficam em services.py.
    """

    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    email: Email
    password: str = Field(min_length=8, max_length=128)
    birth_date: date
    school_year: int = Field(ge=7, le=12)
    gender: GenderCode | None = None
    preferred_language: LanguageCode
    guardian_email: Email | None = None
    privacy_accepted: Literal[True]

    @field_validator("password")
    @classmethod
    def password_has_letter_and_digit(cls, value: str) -> str:
        return check_password(value)

    @field_validator("birth_date")
    @classmethod
    def birth_date_in_range(cls, value: date) -> date:
        """Nem no futuro nem antes de 1900 (P7)."""
        if value > date.today() or value.year < 1900:
            raise ValueError("A data de nascimento não é válida.")
        return value


class RegisterResponse(BaseModel):
    """Resposta 201 (registerResponseSchema em src/lib/auth.ts)."""

    email: str
    account_status: Literal["pending_verification"]
    is_minor: bool
    guardian_email: str | None


class VerifyEmailRequest(BaseModel):
    token: str = Field(min_length=1, max_length=255)


class VerifyEmailResponse(BaseModel):
    account_status: Literal["active", "pending_consent"]


class LoginRequest(BaseModel):
    email: str = Field(min_length=1, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class SessionUser(BaseModel):
    """User da sessão, como o frontend o espera (sessionUserSchema em src/lib/auth.ts)."""

    id: int
    name: str
    email: str
    role: Literal["registered_user", "manager", "administrator"]
    preferred_language: Literal["pt", "en"]

    @classmethod
    def from_user(cls, user: User) -> "SessionUser":
        return cls(
            id=user.id,
            name=user.name,
            email=user.email,
            role=user.role.code,
            preferred_language=user.preferred_language,
        )


def session_response(user: User) -> dict:
    return {"user": SessionUser.from_user(user).model_dump()}


# --- Consentimento parental (US_C019) ------------------------------------------------


class TokenRequest(BaseModel):
    """Corpo com o token de um link enviado por email."""

    token: str = Field(min_length=1, max_length=255)


class ConsentDecisionRequest(TokenRequest):
    decision: Literal["accept", "refuse"]


class ConsentDetails(BaseModel):
    """O pedido de consentimento como o Guardian o vê (UC05, UC06)."""

    status: Literal["pending", "accepted", "refused", "revoked", "expired"]
    minor_name: str
    guardian_email: str
    requested_at: datetime
    expires_at: datetime
    decided_at: datetime | None
    revoked_at: datetime | None
    # RF49: data em que os dados do Minor são eliminados, se não houver um pedido novo.
    erase_at: datetime | None
    language: LanguageCode
    document_version: str
    document: str


# --- Recuperação da palavra-passe (US_C019) -------------------------------------------


class PasswordResetRequest(BaseModel):
    email: Email


class PasswordResetConfirm(TokenRequest):
    password: str = Field(min_length=8, max_length=128)

    @field_validator("password")
    @classmethod
    def password_has_letter_and_digit(cls, value: str) -> str:
        return check_password(value)


class MessageResponse(BaseModel):
    message: str
