"""Security regression tests: auth on every non-public route, owner scoping, body limits, CORS."""

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.security import create_access_token, hash_password
from app.models.user import User

PROTECTED = [
    ("post", "/api/v1/chat", {"json": {"query": "ragi blast", "language": "kn"}}),
    ("get", "/api/v1/weather?lat=12.9&lon=77.5&lang=kn", {}),
    ("post", "/api/v1/voice/synthesize", {"json": {"text": "hi", "language": "kn"}}),
    ("post", "/api/v1/translate", {"json": {"text": "ragi", "target_language": "kn"}}),
    ("get", "/api/v1/farmers", {}),
]


@pytest.mark.parametrize("method,path,kwargs", PROTECTED)
def test_protected_routes_require_token(anon_client: TestClient, method, path, kwargs):
    assert getattr(anon_client, method)(path, **kwargs).status_code == 401


def test_health_is_public(anon_client: TestClient):
    assert anon_client.get("/health").status_code == 200


def _headers_for(db_session, phone: str) -> dict:
    user = User(phone=phone, hashed_password=hash_password("pw-123456"))
    db_session.add(user)
    db_session.commit()
    return {"Authorization": f"Bearer {create_access_token(subject=str(user.id))}"}


def test_farmer_is_invisible_to_other_users(anon_client: TestClient, db_session):
    alice, bob = _headers_for(db_session, "9111111111"), _headers_for(db_session, "9222222222")
    created = anon_client.post(
        "/api/v1/farmers", json={"name": "Alice Farm", "phone": "9333333333"}, headers=alice
    )
    assert created.status_code == 201
    fid = created.json()["id"]

    assert anon_client.get(f"/api/v1/farmers/{fid}", headers=bob).status_code == 404
    assert anon_client.put(f"/api/v1/farmers/{fid}", json={"name": "Hacked"}, headers=bob).status_code == 404
    assert anon_client.delete(f"/api/v1/farmers/{fid}", headers=bob).status_code == 404
    assert anon_client.get("/api/v1/farmers", headers=bob).json() == []
    assert anon_client.get(f"/api/v1/farmers/{fid}", headers=alice).json()["name"] == "Alice Farm"


def test_owner_id_cannot_be_set_by_client(anon_client: TestClient, db_session):
    alice = _headers_for(db_session, "9444444444")
    resp = anon_client.post(
        "/api/v1/farmers", json={"name": "Spoof", "phone": "9555555555", "owner_id": 999}, headers=alice
    )
    assert resp.status_code == 201
    assert resp.json()["owner_id"] != 999


def test_oversized_body_rejected_before_reading(client: TestClient):
    too_big = str(settings.max_request_bytes + 1)
    resp = client.post("/api/v1/chat", content=b"{}", headers={"Content-Length": too_big})
    assert resp.status_code == 413


def test_cors_rejects_unknown_origin(anon_client: TestClient):
    resp = anon_client.options(
        "/api/v1/chat",
        headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "POST"},
    )
    assert resp.headers.get("access-control-allow-origin") is None
    assert "*" not in settings.cors_origin_list


def test_language_is_saved_per_user(client):
    assert client.put("/api/v1/auth/me/language", json={"language": "te"}).json()["language"] == "te"
    assert client.get("/api/v1/auth/me").json()["language"] == "te"
    assert client.put("/api/v1/auth/me/language", json={"language": "fr"}).status_code == 422


def test_language_update_requires_login(anon_client):
    assert anon_client.put("/api/v1/auth/me/language", json={"language": "kn"}).status_code == 401
