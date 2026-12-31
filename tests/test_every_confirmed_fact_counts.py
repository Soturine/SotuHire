"""A fact the person confirmed is never "missing" because the Profile has many others."""

from __future__ import annotations

from typing import Any

import pytest
from apps.api.services.analysis import confirmed_statements
from modules.context import CareerContextEngine, CareerContextPurpose
from tests.ai_stubs import enable_ai, record_requests
from tests.api_test_helpers import api_client

JOB = "Vaga: Desenhista\nRequisitos:\n- AutoCAD\n"
RESUME = "Ana Fictícia\nExperiência\nAtendente de loja"
OTHERS = [f"Curso livre de ofício número {index}" for index in range(30)]


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch, tmp_path: Any) -> Any:
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    return api_client()


def _confirm(client: Any, title: str, **fields: Any) -> None:
    saved = client.post("/api/v1/profile/items", json={"type": "skill", "title": title, **fields})
    assert saved.status_code == 200, saved.text


def _a_long_profile(client: Any) -> None:
    for title in OTHERS:
        _confirm(client, title, evidence="Certificado guardado.")
    # The least certain one was the first to be cut.
    _confirm(client, "AutoCAD", confidence="medium")


def _data(client: Any, path: str, **payload: Any) -> dict[str, Any]:
    response = client.post(f"/api/v1/{path}", json=payload)
    assert response.status_code == 200, response.text
    return response.json()["data"]


def test_ats_sees_every_confirmed_fact(client: Any) -> None:
    _a_long_profile(client)

    ats = _data(client, "ats/analyze", resume_text=RESUME, job_text=JOB, job_keywords=["AutoCAD"])

    assert ats["context_evidence_keywords"] == ["AutoCAD"]
    [autocad] = ats["report"]["adherence"]["items"]
    assert autocad["requirement"] == "AutoCAD"
    assert autocad["status"] != "missing"
    assert ats["evidence_used"][0]["title"] == "AutoCAD"
    assert len(ats["evidence_used"]) <= 20  # the trace keeps the closest ones, not the Profile


def test_match_receives_every_confirmed_fact(client: Any) -> None:
    _a_long_profile(client)

    match = _data(client, "match/analyze", resume_text=RESUME, job_text=JOB)

    assert match["context_evidence_count"] == 31


def test_facts_read_from_the_same_document_stay_apart(client: Any) -> None:
    for title in ("Solda", "Torno", "Fresa"):
        _confirm(client, title, source="resume", source_ref="curriculo-ficticio.pdf")
    for company in ("Oficina Aurora", "Oficina Boreal"):
        _confirm(
            client,
            "Torneiro",
            type="experience",
            description=f"Trabalho na {company}.",
            source="resume",
            source_ref="curriculo-ficticio.pdf",
        )

    statements = confirmed_statements("Solda, Torno e Fresa")

    assert {"Solda", "Torno", "Fresa"} <= set(statements)
    assert len([text for text in statements if text.startswith("Torneiro")]) == 2


def test_tailoring_uses_the_facts_closest_to_the_vacancy_and_says_how_many(client: Any) -> None:
    _a_long_profile(client)

    tailor = _data(
        client,
        "resume/tailor",
        target_role="Desenhista",
        job_text=JOB,
        evidence_text="Atendente de loja.",
    )

    assert "autocad" in [keyword.casefold() for keyword in tailor["tailor"]["keywords_added"]]
    assert tailor["evidence_used"][0]["title"] == "AutoCAD"
    assert tailor["confirmed_facts_total"] == 31
    assert 0 < tailor["confirmed_facts_used"] < 31


def test_a_short_profile_is_used_whole(client: Any) -> None:
    for title in ("AutoCAD", "Costura", "Pintura"):
        _confirm(client, title)

    tailor = _data(
        client, "resume/tailor", target_role="Desenhista", job_text=JOB, evidence_text="Loja."
    )

    assert (tailor["confirmed_facts_used"], tailor["confirmed_facts_total"]) == (3, 3)


def test_what_is_counted_is_what_the_provider_receives(client: Any, monkeypatch: Any) -> None:
    _a_long_profile(client)
    _confirm(client, "Tenho uma condição de saúde", type="constraint", sensitive=True)
    enable_ai("openai", memory=True)
    sent = record_requests(monkeypatch, {"suggested_bullets": ["Usou AutoCAD."]})

    tailor = _data(
        client, "resume/tailor", target_role="Desenhista", job_text=JOB, evidence_text="Loja."
    )

    [request] = sent
    received = [title for title in [*OTHERS, "AutoCAD"] if f"- {title} " in request]
    assert len(received) == tailor["confirmed_facts_used"]
    assert "AutoCAD" in received
    assert "condição de saúde" not in request
    assert tailor["confirmed_facts_total"] == 31


def test_no_fact_is_counted_when_none_went_to_the_provider(client: Any, monkeypatch: Any) -> None:
    _a_long_profile(client)
    enable_ai("openai", memory=False)
    sent = record_requests(monkeypatch, {"suggested_bullets": ["Atendeu clientes."]})

    tailor = _data(
        client, "resume/tailor", target_role="Desenhista", job_text=JOB, evidence_text="Loja."
    )

    assert not any(title in sent[0] for title in OTHERS)
    # The local suggestions still stand on them.
    assert tailor["confirmed_facts_used"] > 0


def test_ranking_prefers_what_the_vacancy_names_and_keeps_the_order_of_the_rest(
    client: Any,
) -> None:
    for title in ("Costura", "Desenhos técnicos", "Pintura", "Leitura de desenho mecânico"):
        _confirm(client, title)

    context = CareerContextEngine().build(CareerContextPurpose.TAILOR, max_evidence=2_000)
    ranked = context.ranked_for("Vaga para desenho mecânico")

    titles = [item.title for item in ranked.evidence]
    assert titles[:2] == ["Leitura de desenho mecânico", "Desenhos técnicos"]
    assert set(titles) == {item.title for item in context.evidence}
