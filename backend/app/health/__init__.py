"""Estado da API, usado pelo frontend (rodapé) e pelo Docker (healthcheck)."""

from flask import Blueprint

bp = Blueprint("health", __name__)

from app.health import routes  # noqa: E402, F401
