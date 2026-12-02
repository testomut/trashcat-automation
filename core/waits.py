"""Condition-based polling. The framework never sleeps a fixed time to "let the game catch up"."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import TypeVar

from core.exceptions import GameWaitTimeoutError

T = TypeVar("T")


def wait_until(
    probe: Callable[[], T],
    predicate: Callable[[T], bool] = bool,
    *,
    timeout: float,
    interval: float = 0.2,
    description: str,
    clock: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
) -> T:
    """Call `probe` until `predicate(value)` holds; return that value.

    Exceptions from `probe` count as "not yet" (an object may not exist while a scene loads), but the last one
    is kept and reported, so a real error is not hidden behind a bare timeout.
    """
    deadline = clock() + timeout
    last_value: object = None
    last_error: BaseException | None = None
    attempts = 0
    while True:
        attempts += 1
        try:
            value = probe()
            if predicate(value):
                return value
            last_value, last_error = value, None
        except Exception as exc:
            last_error = exc
        if clock() >= deadline:
            detail = f"last error: {last_error!r}" if last_error else f"last value: {last_value!r}"
            raise GameWaitTimeoutError(
                f"Timed out after {timeout:.1f}s ({attempts} attempts) waiting for {description}; {detail}"
            ) from last_error
        sleep(interval)
