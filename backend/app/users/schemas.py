"""Pedidos e respostas do módulo users (pydantic).

Só os campos previstos entram e saem (RNF37): o hash da palavra-passe, os tokens e o
estado da conta nunca são devolvidos, e os campos a mais num pedido são ignorados.
"""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

GenderCode = Literal["female", "male", "other", "prefer_not_to_say"]
LanguageCode = Literal["pt", "en"]


class UserStats(BaseModel):
    at: datetime
    user_id: int
    completed_resources: int


class Profile(BaseModel):
    """Dados pessoais do User da sessão (GET e PATCH /api/v1/users/me)."""

    id: int
    name: str
    email: str
    birth_date: date
    school_year: int | None
    gender: GenderCode | None
    preferred_language: LanguageCode
    photo_url: str | None
    role: Literal["registered_user", "manager", "administrator"]


class ProfileUpdate(BaseModel):
    """Campos que o próprio User pode alterar. Só os enviados no pedido mudam.

    A data de nascimento só é corrigida pelo Administrator (RF48); o email, o Role e o
    estado da conta também não se alteram aqui.
    """

    name: str | None = Field(default=None, max_length=100)
    school_year: int | None = Field(default=None, ge=7, le=12)
    gender: GenderCode | None = None
    preferred_language: LanguageCode | None = None

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("O nome não pode ficar vazio.")
        return value
