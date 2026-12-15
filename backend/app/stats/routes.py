"""Endpoints de /api/v1/stats. Ver o docstring do módulo."""

from app.security.permissions import permission_required
from app.stats import bp, services


@bp.get("/users")
@permission_required("indicator.view")
def users_stats():
    return services.get_user_totals().model_dump(mode="json")


@bp.get("/resources")
@permission_required("indicator.view")
def resources_stats():
    return services.get_resource_stats().model_dump(mode="json")
