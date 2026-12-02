"""API REST da Plataforma de Literacia em Saúde para Jovens (ADR-0005, ADR-0007)."""

import os

from flask import Flask

from app.config import CONFIGS
from app.errors import error_response, register_error_handlers
from app.extensions import csrf, db, login_manager
from app.security.csrf import register_csrf_cookie

API_PREFIX = "/api/v1"


def create_app(config_name: str | None = None, overrides: dict | None = None) -> Flask:
    app = Flask(__name__)
    config_name = config_name or os.environ.get("FLASK_ENV", "production")
    app.config.from_object(CONFIGS[config_name])
    app.config.update(overrides or {})
    if not app.config.get("SECRET_KEY"):
        raise RuntimeError("Defina a variável de ambiente SECRET_KEY.")

    db.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)
    register_error_handlers(app)
    register_csrf_cookie(app)
    _register_login_manager()
    _register_blueprints(app)
    return app


def _register_blueprints(app: Flask) -> None:
    from app import auth, health, stats, users

    app.register_blueprint(health.bp, url_prefix=API_PREFIX)
    app.register_blueprint(auth.bp, url_prefix=f"{API_PREFIX}/auth")
    app.register_blueprint(users.bp, url_prefix=f"{API_PREFIX}/users")
    app.register_blueprint(stats.bp, url_prefix=f"{API_PREFIX}/stats")


def _register_login_manager() -> None:
    @login_manager.user_loader
    def load_user(user_id: str):
        # Implementado na US_B011: carregar o User e confirmar que a conta está ativa (ADR-0003).
        return None

    @login_manager.unauthorized_handler
    def unauthorized():
        return error_response(401, "unauthorized", "Inicie sessão para continuar.")
