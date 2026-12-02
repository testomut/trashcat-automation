"""Offline checks of the polling helper: it returns as soon as the condition holds, and on timeout it reports
the last value or the last error instead of hiding it."""

from __future__ import annotations

import pytest

from core.exceptions import GameWaitTimeoutError
from core.waits import hold_while, wait_until


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += seconds


def test_returns_first_value_that_matches() -> None:
    clock = FakeClock()
    values = iter(["Loading...", "Loading...", "Run!"])
    result = wait_until(lambda: next(values), lambda v: v == "Run!", timeout=5, interval=1,
                        description="run text", clock=clock, sleep=clock.sleep)
    assert result == "Run!"
    assert clock.now == 2, f"Failed to compare elapsed polling time! Expected: 2, Actual: {clock.now}"


def test_timeout_reports_last_value() -> None:
    clock = FakeClock()
    with pytest.raises(GameWaitTimeoutError, match=r"last value: 'Loading\.\.\.'"):
        wait_until(lambda: "Loading...", lambda v: v == "Run!", timeout=1, interval=0.5,
                   description="run text", clock=clock, sleep=clock.sleep)


def test_timeout_reports_last_error_and_chains_it() -> None:
    clock = FakeClock()

    def broken() -> str:
        raise RuntimeError("socket closed")

    with pytest.raises(GameWaitTimeoutError, match="socket closed") as info:
        wait_until(broken, timeout=1, interval=0.5, description="anything", clock=clock, sleep=clock.sleep)
    assert isinstance(info.value.__cause__, RuntimeError)


def test_errors_before_success_are_tolerated() -> None:
    clock = FakeClock()
    answers: list[object] = [RuntimeError("not loaded"), "Run!"]

    def probe() -> object:
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    assert wait_until(probe, timeout=5, interval=1, description="x", clock=clock, sleep=clock.sleep) == "Run!"


def test_assertion_in_probe_ends_the_wait_at_once() -> None:
    calls = []

    def probe() -> int:
        calls.append(1)
        raise AssertionError("run paused")

    with pytest.raises(AssertionError, match="run paused"):
        wait_until(probe, timeout=5, interval=0, description="never")
    assert len(calls) == 1


def test_hold_while_checks_invariant_until_condition_ends() -> None:
    states = iter([True, True, False])
    checks = hold_while(lambda: next(states), lambda: True, timeout=5, interval=0, description="window")
    assert checks == 2


def test_hold_while_fails_when_invariant_breaks() -> None:
    lives = iter([2, 1])
    with pytest.raises(AssertionError, match="broken at check 2"):
        hold_while(lambda: True, lambda: next(lives) == 2, timeout=5, interval=0, description="lives == 2")


def test_hold_while_fails_when_condition_never_ends() -> None:
    clock = iter([0.0, 10.0, 20.0])
    with pytest.raises(GameWaitTimeoutError, match="still held"):
        hold_while(
            lambda: True, lambda: True, timeout=5, interval=0, description="window",
            clock=lambda: next(clock), sleep=lambda _: None,
        )
