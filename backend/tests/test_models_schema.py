"""Os modelos SQLAlchemy têm de coincidir com as tabelas do database/schema.sql (ADR-0007)."""

import pytest
from sqlalchemy import inspect

from app.extensions import db
from app.models import Base

TABLES = sorted(Base.metadata.tables)


@pytest.mark.parametrize("table_name", TABLES)
def test_model_matches_schema(app, table_name):
    with app.app_context():
        inspector = inspect(db.engine)
        assert inspector.has_table(table_name), f"{table_name} não existe no schema.sql"

        db_columns = {column["name"]: column for column in inspector.get_columns(table_name)}
        model_table = Base.metadata.tables[table_name]

        assert set(model_table.columns.keys()) == set(db_columns), "colunas diferentes"
        for column in model_table.columns:
            db_column = db_columns[column.name]
            assert column.nullable == db_column["nullable"], f"{column.name}: obrigatoriedade"
            assert type(column.type)._type_affinity is type(db_column["type"])._type_affinity, (
                f"{column.name}: tipo {column.type} no modelo, {db_column['type']} no schema"
            )

        db_pk = inspector.get_pk_constraint(table_name)["constrained_columns"]
        assert sorted(column.name for column in model_table.primary_key) == sorted(db_pk)


def test_every_table_is_mapped(app):
    """Uma tabela nova no schema.sql obriga a criar o modelo correspondente."""
    with app.app_context():
        assert set(inspect(db.engine).get_table_names()) == set(Base.metadata.tables)
