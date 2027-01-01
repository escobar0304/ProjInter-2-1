"""Endpoints de /api/v1/auth. Ver o docstring do módulo."""

from flask import request
from flask_login import current_user, login_required

from app.auth import bp, consent, recovery, services
from app.auth.schemas import (
    ConsentDecisionRequest,
    LoginRequest,
    MessageResponse,
    PasswordResetConfirm,
    PasswordResetRequest,
    RegisterRequest,
    TokenRequest,
    VerifyEmailRequest,
    VerifyEmailResponse,
    session_response,
)
from app.validation import parse_body


@bp.post("/register")
def register():
    """UC01 a UC03: cria a conta em pending_verification e envia os emails."""
    payload = parse_body(RegisterRequest)
    return services.register(payload).model_dump(), 201


@bp.post("/verify-email")
def verify_email():
    """UC04: confirma o email com o token do link e devolve o novo estado da conta."""
    payload = parse_body(VerifyEmailRequest)
    status = services.verify_email(payload.token)
    return VerifyEmailResponse(account_status=status).model_dump()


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


# --- Consentimento parental (US_C019) ------------------------------------------------
# O Guardian não tem conta (D11): estes pedidos não precisam de sessão, só do token do link.


@bp.post("/consent/lookup")
def consent_lookup():
    """UC05: o pedido de consentimento, com o texto legal e o estado."""
    payload = parse_body(TokenRequest)
    return consent.details(payload.token).model_dump(mode="json")


@bp.post("/consent/decide")
def consent_decide():
    """UC05: aceitar ou recusar o pedido (uma só vez)."""
    payload = parse_body(ConsentDecisionRequest)
    result = consent.decide(payload.token, payload.decision == "accept")
    return result.model_dump(mode="json")


@bp.post("/consent/revocation/lookup")
def consent_revocation_lookup():
    """UC06: a autorização que o Guardian pode retirar."""
    payload = parse_body(TokenRequest)
    return consent.revocation_details(payload.token).model_dump(mode="json")


@bp.post("/consent/revoke")
def consent_revoke():
    """UC06, RF45: retira a autorização e suspende a conta do Minor."""
    payload = parse_body(TokenRequest)
    return consent.revoke(payload.token).model_dump(mode="json")


@bp.post("/consent/erase")
def consent_erase():
    """RF49: depois de revogar, o Guardian pede a eliminação imediata dos dados do Minor."""
    payload = parse_body(TokenRequest)
    consent.erase(payload.token)
    return "", 204


# --- Recuperação da palavra-passe (US_C019) -------------------------------------------


@bp.post("/password-reset")
def password_reset():
    """UC08: envia o link, se a conta existir. A resposta é sempre a mesma (RNF32)."""
    payload = parse_body(PasswordResetRequest)
    message = recovery.request_reset(payload.email, request.remote_addr or "")
    return MessageResponse(message=message).model_dump(), 202


@bp.post("/password-reset/confirm")
def password_reset_confirm():
    """UC08: define a palavra-passe nova e termina as outras sessões."""
    payload = parse_body(PasswordResetConfirm)
    recovery.reset_password(payload.token, payload.password)
    return "", 204
