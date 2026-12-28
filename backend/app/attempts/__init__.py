"""Correção automática e registo das tentativas dos questionários.

RF19, RF21. User Story: US_C005 (Diogo Escobar).

Blueprint bp (/api/v1), para o User com sessão iniciada:
    POST  /questionnaires/<id>/attempts   submete as respostas; devolve a classificação
    GET   /questionnaires/<id>/attempts   as minhas tentativas e se posso submeter outra

Organização do módulo (ADR-0007):
- grading.py: a correção, uma função pura, sem base de dados (testada à parte, US_C012);
- routes.py: endpoints HTTP; validam o pedido e chamam o serviço;
- services.py: regras de negócio e a transação;
- schemas.py: formato dos pedidos e das respostas (pydantic).
"""

from flask import Blueprint

bp = Blueprint("attempts", __name__)

from app.attempts import routes  # noqa: E402, F401
