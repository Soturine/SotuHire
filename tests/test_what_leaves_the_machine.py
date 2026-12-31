"""Profile data goes to a provider only with permission, and what is marked sensitive never does."""

from __future__ import annotations

from pathlib import Path

import pytest
from modules.profile.models import ProfileItem
from modules.profile.service import UniversalCareerProfileService
from tests.ai_stubs import PROVIDERS, enable_ai, record_requests
from tests.api_test_helpers import api_client

FACT = "Cozinha industrial na Padaria Aurora"
PRIVATE = ("Vaga PCD, deficiência visual", "Afastamento por tratamento de saúde", "Turno curto")
WISHLIST = ("/api/v1/radar/wishlists/draft", {"free_text": "quero trabalhar em cozinha"})
TAILOR = (
    "/api/v1/resume/tailor",
    {
        "target_role": "Cozinheiro",
        "job_text": "Vaga: Cozinheiro\nRequisitos:\n- cozinha industrial",
        "evidence_text": "cozinha",
    },
)


@pytest.fixture(autouse=True)
def _profile(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    service = UniversalCareerProfileService()
    service.update_profile({"headline": "Auxiliar de cozinha"})
    for item in (
        ProfileItem(type="experience", title=FACT, source="manual"),
        ProfileItem(type="constraint", title="Não trabalho aos domingos", source="manual"),
        ProfileItem(type="constraint", title=PRIVATE[0], source="manual"),
        ProfileItem(type="constraint", title=PRIVATE[1], source="manual", sensitive=True),
        ProfileItem(type="target_role", title=PRIVATE[2], source="manual", sensitive=True),
    ):
        service.add_item(item, confirmed_by_user=True)


@pytest.mark.parametrize("provider", PROVIDERS)
@pytest.mark.parametrize("route", [WISHLIST, TAILOR], ids=["wishlist", "tailor"])
def test_without_permission_nothing_of_the_profile_is_sent(
    monkeypatch: pytest.MonkeyPatch, provider: str, route: tuple[str, dict[str, str]]
) -> None:
    sent = record_requests(monkeypatch, {})
    enable_ai(provider, memory=False)

    answer = api_client().post(route[0], json=route[1])

    assert answer.status_code == 200
    assert sent, "the provider should have been called"
    text = " ".join(sent)
    for private in (FACT, "Auxiliar de cozinha", "domingos", *PRIVATE):
        assert private not in text
    assert "Contexto de carreira não foi enviado ao provider externo." in answer.text or (
        route is TAILOR
    )


@pytest.mark.parametrize("provider", PROVIDERS)
@pytest.mark.parametrize("route", [WISHLIST, TAILOR], ids=["wishlist", "tailor"])
def test_with_permission_what_is_sensitive_still_stays(
    monkeypatch: pytest.MonkeyPatch, provider: str, route: tuple[str, dict[str, str]]
) -> None:
    sent = record_requests(monkeypatch, {})
    enable_ai(provider, memory=True)

    assert api_client().post(route[0], json=route[1]).status_code == 200

    text = " ".join(sent)
    assert FACT in text
    assert "domingos" in text
    for private in PRIVATE:
        assert private not in text
