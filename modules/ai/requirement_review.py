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
from contextvars import copy_context
from threading import Lock

from modules.ai.deadline import remaining_ai_seconds
from modules.ai.provider_errors import ProviderCallError, ProviderErrorCategory
from modules.ai.providers.base import AIProvider
from modules.ai.schemas.requirement_review import RequirementReading, RequirementReviewOutput

PROVIDER_NAMES = {
    "gemini": "Gemini",
    "openai": "OpenAI",
    "anthropic": "Claude",
    "ollama": "Ollama",
    "lm_studio": "LM Studio",
    "openai_compatible": "O servidor local de IA",
}
_REASONS = {
    ProviderErrorCategory.AUTHENTICATION: "{0} recusou a chave salva. O resultado é só das regras locais.",
    ProviderErrorCategory.PERMISSION: "{0} não liberou este modelo para a sua chave. O resultado é só das regras locais.",
    ProviderErrorCategory.INSUFFICIENT_QUOTA: "{0} informou que a cota da conta acabou. O resultado é só das regras locais.",
    ProviderErrorCategory.BILLING_REQUIRED: "{0} pediu para ativar a cobrança da conta. O resultado é só das regras locais.",
    ProviderErrorCategory.PROJECT_LIMIT: "{0} informou que o limite do projeto acabou. O resultado é só das regras locais.",
    ProviderErrorCategory.RATE_LIMIT: "{0} pediu para esperar antes de novas consultas. O resultado é só das regras locais.",
    ProviderErrorCategory.MODEL_NOT_FOUND: "{0} não tem o modelo escolhido. O resultado é só das regras locais.",
    ProviderErrorCategory.MODEL_UNAVAILABLE: "{0} está com o modelo indisponível agora. O resultado é só das regras locais.",
    ProviderErrorCategory.SAFETY_BLOCK: "{0} se recusou a ler este texto. O resultado é só das regras locais.",
    ProviderErrorCategory.SCHEMA_INVALID: "{0} respondeu fora do formato combinado. O resultado é só das regras locais.",
    ProviderErrorCategory.EMPTY_RESPONSE: "{0} devolveu uma resposta vazia. O resultado é só das regras locais.",
    ProviderErrorCategory.TRUNCATED_RESPONSE: "{0} cortou a resposta no meio. O resultado é só das regras locais.",
    ProviderErrorCategory.TIMEOUT: "{0} não respondeu a tempo. O resultado é só das regras locais.",
}
_NO_ANSWER = "{0} não respondeu. O resultado é só das regras locais."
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
# Two to six capitalised words and nothing else, as a name is written at the top of a resume.
_NAME_WORD = r"(?:[^\W\d_a-z][^\W\d_]*\.?|d[aeo]s?|e)"
_NAME = re.compile(rf"{_NAME_WORD}(?: {_NAME_WORD}){{1,5}}")
_Found = dict[str, tuple[RequirementReading, str]]
_CACHE: OrderedDict[str, list[RequirementReading]] = OrderedDict()
_CACHE_SIZE = 64
_CACHE_LOCK = Lock()


def _without_contact(lines: Sequence[str]) -> list[str]:
    """Drop the lines that say who the person is; none of them answers a requirement."""
    filled = [line for line in lines if line.strip()]
    contact = [bool(_CONTACT.search(line)) for line in filled]
    # The name has no pattern of its own: it is the first line, right above the contact ones.
    named = any(contact[1:6]) and _NAME.fullmatch(filled[0].strip()) is not None
    return [
        line
        for position, line in enumerate(filled)
        if not contact[position] and not (named and position == 0)
    ]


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
        useful = _without_contact(lines)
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
        if self.answered < self.asked and self.error is None:
            return (
                f"A IA leu {self.answered} de {self.asked} requisitos em aberto a tempo. "
                "Analise de novo para ela ler o resto."
            )
        if self.lines_left_out:
            return f"{self.lines_left_out} linha(s) passaram do limite e não foram enviadas à IA."
        return ""

    @property
    def failure(self) -> str:
        """Say who did not answer and why, without the text a provider puts in its errors."""
        if self.answered or (self.error is None and not self.timed_out):
            return ""
        return failure_text(self.provider.name, self.error or TimeoutError())

    def _ask(self, requirements: list[str], lines: list[str]) -> None:
        chosen = requirements[:MAX_REQUIREMENTS]
        self._seen.update(requirements)
        self.asked += len(requirements)
        size = _BATCH.get(self.provider.name, MAX_REQUIREMENTS)
        batches = [chosen[start : start + size] for start in range(0, len(chosen), size)]
        pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="meaning")
        started = time.monotonic()
        # Each worker needs its own copy of the context: the time left for AI in this request.
        futures = {
            pool.submit(copy_context().run, self._read_batch, batch, lines, started): batch
            for batch in batches
        }
        done, late = wait(futures, timeout=min(self.budget_seconds, remaining_ai_seconds()))
        pool.shutdown(wait=False, cancel_futures=True)
        self.timed_out = self.timed_out or bool(late)
        for future in done:
            try:
                found = future.result()
            except Exception as error:  # any provider failure keeps the answer of the rules
                self.error = error
                continue
            self.answered += len(futures[future])
            for requirement, answer in found.items():
                self._known.setdefault(requirement, answer)

    def _read_batch(self, batch: list[str], lines: list[str], started: float) -> _Found:
        """Find a line for each requirement; a local model then reads each link again by itself.

        With forty lines in sight a small model tied "inventory" to "I deliver pizza"; shown only
        those two, it took that back. A local call is free. A paid service gets one call: forty more
        per analysis would spend the quota of the person's account.
        """
        found = _answers(batch, lines, self._call(batch, lines, started))
        if self.provider.name not in _BATCH or len(lines) == 1:
            return found
        for requirement, (reading, line) in list(found.items()):
            if reading.link in {"same", "equivalent"}:
                del found[requirement]
                found |= _answers([requirement], [line], self._call([requirement], [line], started))
        return found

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


def _answers(
    batch: Sequence[str], lines: Sequence[str], readings: Sequence[RequirementReading]
) -> _Found:
    found: _Found = {}
    for reading in readings:
        if 1 <= reading.requirement <= len(batch) and 1 <= reading.line <= len(lines):
            found.setdefault(batch[reading.requirement - 1], (reading, lines[reading.line - 1]))
    return found


def failure_text(provider: str, error: Exception) -> str:
    """Who did not answer and why, in the words the person sees."""
    name = PROVIDER_NAMES.get(provider, "A IA")
    if isinstance(error, ProviderCallError):
        return _REASONS.get(error.error.category, _NO_ANSWER).format(name)
    if isinstance(error, TimeoutError):
        return _REASONS[ProviderErrorCategory.TIMEOUT].format(name)
    return _NO_ANSWER.format(name)


def forget_readings() -> None:
    """Drop the answers kept in memory for this run of the app."""
    with _CACHE_LOCK:
        _CACHE.clear()


__all__ = [
    "BUDGET_SECONDS",
    "PROMPT_ID",
    "ProviderMeaningReader",
    "failure_text",
    "forget_readings",
]
