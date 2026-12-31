"""What an optional model may say about each requirement: a classification, never a verdict.

The model points at a numbered line and classifies it. It cannot write evidence, quote text or
answer "met": the code reads the line back from the person's own document and decides.
"""

from __future__ import annotations

from typing import ClassVar, Literal

from pydantic import Field

from modules.ai.schemas.common import StrictSchema


class RequirementReading(StrictSchema):
    """One requirement read against the numbered lines."""

    requirement: int = Field(ge=1, description="Number of the requirement.")
    line: int = Field(ge=0, description="Number of the line that speaks to it; 0 when none does.")
    link: Literal["same", "equivalent", "related", "unrelated", "denied"]
    who: Literal["candidate", "someone_else", "unclear"]
    when: Literal["done_or_current", "in_progress", "planned", "expired"]
    depth: Literal["practice", "training_only", "limited"]


class RequirementReviewOutput(StrictSchema):
    # "No line speaks to any of them": the prompt asks to leave those out.
    EMPTY_IS_AN_ANSWER: ClassVar[bool] = True

    readings: list[RequirementReading] = Field(max_length=60)


__all__ = ["RequirementReading", "RequirementReviewOutput"]
