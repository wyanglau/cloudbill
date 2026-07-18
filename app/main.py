"""FastAPI application factory, router wiring, and domain-error handlers."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import anomalies, chat, costs, demo, digest, health, ingest, meta
from app.api.schemas import fail
from app.config import get_settings
from app.db.session import get_session_factory, init_db
from app.providers.base import (
    CostProviderError,
    ProviderNotConfiguredError,
    UnknownProviderError,
)
from app.services.ai_client import AIServiceError
from app.services.chat import InvalidQuestionError
from app.services.demo import DemoModeDisabledError, seed_demo_data
from app.web.routes import STATIC_DIR
from app.web.routes import router as web_router

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    if get_settings().demo_mode:
        _seed_demo()
    yield


def _seed_demo() -> None:
    session = get_session_factory()()
    try:
        result = seed_demo_data(session)
        logger.info(
            "Demo mode active: seeded %d records / %d anomalies across %s",
            result.records_upserted, result.anomalies_detected, result.providers,
        )
    except Exception:
        logger.exception("Demo seeding failed; continuing with existing data")
    finally:
        session.close()


def _envelope(status_code: int, message: str) -> JSONResponse:
    return JSONResponse(status_code=status_code, content=fail(message).model_dump())


def _register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(UnknownProviderError)
    async def unknown_provider(request: Request, exc: UnknownProviderError):
        return _envelope(404, str(exc))

    @app.exception_handler(ProviderNotConfiguredError)
    async def provider_not_configured(request: Request, exc: ProviderNotConfiguredError):
        return _envelope(501, str(exc))

    @app.exception_handler(CostProviderError)
    async def provider_error(request: Request, exc: CostProviderError):
        logger.error("Cost provider failure: %s", exc)
        return _envelope(502, str(exc))

    @app.exception_handler(AIServiceError)
    async def ai_error(request: Request, exc: AIServiceError):
        logger.error("AI service failure: %s", exc)
        return _envelope(502, str(exc))

    @app.exception_handler(InvalidQuestionError)
    async def invalid_question(request: Request, exc: InvalidQuestionError):
        return _envelope(422, str(exc))

    @app.exception_handler(DemoModeDisabledError)
    async def demo_disabled(request: Request, exc: DemoModeDisabledError):
        return _envelope(403, str(exc))

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        details = "; ".join(
            f"{'.'.join(str(loc) for loc in err.get('loc', []))}: {err.get('msg', '')}"
            for err in exc.errors()
        )
        return _envelope(422, f"Invalid request: {details}")

    @app.exception_handler(Exception)
    async def unhandled_error(request: Request, exc: Exception):
        logger.exception("Unhandled error on %s %s", request.method, request.url.path)
        return _envelope(500, "Internal server error.")


def create_app() -> FastAPI:
    app = FastAPI(title="CloudBill", version="0.2.0", lifespan=lifespan)

    app.include_router(health.router, prefix="/api")
    app.include_router(meta.router, prefix="/api")
    app.include_router(costs.router, prefix="/api")
    app.include_router(anomalies.router, prefix="/api")
    app.include_router(ingest.router, prefix="/api")
    app.include_router(digest.router, prefix="/api")
    app.include_router(demo.router, prefix="/api")
    app.include_router(chat.router)  # POST /chat at the root (deliverable contract)
    app.include_router(web_router)
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    _register_error_handlers(app)
    return app


app = create_app()
