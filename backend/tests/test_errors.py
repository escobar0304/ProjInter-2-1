from pydantic import BaseModel, Field

from app.errors import ApiError
from app.validation import parse_body


def test_unknown_route_uses_common_format(client):
    response = client.get("/api/v1/does-not-exist")
    assert response.status_code == 404
    assert response.get_json() == {
        "code": "not_found",
        "message": "O recurso pedido não existe.",
        "field": None,
    }


def test_api_error(app):
    @app.get("/api/v1/test-conflict")
    def conflict():
        raise ApiError(409, "email_in_use", "Este email já está registado.", field="email")

    response = app.test_client().get("/api/v1/test-conflict")
    assert response.status_code == 409
    assert response.get_json() == {
        "code": "email_in_use",
        "message": "Este email já está registado.",
        "field": "email",
    }


def test_validation_error_names_the_field(app):
    class Payload(BaseModel):
        name: str = Field(min_length=2)

    app.config["WTF_CSRF_ENABLED"] = False

    @app.post("/api/v1/test-validation")
    def validate():
        return parse_body(Payload).model_dump()

    client = app.test_client()
    bad = client.post("/api/v1/test-validation", json={"name": "x"})
    assert bad.status_code == 422
    assert bad.get_json()["field"] == "name"

    good = client.post("/api/v1/test-validation", json={"name": "Ana"})
    assert good.get_json() == {"name": "Ana"}


def test_unexpected_error_hides_details(app):
    @app.get("/api/v1/test-crash")
    def crash():
        raise RuntimeError("segredo interno")

    response = app.test_client().get("/api/v1/test-crash")
    assert response.status_code == 500
    assert "segredo" not in response.get_data(as_text=True)
