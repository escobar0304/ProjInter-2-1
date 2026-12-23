"""Pedidos fora do normal: a API responde 404 ou 422, nunca 500."""

import pytest

BIGINT_OVER = str(2**63)


@pytest.fixture
def manager(login_as):
    return login_as("manager")


def test_id_too_big_in_url_is_not_found(manager):
    response = manager.get(f"/api/v1/admin/resources/{BIGINT_OVER}")
    assert response.status_code == 404
    assert response.get_json()["code"] == "not_found"


def test_largest_bigint_id_is_still_a_normal_lookup(manager):
    response = manager.get(f"/api/v1/admin/resources/{2**63 - 1}")
    assert response.status_code == 404


def test_nul_character_in_body_is_rejected(manager):
    response = manager.post(
        "/api/v1/admin/health-areas",
        json={"translations": {"pt": {"title": "Sono\u0000"}}},
        headers=manager.csrf_headers,
    )
    assert response.status_code == 422
    body = response.get_json()
    assert body["code"] == "validation_error"
    assert body["field"] == "translations.pt.title"


def test_nul_character_in_a_list_is_found(manager):
    response = manager.post(
        "/api/v1/admin/health-areas",
        json={"translations": {"pt": {"title": "Sono"}}, "tags": ["ok", "a\u0000"]},
        headers=manager.csrf_headers,
    )
    assert response.status_code == 422
    assert response.get_json()["field"] == "tags.1"


def test_nul_character_in_query_is_rejected(login_as):
    admin = login_as("administrator")
    response = admin.get("/api/v1/admin/users?search=a%00b")
    assert response.status_code == 422
    assert response.get_json()["field"] == "search"


@pytest.mark.parametrize(
    ("url", "status"),
    [
        (f"/api/v1/admin/users?page={2**63}", 422),
        (f"/api/v1/resources?health_area_id={2**63}", 404),
        (f"/api/v1/admin/resources?health_area_id={2**63}", 422),
    ],
)
def test_number_too_big_in_query_is_not_an_error(login_as, url, status):
    response = login_as("administrator").get(url)
    assert response.status_code == status


def test_id_too_big_in_body_is_rejected(manager):
    response = manager.post(
        "/api/v1/admin/resources",
        json={
            "type": "workshop",
            "health_area_id": 2**63,
            "translations": {"pt": {"name": "Recurso"}},
        },
        headers=manager.csrf_headers,
    )
    assert response.status_code == 422
    assert response.get_json()["code"] == "validation_error"
