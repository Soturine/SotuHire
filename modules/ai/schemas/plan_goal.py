"""What an optional model may say about a request typed to the Copilot: which goal it is."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from modules.ai.schemas.common import StrictSchema

PlanGoal = Literal[
    "interview",
    "public_exam",
    "academic",
    "transition",
    "application",
    "resume",
    "portfolio",
    "follow_up",
    "search",
    "learning",
    "none",
]


class PlanGoalOutput(StrictSchema):
    """One goal from a closed list, and the subject copied from the request."""

    goal: PlanGoal
    topic: str = Field(max_length=80, description="Subject copied from the request, or empty.")


__all__ = ["PlanGoal", "PlanGoalOutput"]
