"""Registo, verificação do email, consentimento parental e sessão (serviço de domínio Registration).

User Stories: US_B010 (João Crasto), US_B011 (Diogo Escobar).

Organização do módulo (ADR-0007):
- routes.py: endpoints HTTP; validam o pedido e chamam o serviço;
- services.py: regras de negócio e transações;
- schemas.py: formato dos pedidos e das respostas (pydantic).
"""

from flask import Blueprint

bp = Blueprint("auth", __name__)

from app.auth import routes  # noqa: E402, F401
