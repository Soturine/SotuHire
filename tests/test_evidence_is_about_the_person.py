"""What SotuHire remembers about a vacancy never counts as proof of the person."""

import re
from pathlib import Path

import pytest
from apps.api.schemas.analysis import AtsAnalyzeRequest, MatchAnalyzeRequest
from apps.api.services.analysis import analyze_ats, analyze_match
from modules.ai.structured_analysis import analyze_structured
from modules.context import (
    CareerContextEngine,
    CareerContextPurpose,
    context_to_memory_evidence,
)
from modules.local_api import LocalCompanionService
from modules.local_api.schemas import BrowserCapturePayload, CaptureActionRequest
from modules.memory.schemas import CareerEvidence
from modules.profile import ProfileItem, UniversalCareerProfileService

COOK = "Cozinheiro há 5 anos em restaurante."
JOB = "Requisitos\n- Python\n- FastAPI\n- pytest"


@pytest.fixture()
def service(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> LocalCompanionService:
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    return LocalCompanionService()


def _capture() -> CaptureActionRequest:
    return CaptureActionRequest(
        capture=BrowserCapturePayload(
            url="https://jobs.example/1", job_title="Pessoa Desenvolvedora", visible_text=JOB
        )
    )


def test_a_saved_vacancy_does_not_prove_its_own_requirements(
    service: LocalCompanionService,
) -> None:
    before = analyze_match(MatchAnalyzeRequest(resume_text=COOK, job_text=JOB))[0]

    service.track_capture(_capture())
    after, _warnings = analyze_match(MatchAnalyzeRequest(resume_text=COOK, job_text=JOB))
    ats, _warnings = analyze_ats(AtsAnalyzeRequest(resume_text=COOK, job_text=JOB))

    assert (before.analysis.match_score, before.analysis.ats_score) == (0, 0)
    assert (after.analysis.match_score, after.analysis.ats_score) == (0, 0)
    assert after.context_evidence_count == 0
    assert (ats.ats_score, ats.present) == (0, [])


def test_the_extension_gives_no_score_without_anything_about_the_person(
    service: LocalCompanionService,
) -> None:
    analyzed = service.analyze_capture(_capture())
    tracked = service.track_capture(_capture())

    assert (analyzed.match_score, analyzed.ats_score) == (None, None)
    assert "Preencha o seu Perfil" in analyzed.message
    assert tracked.match_score is None
    assert len(service.tracker.list_analyses()) == 1


def test_the_extension_compares_with_confirmed_facts_and_not_with_wishes(
    service: LocalCompanionService,
) -> None:
    profile = UniversalCareerProfileService()
    profile.add_item(
        ProfileItem(type="constraint", title="Não quero trabalhar com FastAPI"),
        confirmed_by_user=True,
    )
    assert service.analyze_capture(_capture()).match_score is None

    profile.add_item(
        ProfileItem(type="skill", title="Python", evidence="Serviços em Python e pytest"),
        confirmed_by_user=True,
    )
    analyzed = service.analyze_capture(_capture())

    assert analyzed.ats_score is not None and 0 < analyzed.ats_score < 100


@pytest.mark.parametrize(
    ("kind", "confirmed", "counts"),
    [
        ("experience", False, True),
        ("project", True, True),
        ("opportunity", False, False),
        ("job_analysis", False, False),
        ("tracker_event", False, False),
        ("preference", True, False),
        # Any public repository can be analyzed, including someone else's.
        ("github_repo", False, False),
        ("github_repo", True, True),
    ],
)
def test_only_what_is_about_the_person_counts(kind: str, confirmed: bool, counts: bool) -> None:
    evidence = CareerEvidence.model_validate(
        {
            "memory_id": "1",
            "title": "Item",
            "source": "memória",
            "kind": kind,
            "excerpt": "Python, FastAPI e pytest",
            "relevance_score": 0.9,
            "confirmed_by_user": confirmed,
        }
    )

    result = analyze_structured(COOK, JOB, memory_evidence=[evidence])

    assert bool(result.analysis.matched_requirements or result.analysis.ats_score) is counts
    assert result.memory_used is counts


def test_every_type_a_person_can_add_by_hand_counts_as_a_fact(
    service: LocalCompanionService,
) -> None:
    page = Path("apps/web/src/routes/profile.tsx").read_text(encoding="utf-8")
    offered = re.findall(r'"(\w+)"', page.split("const MANUAL_TYPES = [")[1].split("]")[0])
    profile = UniversalCareerProfileService()
    for kind in offered:
        profile.add_item(ProfileItem(type=kind, title=f"Fato {kind}"), confirmed_by_user=True)

    context = CareerContextEngine().build(CareerContextPurpose.MATCH, max_evidence=40)
    counted = {item.title for item in context_to_memory_evidence(context, max_items=40)}

    assert len(offered) > 5
    assert counted == {f"Fato {kind}" for kind in offered}


def test_ordinary_words_are_not_taken_for_personal_data(service: LocalCompanionService) -> None:
    profile = UniversalCareerProfileService()
    ordinary = ["Redução de energia na usina", "Organização de cargos", "Tokenização de textos"]
    personal = ["RG 12.345.678-9", "Pretensão de salário"]
    for title in [*ordinary, *personal]:
        profile.add_item(ProfileItem(type="experience", title=title), confirmed_by_user=True)

    context = CareerContextEngine().build(CareerContextPurpose.MATCH, max_evidence=40)

    assert {item.title for item in context.evidence if item.sensitive} == set(personal)
