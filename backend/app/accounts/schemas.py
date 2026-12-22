"""Pedidos e respostas da gestão das contas (pydantic).

Só os campos previstos entram (RNF37): os campos a mais num pedido são ignorados.
"""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, model_validator

from app.auth.schemas import Email

RoleCode = Literal["registered_user", "manager", "administrator"]
AccountStatusCode = Literal[
    "pending_verification", "pending_consent", "active", "suspended", "deactivated"
]
# O Administrator só escolhe estes; os pendentes resultam do registo e do consentimento.
SettableStatus = Literal["active", "suspended", "deactivated"]
ConsentStatusCode = Literal["pending", "accepted", "refused", "revoked", "expired"]

PAGE_SIZE = 20


class Account(BaseModel):
    """Dados de conta que o Administrator vê (matriz de permissões, secção 4).

    Nunca inclui o hash da palavra-passe nem tokens.
    """

    id: int
    name: str
    email: str
    role: RoleCode
    status: AccountStatusCode
    birth_date: date
    is_minor: bool
    school_year: int | None
    email_verified: bool
    consent_status: ConsentStatusCode | None  # o pedido mais recente, se houver
    created_at: datetime
    last_login_at: datetime | None
    status_changed_at: datetime


class AccountPage(BaseModel):
    items: list[Account]
    total: int
    page: int
    page_size: int


class AccountUpdate(BaseModel):
    """Corpo de PATCH /api/v1/admin/users/<id>. Só entram os campos enviados.

    guardian_email só é preciso quando a nova data de nascimento faz do User um Minor
    sem autorização (RF48).
    """

    role: RoleCode | None = None
    status: SettableStatus | None = None
    birth_date: date | None = None
    guardian_email: Email | None = None

    @model_validator(mode="after")
    def something_to_change(self) -> "AccountUpdate":
        if self.role is None and self.status is None and self.birth_date is None:
            raise ValueError("Indica o que queres alterar.")
        return self
