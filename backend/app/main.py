import time
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from sqlalchemy import text

from app.api.dependencies import get_current_user
from app.api.routes import auth, chat, disease, farmer, land, translate, voice, weather
from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.core.rate_limit import custom_rate_limit_exceeded_handler, limiter
from app.db.database import Base, engine
from app.services.voice_service import VoiceUnavailableError

configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    try:
        Base.metadata.create_all(bind=engine)
        # create_all never alters existing tables; add the one column introduced after v1.
        if engine.dialect.name == "postgresql":
            with engine.begin() as conn:
                conn.execute(
                    text(
                        "ALTER TABLE users ADD COLUMN IF NOT EXISTS language VARCHAR(5) NOT NULL DEFAULT 'kn'"
                    )
                )
    except Exception as exc:
        logger.warning(f"Database table initialization skipped: {exc}")
    yield


# API docs are only exposed outside production.
app = FastAPI(
    title=settings.app_name,
    lifespan=lifespan,
    docs_url=None if settings.is_production else "/docs",
    redoc_url=None,
    openapi_url=None if settings.is_production else "/openapi.json",
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, custom_rate_limit_exceeded_handler)


@app.exception_handler(VoiceUnavailableError)
async def voice_unavailable_handler(_: Request, exc: VoiceUnavailableError):
    # The app shows a translated "voice service busy" message for this code.
    return JSONResponse(status_code=503, content={"detail": "voice_unavailable", "reason": str(exc)})


app.add_middleware(SlowAPIMiddleware)


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    """Logs method, path, status and duration only: no IPs, bodies, tokens or query strings."""
    start = time.time()
    response = await call_next(request)
    logger.info(
        f"[HTTP] {request.method} {request.url.path} -> {response.status_code} "
        f"in {(time.time() - start) * 1000:.0f}ms"
    )
    return response


@app.middleware("http")
async def body_size_limit_middleware(request: Request, call_next):
    """Rejects oversized bodies from Content-Length before anything is read into memory."""
    length = request.headers.get("content-length")
    if length and length.isdigit() and int(length) > settings.max_request_bytes:
        return JSONResponse(status_code=413, content={"detail": "Request body too large."})
    return await call_next(request)


@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):
    """HTTPS redirect + HSTS in production; defensive headers everywhere."""
    enforce = settings.is_production or settings.enforce_https
    proto = request.headers.get("x-forwarded-proto", request.url.scheme).lower()
    if enforce and proto == "http" and request.url.hostname not in {"localhost", "127.0.0.1", "testserver"}:
        return RedirectResponse(url=str(request.url).replace("http://", "https://", 1), status_code=301)

    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    if enforce:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


# App-identity header: a SPEED BUMP against naive scripts, NOT authentication.
# The value ships inside the APK and can be extracted. Real protection = JWT + rate limits.
EXEMPT_APP_KEY_PATHS = {"/health", "/api/health", "/api/v1/health"}


@app.middleware("http")
async def app_identity_middleware(request: Request, call_next):
    if settings.app_client_key_enforce or settings.is_production:
        path = request.url.path
        if path.startswith(settings.api_prefix) and path not in EXEMPT_APP_KEY_PATHS:
            if (
                request.method != "OPTIONS"
                and request.headers.get("X-App-Client-Key") != settings.app_client_key
            ):
                return JSONResponse(status_code=403, content={"detail": "Forbidden."})
    return await call_next(request)


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,  # auth is a Bearer header, not cookies
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-App-Client-Key"],
)


@app.get("/api/health")
@app.get("/api/v1/health")
@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


# Public: auth. Everything else requires a valid access token.
app.include_router(auth.router, prefix=settings.api_prefix)
app.include_router(farmer.router, prefix=settings.api_prefix)  # per-route auth + owner scoping
_protected = [Depends(get_current_user)]
for module in (chat, weather, disease, voice, translate, land):
    app.include_router(module.router, prefix=settings.api_prefix, dependencies=_protected)
