from app import create_app


def test_health_ok(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_health_without_database():
    app = create_app(
        "testing",
        {
            "SQLALCHEMY_DATABASE_URI": "postgresql+psycopg://nobody@127.0.0.1:1/none?connect_timeout=1"
        },
    )
    response = app.test_client().get("/api/v1/health")
    assert response.status_code == 503
    assert response.get_json()["code"] == "database_unavailable"
