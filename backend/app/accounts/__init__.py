"""Gestão das contas pelo Administrator (backoffice).

UC46 e UC47 (RF32, RF33, RF35, RF47, RF48). User Story: US_C011 (Diogo Escobar).

Blueprint admin_bp (/api/v1/admin), com a permissão user.manage:

    GET   /users          lista paginada, com pesquisa e filtros por Role e estado
    PATCH /users/<id>     muda o Role, o estado ou a data de nascimento

Organização do módulo (ADR-0007):
- routes.py: endpoints HTTP; validam o pedido e chamam o serviço;
- services.py: regras de negócio e transações;
- schemas.py: formato dos pedidos e das respostas (pydantic).
"""

from flask import Blueprint

admin_bp = Blueprint("accounts_admin", __name__)

from app.accounts import routes  # noqa: E402, F401
