"""Run progress: distance and score grow while running and the HUD shows the game's own values.

The game values change every frame, so a HUD reading is compared with component readings taken just before
and just after it: the HUD must lie between them. This avoids a flaky "equal at the same instant" check.
"""

from __future__ import annotations

import math

import pytest

from fixtures.game import Run
from utils.steps import step

pytestmark = [pytest.mark.e2e, pytest.mark.gameplay, pytest.mark.positive]

MIN_PROGRESS_M = 20.0


@pytest.mark.case_id("GMP-010")
def test_distance_and_score_grow_while_running(started_run: Run) -> None:
    """GMP-010 Distance and score increase during a run"""
    with step("1. Remember distance and score"):
        distance_before = started_run.track.get_distance()
        score_before = started_run.track.get_score()
    with step(f"2. Wait until the character runs {MIN_PROGRESS_M:.0f} m"):
        started_run.track.wait_until_distance_grows(MIN_PROGRESS_M)
    with step("3. Score grew too"):
        score_after = started_run.track.get_score()
        assert score_after > score_before, (
            f"Failed to compare score after {MIN_PROGRESS_M} m! Expected: > {score_before}, Actual: {score_after}"
            f" (distance was {distance_before:.1f})"
        )


@pytest.mark.ui
@pytest.mark.case_id("GMP-011")
def test_hud_distance_matches_the_track(started_run: Run) -> None:
    """GMP-011 HUD distance shows TrackManager.worldDistance rounded down"""
    with step("1. Read the track, the HUD, then the track again"):
        before = math.floor(started_run.track.get_distance())
        shown = started_run.hud.get_distance_text()
        after = math.floor(started_run.track.get_distance())
    with step("2. The HUD value lies between the two track readings"):
        assert before <= shown <= after, (
            f"Failed to compare HUD distance! Expected: between {before} and {after}, Actual: {shown}"
        )


@pytest.mark.ui
@pytest.mark.case_id("GMP-012")
def test_hud_score_matches_the_track(started_run: Run) -> None:
    """GMP-012 HUD score shows TrackManager.score"""
    with step("1. Let the score start counting"):
        started_run.track.wait_until_distance_grows(5.0)
    with step("2. Read the track, the HUD, then the track again"):
        before = started_run.track.get_score()
        shown = started_run.hud.get_score_text()
        after = started_run.track.get_score()
    with step("3. The HUD value lies between the two track readings"):
        assert before <= shown <= after, (
            f"Failed to compare HUD score! Expected: between {before} and {after}, Actual: {shown}"
        )
