"""Ask the configured model which career goal a sentence is about.

Used only when the rules recognized none and the person pressed the button that names who will read
the sentence. Nothing else is sent. The model picks from a closed list: the screens and the steps
come from ``modules/copilot_v2/planning.py``, whatever it answers.
"""

from __future__ import annotations

from dataclasses import dataclass

from modules.ai.providers.base import AIProvider
from modules.ai.requirement_review import failure_text
from modules.ai.schemas.plan_goal import PlanGoalOutput
from modules.core.text_utils import normalize_text

PROMPT_ID = "plan_goal_v1"
MAX_INTENT = 500
_WITH_TOPIC = {"transition", "academic", "learning"}


@dataclass(frozen=True, slots=True)
class GoalReading:
    goal: str = ""
    topic: str = ""
    failure: str = ""


def read_goal(provider: AIProvider, intent: str) -> GoalReading:
    """Classify the sentence, or say who did not answer and why."""
    from modules.ai.prompt_loader import default_prompt_registry

    try:
        output = provider.generate_structured(
            default_prompt_registry().get(PROMPT_ID), {"intent": intent[:MAX_INTENT]}
        )
        answer = PlanGoalOutput.model_validate(output, from_attributes=True)
    except Exception as error:  # any provider failure keeps the plan of the rules
        return GoalReading(failure=failure_text(provider.name, error))
    if answer.goal == "none":
        return GoalReading()
    topic = " ".join(answer.topic.split()) if answer.goal in _WITH_TOPIC else ""
    # The subject is the person's own words or nothing: a word the model added is not shown.
    if f" {normalize_text(topic)} " not in f" {normalize_text(intent)} ":
        topic = ""
    return GoalReading(goal=answer.goal, topic=topic)


__all__ = ["PROMPT_ID", "GoalReading", "read_goal"]
