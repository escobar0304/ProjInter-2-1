"""Questionários de diagnóstico e final: gestão pelo Manager e leitura pelo aluno.

UC39 (RF29), UC25 e UC27 (RF18, RF20). User Stories: US_C002 e US_C004 (João Crasto).

Blueprint admin_bp (/api/v1/admin), com a permissão questionnaire.manage:

    GET/POST          /resources/<id>/questionnaires   questionários de um recurso
    GET/PATCH/DELETE  /questionnaires/<id>             dados, textos e estado
    POST              /questionnaires/<id>/questions   pergunta nova, com as opções
    PATCH/DELETE      /questions/<id>                  pergunta, opções e ordem

As opções de resposta criam-se, alteram-se e apagam-se com a sua pergunta, num só pedido:
assim a resposta correta muda de uma opção para outra sem estados intermédios inválidos.

Blueprint bp (/api/v1), para o User com sessão iniciada:

    GET               /questionnaires/<id>             perguntas para responder, sem a correta

As respostas submetem-se no módulo attempts (US_C005).

Organização do módulo (ADR-0007):
- routes.py: endpoints HTTP; validam o pedido e chamam o serviço;
- services.py: regras de negócio e transações;
- schemas.py: formato dos pedidos e das respostas (pydantic).
"""

from flask import Blueprint

bp = Blueprint("questionnaires", __name__)
admin_bp = Blueprint("questionnaires_admin", __name__)

from app.questionnaires import routes  # noqa: E402, F401
