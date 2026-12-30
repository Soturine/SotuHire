"""One time budget for everything a request asks of AI providers.

The local API answers within a fixed limit. Each provider had its own timeout, longer than that
limit and restarted by every retry and repair, so a slow provider cost the person the whole answer:
the local result was ready and was thrown away with the request.

`ai_deadline` opens a budget; nested ones can only shorten it. `within_ai_deadline` decorates a
provider's public methods, so a call made outside a request has a budget too. `call_with_deadline`
runs the network part and gives up on time even if the SDK does not.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar, copy_context
from functools import wraps
from typing import Concatenate, ParamSpec, TypeVar

from modules.ai.provider_errors import ProviderError, ProviderErrorCategory

T = TypeVar("T")
S = TypeVar("S")
P = ParamSpec("P")

# For a provider call that no request limits: a schedule, a script, the Companion.
DEFAULT_BUDGET_SECONDS = 60.0
# What is left of a request's limit after the AI: finish the local result and send the answer.
AI_SHARE_OF_REQUEST = 5 / 6
# Not worth starting a paid request that has less than this to finish.
MINIMUM_CALL_SECONDS = 1.0

_deadline: ContextVar[float | None] = ContextVar("sotuhire_ai_deadline", default=None)


class AiDeadlineExceeded(TimeoutError):
    """The time for AI in this request is over. Nothing should be retried."""

    def __init__(self) -> None:
        super().__init__("O provedor de IA não respondeu dentro do tempo desta operação.")


@contextmanager
def ai_deadline(seconds: float) -> Iterator[None]:
    """Give the enclosed work at most `seconds` of AI, or less if a budget is already running."""
    own = time.monotonic() + max(0.0, seconds)
    current = _deadline.get()
    token = _deadline.set(own if current is None else min(own, current))
    try:
        yield
    finally:
        _deadline.reset(token)


def remaining_ai_seconds() -> float:
    """Time left for AI; the default budget when none is running."""
    deadline = _deadline.get()
    return DEFAULT_BUDGET_SECONDS if deadline is None else max(0.0, deadline - time.monotonic())


def can_wait(seconds: float) -> bool:
    """Whether a call would still fit after this pause (a retry delay, a `Retry-After`)."""
    return remaining_ai_seconds() - seconds >= MINIMUM_CALL_SECONDS


def within_ai_deadline(
    method: Callable[Concatenate[S, P], T],
) -> Callable[Concatenate[S, P], T]:
    """Make retries and repair of one provider call share a budget, also outside a request."""

    @wraps(method)
    def bounded(self: S, /, *args: P.args, **kwargs: P.kwargs) -> T:
        with ai_deadline(DEFAULT_BUDGET_SECONDS):
            return method(self, *args, **kwargs)

    return bounded


def call_with_deadline(call: Callable[[], T]) -> T:
    """Run the network part of a call and stop waiting when the budget ends.

    `call` gives `remaining_ai_seconds()` to its transport. A transport's timeout counts from the last
    byte received, so it does not bound the total by itself: the wait here does. The thread left
    behind ends by the transport's timeout.
    """
    seconds = remaining_ai_seconds()
    if seconds < MINIMUM_CALL_SECONDS:
        raise AiDeadlineExceeded
    context = copy_context()
    results: list[T] = []
    errors: list[BaseException] = []

    def run() -> None:
        try:
            results.append(context.run(call))
        except BaseException as exc:  # noqa: BLE001 - raised again in the caller's thread
            errors.append(exc)

    worker = threading.Thread(target=run, name="sotuhire-ai-call", daemon=True)
    worker.start()
    worker.join(seconds)
    if errors:
        raise errors[0]
    if not results:
        raise AiDeadlineExceeded
    return results[0]


def deadline_error(
    exc: AiDeadlineExceeded, *, provider: str, model: str, attempt: int, max_attempts: int
) -> ProviderError:
    """The provider error of a call that ran out of budget; retrying cannot help."""
    return ProviderError(
        provider=provider,
        model=model,
        error_code="ai_deadline",
        error_type=type(exc).__name__,
        category=ProviderErrorCategory.TIMEOUT,
        retryable=False,
        sanitized_message=str(exc),
        attempt=attempt,
        max_attempts=max_attempts,
    )


__all__ = [
    "AI_SHARE_OF_REQUEST",
    "DEFAULT_BUDGET_SECONDS",
    "MINIMUM_CALL_SECONDS",
    "AiDeadlineExceeded",
    "ai_deadline",
    "call_with_deadline",
    "can_wait",
    "deadline_error",
    "remaining_ai_seconds",
    "within_ai_deadline",
]
