"""Conclusões por User e autorização por objeto (US_B015)."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import delete, select

from app.extensions import db
from app.models import ContentStatus, Enrollment, HealthArea, ResourceType, TrainingResource


@pytest.fixture
def enrolled_user(app, login_as):
    client = login_as()
    user_id = client.get("/api/v1/auth/me").get_json()["user"]["id"]
    now = datetime.now(UTC)
    with app.app_context():
        published = db.session.scalar(
            select(ContentStatus.id).where(ContentStatus.code == "published")
        )
        area = HealthArea(content_status_id=published)
        db.session.add(area)
        db.session.flush()
        area_id = area.id
        resource_type = db.session.scalar(select(ResourceType.id))
        resources = [
            TrainingResource(
                health_area_id=area_id, resource_type_id=resource_type, content_status_id=published
            )
            for _ in range(3)
        ]
        db.session.add_all(resources)
        db.session.flush()
        resource_ids = [resource.id for resource in resources]
        for resource_id, completed in zip(
            resource_ids, [now - timedelta(days=1), None, now + timedelta(days=1)], strict=True
        ):
            db.session.add(
                Enrollment(
                    user_id=user_id,
                    training_resource_id=resource_id,
                    status="completed" if completed else "not_started",
                    enrolled_at=now - timedelta(days=2),
                    completed_at=completed,
                )
            )
        db.session.commit()
    yield client, user_id
    with app.app_context():
        db.session.execute(
            delete(Enrollment).where(Enrollment.training_resource_id.in_(resource_ids))
        )
        db.session.execute(delete(TrainingResource).where(TrainingResource.id.in_(resource_ids)))
        db.session.execute(delete(HealthArea).where(HealthArea.id == area_id))
        db.session.commit()


def test_own_stats(enrolled_user):
    client, user_id = enrolled_user
    response = client.get("/api/v1/users/me/stats")
    assert response.status_code == 200
    assert response.get_json()["user_id"] == user_id
    assert response.get_json()["completed_resources"] == 1
    assert set(response.get_json()) == {"at", "user_id", "completed_resources"}


def test_other_users_are_forbidden(enrolled_user, login_as):
    _, user_id = enrolled_user
    client = login_as()
    assert client.get(f"/api/v1/users/{user_id}/stats").status_code == 403
    assert client.get("/api/v1/users/me/stats").get_json()["completed_resources"] == 0


@pytest.mark.parametrize("role", ["manager", "administrator"])
def test_authorized_role_can_consult_user(enrolled_user, login_as, role):
    _, user_id = enrolled_user
    client = login_as(role)
    response = client.get(f"/api/v1/users/{user_id}/stats")
    assert response.status_code == 200
    assert response.get_json()["user_id"] == user_id
    assert response.get_json()["completed_resources"] == 1
    assert client.get("/api/v1/users/9223372036854775807/stats").status_code == 404


@pytest.mark.parametrize("path", ["/api/v1/users/me/stats", "/api/v1/users/1/stats"])
def test_session_required(client, path):
    assert client.get(path).status_code == 401
