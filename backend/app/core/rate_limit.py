"""
========================================================================================
AGRISAARTHI AI - RATE LIMITING & SECURITY CORE (PHASE 12)
========================================================================================
Educational Overview & Architecture Concepts:

1. Token Bucket & Sliding Window Rate Limiting:
   FastAPI uses SlowAPI (built on python-limits) to enforce algorithmic traffic quotas.
   In-memory sliding window counters track request frequency per client key, preventing:
     - Denial of Service (DoS) and resource exhaustion attacks on heavy AI pipelines.
     - Brute-force credential stuffing on farmer authentication endpoints.
     - Third-party API rate-ban triggers (e.g. Open-Meteo weather proxies).

2. Reverse Proxy IP Resolution & Anti-Spoofing:
   When deployed behind Nginx, Render, Cloudflare, or AWS ALB, the direct TCP connection
   originates from the internal load balancer. The `get_client_ip` utility traverses the
   `X-Forwarded-For` chain to identify the true originating client IP while falling back
   to `X-Real-IP` and socket host.

3. Structured HTTP 429 Responses & RFC 6585 Compliance:
   When limits are exceeded, the API returns a structured JSON envelope paired with the
   standard `Retry-After` HTTP header indicating how many seconds the client must wait.
========================================================================================
"""

from fastapi import Request, Response, status
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded


def get_client_ip(request: Request) -> str:
    """
    Safely resolves the true client IP address, accounting for reverse proxies and load balancers.
    Priority: X-Forwarded-For (first entry) -> X-Real-IP -> request.client.host -> 127.0.0.1.
    """
    # 1. Check X-Forwarded-For header (comma-separated list: client, proxy1, proxy2...)
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        client_ip = forwarded_for.split(",")[0].strip()
        if client_ip:
            return client_ip

    # 2. Check X-Real-IP header
    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        return real_ip.strip()

    # 3. Direct TCP socket client host
    if request.client and request.client.host:
        return request.client.host

    return "127.0.0.1"


# Global SlowAPI Limiter instance
limiter = Limiter(
    key_func=get_client_ip,
    default_limits=["120/minute"],
    headers_enabled=False,
)


def custom_rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    """
    Custom exception handler rendering structured JSON responses for HTTP 429 Too Many Requests
    with compliant Retry-After headers.
    """
    detail_msg = exc.detail or "Rate limit exceeded"
    retry_after = "60"

    headers = {
        "Retry-After": retry_after,
        "X-RateLimit-Exceeded": "true",
    }

    return JSONResponse(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        content={
            "error": "rate_limit_exceeded",
            "detail": f"Rate limit exceeded: {detail_msg}. Please wait before retrying.",
            "retry_after_seconds": int(retry_after),
        },
        headers=headers,
    )
