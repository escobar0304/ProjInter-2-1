"""Pedidos e respostas do módulo auth (pydantic)."""

from typing import Literal

from pydantic import BaseModel, Field

from app.models import User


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
