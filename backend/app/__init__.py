"""API REST da Plataforma de Literacia em Saúde para Jovens (ADR-0005, ADR-0007)."""

import os

from flask import Flask
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.routing import IntegerConverter

from app.config import CONFIGS
from app.errors import error_response, register_error_handlers
from app.extensions import csrf, db, login_manager
from app.security.csrf import register_csrf_cookie
from app.validation import reject_nul_in_query

API_PREFIX = "/api/v1"
BIGINT_MAX = 2**63 - 1


class IdConverter(IntegerConverter):
    """<int:...> nos endereços: um id maior do que um bigint é 404, não um erro na base de dados."""

    def __init__(self, url_map, *args, **kwargs):
        kwargs.setdefault("max", BIGINT_MAX)
        super().__init__(url_map, *args, **kwargs)


def create_app(config_name: str | None = None, overrides: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.url_map.converters["int"] = IdConverter
    config_name = config_name or os.environ.get("FLASK_ENV", "production")
    app.config.from_object(CONFIGS[config_name])
    app.config.update(overrides or {})
    if not app.config.get("SECRET_KEY"):
        raise RuntimeError("Defina a variável de ambiente SECRET_KEY.")

    if app.config["TRUSTED_PROXIES"]:
        # Atrás do Nginx: o IP do cliente vem no X-Forwarded-For (limite de tentativas, RNF29).
        proxies = app.config["TRUSTED_PROXIES"]
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=proxies, x_proto=proxies)

    db.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)
    register_error_handlers(app)
    app.before_request(reject_nul_in_query)
    register_csrf_cookie(app)
    _register_login_manager()
    _register_blueprints(app)
    return app


def _register_blueprints(app: Flask) -> None:
    from app import (
        accounts,
        attempts,
        auth,
        content,
        exports,
        health,
        metrics,
        questionnaires,
        stats,
        users,
    )
    from app.enrollments import bp as enrollments_bp

    app.register_blueprint(health.bp, url_prefix=API_PREFIX)
    app.register_blueprint(attempts.bp, url_prefix=API_PREFIX)
    app.register_blueprint(auth.bp, url_prefix=f"{API_PREFIX}/auth")
    app.register_blueprint(users.bp, url_prefix=f"{API_PREFIX}/users")
    app.register_blueprint(exports.bp, url_prefix=f"{API_PREFIX}/users")
    app.register_blueprint(stats.bp, url_prefix=f"{API_PREFIX}/stats")
    app.register_blueprint(content.bp, url_prefix=API_PREFIX)
    app.register_blueprint(enrollments_bp, url_prefix=API_PREFIX)
    app.register_blueprint(metrics.bp, url_prefix=API_PREFIX)
    app.register_blueprint(content.admin_bp, url_prefix=f"{API_PREFIX}/admin")
    app.register_blueprint(accounts.admin_bp, url_prefix=f"{API_PREFIX}/admin")
    app.register_blueprint(questionnaires.bp, url_prefix=API_PREFIX)
    app.register_blueprint(questionnaires.admin_bp, url_prefix=f"{API_PREFIX}/admin")


def _register_login_manager() -> None:
    @login_manager.user_loader
    def load_user(user_id: str):
        from app.auth.services import load_session_user

        return load_session_user(user_id)

    @login_manager.unauthorized_handler
    def unauthorized():
        return error_response(401, "unauthorized", "Inicie sessão para continuar.")
