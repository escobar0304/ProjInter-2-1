"""Catálogo público, inscrições e acesso à formação (US_C003)."""

from flask import Blueprint

bp = Blueprint("enrollments", __name__)

from app.enrollments import routes  # noqa: E402, F401
