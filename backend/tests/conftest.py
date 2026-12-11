"""Fixtures dos testes.

Os testes usam uma base de dados PostgreSQL própria (TEST_DATABASE_URL), que é
apagada e criada de novo a partir do database/schema.sql no início da sessão.
"""

import os
from datetime import date
from pathlib import Path

import psycopg
import pytest
from sqlalchemy import delete, select
from sqlalchemy.engine import make_url

from app import create_app
from app.extensions import db
from app.models import AccountStatus, AuditEvent, Role, User
from app.security.passwords import hash_password

SCHEMA = Path(__file__).resolve().parents[2] / "database" / "schema.sql"
TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://postgres:postgres@localhost:5432/plataforma_test"
)


def _libpq_url(url: str) -> str:
    """postgresql+psycopg://... → postgresql://... (formato do psycopg)."""
    return make_url(url).set(drivername="postgresql").render_as_string(hide_password=False)


@pytest.fixture(scope="session", autouse=True)
def database():
    with psycopg.connect(_libpq_url(TEST_DATABASE_URL), autocommit=True) as conn:
        conn.execute("DROP SCHEMA IF EXISTS public CASCADE")
        conn.execute("CREATE SCHEMA public")
        conn.execute(SCHEMA.read_text(encoding="utf-8"))
    yield


@pytest.fixture
def app():
    app = create_app("testing", {"SQLALCHEMY_DATABASE_URI": TEST_DATABASE_URL})
    yield app
    # Cada teste cria uma aplicação com o seu pool de ligações: fecha-o logo, para não
    # chegar ao limite de ligações do PostgreSQL (max_connections) com muitos testes.
    with app.app_context():
        db.engine.dispose()


@pytest.fixture
def client(app):
    return app.test_client()


TEST_PASSWORD = "Literacia2026"


@pytest.fixture
def login_as(app):
    """Cliente de testes com sessão iniciada por um User ativo com o Role indicado.

    Exemplo:

        def test_manager_ve_indicadores(login_as):
            client = login_as("manager")
            assert client.get("/api/v1/stats/users").status_code == 200

    O pedido de início de sessão passa pela API (POST /api/v1/auth/login), com o token CSRF.
    O cliente devolvido tem o cabeçalho X-CSRFToken em client.csrf_headers, para os
    pedidos que alteram dados. Os Users criados são apagados no fim do teste.
    """
    password_hash = hash_password(TEST_PASSWORD)
    created: list[int] = []

    def login(role: str = "registered_user", email: str | None = None):
        email = email or f"{role}.{len(created)}@teste.invalid"
        with app.app_context():
            user = User(
                name=f"Teste {role}",
                email=email,
                password_hash=password_hash,
                birth_date=date(2008, 5, 1),
                role_id=db.session.scalar(select(Role.id).where(Role.code == role)),
                account_status_id=db.session.scalar(
                    select(AccountStatus.id).where(AccountStatus.code == "active")
                ),
            )
            db.session.add(user)
            db.session.commit()
            created.append(user.id)

        client = app.test_client()
        client.get("/api/v1/health")
        client.csrf_headers = {"X-CSRFToken": client.get_cookie("csrf_token").value}
        response = client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": TEST_PASSWORD},
            headers=client.csrf_headers,
        )
        assert response.status_code == 200, response.get_json()
        # O início de sessão começa uma sessão nova, com um token CSRF novo (RNF33).
        client.csrf_headers = {"X-CSRFToken": client.get_cookie("csrf_token").value}
        return client

    yield login

    with app.app_context():
        db.session.execute(delete(AuditEvent).where(AuditEvent.target_id.in_(created)))
        db.session.execute(delete(User).where(User.id.in_(created)))
        db.session.commit()
