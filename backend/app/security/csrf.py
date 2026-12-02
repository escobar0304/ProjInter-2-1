"""Cookie com o token CSRF para o frontend (ADR-0003).

O frontend lê o cookie csrf_token e envia-o no cabeçalho X-CSRFToken nos pedidos
que alteram dados (POST, PUT, PATCH, DELETE). O Flask-WTF valida-o.
"""

from flask import Flask, Response, current_app
from flask_wtf.csrf import generate_csrf


def register_csrf_cookie(app: Flask) -> None:
    @app.after_request
    def set_csrf_cookie(response: Response) -> Response:
        response.set_cookie(
            current_app.config["CSRF_COOKIE_NAME"],
            generate_csrf(),
            secure=current_app.config["SESSION_COOKIE_SECURE"],
            samesite="Lax",
            httponly=False,  # o frontend precisa de o ler
        )
        return response
