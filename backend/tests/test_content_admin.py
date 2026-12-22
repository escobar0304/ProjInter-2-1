"""Backoffice dos conteúdos (US_C001): áreas de saúde, categorias, recursos, Levels e
materiais de apoio, com autorização, validação, estados, remoção e leitura pública."""

import pytest
from sqlalchemy import delete, select

from app.extensions import db
from app.models import (
    AuditEvent,
    Category,
    ContentStatus,
    Enrollment,
    HealthArea,
    Publication,
    TrainingResource,
    TrainingResourceTranslation,
    User,
)

ADMIN = "/api/v1/admin"


@pytest.fixture
def cleanup(app):
    """Guarda os ids criados em cada teste e apaga-os no fim (a BD de testes é partilhada)."""
    created: dict[str, list[int]] = {
        "enrollments": [],
        "publications": [],
        "resources": [],
        "areas": [],
        "categories": [],
    }
    yield created
    with app.app_context():
        db.session.execute(delete(Enrollment).where(Enrollment.id.in_(created["enrollments"])))
        db.session.execute(delete(Publication).where(Publication.id.in_(created["publications"])))
        db.session.execute(
            delete(TrainingResource).where(
                (TrainingResource.id.in_(created["resources"]))
                | (TrainingResource.health_area_id.in_(created["areas"]))
            )
        )
        db.session.execute(delete(HealthArea).where(HealthArea.id.in_(created["areas"])))
        db.session.execute(delete(Category).where(Category.id.in_(created["categories"])))
        db.session.commit()


@pytest.fixture
def manager(login_as):
    return login_as("manager")


def _area(client, cleanup, status="draft", **extra):
    body = {"status": status, "translations": {"pt": {"title": "Sono"}}, **extra}
    response = client.post(f"{ADMIN}/health-areas", json=body, headers=client.csrf_headers)
    assert response.status_code == 201, response.get_json()
    cleanup["areas"].append(response.get_json()["id"])
    return response.get_json()


def _resource(client, cleanup, area_id, status="draft", name="Dormir bem"):
    body = {
        "health_area_id": area_id,
        "type": "workshop",
        "status": status,
        "translations": {"pt": {"name": name, "description": "Hábitos de sono"}},
    }
    response = client.post(f"{ADMIN}/resources", json=body, headers=client.csrf_headers)
    assert response.status_code == 201, response.get_json()
    cleanup["resources"].append(response.get_json()["id"])
    return response.get_json()


def _enroll(app, cleanup, resource_id):
    with app.app_context():
        user_id = db.session.scalar(select(User.id).order_by(User.id.desc()))
        enrollment = Enrollment(user_id=user_id, training_resource_id=resource_id)
        db.session.add(enrollment)
        db.session.commit()
        cleanup["enrollments"].append(enrollment.id)


# --- Autorização -----------------------------------------------------------------------


@pytest.mark.parametrize(
    "path", ["/health-areas", "/categories", "/categories/1", "/resources", "/resources/1"]
)
def test_backoffice_requires_session(client, path):
    assert client.get(f"{ADMIN}{path}").status_code == 401


def test_registered_user_cannot_manage_content(login_as):
    client = login_as("registered_user")
    assert client.get(f"{ADMIN}/resources").status_code == 403
    response = client.post(
        f"{ADMIN}/health-areas",
        json={"translations": {"pt": {"title": "X"}}},
        headers=client.csrf_headers,
    )
    assert response.status_code == 403


@pytest.mark.parametrize("role", ["manager", "administrator"])
def test_manager_and_administrator_can_manage_content(login_as, role):
    client = login_as(role)
    for path in ("/health-areas", "/categories", "/resources"):
        response = client.get(f"{ADMIN}{path}")
        assert response.status_code == 200
        assert isinstance(response.get_json(), list)


def test_changes_require_csrf_token(manager):
    response = manager.post(f"{ADMIN}/health-areas", json={"translations": {"pt": {"title": "X"}}})
    assert response.status_code == 400
    assert response.get_json()["code"] == "csrf_invalid"


# --- Áreas de saúde --------------------------------------------------------------------


def test_health_area_crud(app, manager, cleanup):
    area = _area(
        manager,
        cleanup,
        icon_url="/uploads/sono.svg",
        translations={
            "pt": {"title": "  Sono  ", "subtitle": "Dormir bem"},
            "en": {"title": "Sleep"},
        },
    )
    assert area["status"] == "draft"
    assert area["translations"]["pt"]["title"] == "Sono"
    assert area["translations"]["en"]["title"] == "Sleep"
    assert area["resource_count"] == 0

    path = f"{ADMIN}/health-areas/{area['id']}"
    response = manager.patch(
        path,
        json={"status": "published", "icon_url": None, "translations": {"en": None}},
        headers=manager.csrf_headers,
    )
    assert response.status_code == 200
    updated = response.get_json()
    assert updated["status"] == "published"
    assert updated["icon_url"] is None
    assert set(updated["translations"]) == {"pt"}
    assert updated["translations"]["pt"]["subtitle"] == "Dormir bem"

    published = manager.get(f"{ADMIN}/health-areas?status=published").get_json()
    assert area["id"] in [item["id"] for item in published]
    drafts = manager.get(f"{ADMIN}/health-areas?status=draft").get_json()
    assert area["id"] not in [item["id"] for item in drafts]

    with app.app_context():
        actions = db.session.scalars(
            select(AuditEvent.action).where(
                AuditEvent.target_type == "health_area", AuditEvent.target_id == area["id"]
            )
        ).all()
    assert actions == ["content.create", "content.update"]

    response = manager.delete(path, headers=manager.csrf_headers)
    assert response.get_json() == {"id": area["id"], "result": "deleted"}
    assert manager.get(path).status_code == 404


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({"translations": {"en": {"title": "Sleep"}}}, "translations"),
        ({"translations": {"pt": {"title": "   "}}}, "translations.pt.title"),
        ({"translations": {"pt": {"title": "S" * 151}}}, "translations.pt.title"),
        ({"translations": {"pt": {"title": "Sono"}}, "status": "visible"}, "status"),
        (
            {"translations": {"pt": {"title": "Sono"}}, "image_url": "javascript:alert(1)"},
            "image_url",
        ),
        ({"translations": {"pt": {"title": "Sono"}}, "image_url": "//evil.example"}, "image_url"),
        ({"translations": {"fr": {"title": "Sommeil"}}}, "translations.fr"),
    ],
)
def test_health_area_validation(manager, body, field):
    response = manager.post(f"{ADMIN}/health-areas", json=body, headers=manager.csrf_headers)
    assert response.status_code == 422
    assert response.get_json()["field"].startswith(field)


def test_portuguese_text_cannot_be_removed(manager, cleanup):
    area = _area(manager, cleanup)
    response = manager.patch(
        f"{ADMIN}/health-areas/{area['id']}",
        json={"translations": {"pt": None}},
        headers=manager.csrf_headers,
    )
    assert response.status_code == 422


def test_unknown_items_return_404(manager):
    for path in ("/health-areas/0", "/categories/0", "/resources/0"):
        assert manager.get(f"{ADMIN}{path}").status_code == 404
        assert manager.delete(f"{ADMIN}{path}", headers=manager.csrf_headers).status_code == 404
    response = manager.patch(f"{ADMIN}/levels/0", json={}, headers=manager.csrf_headers)
    assert response.status_code == 404


def test_invalid_filters_are_rejected(manager):
    assert manager.get(f"{ADMIN}/health-areas?status=visible").status_code == 422
    assert manager.get(f"{ADMIN}/resources?type=course").status_code == 422
    assert manager.get(f"{ADMIN}/resources?health_area_id=abc").status_code == 422


def test_health_area_in_use_is_archived(manager, cleanup):
    area = _area(manager, cleanup)
    _resource(manager, cleanup, area["id"])
    response = manager.delete(f"{ADMIN}/health-areas/{area['id']}", headers=manager.csrf_headers)
    assert response.get_json() == {"id": area["id"], "result": "archived"}
    archived = manager.get(f"{ADMIN}/health-areas/{area['id']}").get_json()
    assert archived["status"] == "archived"
    assert archived["resource_count"] == 1


# --- Categorias ------------------------------------------------------------------------


def test_category_crud_and_removal(app, manager, cleanup):
    response = manager.post(
        f"{ADMIN}/categories",
        json={"translations": {"pt": {"name": "Guias"}, "en": {"name": "Guides"}}},
        headers=manager.csrf_headers,
    )
    assert response.status_code == 201
    category = response.get_json()
    cleanup["categories"].append(category["id"])
    assert category["status"] == "draft"
    assert category["publication_count"] == 0

    path = f"{ADMIN}/categories/{category['id']}"
    response = manager.patch(
        path,
        json={"status": "published", "translations": {"pt": {"name": "Guias práticos"}}},
        headers=manager.csrf_headers,
    )
    assert response.get_json()["translations"]["pt"]["name"] == "Guias práticos"
    assert response.get_json()["translations"]["en"]["name"] == "Guides"

    area = _area(manager, cleanup)
    with app.app_context():
        publication = Publication(
            health_area_id=area["id"],
            category_id=category["id"],
            author="DGS",
            url="https://www.dgs.pt",
            content_status_id=db.session.scalar(
                select(ContentStatus.id).where(ContentStatus.code == "published")
            ),
        )
        db.session.add(publication)
        db.session.commit()
        cleanup["publications"].append(publication.id)

    response = manager.delete(path, headers=manager.csrf_headers)
    assert response.get_json()["result"] == "archived"
    assert manager.get(path).get_json()["publication_count"] == 1

    with app.app_context():
        db.session.execute(delete(Publication).where(Publication.id == publication.id))
        db.session.commit()
    assert manager.delete(path, headers=manager.csrf_headers).get_json()["result"] == "deleted"


# --- Recursos formativos ----------------------------------------------------------------


def test_resource_crud(app, manager, cleanup):
    area = _area(manager, cleanup)
    resource = _resource(manager, cleanup, area["id"])
    assert resource["type"] == "workshop"
    assert resource["status"] == "draft"
    assert resource["levels"] == [] and resource["materials"] == []
    assert resource["enrollment_count"] == 0

    path = f"{ADMIN}/resources/{resource['id']}"
    response = manager.patch(
        path,
        json={
            "type": "webinar",
            "video_url": "https://video.example/sono",
            "translations": {"en": {"name": "Sleeping well"}},
        },
        headers=manager.csrf_headers,
    )
    assert response.status_code == 200
    updated = response.get_json()
    assert updated["type"] == "webinar"
    assert updated["video_url"] == "https://video.example/sono"
    assert set(updated["translations"]) == {"pt", "en"}
    assert updated["updated_at"] >= resource["updated_at"]

    response = manager.delete(path, headers=manager.csrf_headers)
    assert response.get_json()["result"] == "deleted"
    assert manager.get(path).status_code == 404
    with app.app_context():
        texts = db.session.scalar(
            select(TrainingResourceTranslation.name).where(
                TrainingResourceTranslation.training_resource_id == resource["id"]
            )
        )
    assert texts is None


def test_resource_needs_existing_health_area(manager):
    response = manager.post(
        f"{ADMIN}/resources",
        json={"health_area_id": 0, "type": "workshop", "translations": {"pt": {"name": "X"}}},
        headers=manager.csrf_headers,
    )
    assert response.status_code == 404


def test_resource_is_published_only_in_published_area(manager, cleanup):
    area = _area(manager, cleanup)
    body = {
        "health_area_id": area["id"],
        "type": "webinar",
        "status": "published",
        "translations": {"pt": {"name": "Ansiedade"}},
    }
    response = manager.post(f"{ADMIN}/resources", json=body, headers=manager.csrf_headers)
    assert response.status_code == 409
    assert response.get_json()["code"] == "health_area_not_published"

    resource = _resource(manager, cleanup, area["id"])
    path = f"{ADMIN}/resources/{resource['id']}"
    response = manager.patch(path, json={"status": "published"}, headers=manager.csrf_headers)
    assert response.status_code == 409

    manager.patch(
        f"{ADMIN}/health-areas/{area['id']}",
        json={"status": "published"},
        headers=manager.csrf_headers,
    )
    response = manager.patch(path, json={"status": "published"}, headers=manager.csrf_headers)
    assert response.status_code == 200
    assert response.get_json()["status"] == "published"


def test_resource_list_filters(manager, cleanup):
    area = _area(manager, cleanup, status="published")
    other_area = _area(manager, cleanup)
    first = _resource(
        manager, cleanup, area["id"], status="published", name="Alimentação no ginásio"
    )
    second = _resource(manager, cleanup, other_area["id"], name="Saúde mental")

    def ids(query: str) -> list[int]:
        response = manager.get(f"{ADMIN}/resources{query}")
        assert response.status_code == 200
        return [item["id"] for item in response.get_json()]

    assert ids(f"?health_area_id={area['id']}") == [first["id"]]
    assert first["id"] in ids("?q=GINÁSIO")
    assert second["id"] not in ids("?q=ginásio")
    assert first["id"] in ids("?status=published")
    assert second["id"] not in ids("?status=published")
    assert second["id"] in ids("?type=workshop")
    assert second["id"] not in ids("?type=webinar")

    summary = next(
        item for item in manager.get(f"{ADMIN}/resources").get_json() if item["id"] == first["id"]
    )
    assert summary["name"] == "Alimentação no ginásio"
    assert summary["level_count"] == 0


def test_resource_with_enrollments_is_archived(app, manager, cleanup):
    area = _area(manager, cleanup)
    resource = _resource(manager, cleanup, area["id"])
    response = manager.post(
        f"{ADMIN}/resources/{resource['id']}/levels",
        json={"translations": {"pt": {"title": "Introdução"}}},
        headers=manager.csrf_headers,
    )
    level_id = response.get_json()["levels"][0]["id"]
    _enroll(app, cleanup, resource["id"])

    response = manager.delete(f"{ADMIN}/levels/{level_id}", headers=manager.csrf_headers)
    assert response.status_code == 409
    assert response.get_json()["code"] == "resource_in_use"

    path = f"{ADMIN}/resources/{resource['id']}"
    response = manager.delete(path, headers=manager.csrf_headers)
    assert response.get_json() == {"id": resource["id"], "result": "archived"}
    archived = manager.get(path).get_json()
    assert archived["status"] == "archived"
    assert archived["enrollment_count"] == 1
    assert len(archived["levels"]) == 1


# --- Levels e materiais de apoio ----------------------------------------------------------


def test_levels(manager, cleanup):
    area = _area(manager, cleanup)
    resource = _resource(manager, cleanup, area["id"])
    levels_path = f"{ADMIN}/resources/{resource['id']}/levels"
    for title in ("Nível 1", "Nível 2"):
        response = manager.post(
            levels_path,
            json={"translations": {"pt": {"title": title}}},
            headers=manager.csrf_headers,
        )
        assert response.status_code == 201
    levels = response.get_json()["levels"]
    assert [(level["position"], level["translations"]["pt"]["title"]) for level in levels] == [
        (1, "Nível 1"),
        (2, "Nível 2"),
    ]

    response = manager.post(
        levels_path,
        json={"position": 1, "translations": {"pt": {"title": "Repetido"}}},
        headers=manager.csrf_headers,
    )
    assert response.status_code == 409
    assert response.get_json()["field"] == "position"

    first, second = levels
    response = manager.patch(
        f"{ADMIN}/levels/{second['id']}",
        json={"position": 1},
        headers=manager.csrf_headers,
    )
    assert response.status_code == 409

    response = manager.patch(
        f"{ADMIN}/levels/{first['id']}",
        json={"position": 3, "status": "published", "video_url": "https://video.example/1"},
        headers=manager.csrf_headers,
    )
    assert response.status_code == 200
    reordered = response.get_json()["levels"]
    assert [level["id"] for level in reordered] == [second["id"], first["id"]]
    assert reordered[1]["status"] == "published"

    response = manager.delete(f"{ADMIN}/levels/{second['id']}", headers=manager.csrf_headers)
    assert [level["id"] for level in response.get_json()["levels"]] == [first["id"]]


def test_support_materials(manager, cleanup):
    area = _area(manager, cleanup)
    resource = _resource(manager, cleanup, area["id"])
    other = _resource(manager, cleanup, area["id"], name="Outro")
    level = manager.post(
        f"{ADMIN}/resources/{other['id']}/levels",
        json={"translations": {"pt": {"title": "Nível do outro"}}},
        headers=manager.csrf_headers,
    ).get_json()["levels"][0]

    materials_path = f"{ADMIN}/resources/{resource['id']}/materials"
    response = manager.post(
        materials_path,
        json={"title": "Guia", "file_url": "/uploads/guia.pdf", "level_id": level["id"]},
        headers=manager.csrf_headers,
    )
    assert response.status_code == 422
    assert response.get_json()["field"] == "level_id"

    response = manager.post(
        materials_path,
        json={"title": "Guia do sono", "file_url": "/uploads/guia.pdf", "language": "en"},
        headers=manager.csrf_headers,
    )
    assert response.status_code == 201
    [material] = response.get_json()["materials"]
    assert material["language"] == "en"
    assert material["level_id"] is None

    response = manager.post(
        materials_path,
        json={"title": "Sem endereço", "file_url": "ftp://x"},
        headers=manager.csrf_headers,
    )
    assert response.status_code == 422

    response = manager.delete(f"{ADMIN}/materials/{material['id']}", headers=manager.csrf_headers)
    assert response.get_json()["materials"] == []
    response = manager.delete(f"{ADMIN}/materials/{material['id']}", headers=manager.csrf_headers)
    assert response.status_code == 404


# --- Leitura pública ----------------------------------------------------------------------


def test_public_health_areas_show_only_published(client, manager, cleanup):
    published = _area(
        manager,
        cleanup,
        status="published",
        translations={"pt": {"title": "Nutrição"}, "en": {"title": "Nutrition"}},
    )
    only_pt = _area(manager, cleanup, status="published", translations={"pt": {"title": "Sono"}})
    draft = _area(manager, cleanup)

    areas = {area["id"]: area for area in client.get("/api/v1/health-areas").get_json()}
    assert published["id"] in areas and only_pt["id"] in areas
    assert draft["id"] not in areas
    assert areas[published["id"]]["title"] == "Nutrição"
    assert "status" not in areas[published["id"]]

    english = {area["id"]: area for area in client.get("/api/v1/health-areas?lang=en").get_json()}
    assert english[published["id"]]["title"] == "Nutrition"
    assert english[published["id"]]["language"] == "en"
    assert english[only_pt["id"]]["title"] == "Sono"
    assert english[only_pt["id"]]["language"] == "pt"

    assert client.get(f"/api/v1/health-areas/{published['id']}").status_code == 200
    assert client.get(f"/api/v1/health-areas/{draft['id']}").status_code == 404
    assert client.get("/api/v1/health-areas?lang=fr").status_code == 422


def test_public_categories(client, manager, cleanup):
    for status in ("published", "draft"):
        response = manager.post(
            f"{ADMIN}/categories",
            json={"status": status, "translations": {"pt": {"name": f"Categoria {status}"}}},
            headers=manager.csrf_headers,
        )
        cleanup["categories"].append(response.get_json()["id"])
    names = [category["name"] for category in client.get("/api/v1/categories").get_json()]
    assert "Categoria published" in names
    assert "Categoria draft" not in names
