from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.database import check_db_health
from app.core.logging import configure_logging, get_logger
from app.core.rate_limit import limiter

settings = get_settings()
configure_logging(settings.log_level)
logger = get_logger("opportunityos.api")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ok, detail = check_db_health()
    logger.info(
        "OpportunityOS API starting",
        extra={
            "extra_data": {
                "db_ok": ok,
                "db_dialect": detail,
                "ai_provider": settings.ai_provider,
            }
        },
    )
    yield
    logger.info("OpportunityOS API shutting down")


def create_app() -> FastAPI:
    app = FastAPI(
        title="OpportunityOS API",
        version="0.1.0",
        description=(
            "Agentic Student Operating System backend API — opportunity radar, deterministic "
            "eligibility matching, productivity workflows, ingestion, and controlled AI tools."
        ),
        openapi_url="/api/v1/openapi.json",
        docs_url="/api/v1/docs",
        redoc_url="/api/v1/redoc",
        lifespan=lifespan,
    )

    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "X-CSRF-Token", "X-Requested-With"],
    )

    @app.middleware("http")
    async def request_logging_and_origin_guard(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or str(uuid4())
        request.state.request_id = request_id

        # Origin/Referer CSRF defense for cookie-authenticated unsafe requests
        if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
            has_cookie = settings.session_cookie_name in request.cookies
            if has_cookie:
                origin = request.headers.get("origin")
                referer = request.headers.get("referer")
                allowed = set(settings.cors_origin_list) | {settings.frontend_url.rstrip("/")}
                if origin and origin.rstrip("/") not in allowed:
                    return JSONResponse(
                        status_code=403,
                        content={
                            "detail": "Cross-origin state mutation rejected",
                            "code": "csrf_origin_denied",
                        },
                    )
                if not origin and referer:
                    ref_origin = "/".join(referer.split("/")[:3]).rstrip("/")
                    if ref_origin not in allowed:
                        return JSONResponse(
                            status_code=403,
                            content={
                                "detail": "Cross-origin referer rejected",
                                "code": "csrf_referer_denied",
                            },
                        )

        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "detail": exc.detail,
                "status_code": exc.status_code,
                "request_id": getattr(request.state, "request_id", None),
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        return JSONResponse(
            status_code=422,
            content={
                "detail": "Validation failed",
                "errors": exc.errors(),
                "request_id": getattr(request.state, "request_id", None),
            },
        )

    @app.get("/health", tags=["health"])
    @app.get("/api/v1/health", tags=["health"])
    def health():
        db_ok, db_detail = check_db_health()
        redis_configured = bool(settings.redis_url)
        return {
            "status": "ok" if db_ok else "degraded",
            "service": "opportunityos-api",
            "database": {"connected": db_ok, "dialect": db_detail},
            "worker": {
                "mode": "celery_redis" if redis_configured else "in_process_fallback",
                "redis_configured": redis_configured,
            },
            "ai": {
                "provider": settings.ai_provider,
                "configured": settings.is_ai_configured,
            },
        }

    app.include_router(api_router)

    return app


app = create_app()
