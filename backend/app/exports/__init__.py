"""Exportação dos resultados do próprio User em CSV (US_C014; RF44, RF46).

User Story: US_C014 (Diogo Escobar).

Organização do módulo (ADR-0007):
- routes.py: GET /api/v1/users/me/results.csv;
- services.py: as linhas do CSV (uma por resposta) e a proteção contra fórmulas.
"""

from flask import Blueprint

bp = Blueprint("exports", __name__)

from app.exports import routes  # noqa: E402, F401
