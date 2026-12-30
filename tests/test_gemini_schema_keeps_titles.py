"""The schema sent to Gemini drops the keyword `title`, never a field that is called `title`."""

from __future__ import annotations

from typing import Any

import pytest
from modules.ai.prompt_loader import default_prompt_registry
from modules.ai.providers.gemini_provider import gemini_response_json_schema


def _fields(schema: Any, path: str = "") -> set[str]:
    found: set[str] = set()
    if isinstance(schema, dict):
        for group in ("properties", "$defs"):
            for name, nested in (schema.get(group) or {}).items():
                found.add(f"{path}/{group}/{name}")
                found |= _fields(nested, f"{path}/{group}/{name}")
    return found


@pytest.mark.parametrize("prompt_id", default_prompt_registry().list_prompt_ids())
def test_every_field_and_model_is_declared(prompt_id: str) -> None:
    spec = default_prompt_registry().get(prompt_id)
    original = spec.output_schema.model_json_schema()
    sent = gemini_response_json_schema(spec.output_schema)

    assert _fields(sent) == _fields(original)
    assert set(sent.get("required", [])) <= set(sent.get("properties", {}))
    assert "title" not in sent
