"""Contagens de recursos e inscrições, com autorização e datas de referência."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import delete, select

from app.extensions import db
from app.models import ContentStatus, Enrollment, HealthArea, ResourceType, TrainingResource


@pytest.mark.parametrize("role", ["manager", "administrator"])
def test_resources_stats(app, login_as, role):
    client = login_as(role)
    user_id = client.get("/api/v1/auth/me").get_json()["user"]["id"]
    before = client.get("/api/v1/stats/resources").get_json()
    now = datetime.now(UTC)
    with app.app_context():
        statuses = dict(db.session.execute(select(ContentStatus.code, ContentStatus.id)).all())
        area = HealthArea(content_status_id=statuses["published"])
        db.session.add(area)
        db.session.flush()
        area_id = area.id
        resource_type = db.session.scalar(select(ResourceType.id))
        resources = [
            TrainingResource(
                health_area_id=area_id,
                resource_type_id=resource_type,
                content_status_id=statuses[status],
                created_at=now + timedelta(days=offset),
            )
            for status, offset in [
                ("published", -1),
                ("draft", -1),
                ("archived", -1),
                ("published", 1),
            ]
        ]
        db.session.add_all(resources)
        db.session.flush()
        resource_ids = [resource.id for resource in resources]
        db.session.add_all(
            [
                Enrollment(
                    user_id=user_id,
                    training_resource_id=resource_ids[0],
                    enrolled_at=now - timedelta(days=1),
                ),
                Enrollment(
                    user_id=user_id,
                    training_resource_id=resource_ids[1],
                    enrolled_at=now - timedelta(days=1),
                ),
                Enrollment(
                    user_id=user_id,
                    training_resource_id=resource_ids[2],
                    enrolled_at=now + timedelta(days=1),
                ),
            ]
        )
        db.session.commit()
    try:
        response = client.get("/api/v1/stats/resources")
        assert response.status_code == 200
        result = response.get_json()
        assert set(result) == {"at", "published_resources", "enrollments"}
        assert result["published_resources"] == before["published_resources"] + 1
        assert result["enrollments"] == before["enrollments"] + 2
        assert datetime.fromisoformat(result["at"]) >= now
    finally:
        with app.app_context():
            db.session.execute(
                delete(Enrollment).where(Enrollment.training_resource_id.in_(resource_ids))
            )
            db.session.execute(
                delete(TrainingResource).where(TrainingResource.id.in_(resource_ids))
            )
            db.session.execute(delete(HealthArea).where(HealthArea.id == area_id))
            db.session.commit()


def test_resources_stats_without_session(client):
    response = client.get("/api/v1/stats/resources")
    assert response.status_code == 401
    assert response.get_json()["code"] == "unauthorized"


def test_resources_stats_without_permission(login_as):
    response = login_as().get("/api/v1/stats/resources")
    assert response.status_code == 403
    assert response.get_json()["code"] == "forbidden"
