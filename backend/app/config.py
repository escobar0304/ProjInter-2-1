"""Configuração da API, lida das variáveis de ambiente."""

import os
import secrets
from datetime import timedelta


class Config:
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "postgresql+psycopg://postgres:postgres@localhost:5432/plataforma"
    )
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
    SECRET_KEY = os.environ.get("SECRET_KEY")

    # Sessão em cookie (ADR-0003): inacessível ao JavaScript e só enviada pelo próprio site.
    SESSION_COOKIE_NAME = "session"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = True
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_SECURE = True
    # A sessão expira depois de 30 minutos sem pedidos (RNF33); cada pedido renova o prazo.
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=30)

    # Número de proxies à frente da API (o Nginx no Docker). Com 0, o X-Forwarded-For é ignorado.
    TRUSTED_PROXIES = int(os.environ.get("TRUSTED_PROXIES", "0"))

    # CSRF (ADR-0003): o frontend lê o cookie csrf_token e devolve-o no cabeçalho X-CSRFToken.
    WTF_CSRF_TIME_LIMIT = None
    CSRF_COOKIE_NAME = "csrf_token"

    JSON_SORT_KEYS = False

    # Endereço do site, para os links dos emails (verificação, consentimento, recuperação).
    PUBLIC_URL = os.environ.get("PUBLIC_URL", "http://localhost:8080")

    # O volume privado é partilhado com o Nginx no Docker (ADR-0004).
    UPLOADS_ROOT = os.environ.get("UPLOADS_ROOT", "/srv/uploads")
    UPLOADS_ACCEL_REDIRECT = os.environ.get("UPLOADS_ACCEL_REDIRECT", "false").lower() == "true"

    # Emails (US_C019). Sem SMTP_HOST, os emails só são escritos no log (app/email.py).
    # As credenciais vêm sempre do ambiente (.env), nunca do repositório.
    SMTP_HOST = os.environ.get("SMTP_HOST", "")
    SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
    SMTP_STARTTLS = os.environ.get("SMTP_STARTTLS", "true").lower() == "true"
    SMTP_USERNAME = os.environ.get("SMTP_USERNAME", "")
    SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "")
    MAIL_FROM = os.environ.get("MAIL_FROM", "Literacia em Saúde <nao-responder@literacia.invalid>")


class DevelopmentConfig(Config):
    # Em desenvolvimento não há HTTPS.
    SESSION_COOKIE_SECURE = False
    REMEMBER_COOKIE_SECURE = False
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)


class TestingConfig(DevelopmentConfig):
    TESTING = True
    # Os testes leem os links no log: nunca enviam emails, mesmo com SMTP_HOST no ambiente.
    SMTP_HOST = ""
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "TEST_DATABASE_URL", "postgresql+psycopg://postgres:postgres@localhost:5432/plataforma_test"
    )


class ProductionConfig(Config):
    pass


CONFIGS = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
