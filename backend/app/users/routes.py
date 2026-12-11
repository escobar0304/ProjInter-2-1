"""Endpoints de /api/v1/users. Ver o docstring do módulo."""

from flask_login import current_user, login_required

from app.users import bp, services
from app.users.schemas import ProfileUpdate
from app.validation import parse_body


@bp.get("/me")
@login_required
def get_me():
    """Dados pessoais do User da sessão."""
    return services.get_profile(current_user._get_current_object()).model_dump(mode="json")


@bp.patch("/me")
@login_required
def update_me():
    """Altera os dados pessoais do User da sessão; devolve o perfil atualizado."""
    changes = parse_body(ProfileUpdate)
    return services.update_profile(current_user._get_current_object(), changes).model_dump(
        mode="json"
    )
