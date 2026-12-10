"""FastAPI application factory, middleware, and exception handlers."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import ConfigurationError, get_settings
from app.routers import ai, auth, careers, profile, progress, projects, roadmaps, system, workspace

logger = logging.getLogger(__name__)


class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    """Reject excessively large request payloads before route processing."""

    def __init__(self, app: FastAPI, max_bytes: int) -> None:
        super().__init__(app)
        self.max_bytes = max_bytes

    async def dispatch(self, request: Request, call_next):
        content_length = request.headers.get("content-length")
        if content_length:
            try:
                if int(content_length) > self.max_bytes:
                    return JSONResponse(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        content={"detail": "Request payload exceeds allowed size limit."},
                    )
            except ValueError:
                pass
        return await call_next(request)


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Validate startup configuration cleanly without crashing serverless cold starts."""
    settings = get_settings()
    if settings.is_production:
        settings.require_jwt_secret()
    yield


def create_app() -> FastAPI:
    """Construct and configure the FastAPI application instance."""
    settings = get_settings()

    fastapi_app = FastAPI(
        title="CareerPath AI API",
        description="AI-powered career guidance backend for B.Tech students.",
        version="1.0.0",
        docs_url="/docs" if not settings.is_production else None,
        redoc_url="/redoc" if not settings.is_production else None,
        lifespan=lifespan,
    )

    fastapi_app.add_middleware(
        RequestSizeLimitMiddleware,
        max_bytes=settings.max_request_bytes,
    )

    fastapi_app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.frontend_origins),
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization", "X-CSRF-Token"],
    )

    @fastapi_app.exception_handler(ConfigurationError)
    async def configuration_error_handler(_: Request, exc: ConfigurationError):
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"detail": str(exc)},
        )

    @fastapi_app.exception_handler(RequestValidationError)
    async def validation_error_handler(_: Request, exc: RequestValidationError):
        first_err = exc.errors()[0] if exc.errors() else {}
        field = ".".join(str(p) for p in first_err.get("loc", []) if p != "body")
        msg = first_err.get("msg", "Invalid request data.")
        detail = f"{field}: {msg}" if field else msg
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={"detail": detail, "errors": jsonable_encoder(exc.errors())},
        )

    @fastapi_app.exception_handler(HTTPException)
    async def http_exception_handler(_: Request, exc: HTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail},
            headers=exc.headers,
        )

    @fastapi_app.exception_handler(Exception)
    async def unhandled_exception_handler(_: Request, exc: Exception):
        logger.exception("Unhandled server exception: %s", type(exc).__name__)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "An unexpected server error occurred. Please try again."},
        )

    fastapi_app.include_router(system.router)
    fastapi_app.include_router(auth.router)
    fastapi_app.include_router(profile.router)
    fastapi_app.include_router(careers.router)
    fastapi_app.include_router(ai.router)
    fastapi_app.include_router(roadmaps.router)
    fastapi_app.include_router(progress.router)
    fastapi_app.include_router(projects.router)
    fastapi_app.include_router(workspace.router)

    return fastapi_app


app = create_app()
