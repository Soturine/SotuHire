"""Ask the configured model which line speaks to each requirement the rules left open.

The request carries numbered requirements and numbered lines, without the lines that only hold
contact data. The answer is checked against what was sent, nothing is stored on disk, and any
failure leaves the answer of the rules as it was.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
from collections import OrderedDict
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor, wait
from threading import Lock

from modules.ai.providers.base import AIProvider
from modules.ai.schemas.requirement_review import RequirementReading, RequirementReviewOutput

PROMPT_ID = "requirement_review_v1"
MAX_REQUIREMENTS = 40
MAX_LINES = 300
MAX_LINE = 500
BUDGET_SECONDS = 24.0
# A small model on the person's own machine reads a few at a time better than all at once.
_BATCH = {"ollama": 5, "lm_studio": 5, "openai_compatible": 5}
_CONTACT = re.compile(
    r"[\w.+-]+@[\w-]+\.\w+|(?:https?://|www\.|linkedin\.com|github\.com)\S*|"
    r"(?:\+\d{1,3}[ .-]?)?\(?\d{2,3}\)?[ .-]?\d{4,5}[ .-]\d{4}\b|\b\d{3}\.\d{3}\.\d{3}-\d{2}\b",
    re.IGNORECASE,
)
_CACHE: OrderedDict[str, list[RequirementReading]] = OrderedDict()
_CACHE_SIZE = 64
_CACHE_LOCK = Lock()


class ProviderMeaningReader:
    """One review: remembers what it asked, so a second pass over the same text costs nothing."""

    def __init__(self, provider: AIProvider, *, budget_seconds: float = BUDGET_SECONDS) -> None:
        self.provider = provider
        self.budget_seconds = budget_seconds
        self.asked = 0
        self.answered = 0
        self.lines_left_out = 0
        self.error: Exception | None = None
        self.timed_out = False
        self._known: dict[str, tuple[RequirementReading, str]] = {}
        self._seen: set[str] = set()

    def read(
        self, requirements: Sequence[str], lines: Sequence[str]
    ) -> dict[str, tuple[RequirementReading, str]]:
        useful = [line for line in lines if line.strip() and not _CONTACT.search(line)]
        sent = [line for line in useful if len(line) <= MAX_LINE][:MAX_LINES]
        new = [text for text in dict.fromkeys(requirements) if text not in self._seen]
        if new and sent:
            self.lines_left_out = max(self.lines_left_out, len(useful) - len(sent))
            self._ask(new, sent)
        present = set(lines)
        return {
            text: self._known[text]
            for text in requirements
            if text in self._known and self._known[text][1] in present
        }

    @property
    def coverage(self) -> str:
        """What was not read by the model, in the words the person sees."""
        parts = []
        if self.answered < self.asked and self.error is None:
            parts.append(f"A IA leu {self.answered} de {self.asked} requisitos em aberto a tempo.")
        if self.lines_left_out:
            parts.append(f"{self.lines_left_out} linha(s) longas demais não foram enviadas à IA.")
        return " ".join(parts)

    def _ask(self, requirements: list[str], lines: list[str]) -> None:
        chosen = requirements[:MAX_REQUIREMENTS]
        self._seen.update(requirements)
        self.asked += len(requirements)
        size = _BATCH.get(self.provider.name, MAX_REQUIREMENTS)
        batches = [chosen[start : start + size] for start in range(0, len(chosen), size)]
        pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="meaning")
        started = time.monotonic()
        futures = {pool.submit(self._call, batch, lines, started): batch for batch in batches}
        done, late = wait(futures, timeout=self.budget_seconds)
        pool.shutdown(wait=False, cancel_futures=True)
        self.timed_out = self.timed_out or bool(late)
        for future in done:
            batch = futures[future]
            try:
                readings = future.result()
            except Exception as error:  # any provider failure keeps the answer of the rules
                self.error = error
                continue
            self.answered += len(batch)
            for reading in readings:
                if 1 <= reading.requirement <= len(batch) and 1 <= reading.line <= len(lines):
                    self._known.setdefault(
                        batch[reading.requirement - 1], (reading, lines[reading.line - 1])
                    )

    def _call(self, batch: list[str], lines: list[str], started: float) -> list[RequirementReading]:
        from modules.ai.prompt_loader import default_prompt_registry

        spec = default_prompt_registry().get(PROMPT_ID)
        payload: dict[str, object] = {
            "requirements": "\n".join(f"{n}. {text}" for n, text in enumerate(batch, 1)),
            "lines": "\n".join(f"{n}. {text}" for n, text in enumerate(lines, 1)),
        }
        # The provider, its address and the prompt are part of the key: answers never cross them.
        endpoint = getattr(getattr(self.provider, "endpoint", None), "base_url", "")
        identity = [self.provider.name, getattr(self.provider, "model", ""), endpoint, spec.version]
        key = hashlib.sha256(json.dumps([identity, payload]).encode()).hexdigest()
        with _CACHE_LOCK:
            if key in _CACHE:
                _CACHE.move_to_end(key)
                return _CACHE[key]
        if time.monotonic() - started > self.budget_seconds:
            raise TimeoutError("The review ran out of time before this part was sent.")
        output = self.provider.generate_structured(spec, payload)
        readings = RequirementReviewOutput.model_validate(output, from_attributes=True).readings
        with _CACHE_LOCK:
            _CACHE[key] = readings
            while len(_CACHE) > _CACHE_SIZE:
                _CACHE.popitem(last=False)
        return readings


def forget_readings() -> None:
    """Drop the answers kept in memory for this run of the app."""
    with _CACHE_LOCK:
        _CACHE.clear()


__all__ = ["BUDGET_SECONDS", "PROMPT_ID", "ProviderMeaningReader", "forget_readings"]
