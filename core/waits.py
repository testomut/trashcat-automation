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
    is kept and reported, so a real error is not hidden behind a bare timeout. AssertionError is the exception:
    a probe raises it for a state that will not fix itself, and it ends the wait at once.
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
        except AssertionError:
            raise  # a broken invariant (e.g. the run got paused) is a failure, not "not yet"
        except Exception as exc:
            last_error = exc
        if clock() >= deadline:
            detail = f"last error: {last_error!r}" if last_error else f"last value: {last_value!r}"
            raise GameWaitTimeoutError(
                f"Timed out after {timeout:.1f}s ({attempts} attempts) waiting for {description}; {detail}"
            ) from last_error
        sleep(interval)


def hold(
    probe: Callable[[], T],
    predicate: Callable[[T], bool],
    *,
    duration: float,
    interval: float = 0.2,
    description: str,
    clock: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
) -> T:
    """Check that `predicate(probe())` stays true for `duration` seconds; fail on the first value that breaks it.

    This is for "nothing must happen" rules (no score during pause, no second life lost). The duration is the
    observation window the rule is checked over, not a guess at when the game is ready.
    """
    deadline = clock() + duration
    while True:
        value = probe()
        assert predicate(value), f"Failed to hold {description}! Actual: {value!r}"
        if clock() >= deadline:
            return value
        sleep(interval)


def hold_while(
    condition: Callable[[], bool],
    invariant: Callable[[], bool],
    *,
    timeout: float,
    interval: float = 0.1,
    description: str,
    clock: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
) -> int:
    """Check `invariant()` on every poll for as long as `condition()` is true; return the number of checks.

    For rules bounded by a game state rather than a fixed time (no life lost while the post-hit invincibility
    lasts). Fails if the invariant breaks, or if the condition never ends within `timeout`.
    """
    deadline = clock() + timeout
    checks = 0
    while condition():
        checks += 1
        assert invariant(), f"Failed to hold {description} (broken at check {checks})"
        if clock() >= deadline:
            raise GameWaitTimeoutError(f"{description}: the condition still held after {timeout:.1f}s")
        sleep(interval)
    return checks
