"""Gestão dos conteúdos de formação pelo Manager (backoffice) e leitura pública.

Serviço de domínio Content Management (UC31 a UC34, UC40; RF26, RF27, RF30).

User Story: US_C001 (Diogo Escobar).

Dois blueprints:
- admin_bp (/api/v1/admin): criar, consultar, alterar e remover áreas de saúde,
  categorias e recursos formativos (com Levels e materiais de apoio). Exige a
  permissão content.manage;
- bp (/api/v1): leitura pública das áreas de saúde e das categorias publicadas.
  A pesquisa pública dos recursos e a inscrição ficam na US_C003.

Organização do módulo (ADR-0007):
- routes.py: endpoints HTTP; validam o pedido e chamam o serviço;
- services.py: regras de negócio e transações;
- schemas.py: formato dos pedidos e das respostas (pydantic).
"""

from flask import Blueprint

bp = Blueprint("content", __name__)
admin_bp = Blueprint("content_admin", __name__)

from app.content import routes  # noqa: E402, F401
