"""Modelos SQLAlchemy, um ficheiro por área do modelo relacional.

- account.py: conta e acesso (US_B021).
- As áreas de formação e questionários e da biblioteca virtual chegam com a US_B009.
"""

from app.models.account import (
    AccountStatus,
    Gender,
    Language,
    ParentalConsent,
    Permission,
    Role,
    SchoolYear,
    User,
    UserToken,
    role_permissions,
)
from app.models.base import Base

__all__ = [
    "AccountStatus",
    "Base",
    "Gender",
    "Language",
    "ParentalConsent",
    "Permission",
    "Role",
    "SchoolYear",
    "User",
    "UserToken",
    "role_permissions",
]
