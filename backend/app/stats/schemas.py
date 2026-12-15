"""Pedidos e respostas do módulo stats (pydantic)."""

from datetime import datetime

from pydantic import BaseModel


class UserTotals(BaseModel):
    at: datetime
    registered_users: int
    active_users: int


class ResourceStats(BaseModel):
    at: datetime
    published_resources: int
    enrollments: int
