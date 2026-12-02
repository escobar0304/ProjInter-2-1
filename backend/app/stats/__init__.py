"""Indicadores de utilização para o Manager e o Administrator.

Serviço de domínio Learning Indicators.

User Stories: US_B013, US_B014 (Pedro Vale).

Organização do módulo (ADR-0007):
- routes.py: endpoints HTTP; validam o pedido e chamam o serviço;
- services.py: regras de negócio e transações;
- schemas.py: formato dos pedidos e das respostas (pydantic).
"""

from flask import Blueprint

bp = Blueprint("stats", __name__)

from app.stats import routes  # noqa: E402, F401
