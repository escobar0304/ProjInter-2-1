"""Métricas de aprendizagem: ganho de cada inscrição e estatísticas por grupo.

RF37 a RF39 (UC23, UC42, UC43). User Story: US_C006 (Diogo Escobar).

As definições e os casos-limite estão em docs/metricas/metricas.md (US_A009), e os valores de
referência em docs/metricas/consultas-metricas.sql e no protótipo da US_A016.

Blueprint bp (/api/v1):

    GET /users/me/learning     o pré, o pós e o ganho de cada inscrição do próprio aluno
    GET /stats/learning        estatísticas por recurso, área de saúde ou ano (indicator.view)

Organização do módulo (ADR-0007):
- calculations.py: funções puras, sem base de dados (testadas à parte, US_C012);
- routes.py: endpoints HTTP; validam o pedido e chamam o serviço;
- services.py: leitura das primeiras tentativas na base de dados;
- schemas.py: formato dos pedidos e das respostas (pydantic).
"""

from flask import Blueprint

bp = Blueprint("metrics", __name__)

from app.metrics import routes  # noqa: E402, F401
