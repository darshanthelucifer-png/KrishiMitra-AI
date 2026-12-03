"""
Automated unit tests for Phase 12: Rate Limiting & Security Hardening.
Tests client IP extraction from reverse proxy headers, security response headers,
and structured HTTP 429 Too Many Requests responses.
"""

from unittest.mock import MagicMock

from fastapi import Request
from fastapi.testclient import TestClient

from app.core.rate_limit import get_client_ip, limiter
from app.main import app


def test_security_headers_middleware(client: TestClient):
    """Verifies that all HTTP responses include essential security hardening headers."""
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.headers.get("X-Content-Type-Options") == "nosniff"
    assert response.headers.get("X-Frame-Options") == "DENY"
    assert response.headers.get("Referrer-Policy") == "no-referrer"


def test_client_ip_extraction_forwarded_for():
    """Verifies that true client IP is parsed from comma-separated X-Forwarded-For header."""
    mock_request = MagicMock(spec=Request)
    mock_request.headers = {"X-Forwarded-For": "203.0.113.195, 70.41.3.18, 150.172.238.178"}
    mock_request.client = None

    ip = get_client_ip(mock_request)
    assert ip == "203.0.113.195"


def test_client_ip_extraction_real_ip():
    """Verifies that X-Real-IP is used when X-Forwarded-For is absent."""
    mock_request = MagicMock(spec=Request)
    mock_request.headers = {"X-Real-IP": "198.51.100.42"}
    mock_request.client = None

    ip = get_client_ip(mock_request)
    assert ip == "198.51.100.42"


def test_client_ip_extraction_direct_socket():
    """Verifies direct TCP socket host is used when no proxy headers exist."""
    mock_request = MagicMock(spec=Request)
    mock_request.headers = {}
    mock_client = MagicMock()
    mock_client.host = "192.168.1.50"
    mock_request.client = mock_client

    ip = get_client_ip(mock_request)
    assert ip == "192.168.1.50"


def test_rate_limit_exceeded_structured_json_response():
    """
    Verifies that exceeding an endpoint rate limit returns structured JSON
    with error code, human-readable guidance, and standard Retry-After header.
    """

    # Create an ephemeral test endpoint with a strict 2/minute quota
    @app.get("/api/v1/test-rate-limit-quota")
    @limiter.limit("2/minute")
    def test_quota_endpoint(request: Request):
        return {"status": "success"}

    test_client = TestClient(app)
    headers = {"X-Forwarded-For": "198.51.100.99"}

    # Request 1: OK
    r1 = test_client.get("/api/v1/test-rate-limit-quota", headers=headers)
    assert r1.status_code == 200

    # Request 2: OK
    r2 = test_client.get("/api/v1/test-rate-limit-quota", headers=headers)
    assert r2.status_code == 200

    # Request 3: Exceeded (429)
    r3 = test_client.get("/api/v1/test-rate-limit-quota", headers=headers)
    assert r3.status_code == 429
    data = r3.json()
    assert data["error"] == "rate_limit_exceeded"
    assert "detail" in data
    assert "Retry-After" in r3.headers
    assert data["retry_after_seconds"] >= 1
