"""An optional model may only name the goal of a request; the steps stay those of the rules."""

from __future__ import annotations

from pathlib import Path

import pytest
from modules.ai.exceptions import ProviderUnavailableError
from modules.copilot_v2.planning import _GOALS
from modules.copilot_v2.service import CareerCopilot
from tests.ai_stubs import enable_ai, record_requests
from tests.api_test_helpers import api_client

UNKNOWN = "Vou falar com a gerente na terça"


class Model:
    name = "gemini"

    def __init__(self, answer: object) -> None:
        self.answer = answer
        self.asked: list[object] = []

    def generate_structured(self, spec: object, payload: object) -> object:
        self.asked.append(payload)
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


@pytest.fixture
def copilot(tmp_path: Path) -> CareerCopilot:
    return CareerCopilot(tmp_path / "career.sqlite3")


def test_the_model_names_a_goal_and_the_rules_give_the_steps(copilot: CareerCopilot) -> None:
    model = Model({"goal": "interview", "topic": ""})
    plan = copilot.plan(UNKNOWN, model)  # type: ignore[arg-type]
    allowed = {step.route for goal in _GOALS if goal.code == "interview" for step in goal.steps}

    assert plan.context_summary["goals"] == ["interview"]
    assert plan.context_summary["read_by"] == "gemini"
    assert allowed <= {step.payload["route"] for step in plan.steps}
    assert model.asked == [{"intent": UNKNOWN}]


def test_a_goal_the_rules_know_is_never_sent(copilot: CareerCopilot) -> None:
    model = Model({"goal": "learning", "topic": ""})
    plan = copilot.plan("Preparar entrevista", model)  # type: ignore[arg-type]
    assert (plan.context_summary["goals"], model.asked) == (["interview"], [])


@pytest.mark.parametrize(
    "answer",
    [
        {"goal": "none", "topic": ""},
        {"goal": "delete_everything", "topic": ""},
        {"goal": "interview"},
        {},
        ProviderUnavailableError("down"),
        TimeoutError(),
    ],
)
def test_a_useless_answer_leaves_the_general_review(copilot: CareerCopilot, answer: object) -> None:
    summary = copilot.plan(UNKNOWN, Model(answer)).context_summary  # type: ignore[arg-type]
    assert (summary["recognized"], summary["method"]) == (False, "local_rules")
    assert bool(summary["note"]) == (answer != {"goal": "none", "topic": ""})


def test_the_subject_is_a_piece_of_the_sentence_or_nothing(copilot: CareerCopilot) -> None:
    sentence = "Não aguento o balcão, penso em eletricista"
    real = copilot.plan(sentence, Model({"goal": "transition", "topic": "Eletricista"}))  # type: ignore[arg-type]
    made_up = copilot.plan(sentence, Model({"goal": "transition", "topic": "engenharia"}))  # type: ignore[arg-type]
    piece = copilot.plan(sentence, Model({"goal": "transition", "topic": "eletric"}))  # type: ignore[arg-type]
    assert real.context_summary["topic"] == "Eletricista"
    assert (made_up.context_summary["topic"], piece.context_summary["topic"]) == ("", "")


def test_nothing_is_sent_without_the_button(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    sent = record_requests(monkeypatch, {"goal": "interview", "topic": ""})
    enable_ai("openai")
    client = api_client()

    first = client.post("/api/v2/copilot/plans", json={"intent": UNKNOWN}).json()["data"]
    assert (first["context_summary"]["recognized"], sent) == (False, [])

    asked = client.post("/api/v2/copilot/plans", json={"intent": UNKNOWN, "use_ai": True})
    assert asked.json()["data"]["context_summary"]["goals"] == ["interview"]
    assert len(sent) == 1 and UNKNOWN in sent[0]


def test_a_cancelled_plan_says_so_in_portuguese(copilot: CareerCopilot) -> None:
    plan = copilot.plan(UNKNOWN)
    assert copilot.transition_plan(plan.plan_id, "cancel").status == "cancelled"
    with pytest.raises(ValueError, match="já foi concluído ou cancelado"):
        copilot.transition_plan(plan.plan_id, "cancel")
