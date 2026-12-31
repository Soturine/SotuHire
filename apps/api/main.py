"""FastAPI application factory for the SotuHire frontend API."""

from __future__ import annotations

import logging
import sqlite3

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from modules.security import LocalAuthManager, RequestPolicy
from modules.storage.backup import UnfinishedRestoreError, recover_interrupted_restore
from modules.storage.json_recovery import JsonStoreError, JsonStoreUnavailableError

from apps.api.config import ApiSettings
from apps.api.middleware import LocalSecurityMiddleware
from apps.api.routes import (
    ai_quality,
    analysis,
    application_lab,
    career,
    career_intelligence,
    copilot_v2,
    data,
    extension,
    health,
    interviews,
    local_ai,
    local_security,
    notifications,
    opportunities,
    outcomes,
    professional_assets,
    profile,
    public_exams,
    radar,
    sources,
    taxonomy,
    tracker,
)
from apps.api.routes import settings as settings_routes
from apps.api.schemas.common import ApiError, ErrorEnvelope

LOGGER = logging.getLogger("sotuhire.api")
STORE_BUSY = "Os dados locais estão em uso por outro processo. Tente de novo em instantes."


async def _undo_interrupted_restore(request: Request) -> None:
    """No route sees the data of a restore that is running or that was killed halfway."""
    if request.url.path != "/api/v1/health":  # it reads no data, and says that the API is up
        await run_in_threadpool(recover_interrupted_restore)


def create_app(settings: ApiSettings | None = None) -> FastAPI:
    """Create the FastAPI app with local-first defaults."""
    resolved = settings or ApiSettings.from_env()
    app = FastAPI(
        title="SotuHire Local Frontend API",
        version=resolved.version,
        description="Local-first API layer for SotuHire frontend clients.",
        dependencies=[Depends(_undo_interrupted_restore)],
    )
    app.state.settings = resolved
    app.state.local_auth = LocalAuthManager(
        installation_token=resolved.installation_token,
        pairing_bootstrap=resolved.pairing_bootstrap,
        bootstrap_single_use=resolved.pairing_single_use,
        token_path=resolved.auth_path,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=resolved.allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=[
            "Content-Type",
            "Authorization",
            "X-SotuHire-Token",
            "X-SotuHire-CSRF",
            "X-SotuHire-Pairing-Bootstrap",
            "X-Idempotency-Key",
            "X-Request-ID",
        ],
    )
    app.add_middleware(
        LocalSecurityMiddleware,
        auth=app.state.local_auth,
        policy=RequestPolicy(
            max_body_bytes=resolved.max_body_bytes,
            max_batch_items=resolved.max_batch_items,
            max_json_depth=resolved.max_json_depth,
            timeout_seconds=resolved.request_timeout_seconds,
            rate_limit_requests=resolved.rate_limit_requests,
            rate_limit_window_seconds=resolved.rate_limit_window_seconds,
        ),
        allowed_origins=resolved.allowed_origins,
        allowed_hosts=resolved.allowed_hosts,
    )
    app.include_router(health.router)
    app.include_router(local_security.router)
    app.include_router(data.router)
    app.include_router(analysis.router)
    app.include_router(application_lab.application_lab_router)
    app.include_router(application_lab.resume_studio_router)
    app.include_router(interviews.router)
    app.include_router(career.router)
    app.include_router(career_intelligence.router)
    app.include_router(copilot_v2.router)
    app.include_router(opportunities.router)
    app.include_router(taxonomy.router)
    app.include_router(ai_quality.router)
    app.include_router(local_ai.router)
    app.include_router(outcomes.router)
    app.include_router(tracker.router)
    app.include_router(settings_routes.router)
    app.include_router(profile.router)
    app.include_router(public_exams.router)
    app.include_router(professional_assets.router)
    app.include_router(sources.router)
    app.include_router(radar.router)
    app.include_router(notifications.router)
    app.include_router(extension.router)
    _install_exception_handlers(app)
    return app


def _install_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
        return _error_response(
            code="http_error",
            message=str(exc.detail),
            status_code=exc.status_code,
            request_id=_request_id(request),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        # Where and why, never what was sent: it may be a key, a resume or bytes that are not text.
        errors = [{key: error[key] for key in ("type", "loc", "msg")} for error in exc.errors()]
        return _error_response(
            code="invalid_payload",
            message="Payload inválido para o contrato da API.",
            status_code=422,
            details={"errors": errors},
            request_id=_request_id(request),
        )

    @app.exception_handler(JsonStoreError)
    async def store_exception_handler(request: Request, exc: JsonStoreError) -> JSONResponse:
        # The store path stays in the local log; the client gets the recovery step.
        LOGGER.error("Local store unavailable: %s", type(exc).__name__)
        if isinstance(exc, UnfinishedRestoreError):
            return _error_response(
                code="store_needs_recovery",
                message=str(exc),
                status_code=503,
                request_id=_request_id(request),
            )
        busy = isinstance(exc, JsonStoreUnavailableError)
        return _error_response(
            code="store_busy" if busy else "store_needs_recovery",
            message=(
                STORE_BUSY
                if busy
                else "Um arquivo de dados local está danificado e foi preservado em quarentena. "
                "Nada foi sobrescrito: restaure um backup em Configurações › Dados."
            ),
            status_code=503,
            request_id=_request_id(request),
        )

    @app.exception_handler(sqlite3.OperationalError)
    async def database_exception_handler(
        request: Request, exc: sqlite3.OperationalError
    ) -> JSONResponse:
        if getattr(exc, "sqlite_errorcode", 0) & 0xFF not in {
            sqlite3.SQLITE_BUSY,
            sqlite3.SQLITE_LOCKED,
        }:
            raise exc
        LOGGER.warning("Local database is busy")
        return _error_response(
            code="store_busy",
            message=STORE_BUSY,
            status_code=503,
            request_id=_request_id(request),
        )


def _error_response(
    *,
    code: str,
    message: str,
    status_code: int,
    request_id: str = "",
    details: dict[str, object] | None = None,
) -> JSONResponse:
    payload = ErrorEnvelope(
        error=ApiError(code=code, message=message, details=details or {}),
        request_id=request_id,
    )
    return JSONResponse(status_code=status_code, content=payload.model_dump(mode="json"))


def _request_id(request: Request) -> str:
    return request.headers.get("x-request-id", "")


app = create_app()
