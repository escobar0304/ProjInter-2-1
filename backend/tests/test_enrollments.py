"""Pesquisa, inscrições e acesso reservado à formação (US_C003)."""

from decimal import Decimal

import pytest
from sqlalchemy import delete, select

from app.extensions import db
from app.models import (
    Attempt,
    ContentStatus,
    Enrollment,
    HealthArea,
    Level,
    LevelProgress,
    LevelTranslation,
    Questionnaire,
    ResourceType,
    SupportMaterial,
    TrainingResource,
    TrainingResourceTranslation,
)

API = "/api/v1"


@pytest.fixture
def catalogue(app, tmp_path):
    """Publicações, rascunhos e ficheiros privados isolados para cada teste."""
    app.config.update(UPLOADS_ROOT=str(tmp_path), UPLOADS_ACCEL_REDIRECT=False)
    (tmp_path / "materials").mkdir()
    (tmp_path / "materials" / "guia.pdf").write_bytes(b"guia de teste")
    (tmp_path / "videos").mkdir()
    (tmp_path / "videos" / "aula.mp4").write_bytes(b"video de teste")
    with app.app_context():
        statuses = dict(db.session.execute(select(ContentStatus.code, ContentStatus.id)).all())
        types = dict(db.session.execute(select(ResourceType.code, ResourceType.id)).all())
        published = statuses["published"]
        draft = statuses["draft"]
        area = HealthArea(content_status_id=published)
        hidden_area = HealthArea(content_status_id=draft)
        db.session.add_all([area, hidden_area])
        db.session.flush()

        def resource(area_id, status, kind, name):
            item = TrainingResource(
                health_area_id=area_id,
                content_status_id=status,
                resource_type_id=types[kind],
                video_url="/uploads/videos/aula.mp4",
                translations=[TrainingResourceTranslation(language_code="pt", name=name)],
            )
            db.session.add(item)
            db.session.flush()
            return item.id

        course = resource(area.id, published, "workshop", "Introdução ao sono")
        webinar = resource(area.id, published, "webinar", "Sono e descanso")
        hidden = resource(area.id, draft, "workshop", "Sono em rascunho")
        in_hidden_area = resource(hidden_area.id, published, "workshop", "Sono oculto")
        db.session.add(
            TrainingResourceTranslation(
                training_resource_id=course,
                language_code="en",
                name="Introduction to sleep",
                description="Rest and wellbeing",
            )
        )
        level = Level(
            training_resource_id=course,
            content_status_id=published,
            position=1,
            video_url="videos/aula.mp4",
            translations=[
                LevelTranslation(
                    language_code="pt", title="Começar", description="Texto reservado."
                )
            ],
        )
        hidden_level = Level(training_resource_id=course, content_status_id=draft, position=2)
        diagnostic = Questionnaire(
            training_resource_id=course, type="diagnostic", content_status_id=published
        )
        final = Questionnaire(
            training_resource_id=course, type="final", content_status_id=published
        )
        no_levels_final = Questionnaire(
            training_resource_id=webinar, type="final", content_status_id=published
        )
        db.session.add_all([level, hidden_level, diagnostic, final, no_levels_final])
        db.session.flush()
        material = SupportMaterial(
            training_resource_id=course,
            level_id=level.id,
            language_code="pt",
            title="Guia",
            file_url="/uploads/materials/guia.pdf",
        )
        hidden_material = SupportMaterial(
            training_resource_id=course,
            level_id=hidden_level.id,
            language_code="pt",
            title="Rascunho",
            file_url="/uploads/materials/guia.pdf",
        )
        db.session.add_all([material, hidden_material])
        db.session.flush()
        data = {
            "course": course,
            "webinar": webinar,
            "hidden": hidden,
            "in_hidden_area": in_hidden_area,
            "area": area.id,
            "level": level.id,
            "hidden_level": hidden_level.id,
            "diagnostic": diagnostic.id,
            "final": final.id,
            "no_levels_final": no_levels_final.id,
            "material": material.id,
            "hidden_material": hidden_material.id,
        }
        area_ids = [area.id, hidden_area.id]
        resource_ids = [course, webinar, hidden, in_hidden_area]
        db.session.commit()
    yield data
    with app.app_context():
        db.session.execute(delete(Attempt).where(Attempt.training_resource_id.in_(resource_ids)))
        db.session.execute(
            delete(Enrollment).where(Enrollment.training_resource_id.in_(resource_ids))
        )
        db.session.execute(delete(TrainingResource).where(TrainingResource.id.in_(resource_ids)))
        db.session.execute(delete(HealthArea).where(HealthArea.id.in_(area_ids)))
        db.session.commit()


def _url(resource_id, suffix=""):
    return f"{API}/resources/{resource_id}{suffix}"


def _enroll(client, resource_id):
    return client.post(_url(resource_id, "/enrollments"), headers=client.csrf_headers)


def _open(client, resource_id):
    return client.post(_url(resource_id, "/content"), headers=client.csrf_headers)


def _open_level(client, catalogue, *, completed=False):
    return client.post(
        _url(catalogue["course"], f"/levels/{catalogue['level']}/content"),
        json={"completed": completed},
        headers=client.csrf_headers,
    )


def _answer_diagnostic(app, catalogue, enrollment_id):
    with app.app_context():
        db.session.add(
            Attempt(
                enrollment_id=enrollment_id,
                questionnaire_id=catalogue["diagnostic"],
                training_resource_id=catalogue["course"],
                attempt_number=1,
                score=Decimal("65.00"),
            )
        )
        db.session.commit()


def test_search_publication_filters_and_pagination(client, catalogue):
    response = client.get(f"{API}/resources?q=sono&page_size=1")
    assert response.status_code == 200
    assert response.json["total"] == 2
    assert [item["id"] for item in response.json["items"]] == [catalogue["webinar"]]
    response = client.get(f"{API}/resources?q=sono&page_size=1&page=2")
    assert [item["id"] for item in response.json["items"]] == [catalogue["course"]]
    response = client.get(
        f"{API}/resources?health_area_id={catalogue['area']}&type=workshop&q=wellbeing&lang=en"
    )
    assert response.json["items"][0]["name"] == "Introduction to sleep"
    assert response.json["total"] == 1
    response = client.get(f"{API}/resources?level=1")
    assert [item["id"] for item in response.json["items"]] == [catalogue["course"]]
    assert client.get(f"{API}/resources?level=2").json["total"] == 0
    assert client.get(f"{API}/resources?q=%25").json["total"] == 0
    for key in ("hidden", "in_hidden_area"):
        assert client.get(_url(catalogue[key])).status_code == 404


@pytest.mark.parametrize(
    "query, field", [("page=0", "page"), ("type=other", "type"), ("level=32768", "level")]
)
def test_search_rejects_invalid_filters(client, query, field):
    response = client.get(f"{API}/resources?{query}")
    assert response.status_code == 422
    assert response.json["field"] == field


def test_public_detail_has_metadata_only(client, catalogue):
    response = client.get(_url(catalogue["course"], "?lang=en"))
    assert response.status_code == 200
    assert response.json["levels"] == [
        {"id": catalogue["level"], "position": 1, "title": "Começar", "progress": None}
    ]
    assert response.json["questionnaires"] == [
        {"id": catalogue["diagnostic"], "type": "diagnostic"},
        {"id": catalogue["final"], "type": "final"},
    ]
    assert response.json["enrollment"] is None
    assert "video_url" not in response.json
    assert "materials" not in response.json
    assert "no-store" in response.headers["Cache-Control"]


def test_enroll_twice_and_list_only_mine(login_as, catalogue):
    student = login_as()
    other_student = login_as()
    resource_id = catalogue["course"]
    first = _enroll(student, resource_id)
    second = _enroll(student, resource_id)
    assert first.status_code == 201
    assert second.status_code == 200
    assert first.json == second.json
    assert student.get(_url(resource_id)).json["enrollment"] == first.json
    mine = student.get(f"{API}/users/me/enrollments").json
    assert [item["id"] for item in mine] == [first.json["id"]]
    assert mine[0]["resource_name"] == "Introdução ao sono"
    assert other_student.get(f"{API}/users/me/enrollments").json == []
    assert other_student.get(_url(resource_id)).json["enrollment"] is None


def test_private_endpoints_require_session(client, catalogue):
    client.get(f"{API}/health")
    client.csrf_headers = {"X-CSRFToken": client.get_cookie("csrf_token").value}
    resource_id = catalogue["course"]
    assert _enroll(client, resource_id).status_code == 401
    assert _open(client, resource_id).status_code == 401
    assert _open_level(client, catalogue).status_code == 401
    assert client.get(_url(resource_id, "/video")).status_code == 401
    path = _url(resource_id, f"/materials/{catalogue['material']}/download")
    assert client.get(path).status_code == 401
    assert client.get(f"{API}/users/me/enrollments").status_code == 401


def test_content_and_direct_files_require_enrollment_and_diagnostic(app, login_as, catalogue):
    student = login_as()
    resource_id = catalogue["course"]
    path = _url(resource_id, f"/materials/{catalogue['material']}/download")
    video = _url(resource_id, "/video")

    def assert_blocked(code):
        requests = [
            _open(student, resource_id),
            _open_level(student, catalogue),
            student.get(path),
            student.get(video),
        ]
        for response in requests:
            assert response.status_code == 403
            assert response.json["code"] == code

    assert_blocked("not_enrolled")
    enrollment = _enroll(student, resource_id).json
    assert_blocked("diagnostic_required")
    _answer_diagnostic(app, catalogue, enrollment["id"])
    response = _open_level(student, catalogue)
    assert response.status_code == 200
    assert response.json["description"] == "Texto reservado."
    assert response.json["materials"][0]["download_url"] == path
    download = student.get(path)
    assert download.data == b"guia de teste"
    assert download.headers["Content-Disposition"].startswith("attachment;")
    partial = student.get(video, headers={"Range": "bytes=0-4"})
    assert partial.status_code == 206
    assert partial.data == b"video"
    hidden = _url(resource_id, f"/materials/{catalogue['hidden_material']}/download")
    assert student.get(hidden).status_code == 404
    assert student.get("/uploads/materials/guia.pdf").status_code == 404
    app.config["UPLOADS_ACCEL_REDIRECT"] = True
    assert student.get(path).headers["X-Accel-Redirect"] == "/protected-uploads/materials/guia.pdf"


def test_level_progress_unlocks_final_and_is_not_reset(app, login_as, catalogue):
    student = login_as()
    enrollment_id = _enroll(student, catalogue["course"]).json["id"]
    _answer_diagnostic(app, catalogue, enrollment_id)
    final = f"{API}/questionnaires/{catalogue['final']}/attempts"
    assert student.get(final).json["blocked_reason"] == "content_required"
    assert _open_level(student, catalogue).json["progress"] == 0
    assert student.get(final).json["blocked_reason"] == "content_required"
    assert _open_level(student, catalogue, completed=True).json["progress"] == 100
    assert _open_level(student, catalogue).json["progress"] == 100
    assert student.get(final).json["blocked_reason"] is None
    with app.app_context():
        assert db.session.get(LevelProgress, (enrollment_id, catalogue["level"])).progress == 100
        assert db.session.get(Enrollment, enrollment_id).content_accessed_at is None


def test_first_open_without_published_levels_unlocks_final(app, login_as, catalogue):
    student = login_as()
    resource_id = catalogue["webinar"]
    enrollment_id = _enroll(student, resource_id).json["id"]
    final = f"{API}/questionnaires/{catalogue['no_levels_final']}/attempts"
    assert student.get(final).json["blocked_reason"] == "content_required"
    assert _open(student, resource_id).status_code == 200
    first = student.get(_url(resource_id)).json["enrollment"]["content_accessed_at"]
    assert first is not None
    assert _open(student, resource_id).status_code == 200
    assert student.get(_url(resource_id)).json["enrollment"]["content_accessed_at"] == first
    assert student.get(final).json["blocked_reason"] is None
    with app.app_context():
        assert db.session.get(Enrollment, enrollment_id).status == "in_progress"
