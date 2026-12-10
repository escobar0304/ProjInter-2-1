"""Endpoints de /api/v1/auth. Ver o docstring do módulo."""

from flask import request
from flask_login import current_user, login_required

from app.auth import bp, services
from app.auth.schemas import LoginRequest, session_response
from app.validation import parse_body


@bp.post("/login")
def login():
    """UC07: inicia sessão e devolve o User. A resposta traz o cookie da sessão."""
    payload = parse_body(LoginRequest)
    user = services.log_in(payload.email, payload.password, request.remote_addr or "")
    return session_response(user)


@bp.post("/logout")
def logout():
    """Termina a sessão. Responde 204 mesmo sem sessão iniciada."""
    services.log_out()
    return "", 204


@bp.get("/me")
@login_required
def me():
    """User da sessão, ou 401 se não houver sessão válida."""
    return session_response(current_user)
