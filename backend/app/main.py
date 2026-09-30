from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

import time
from fastapi.responses import JSONResponse, RedirectResponse

from app.api.routes import auth, chat, disease, farmer, land, market, recommendations, translate, voice, weather
from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.core.rate_limit import custom_rate_limit_exceeded_handler, get_client_ip, limiter
from app.db.database import Base, engine

configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Create DB tables on startup for local development bootstrap."""
    logger.info("Starting AgriSaarthi AI backend...")
    try:
        Base.metadata.create_all(bind=engine)
    except Exception as exc:
        logger.warning(f"Database table initialization skipped: {exc}")
    yield
    logger.info("Stopping AgriSaarthi AI backend...")


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, custom_rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)


# ------------------------------------------------------------------------------
# 1. Request Logging Middleware (No personal data, no secrets logged)
# ------------------------------------------------------------------------------
@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    """Logs sanitized request method, path, response status, and processing duration."""
    start_time = time.time()
    client_ip = get_client_ip(request)
    
    # Process request
    response = await call_next(request)
    duration_ms = (time.time() - start_time) * 1000.0

    # Log telemetry without personal identifiers, passwords, or tokens
    logger.info(
        f"[HTTP] {request.method} {request.url.path} -> {response.status_code} "
        f"in {duration_ms:.2f}ms (client: {client_ip})"
    )
    return response


# ------------------------------------------------------------------------------
# 2. HTTPS Enforcement & Security Hardening Headers Middleware
# ------------------------------------------------------------------------------
@app.middleware("http")
async def security_and_https_middleware(request: Request, call_next):
    """Enforces HTTPS in production and adds defensive browser security headers."""
    # HTTPS redirection / rejection in production environments
    is_prod = settings.environment.lower() == "production" or settings.enforce_https
    proto = request.headers.get("x-forwarded-proto", request.url.scheme).lower()

    if is_prod and proto == "http" and request.url.hostname not in {"localhost", "127.0.0.1", "testserver"}:
        secure_url = str(request.url).replace("http://", "https://", 1)
        return RedirectResponse(url=secure_url, status_code=301)

    response = await call_next(request)

    # Core defensive security headers
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"

    # HTTP Strict Transport Security (HSTS) in production
    if is_prod:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"

    return response


# ------------------------------------------------------------------------------
# 3. Lightweight App-Identity Verification Middleware
# ------------------------------------------------------------------------------
# Security note: This shared client key header (X-App-Client-Key) is client-side obfuscation.
# It is NOT real authentication; a reverse-engineer can extract this value from the APK.
# Its purpose is solely to weed out generic automated scrapers and naive scripts from
# draining server quotas. The true defense is Phase A (zero secrets in client), short-lived
# JWT tokens, server-side input validation, and SlowAPI rate limiting.
EXEMPT_APP_KEY_PATHS = {
    "/health",
    "/api/health",
    "/api/v1/health",
    "/docs",
    "/redoc",
    "/openapi.json",
}


@app.middleware("http")
async def app_identity_verification_middleware(request: Request, call_next):
    if settings.app_client_key_enforce or settings.environment.lower() == "production":
        path = request.url.path
        if path.startswith(settings.api_prefix) and path not in EXEMPT_APP_KEY_PATHS:
            client_key = request.headers.get("X-App-Client-Key")
            if client_key != settings.app_client_key:
                return JSONResponse(
                    status_code=403,
                    content={"detail": "Forbidden: Invalid or missing App Client Key."},
                )

    return await call_next(request)


# ------------------------------------------------------------------------------
# 4. Strict CORS Configuration (Never allows wildcard '*')
# ------------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
@app.get("/api/v1/health")
@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(auth.router, prefix=settings.api_prefix)
app.include_router(farmer.router, prefix=settings.api_prefix)
app.include_router(chat.router, prefix=settings.api_prefix)
app.include_router(weather.router, prefix=settings.api_prefix)
app.include_router(disease.router, prefix=settings.api_prefix)
app.include_router(voice.router, prefix=settings.api_prefix)
app.include_router(translate.router, prefix=settings.api_prefix)
app.include_router(land.router, prefix=settings.api_prefix)
app.include_router(recommendations.router, prefix=settings.api_prefix)
app.include_router(market.router, prefix=settings.api_prefix)
