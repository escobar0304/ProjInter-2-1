"""Erros da API num formato JSON comum (ADR-0005): código, mensagem e campo em causa.

Os detalhes técnicos ficam só no log do servidor; o utilizador vê uma mensagem clara.
"""

from flask import Flask, jsonify
from flask_wtf.csrf import CSRFError
from pydantic import ValidationError
from sqlalchemy.exc import DataError
from werkzeug.exceptions import HTTPException


class ApiError(Exception):
    """Erro de negócio devolvido ao frontend.

    Exemplo: raise ApiError(409, "email_in_use", "Este email já está registado.", field="email")
    """

    def __init__(
        self,
        status: int,
        code: str,
        message: str,
        field: str | None = None,
        headers: dict[str, str] | None = None,
    ):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.field = field
        self.headers = headers or {}


def error_response(status: int, code: str, message: str, field: str | None = None):
    return jsonify({"code": code, "message": message, "field": field}), status


HTTP_MESSAGES = {
    400: ("bad_request", "O pedido não é válido."),
    401: ("unauthorized", "Inicie sessão para continuar."),
    403: ("forbidden", "Não tem permissão para esta ação."),
    404: ("not_found", "O recurso pedido não existe."),
    405: ("method_not_allowed", "Este método não é permitido neste endereço."),
    409: ("conflict", "O pedido entra em conflito com os dados existentes."),
    413: ("payload_too_large", "O pedido é demasiado grande."),
    429: ("too_many_requests", "Demasiados pedidos. Tente novamente mais tarde."),
}


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(ApiError)
    def handle_api_error(error: ApiError):
        body, status = error_response(error.status, error.code, error.message, error.field)
        return body, status, error.headers

    @app.errorhandler(ValidationError)
    def handle_validation_error(error: ValidationError):
        first = error.errors()[0]
        field = ".".join(str(part) for part in first["loc"]) or None
        return error_response(422, "validation_error", "Há dados inválidos no pedido.", field)

    @app.errorhandler(DataError)
    def handle_data_error(error: DataError):
        # Um valor que a base de dados não aceita (ex.: um número maior do que um bigint).
        from app.extensions import db

        db.session.rollback()
        app.logger.warning("Valor recusado pela base de dados: %s", error.orig)
        return error_response(422, "validation_error", "Há dados inválidos no pedido.")

    @app.errorhandler(CSRFError)
    def handle_csrf_error(error: CSRFError):
        return error_response(
            400, "csrf_invalid", "A sessão expirou. Atualize a página e tente novamente."
        )

    @app.errorhandler(HTTPException)
    def handle_http_exception(error: HTTPException):
        status = error.code or 500
        code, message = HTTP_MESSAGES.get(
            status, ("http_error", "Não foi possível tratar o pedido.")
        )
        return error_response(status, code, message)

    @app.errorhandler(Exception)
    def handle_unexpected_error(error: Exception):
        app.logger.exception("Erro inesperado")
        return error_response(500, "internal_error", "Ocorreu um erro inesperado. Tente novamente.")
