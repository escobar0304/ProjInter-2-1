"""Endpoints de /api/v1/stats. Ver o docstring do módulo."""

from app.security.permissions import permission_required
from app.stats import bp, services


@bp.get("/resources")
@permission_required("indicator.view")
def resources_stats():
    return services.get_resource_stats().model_dump(mode="json")
