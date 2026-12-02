from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.errors import ApiError
from app.extensions import db
from app.health import bp


@bp.get("/health")
def health():
    """GET /api/v1/health: confirma que a API responde e que chega à base de dados."""
    try:
        db.session.execute(text("SELECT 1"))
    except SQLAlchemyError as error:
        raise ApiError(
            503, "database_unavailable", "A base de dados não está disponível."
        ) from error
    return {"status": "ok"}
