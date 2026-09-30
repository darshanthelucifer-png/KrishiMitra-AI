"""
Automated unit tests for Phase B Backend Hardening:
1. Short access token expiry (30-60 min)
2. Refresh token flow and rotation via /auth/refresh
3. Token type separation (refresh tokens rejected as access tokens)
4. File upload binary validation (rejection of spoofed files, empty uploads, wrong MIME)
5. App identity header verification
"""

import io
from fastapi.testclient import TestClient
from app.core.config import settings
from app.core.security import create_access_token, create_refresh_token, decode_token
from app.main import app


def test_token_expiry_and_refresh_flow(client: TestClient):
    # 1. Register a test user
    reg_res = client.post(
        "/api/v1/auth/register",
        json={"phone": "9998887766", "password": "secure_password_123"},
    )
    assert reg_res.status_code == 201
    data = reg_res.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["expires_in"] == 3600  # 60 minutes in seconds

    # Verify token payload
    access_payload = decode_token(data["access_token"])
    assert access_payload["type"] == "access"
    
    refresh_payload = decode_token(data["refresh_token"])
    assert refresh_payload["type"] == "refresh"

    # 2. Access /auth/me with access token -> Success (200)
    me_res = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {data['access_token']}"},
    )
    assert me_res.status_code == 200

    # 3. Access /auth/me with refresh token -> Rejected (401)
    me_rejected = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {data['refresh_token']}"},
    )
    assert me_rejected.status_code == 401

    # 4. Exchange refresh token for fresh access token
    refresh_res = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": data["refresh_token"]},
    )
    assert refresh_res.status_code == 200
    new_data = refresh_res.json()
    assert "access_token" in new_data
    assert "refresh_token" in new_data

    # 5. New access token works
    me_new = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {new_data['access_token']}"},
    )
    assert me_new.status_code == 200


def test_upload_validation_rejects_empty_and_spoofed_files(client: TestClient):
    # 1. Empty image upload -> 400
    res_empty = client.post(
        "/api/v1/disease",
        files={"file": ("leaf.jpg", b"", "image/jpeg")},
    )
    assert res_empty.status_code == 400

    # 2. Spoofed extension: text file claiming to be JPEG -> 400
    fake_jpeg = b"This is just plain text content masquerading as JPEG"
    res_fake = client.post(
        "/api/v1/disease",
        files={"file": ("leaf.jpg", fake_jpeg, "image/jpeg")},
    )
    assert res_fake.status_code == 400
    assert "Corrupted or invalid image binary" in res_fake.json()["detail"]

    # 3. Spoofed MIME: executable/script uploaded as audio -> 400
    fake_audio = b"<?php echo 'malicious script'; ?>"
    res_audio_fake = client.post(
        "/api/v1/voice/stt",
        files={"file": ("malicious.php", fake_audio, "text/plain")},
    )
    assert res_audio_fake.status_code == 400


def test_app_identity_verification_enforcement(client: TestClient):
    # Enable app key enforcement
    original_setting = settings.app_client_key_enforce
    try:
        settings.app_client_key_enforce = True

        # Request without header -> 403 Forbidden
        res_no_key = client.get("/api/v1/farmer/profile")
        assert res_no_key.status_code == 403
        assert "Invalid or missing App Client Key" in res_no_key.json()["detail"]

        # Request with invalid key -> 403 Forbidden
        res_wrong_key = client.get(
            "/api/v1/farmer/profile",
            headers={"X-App-Client-Key": "malicious-bot-key"},
        )
        assert res_wrong_key.status_code == 403

        # Public health endpoints remain exempt
        res_health = client.get("/health")
        assert res_health.status_code == 200
    finally:
        settings.app_client_key_enforce = original_setting
