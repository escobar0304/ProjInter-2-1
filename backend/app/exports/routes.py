"""Endpoints da exportação. Ver o docstring do módulo."""

from flask import Response
from flask_login import current_user, login_required

from app.exports import bp, services


@bp.get("/me/results.csv")
@login_required
def my_results_csv():
    """RF44, RF46: as minhas tentativas e respostas, uma linha por resposta."""
    user = current_user._get_current_object()
    body, filename = services.results_csv(user)
    return Response(
        body,
        mimetype="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            # Dados pessoais: o browser e os proxies não guardam cópias.
            "Cache-Control": "no-store",
        },
    )
