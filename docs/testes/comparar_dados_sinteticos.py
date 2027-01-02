"""Compara a correção e as métricas do backend com os dados sintéticos da Sprint A (US_C012).

Corre no CI, no job «Dados sintéticos e métricas», depois de database/seed/gerar_dados.py
(US_A016) carregar os dados que o protótipo das métricas usa. Confirma que:

1. grade() (US_C005), aplicada às respostas gravadas, dá a classificação de cada tentativa;
2. os ganhos de cada inscrição (US_C006) são os da primeira consulta de
   docs/metricas/consultas-metricas.sql;
3. as estatísticas por recurso, ano e tipo (US_C006) são as da segunda consulta.

Uso: DATABASE_URL=postgresql://... python docs/testes/comparar_dados_sinteticos.py
"""

import importlib.util
import os
import re
import sys
from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parents[2]
REFERENCE_SQL = ROOT / "docs" / "metricas" / "consultas-metricas.sql"


def _load(name: str, relative: str):
    """Carrega um módulo do backend pelo caminho. As funções testadas só usam a biblioteca-padrão,
    por isso não é preciso instalar o Flask nem criar a aplicação."""
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


grading = _load("grading", "backend/app/attempts/grading.py")
calculations = _load("calculations", "backend/app/metrics/calculations.py")


def _places(value, places: str):
    if value is None:
        return None
    return Decimal(value).quantize(Decimal(places), rounding=ROUND_HALF_UP)


def _reference_queries() -> list[str]:
    sql = re.sub(r"--.*?$", "", REFERENCE_SQL.read_text(encoding="utf-8"), flags=re.MULTILINE)
    return [part.strip() for part in sql.split(";") if part.strip()]


def check_grading(cursor) -> int:
    cursor.execute(
        """
        SELECT q.questionnaire_id, q.id, o.id
        FROM questions AS q
        LEFT JOIN answer_options AS o ON o.question_id = q.id AND o.is_correct
        """
    )
    correct: dict[int, dict[int, int | None]] = defaultdict(dict)
    for questionnaire_id, question_id, option_id in cursor.fetchall():
        correct[questionnaire_id][question_id] = option_id
    cursor.execute("SELECT attempt_id, question_id, answer_option_id FROM attempt_answers")
    answers: dict[int, dict[int, int]] = defaultdict(dict)
    for attempt_id, question_id, option_id in cursor.fetchall():
        answers[attempt_id][question_id] = option_id
    cursor.execute("SELECT id, questionnaire_id, score FROM attempts")
    attempts = cursor.fetchall()
    for attempt_id, questionnaire_id, score in attempts:
        result = grading.grade(correct[questionnaire_id], answers[attempt_id])
        assert result.score == score, (attempt_id, result.score, score)
    return len(attempts)


def check_gains(cursor, query: str) -> int:
    cursor.execute(query)
    columns = [column.name for column in cursor.description]
    rows = [dict(zip(columns, row, strict=True)) for row in cursor.fetchall()]
    for row in rows:
        pre, post = row["pre_score"], row["post_score"]
        assert calculations.absolute_gain(pre, post) == row["absolute_gain"], row
        assert calculations.normalized_gain(pre, post) == _places(
            row["normalized_gain"], "0.0001"
        ), row
    return len(rows)


def check_statistics(cursor, query: str) -> int:
    # As primeiras tentativas, agrupadas como na consulta de referência (ano atual do User).
    cursor.execute(
        """
        SELECT e.training_resource_id, sy.year, q.type, a.score
        FROM attempts AS a
        JOIN questionnaires AS q ON q.id = a.questionnaire_id
        JOIN enrollments AS e ON e.id = a.enrollment_id
        JOIN users AS u ON u.id = e.user_id
        LEFT JOIN school_years AS sy ON sy.id = u.school_year_id
        WHERE a.attempt_number = 1
        """
    )
    groups: dict[tuple, list[Decimal]] = defaultdict(list)
    for resource_id, year, kind, score in cursor.fetchall():
        groups[(resource_id, year, kind)].append(score)
    cursor.execute(query)
    columns = [column.name for column in cursor.description]
    expected_rows = [dict(zip(columns, row, strict=True)) for row in cursor.fetchall()]
    for expected in expected_rows:
        key = (expected["training_resource_id"], expected["school_year"], expected["type"])
        summary = calculations.describe(groups[key])
        assert summary.n == expected["n"], key
        assert summary.mean == _places(expected["mean_score"], "0.01"), key
        assert summary.median == _places(expected["median_score"], "0.01"), key
        assert summary.stddev == _places(expected["sample_stddev"], "0.01"), key
        assert summary.minimum == _places(expected["minimum_score"], "0.01"), key
        assert summary.maximum == _places(expected["maximum_score"], "0.01"), key
    assert len(expected_rows) == len(groups)
    return len(expected_rows)


def main() -> int:
    gains_query, statistics_query = _reference_queries()[:2]
    with psycopg.connect(os.environ["DATABASE_URL"]) as connection, connection.cursor() as cursor:
        attempts = check_grading(cursor)
        enrollments = check_gains(cursor, gains_query)
        groups = check_statistics(cursor, statistics_query)
    if not (attempts and enrollments and groups):
        print("Sem dados sintéticos para comparar.", file=sys.stderr)
        return 1
    print(
        f"Iguais aos dados sintéticos: {attempts} tentativas corrigidas, "
        f"{enrollments} inscrições com ganhos e {groups} grupos de estatísticas."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
