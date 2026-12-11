"""Pedidos e respostas do módulo stats (pydantic)."""

from datetime import datetime

from pydantic import BaseModel


class ResourceStats(BaseModel):
    at: datetime
    published_resources: int
    enrollments: int
