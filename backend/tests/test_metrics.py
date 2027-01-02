"""Métricas de aprendizagem (US_C006): GET /users/me/learning e GET /stats/learning.

Os valores esperados estão calculados à mão (ver test_metrics_calculations.py) e são também
comparados com as consultas de referência da Sprint A (docs/metricas/consultas-metricas.sql),
sobre os mesmos dados.
"""

import re
import statistics
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pytest
from sqlalchemy import delete, select, text

from app.extensions import db
from app.metrics import calculations, services
from app.models import (
    AccountStatus,
    Attempt,
    ContentStatus,
    Enrollment,
    HealthArea,
    HealthAreaTranslation,
    Questionnaire,
    ResourceType,
    Role,
    SchoolYear,
    TrainingResource,
    TrainingResourceTranslation,
    User,
)

API = "/api/v1"
REFERENCE_SQL = Path(__file__).resolve().parents[2] / "docs" / "metricas" / "consultas-metricas.sql"

# Recurso «Sono»: (ano, [diagnósticos], [finais]) por User, pela ordem das tentativas.
SLEEP = [
    (9, [40], [85]),
    (9, [80], [60]),
    (9, [100], [90]),
    (10, [40, 70], [80, 90]),  # as repetições não contam para a evolução
    (10, [50], []),  # sem final: sem par nem ganho
    (10, [], []),  # inscrito sem tentativas
    (None, [60], [70]),  # ano não indicado
]
# Recurso «Alimentação», só com os três primeiros Users: grupo demasiado pequeno (RNF45).
FOOD = [(9, [20], [40]), (9, [], []), (9, [], [])]


def _status(code):
    return db.session.scalar(select(ContentStatus.id).where(ContentStatus.code == code))


def _user(index, year):
    year_id = db.session.scalar(select(SchoolYear.id).where(SchoolYear.year == year))
    user = User(
        name=f"Aluno {index}",
        email=f"metricas.{index}@teste.invalid",
        password_hash="x",
        birth_date=date(2010, 1, 1),
        school_year_id=year_id if year else None,
        role_id=db.session.scalar(select(Role.id).where(Role.code == "registered_user")),
        account_status_id=db.session.scalar(
            select(AccountStatus.id).where(AccountStatus.code == "active")
        ),
    )
    db.session.add(user)
    db.session.flush()
    return user


def _resource(area_id, name_pt, name_en=None):
    translations = [TrainingResourceTranslation(language_code="pt", name=name_pt)]
    if name_en:
        translations.append(TrainingResourceTranslation(language_code="en", name=name_en))
    resource = TrainingResource(
        health_area_id=area_id,
        resource_type_id=db.session.scalar(select(ResourceType.id)),
        content_status_id=_status("published"),
        translations=translations,
    )
    db.session.add(resource)
    db.session.flush()
    questionnaires = {}
    for kind in ("diagnostic", "final"):
        questionnaire = Questionnaire(
            training_resource_id=resource.id, type=kind, content_status_id=_status("published")
        )
        db.session.add(questionnaire)
        db.session.flush()
        questionnaires[kind] = questionnaire.id
    return resource.id, questionnaires


def _enroll(user, resource_id, questionnaires, diagnostics, finals):
    enrollment = Enrollment(user_id=user.id, training_resource_id=resource_id)
    db.session.add(enrollment)
    db.session.flush()
    for kind, scores in (("diagnostic", diagnostics), ("final", finals)):
        for number, score in enumerate(scores, start=1):
            db.session.add(
                Attempt(
                    enrollment_id=enrollment.id,
                    questionnaire_id=questionnaires[kind],
                    training_resource_id=resource_id,
                    school_year_id=user.school_year_id,
                    attempt_number=number,
                    score=Decimal(score),
                )
            )
    return enrollment.id


@pytest.fixture
def cohort(app):
    with app.app_context():
        area = HealthArea(
            content_status_id=_status("published"),
            translations=[HealthAreaTranslation(language_code="pt", title="Bem-estar")],
        )
        db.session.add(area)
        db.session.flush()
        sleep, sleep_questionnaires = _resource(area.id, "Sono", "Sleep")
        food, food_questionnaires = _resource(area.id, "Alimentação")
        users = [_user(index, year) for index, (year, _, _) in enumerate(SLEEP, start=1)]
        for user, (_, diagnostics, finals) in zip(users, SLEEP, strict=True):
            _enroll(user, sleep, sleep_questionnaires, diagnostics, finals)
        for user, (_, diagnostics, finals) in zip(users, FOOD, strict=False):
            _enroll(user, food, food_questionnaires, diagnostics, finals)
        db.session.commit()
        data = {
            "area": area.id,
            "sleep": sleep,
            "food": food,
            "users": [user.id for user in users],
        }
    yield data
    with app.app_context():
        resources = [data["sleep"], data["food"]]
        db.session.execute(delete(Attempt).where(Attempt.training_resource_id.in_(resources)))
        db.session.execute(delete(Enrollment).where(Enrollment.training_resource_id.in_(resources)))
        db.session.execute(delete(TrainingResource).where(TrainingResource.id.in_(resources)))
        db.session.execute(delete(HealthArea).where(HealthArea.id == data["area"]))
        db.session.execute(delete(User).where(User.id.in_(data["users"])))
        db.session.commit()


def _groups(client, **params):
    response = client.get(f"{API}/stats/learning", query_string=params)
    assert response.status_code == 200, response.get_json()
    return response.get_json()


def _summary(n, mean, median, stddev, minimum, maximum):
    return {
        "n": n,
        "mean": mean,
        "median": median,
        "stddev": stddev,
        "minimum": minimum,
        "maximum": maximum,
    }


# --- GET /users/me/learning ---------------------------------------------------------------


def test_my_learning_requires_a_session(client):
    assert client.get(f"{API}/users/me/learning").status_code == 401


def test_my_learning_uses_the_first_attempts(app, login_as, cohort):
    client = login_as()
    user_id = client.get(f"{API}/auth/me").get_json()["user"]["id"]
    with app.app_context():
        questionnaires = dict(
            db.session.execute(
                select(Questionnaire.type, Questionnaire.id).where(
                    Questionnaire.training_resource_id == cohort["sleep"]
                )
            ).all()
        )
        user = db.session.get(User, user_id)
        _enroll(user, cohort["sleep"], questionnaires, [40, 70], [80, 90])
        _enroll(user, cohort["food"], {}, [], [])
        db.session.commit()

    items = client.get(f"{API}/users/me/learning?lang=en").get_json()
    assert [item["training_resource_id"] for item in items] == [cohort["food"], cohort["sleep"]]
    food, sleep = items
    assert sleep["resource_name"] == "Sleep"
    assert (sleep["pre_score"], sleep["post_score"]) == ("40.00", "80.00")
    assert (sleep["absolute_gain"], sleep["normalized_gain"]) == ("40.00", "0.6667")
    # Sem tradução em inglês, o nome vem em português; sem tentativas, sem valores.
    assert food["resource_name"] == "Alimentação"
    assert food["status"] == "not_started"
    assert [food[key] for key in ("pre_score", "post_score", "absolute_gain")] == [None] * 3
    assert food["normalized_gain"] is None
    with app.app_context():
        db.session.execute(delete(Enrollment).where(Enrollment.user_id == user_id))
        db.session.commit()


def test_my_learning_only_shows_my_enrollments(login_as, cohort):
    assert login_as().get(f"{API}/users/me/learning").get_json() == []


# --- GET /stats/learning ------------------------------------------------------------------


def test_stats_require_indicator_view(client, login_as):
    assert client.get(f"{API}/stats/learning").status_code == 401
    assert login_as("registered_user").get(f"{API}/stats/learning").status_code == 403


@pytest.mark.parametrize("role", ["manager", "administrator"])
def test_stats_by_resource(login_as, cohort, role):
    result = _groups(login_as(role), health_area_id=cohort["area"])
    assert (result["group_by"], result["min_users"]) == ("resource", 5)
    sleep, food = result["groups"]
    assert sleep["key"] == {"id": cohort["sleep"], "name": "Sono", "year": None}
    assert (sleep["enrollments"], sleep["users"], sleep["suppressed"]) == (7, 7, False)
    assert (sleep["complete_pairs"], sleep["normalized_gains"]) == (5, 4)
    assert sleep["pre"] == _summary(6, "61.67", "55.00", "24.01", "40.00", "100.00")
    assert sleep["post"] == _summary(5, "77.00", "80.00", "12.04", "60.00", "90.00")
    assert sleep["absolute_gain"] == _summary(5, "13.00", "10.00", "29.07", "-20.00", "45.00")
    assert sleep["normalized_gain"] == _summary(
        4, "0.1667", "0.4584", "0.8080", "-1.0000", "0.7500"
    )
    # Três Users: só as contagens (RNF45).
    assert (food["enrollments"], food["users"], food["complete_pairs"]) == (3, 3, 1)
    assert food["suppressed"] is True
    assert [food[key] for key in ("pre", "post", "absolute_gain", "normalized_gain")] == [None] * 4


def test_stats_by_health_area(login_as, cohort):
    (area,) = _groups(login_as("manager"), group_by="health_area", health_area_id=cohort["area"])[
        "groups"
    ]
    assert area["key"] == {"id": cohort["area"], "name": "Bem-estar", "year": None}
    # Cada inscrição tem o mesmo peso: um User em dois recursos conta duas vezes.
    assert (area["enrollments"], area["users"], area["complete_pairs"]) == (10, 7, 6)
    assert area["pre"]["n"] == 7 and area["pre"]["minimum"] == "20.00"


def test_stats_by_school_year(login_as, cohort):
    groups = _groups(login_as("manager"), group_by="school_year", health_area_id=cohort["area"])
    years = [(g["key"]["year"], g["enrollments"], g["users"]) for g in groups["groups"]]
    # Inscrito sem tentativas conta no ano atual; o ano não indicado fica no fim.
    assert years == [(9, 6, 3), (10, 3, 3), (None, 1, 1)]
    assert all(group["suppressed"] for group in groups["groups"])


def test_stats_filters(login_as, cohort):
    client = login_as("manager")
    (only,) = _groups(client, training_resource_id=cohort["sleep"])["groups"]
    assert only["key"]["id"] == cohort["sleep"]
    (year,) = _groups(client, training_resource_id=cohort["sleep"], school_year=10)["groups"]
    assert (year["enrollments"], year["complete_pairs"]) == (3, 1)
    assert _groups(client, training_resource_id=cohort["sleep"], school_year=12)["groups"] == []


@pytest.mark.parametrize(
    "query", ["group_by=user", "school_year=13", "health_area_id=0", "training_resource_id=x"]
)
def test_stats_reject_invalid_filters(login_as, query):
    response = login_as("manager").get(f"{API}/stats/learning?{query}")
    assert response.status_code == 422


# --- Comparação com a Sprint A ------------------------------------------------------------


def _reference_queries():
    sql = re.sub(r"--.*?$", "", REFERENCE_SQL.read_text(encoding="utf-8"), flags=re.MULTILINE)
    return [part.strip() for part in sql.split(";") if part.strip()]


def _places(value, places):
    if value is None:
        return None
    return Decimal(value).quantize(Decimal(places), rounding=ROUND_HALF_UP)


def test_same_values_as_the_sprint_a_reference_queries(app, cohort):
    gains_sql, statistics_sql = _reference_queries()[:2]
    resources = {cohort["sleep"], cohort["food"]}
    with app.app_context():
        reference = {
            row.enrollment_id: row
            for row in db.session.execute(text(gains_sql))
            if row.training_resource_id in resources
        }
        rows = [row for row in services._rows() if row.resource_id in resources]
        assert set(reference) == {row.enrollment_id for row in rows}
        for row in rows:
            expected = reference[row.enrollment_id]
            assert (row.pre, row.post) == (expected.pre_score, expected.post_score)
            assert calculations.absolute_gain(row.pre, row.post) == expected.absolute_gain
            assert calculations.normalized_gain(row.pre, row.post) == _places(
                expected.normalized_gain, "0.0001"
            )

        compared = 0
        for expected in db.session.execute(text(statistics_sql)):
            if expected.training_resource_id not in resources:
                continue
            attribute = "pre" if expected.type == "diagnostic" else "post"
            values = [
                getattr(row, attribute)
                for row in rows
                if row.resource_id == expected.training_resource_id
                and row.school_year == expected.school_year
                and getattr(row, attribute) is not None
            ]
            summary = calculations.describe(values)
            assert summary.n == expected.n
            assert summary.mean == _places(expected.mean_score, "0.01")
            assert summary.median == _places(expected.median_score, "0.01")
            assert summary.stddev == _places(expected.sample_stddev, "0.01")
            assert (summary.minimum, summary.maximum) == (
                _places(expected.minimum_score, "0.01"),
                _places(expected.maximum_score, "0.01"),
            )
            compared += 1
        # Sono: diagnóstico e final nos anos 9, 10 e não indicado; Alimentação: ano 9.
        assert compared == 8
        # O desvio-padrão amostral confere com o da biblioteca-padrão do Python.
        assert calculations.describe([Decimal(40), Decimal(80), Decimal(100)]).stddev == _places(
            statistics.stdev([40, 80, 100]), "0.01"
        )
