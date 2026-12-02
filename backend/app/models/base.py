"""Base dos modelos SQLAlchemy.

O database/schema.sql é a fonte de verdade da base de dados (ADR-0001, ADR-0007):
os modelos só mapeiam as tabelas que o schema cria. A aplicação nunca cria nem
altera tabelas (nada de db.create_all()), e o teste tests/test_models_schema.py
confirma que os modelos coincidem com o schema.
"""

from datetime import datetime

from sqlalchemy import DateTime, MetaData
from sqlalchemy.orm import DeclarativeBase, registry


class Base(DeclarativeBase):
    # As datas e horas do schema são timestamptz (com fuso horário).
    registry = registry(
        metadata=MetaData(), type_annotation_map={datetime: DateTime(timezone=True)}
    )
