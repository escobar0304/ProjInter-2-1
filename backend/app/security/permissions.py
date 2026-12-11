"""Permissões verificadas na API em todos os pedidos (RNF24, ADR-0003).

Uso numa rota:

    @bp.get("/users")
    @permission_required("indicator.view")
    def users_stats():
        ...

Sem sessão, a resposta é 401; com sessão, mas sem a permissão no Role do User, é 403.
As permissões de cada Role estão na tabela role_permissions (database/schema.sql).
"""

from collections.abc import Callable
from functools import wraps

from flask import abort
from flask_login import current_user, login_required


def has_permission(user, code: str) -> bool:
    return any(permission.code == code for permission in user.role.permissions)


def permission_required(code: str) -> Callable:
    def decorator(view: Callable) -> Callable:
        @wraps(view)
        @login_required
        def wrapper(*args, **kwargs):
            if not has_permission(current_user, code):
                abort(403)
            return view(*args, **kwargs)

        return wrapper

    return decorator
