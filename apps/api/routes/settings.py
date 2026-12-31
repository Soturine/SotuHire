"""Local settings endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from apps.api.routes.responses import ok
from apps.api.schemas.common import ApiEnvelope
from apps.api.schemas.settings import (
    AiModelsRefreshRequest,
    AiModelsResponse,
    AiProvider,
    AiProvidersResponse,
    AiSettingsResponse,
    AiSettingsTestRequest,
    AiSettingsTestResponse,
    AiSettingsUpdateRequest,
)
from apps.api.services.ai_settings import (
    delete_ai_settings_secret,
    get_ai_settings,
    get_ai_settings_status,
    list_ai_models,
    list_ai_providers,
    refresh_ai_models,
    save_ai_settings,
    test_ai_settings,
)

router = APIRouter(prefix="/api/v1/settings", tags=["settings"])


@router.get("/ai", response_model=ApiEnvelope[AiSettingsResponse])
def ai_settings() -> ApiEnvelope[AiSettingsResponse]:
    """Return safe local AI provider settings."""
    data = get_ai_settings()
    return ok(data, warnings=data.warnings)


@router.get("/ai/status", response_model=ApiEnvelope[AiSettingsResponse])
def ai_settings_status() -> ApiEnvelope[AiSettingsResponse]:
    """Return safe local AI provider status."""
    data = get_ai_settings_status()
    return ok(data, warnings=data.warnings)


@router.get("/ai/providers", response_model=ApiEnvelope[AiProvidersResponse])
def ai_settings_providers() -> ApiEnvelope[AiProvidersResponse]:
    """Return available AI providers without secrets."""
    return ok(list_ai_providers())


@router.get("/ai/models", response_model=ApiEnvelope[AiModelsResponse])
def ai_settings_models(provider: str = "gemini") -> ApiEnvelope[AiModelsResponse]:
    """Return builtin/cache model catalog for one provider."""
    data = list_ai_models(provider)
    return ok(data, warnings=data.warnings)


@router.post("/ai/models/refresh", response_model=ApiEnvelope[AiModelsResponse])
def ai_settings_models_refresh(
    payload: AiModelsRefreshRequest,
) -> ApiEnvelope[AiModelsResponse]:
    """Refresh model catalog using backend-local provider credentials."""
    data = refresh_ai_models(payload)
    return ok(data, warnings=data.warnings, request_id=payload.request_id)


@router.post("/ai", response_model=ApiEnvelope[AiSettingsResponse])
def ai_settings_save(payload: AiSettingsUpdateRequest) -> ApiEnvelope[AiSettingsResponse]:
    """Persist local AI provider settings without returning the key."""
    data = save_ai_settings(payload)
    return ok(data, warnings=data.warnings, request_id=payload.request_id)


@router.post("/ai/test", response_model=ApiEnvelope[AiSettingsTestResponse])
def ai_settings_test(payload: AiSettingsTestRequest) -> ApiEnvelope[AiSettingsTestResponse]:
    """Test local provider configuration safely."""
    return ok(test_ai_settings(payload), request_id=payload.request_id)


@router.delete("/ai", response_model=ApiEnvelope[AiSettingsResponse])
def ai_settings_delete(provider: AiProvider | None = None) -> ApiEnvelope[AiSettingsResponse]:
    """Delete the stored key of one provider (the one in use by default); the others stay."""
    data = delete_ai_settings_secret(provider)
    return ok(data, warnings=data.warnings)
