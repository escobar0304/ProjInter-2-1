"""Endpoints da gestão das contas. Ver o docstring do módulo."""

from typing import get_args

from flask import request
from flask_login import current_user

from app.accounts import admin_bp, schemas, services
from app.errors import ApiError
from app.security.permissions import permission_required
from app.validation import parse_body

MANAGE = "user.manage"

INVALID_QUERY = (422, "validation_error", "Há dados inválidos no pedido.")


def _choice(name: str, allowed: tuple[str, ...]) -> str | None:
    value = request.args.get(name) or None
    if value is not None and value not in allowed:
        raise ApiError(*INVALID_QUERY, field=name)
    return value


def _page() -> int:
    value = request.args.get("page", "1")
    if not value.isdigit() or int(value) < 1:
        raise ApiError(*INVALID_QUERY, field="page")
    return int(value)


@admin_bp.get("/users")
@permission_required(MANAGE)
def list_users():
    """UC46: lista paginada (20 por página), da conta mais recente para a mais antiga."""
    result = services.list_accounts(
        search=(request.args.get("search") or "").strip()[:100] or None,
        role=_choice("role", get_args(schemas.RoleCode)),
        status=_choice("status", get_args(schemas.AccountStatusCode)),
        page=_page(),
    )
    return result.model_dump(mode="json")


@admin_bp.patch("/users/<int:user_id>")
@permission_required(MANAGE)
def update_user(user_id: int):
    """UC46, UC47: muda o Role, o estado ou a data de nascimento (RF33, RF35, RF48)."""
    payload = parse_body(schemas.AccountUpdate)
    actor = current_user._get_current_object()
    return services.update_account(actor, user_id, payload).model_dump(mode="json")
