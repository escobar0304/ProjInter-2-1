from app.security.passwords import hash_password, verify_password
from app.security.tokens import generate_token, hash_token


def test_password_hash_is_argon2id():
    password_hash = hash_password("uma palavra-passe longa")
    assert password_hash.startswith("$argon2id$")
    assert verify_password(password_hash, "uma palavra-passe longa")
    assert not verify_password(password_hash, "outra")
    assert not verify_password("hash-invalido", "outra")


def test_token_is_stored_as_hash():
    token, token_hash = generate_token()
    assert token != token_hash
    assert hash_token(token) == token_hash


def test_csrf_cookie_and_header(app):
    @app.post("/api/v1/test-csrf")
    def protected():
        return {"ok": True}

    client = app.test_client()
    client.get("/api/v1/health")
    token = client.get_cookie("csrf_token")
    assert token is not None and not token.http_only

    rejected = client.post("/api/v1/test-csrf", json={})
    assert rejected.status_code == 400
    assert rejected.get_json()["code"] == "csrf_invalid"

    accepted = client.post("/api/v1/test-csrf", json={}, headers={"X-CSRFToken": token.value})
    assert accepted.status_code == 200


def test_session_cookie_settings(app):
    assert app.config["SESSION_COOKIE_HTTPONLY"]
    assert app.config["SESSION_COOKIE_SAMESITE"] == "Lax"


def test_protected_route_returns_json_401(app):
    from flask_login import login_required

    @app.get("/api/v1/test-private")
    @login_required
    def private():
        return {"ok": True}

    response = app.test_client().get("/api/v1/test-private")
    assert response.status_code == 401
    assert response.get_json()["code"] == "unauthorized"
