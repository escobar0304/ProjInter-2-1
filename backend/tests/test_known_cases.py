"""Casos conhecidos da correção e das métricas (US_C012).

Os casos estão em docs/testes/casos-correcao-metricas.md, cada um com o valor esperado e de
onde vem. Este teste lê as tabelas desse ficheiro e cria um teste por linha, para o documento
e os testes não se desencontrarem.
"""

from decimal import Decimal
from pathlib import Path

import pytest

from app.attempts.grading import grade
from app.metrics.calculations import absolute_gain, describe, normalized_gain

CASES = Path(__file__).resolve().parents[2] / "docs" / "testes" / "casos-correcao-metricas.md"
NO_VALUE = "—"


def _tables() -> dict[str, list[dict[str, str]]]:
    """As tabelas do documento, indexadas pelo cabeçalho da segunda coluna."""
    tables: dict[str, list[dict[str, str]]] = {}
    header: list[str] | None = None
    for line in CASES.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            header = None
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if header is None:
            header = cells
            if header[0] == "Caso":
                tables[header[1]] = []
        elif set(line) <= set("|-: "):
            continue
        elif header[0] == "Caso":
            tables[header[1]].append(dict(zip(header, cells, strict=True)))
    return tables


TABLES = _tables()


def _number(text: str) -> Decimal | None:
    """«−12,50» → Decimal('-12.50'); «—» → None."""
    if text == NO_VALUE:
        return None
    return Decimal(text.replace("−", "-").replace(",", "."))


def _cases(column: str):
    rows = TABLES[column]
    return pytest.mark.parametrize("case", rows, ids=[row["Caso"] for row in rows])


def test_every_table_has_cases():
    assert {column: len(rows) > 0 for column, rows in TABLES.items()} == {
        "Perguntas": True,
        "Pré": True,
        "Valores": True,
    }
    names = [row["Caso"] for rows in TABLES.values() for row in rows]
    assert len(names) == len(set(names)), "há casos com o mesmo nome"
    assert all(row["De onde vem"] for rows in TABLES.values() for row in rows)


@_cases("Perguntas")
def test_grading(case):
    total, right, blank = (int(case[key]) for key in ("Perguntas", "Certas", "Sem resposta"))
    # A opção correta da pergunta n é n; a errada, −n. As últimas ficam sem resposta.
    correct_options = {n: n for n in range(1, total + 1)}
    answers = {n: n if n <= right else -n for n in range(1, total - blank + 1)}
    result = grade(correct_options, answers)
    assert (result.correct, result.total) == (right, total)
    assert result.score == _number(case["Classificação"])


@_cases("Pré")
def test_gains(case):
    pre, post = _number(case["Pré"]), _number(case["Pós"])
    assert absolute_gain(pre, post) == _number(case["Ganho absoluto"])
    assert normalized_gain(pre, post) == _number(case["Ganho normalizado"])


@_cases("Valores")
def test_statistics(case):
    values = [_number(value) for value in case["Valores"].split(";") if value.strip()]
    places = Decimal(1).scaleb(-int(case["Casas"]))
    summary = describe(values, places)
    assert summary.n == int(case["n"])
    assert summary.mean == _number(case["Média"])
    assert summary.median == _number(case["Mediana"])
    assert summary.stddev == _number(case["Desvio-padrão"])
    assert summary.minimum == _number(case["Mínimo"])
    assert summary.maximum == _number(case["Máximo"])
