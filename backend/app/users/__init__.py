"""Dados do User autenticado: consulta e atualização do perfil.

User Stories: US_B012 (Diogo Escobar), US_B015 (Pedro Vale).

Organização do módulo (ADR-0007):
- routes.py: endpoints HTTP; validam o pedido e chamam o serviço;
- services.py: regras de negócio e transações;
- schemas.py: formato dos pedidos e das respostas (pydantic).
"""

from flask import Blueprint

bp = Blueprint("users", __name__)

from app.users import routes  # noqa: E402, F401
