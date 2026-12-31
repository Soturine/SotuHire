from typing import Any

from modules.ai.providers.base import AIProvider
from modules.ai.structured_analysis import analyze_structured
from modules.memory import CareerEvidence


class RecordingProvider(AIProvider):
    name = "gemini"
    model = "fake"

    def __init__(self) -> None:
        self.sent: list[dict[str, object]] = []

    def analyze(self, *args: object, **kwargs: object):
        raise AssertionError("a provider is never asked to write the analysis")

    def generate_structured(self, prompt: Any, payload: dict[str, object]) -> Any:
        self.sent.append(payload)
        return {"readings": []}


def _evidence() -> list[CareerEvidence]:
    return [
        CareerEvidence(
            memory_id="project-1",
            title="Projeto FastAPI",
            source="resume",
            excerpt="API Python com FastAPI e PostgreSQL",
            relevance_score=0.9,
        )
    ]


def test_local_analysis_uses_memory_evidence():
    without_memory = analyze_structured("SQL", "Vaga Python FastAPI")
    with_memory = analyze_structured(
        "SQL",
        "Vaga Python FastAPI",
        memory_evidence=_evidence(),
    )

    assert with_memory.memory_used
    assert with_memory.evidence
    assert with_memory.analysis.match_score > without_memory.analysis.match_score


def test_a_provider_never_receives_the_memory():
    provider = RecordingProvider()

    result = analyze_structured(
        "Desenvolvi APIs em Python",
        "Requisitos:\n- Python\n- Mensageria",
        provider=provider,
        memory_evidence=_evidence(),
    )

    assert result.memory_used
    assert result.provider == "gemini"
    assert provider.sent
    assert "Projeto FastAPI" not in str(provider.sent)
    assert "PostgreSQL" not in str(provider.sent)
