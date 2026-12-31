"""What was read from a document, what was not, and what that means for automated screening."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

# problem: content is missing from the text; attention: read here, but another parser may not;
# info: worth knowing.
Severity = Literal["problem", "attention", "info"]
FindingCode = Literal[
    "no_text",
    "page_is_image",
    "page_read_by_ocr",
    "page_read_in_part",
    "page_not_read",
    "columns_read_separately",
    "columns_unconfirmed",
    "table",
    "contact_outside_body",
    "text_box",
    "diagram",
    "embedded_document",
    "images",
    "hidden_links",
    "replaced_characters",
    "external_relations",
    "active_content",
    "fields_left_out",
]


class ReadabilityFinding(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: FindingCode
    severity: Severity
    message: str
    pages: list[int] = Field(default_factory=list)


class OmittedText(BaseModel):
    """Text left out on purpose, kept here so nothing disappears silently."""

    model_config = ConfigDict(extra="forbid")

    page: int
    text: str
    reason: Literal["repeated_header_or_footer", "page_number", "hidden_text"]


class DocumentReadability(BaseModel):
    """Local reading of one file. It says nothing about any specific commercial ATS."""

    model_config = ConfigDict(extra="forbid")

    parser: str
    pages_total: int = Field(ge=0)
    pages_with_text: int = Field(ge=0)
    words: int = Field(ge=0)
    links: list[str] = Field(default_factory=list)
    omitted: list[OmittedText] = Field(default_factory=list)
    findings: list[ReadabilityFinding] = Field(default_factory=list)

    @property
    def complete(self) -> bool:
        return not any(finding.severity == "problem" for finding in self.findings)
