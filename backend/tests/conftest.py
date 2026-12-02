"""Fixtures dos testes.

Os testes usam uma base de dados PostgreSQL própria (TEST_DATABASE_URL), que é
apagada e criada de novo a partir do database/schema.sql no início da sessão.
"""

import os
from pathlib import Path

import psycopg
import pytest
from sqlalchemy.engine import make_url

from app import create_app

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
    return create_app("testing", {"SQLALCHEMY_DATABASE_URI": TEST_DATABASE_URL})


@pytest.fixture
def client(app):
    return app.test_client()
