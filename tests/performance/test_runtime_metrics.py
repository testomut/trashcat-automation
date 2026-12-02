"""Performance probes limited to what the tools can really measure.

AltTester has no FPS or memory API. What it can read is Unity's own `Time.frameCount`, so the average frame
rate over a window is (frames rendered) / (wall-clock seconds). Wall-clock timings of user flows are measured
on the test side and include the AltTester round trip; they are budgets for regressions, not benchmarks.

The frame-rate budget is relative to the game's own target: TrashCat sets Application.targetFrameRate = 30
(MusicPlayer.Start), so it can never exceed ~30 FPS and an absolute "30" budget would sit exactly on the cap.
The 90% ratio and the run-start budget are ASSUMPTIONS (no requirement states them), read from the environment.
"""

from __future__ import annotations

import os
import time

import pytest

from components.track import Track
from fixtures.game import Run
from screens.main_menu_screen import MainMenuScreen
from services.game_session import GameSession
from utils.steps import step

pytestmark = [pytest.mark.e2e, pytest.mark.performance]

MIN_FPS_RATIO = float(os.environ.get("PERF_MIN_FPS_RATIO", "0.9"))
FPS_WINDOW_S = 5.0
MAX_RUN_START_S = float(os.environ.get("PERF_MAX_RUN_START_S", "10"))


@pytest.mark.case_id("PRF-001")
def test_average_frame_rate_while_running(started_run: Run, session: GameSession) -> None:
    """PRF-001 Average frame rate during a run stays close to the game's target frame rate"""
    with step("1. Read the game's target frame rate"):
        target = session.get_target_frame_rate()
        budget = target * MIN_FPS_RATIO
    with step(f"2. Count frames over {FPS_WINDOW_S:.0f} s of running"):
        fps = session.measure_frame_rate(FPS_WINDOW_S)
    with step("3. Compare with the budget"):
        print(f"average FPS while running: {fps:.1f} (target {target}, budget {budget:.1f})")
        assert fps >= budget, (
            f"Failed to compare average FPS! Expected: >= {budget:.1f} ({MIN_FPS_RATIO:.0%} of target {target}), "
            f"Actual: {fps:.1f}"
        )


@pytest.mark.case_id("PRF-002")
def test_time_from_run_tap_to_movement(
    session: GameSession, main_menu: MainMenuScreen, track: Track
) -> None:
    """PRF-002 Time from tapping Run! to the character moving stays within budget (includes the countdown)"""
    with step("1. Open a ready main menu"):
        session.reset_globals()
        main_menu.open()
        main_menu.wait_until_ready()
    with step("2. Tap Run! and time until TrackManager.isMoving"):
        started = time.monotonic()
        main_menu.press_run()
        track.wait_until_moving(timeout=MAX_RUN_START_S * 2)
        elapsed = time.monotonic() - started
    with step("3. Compare with the budget"):
        print(f"run start time: {elapsed:.2f} s")
        assert elapsed <= MAX_RUN_START_S, (
            f"Failed to compare run start time! Expected: <= {MAX_RUN_START_S} s, Actual: {elapsed:.2f} s"
        )


LONG_SESSION_S = float(os.environ.get("PERF_LONG_SESSION_S", "120"))
MAX_DEGRADATION = float(os.environ.get("PERF_MAX_DEGRADATION", "0.1"))
CHECKPOINT_S = 30.0


def _verify_still_running(run: Run, session: GameSession, window: int) -> None:
    """A paused run renders at full frame rate, so an FPS window taken while paused would be meaningless."""
    assert not session.is_paused(), (
        f"Run was paused around FPS window {window} (focus loss on the test machine? see KnownLimitations)"
    )
    assert run.track.is_moving(), f"Failed to compare TrackManager.isMoving at window {window}! Expected: True"


@pytest.mark.long
@pytest.mark.case_id("PRF-003")
def test_long_session_keeps_frame_rate(started_run: Run, session: GameSession) -> None:
    """PRF-003 A long run (speed rising to max, segments spawned and recycled) does not degrade the frame rate"""
    with step("1. Read the game's target frame rate and measure the first window"):
        target = session.get_target_frame_rate()
        first = session.measure_frame_rate(FPS_WINDOW_S)
    samples = [first]
    with step(f"2. Keep running for {LONG_SESSION_S:.0f} s, measuring a window every {CHECKPOINT_S:.0f} s"):
        started = time.monotonic()
        while time.monotonic() - started < LONG_SESSION_S:
            time.sleep(max(0.0, CHECKPOINT_S - FPS_WINDOW_S))  # the run itself is the load under test
            _verify_still_running(started_run, session, len(samples))
            samples.append(session.measure_frame_rate(FPS_WINDOW_S))
            _verify_still_running(started_run, session, len(samples))
        print("FPS windows: " + ", ".join(f"{s:.1f}" for s in samples))
    with step("3. The run is still going and the last window is within the degradation budget of the first"):
        assert started_run.track.is_moving(), "Failed to compare TrackManager.isMoving! Expected: True"
        last, floor = samples[-1], min(samples)
        assert last >= first * (1 - MAX_DEGRADATION), (
            f"Failed to compare FPS degradation! Expected: last >= {first * (1 - MAX_DEGRADATION):.1f} "
            f"(first {first:.1f} - {MAX_DEGRADATION:.0%}), Actual: {last:.1f}; windows {samples}"
        )
        assert floor >= target * MIN_FPS_RATIO, (
            f"Failed to compare lowest FPS window! Expected: >= {target * MIN_FPS_RATIO:.1f}, Actual: {floor:.1f}"
        )
