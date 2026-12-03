"""End-to-end API flow through the real app: register -> login -> profile -> farmer CRUD -> chat."""

from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient


def test_full_user_journey(anon_client: TestClient):
    c = anon_client
    assert c.get("/health").json() == {"status": "ok"}

    # Register and login
    creds = {"phone": "9888777666", "password": "S3cure-pass!"}
    assert c.post("/api/v1/auth/register", json=creds).status_code == 201
    login = c.post("/api/v1/auth/login", json=creds)
    assert login.status_code == 200
    tokens = login.json()
    auth = {"Authorization": f"Bearer {tokens['access_token']}"}

    # Protected route without / with token
    assert c.get("/api/v1/auth/me").status_code == 401
    assert c.get("/api/v1/auth/me", headers=auth).json()["phone"] == creds["phone"]

    # Refresh issues a new working access token
    refreshed = c.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refreshed.status_code == 200
    auth = {"Authorization": f"Bearer {refreshed.json()['access_token']}"}

    # Farmer CRUD
    created = c.post("/api/v1/farmers", json={"name": "Basavaraj", "phone": "9123456780"}, headers=auth)
    assert created.status_code == 201
    fid = created.json()["id"]
    assert c.put(f"/api/v1/farmers/{fid}", json={"language": "hi"}, headers=auth).json()["language"] == "hi"
    assert len(c.get("/api/v1/farmers", headers=auth).json()) == 1
    assert c.delete(f"/api/v1/farmers/{fid}", headers=auth).status_code == 204

    # Chat: greeting answers directly; an unanswerable question hits the confidence gate
    greet = c.post("/api/v1/chat", json={"query": "namaskara", "language": "kn"}, headers=auth).json()
    assert greet["model_used"] == "greeting" and greet["language"] == "kn"

    with patch(
        "app.ai.hybrid_retriever.HybridRetriever.retrieve", new=AsyncMock(return_value=([], 0.0, False))
    ):
        gated = c.post(
            "/api/v1/chat", json={"query": "satellite orbit maths", "language": "en"}, headers=auth
        ).json()
    assert gated["sources_found"] is False and gated["citations"] == []
    assert gated["model_used"] == "confidence-gate"
