"""Gives the Local Companion the web app's AI settings, permissions and traces."""

from __future__ import annotations

from fastapi import HTTPException
from modules.local_api.app import CompanionUnavailableError
from modules.local_api.schemas import CompanionFeedbackRequest, CompanionRepositoryRequest

from apps.api.schemas.ai_quality import AiFeedbackCreate
from apps.api.schemas.analysis import GitHubRepoAnalyzeRequest
from apps.api.services.ai_quality import create_feedback
from apps.api.services.ai_settings import get_ai_runtime
from apps.api.services.analysis import analyze_github_repo


class CompanionAppBridge:
    """Implements modules.local_api.app.AppBridge in the Companion's own process."""

    def analyze_repository(self, request: CompanionRepositoryRequest) -> dict[str, object]:
        extension = get_ai_runtime("extension")
        try:
            response, _ = analyze_github_repo(
                GitHubRepoAnalyzeRequest(
                    repo_url=request.project.url,
                    fallback_payload=request.project,
                    request_id=request.request_id,
                ),
                # Both permissions apply: AI in the extension and AI in the GitHub analysis.
                runtime=extension if extension.provider_name == "local" else None,
            )
        except HTTPException as exc:
            raise CompanionUnavailableError(str(exc.detail)) from exc
        return response.model_dump(mode="json", exclude={"profile_evidence_candidates"})

    def save_feedback(self, request: CompanionFeedbackRequest) -> str:
        try:
            return create_feedback(AiFeedbackCreate(**request.model_dump())).feedback_id
        except KeyError:
            raise
        except LookupError as exc:
            raise KeyError("Execução de IA não encontrada.") from exc
