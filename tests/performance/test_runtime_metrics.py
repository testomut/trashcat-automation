"""Performance probes, limited to what the tools can really measure.

AltTester has no FPS, memory or CPU API. What it can read is Unity's own `Time.frameCount` and
`Time.unscaledDeltaTime`:
- frame rate: back-to-back windows of ~1 s (GameSession.sample_frames), each average exact from frameCount,
  no gaps between them, so a slow second is always seen as a low window;
- frame time: one sampled frame per window (unscaledDeltaTime). A single long frame between two samples is not
  seen; true per-frame minimum FPS would need a recorder inside the build. Reported, asserted only as a spike
  guard.

Budgets are relative to the game's own target (MusicPlayer.Start: Application.targetFrameRate = 30, a cap).
The ratios are ASSUMPTIONS (no requirement states them) and can be set from the environment.

PRF-001 and PRF-002 are the short regression checks; PRF-003 is the endurance run (marker `long`), with its
length set by PERF_ENDURANCE_S.
"""

from __future__ import annotations

import os
import time

import pytest

from components.track import Track
from fixtures.game import Run
from screens.main_menu_screen import MainMenuScreen
from services.game_session import FrameStats, GameSession
from utils.steps import step

pytestmark = [pytest.mark.e2e, pytest.mark.performance]

AVG_FPS_RATIO = float(os.environ.get("PERF_AVG_FPS_RATIO", "0.9"))  # average over a window set >= 90% target
MIN_FPS_RATIO = float(os.environ.get("PERF_MIN_FPS_RATIO", "0.75"))  # no ~1 s window below 75% of target
MAX_SAMPLED_FRAME_S = float(os.environ.get("PERF_MAX_SAMPLED_FRAME_S", "0.25"))  # spike guard: 4 FPS frame
SHORT_RUN_S = float(os.environ.get("PERF_SHORT_S", "10"))
ENDURANCE_S = float(os.environ.get("PERF_ENDURANCE_S", "120"))
MAX_DEGRADATION = float(os.environ.get("PERF_MAX_DEGRADATION", "0.1"))
MAX_RUN_START_S = float(os.environ.get("PERF_MAX_RUN_START_S", "10"))


def _verify_frame_budget(stats: FrameStats, target: int) -> None:
    assert stats.average_fps >= target * AVG_FPS_RATIO, (
        f"Failed to compare average FPS! Expected: >= {target * AVG_FPS_RATIO:.1f}, Actual: {stats.summary()}"
    )
    assert stats.min_fps >= target * MIN_FPS_RATIO, (
        f"Failed to compare slowest ~1 s window! Expected: >= {target * MIN_FPS_RATIO:.1f}, "
        f"Actual: {stats.summary()}"
    )
    assert max(stats.frame_times) <= MAX_SAMPLED_FRAME_S, (
        f"Failed to compare sampled frame time! Expected: <= {MAX_SAMPLED_FRAME_S * 1000:.0f} ms, "
        f"Actual: {stats.summary()}"
    )


@pytest.mark.case_id("PRF-001")
def test_frame_rate_while_running(started_run: Run, session: GameSession) -> None:
    """PRF-001 During a run, frame rate stays near the game's target in every ~1 s window"""
    with step("1. Read the game's target frame rate"):
        target = session.get_target_frame_rate()
    with step(f"2. Sample back-to-back ~1 s windows for {SHORT_RUN_S:.0f} s of running"):
        stats = session.sample_frames(SHORT_RUN_S)
        print(f"frame stats: {stats.summary()} (target {target})")
    with step("3. Average, slowest window and sampled frame times are within budget"):
        assert not session.is_paused(), "Run was paused during the measurement (focus loss? see KnownLimitations)"
        _verify_frame_budget(stats, target)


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


@pytest.mark.long
@pytest.mark.case_id("PRF-003")
def test_endurance_run_keeps_frame_rate(started_run: Run, session: GameSession) -> None:
    """PRF-003 Endurance: a long run (speed to max, segments recycled) keeps its frame rate to the end"""
    with step("1. Read the game's target frame rate"):
        target = session.get_target_frame_rate()
    with step(f"2. Sample back-to-back ~1 s windows for {ENDURANCE_S:.0f} s, checking the run is still going"):
        stats = FrameStats()
        end = time.monotonic() + ENDURANCE_S
        while time.monotonic() < end:
            chunk = session.sample_frames(min(10.0, max(1.0, end - time.monotonic())))
            assert not session.is_paused(), (
                f"Run was paused after {len(stats.windows)} windows (focus loss? see KnownLimitations)"
            )
            assert started_run.track.is_moving(), "Failed to compare TrackManager.isMoving! Expected: True"
            stats.windows += chunk.windows
            stats.frame_times += chunk.frame_times
        print(f"frame stats: {stats.summary()} (target {target})")
    with step("3. Whole run within the frame budget"):
        _verify_frame_budget(stats, target)
    with step(f"4. The last third is not slower than the first third by more than {MAX_DEGRADATION:.0%}"):
        third = max(1, len(stats.windows) // 3)
        first = sum(stats.windows[:third]) / third
        last = sum(stats.windows[-third:]) / third
        assert last >= first * (1 - MAX_DEGRADATION), (
            f"Failed to compare FPS degradation! Expected: last third >= {first * (1 - MAX_DEGRADATION):.1f} "
            f"(first third {first:.1f}), Actual: {last:.1f}"
        )
