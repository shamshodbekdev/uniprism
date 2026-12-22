"""
UniPrism Backend — FastAPI entrypoint.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.base import RequestResponseEndpoint

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.logging import get_logger, setup_logging
from app.db.redis import close_redis, init_redis
from app.db.session import close_db, init_db

setup_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Startup & shutdown lifecycle."""
    logger.info("🚀 Starting UniPrism backend", env=settings.app_env)

    # Startup
    await init_db()
    await init_redis()
    logger.info("✅ Database & Redis connected")

    yield

    # Shutdown
    await close_redis()
    await close_db()
    logger.info("👋 UniPrism backend stopped")


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="UniPrism — AI-driven college admissions platform API",
    docs_url="/docs" if settings.app_env == "development" else None,
    redoc_url="/redoc" if settings.app_env == "development" else None,
    openapi_url="/openapi.json" if settings.app_env == "development" else None,
    lifespan=lifespan,
)

# Mount uploads directory (must be outside FastAPI() constructor)
uploads_path = Path("uploads")
uploads_path.mkdir(exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(uploads_path)), name="uploads")

# ============================================================
# Middleware
# ============================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Request-Id"],
)


@app.middleware("http")
async def add_request_id(request: Request, call_next: RequestResponseEndpoint) -> Response:
    """Add request ID to every request."""
    import uuid

    request_id = str(uuid.uuid4())[:8]
    response = await call_next(request)
    response.headers["X-Request-Id"] = request_id
    return response


# ============================================================
# Exception handlers
# ============================================================


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error(
        "Unhandled exception",
        path=request.url.path,
        method=request.method,
        error=str(exc),
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )


# ============================================================
# Routes
# ============================================================

app.include_router(api_router, prefix="/api/v1")


@app.get("/", tags=["Root"])
async def root() -> dict[str, str | None]:
    """Root endpoint."""
    return {
        "app": settings.app_name,
        "version": "0.1.0",
        "env": settings.app_env,
        "docs": "/docs" if settings.app_env == "development" else None,
    }


@app.get("/health", tags=["Health"])
async def health() -> dict[str, str]:
    """Health check."""
    return {"status": "ok", "app": settings.app_name}
