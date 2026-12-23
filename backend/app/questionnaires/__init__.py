"""Gestão dos questionários de diagnóstico e final pelo Manager (backoffice).

UC39 (RF29). User Story: US_C002 (João Crasto).

Blueprint admin_bp (/api/v1/admin), com a permissão questionnaire.manage:

    GET/POST          /resources/<id>/questionnaires   questionários de um recurso
    GET/PATCH/DELETE  /questionnaires/<id>             dados, textos e estado
    POST              /questionnaires/<id>/questions   pergunta nova, com as opções
    PATCH/DELETE      /questions/<id>                  pergunta, opções e ordem

As opções de resposta criam-se, alteram-se e apagam-se com a sua pergunta, num só pedido:
assim a resposta correta muda de uma opção para outra sem estados intermédios inválidos.

Organização do módulo (ADR-0007):
- routes.py: endpoints HTTP; validam o pedido e chamam o serviço;
- services.py: regras de negócio e transações;
- schemas.py: formato dos pedidos e das respostas (pydantic).
"""

from flask import Blueprint

admin_bp = Blueprint("questionnaires_admin", __name__)

from app.questionnaires import routes  # noqa: E402, F401
