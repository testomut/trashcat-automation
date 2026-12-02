"""Player controls during a run, driven by real input (arrow keys on standalone, swipes on Android).

The run is prepared by the `started_run` fixture (fixed seed, invincible). The checks read the game's own
state (`CharacterInputController`): lane, isJumping, isSliding. Jump and slide last a fraction of a second, so
the steps that observe them run the game in slow motion (Time.timeScale 0.3); this slows the game, it does not
change what the input does, and the `driver` fixture restores 1.0 after every test.
"""

from __future__ import annotations

import pytest

from core.driver import GameDriver
from fixtures.game import Run
from models.trashcat import LANE_LEFT, LANE_MIDDLE, LANE_RIGHT, MAX_LIVES, START_LANE
from utils.steps import step

pytestmark = [pytest.mark.e2e, pytest.mark.gameplay, pytest.mark.user_input]

SLOW_MOTION = 0.3
ACTION_TIMEOUT = 3.0
ACTION_END_TIMEOUT = 15.0  # ~7-8 m of track at slow motion


@pytest.mark.positive
@pytest.mark.case_id("GMP-001")
def test_run_starts_in_middle_lane_with_full_lives(started_run: Run) -> None:
    """GMP-001 A new run starts in the middle lane with all lives"""
    with step("1. Check the starting lane and lives"):
        started_run.character.verify_lane(START_LANE)
        lives = started_run.character.get_life()
        assert lives == MAX_LIVES, f"Failed to compare lives at run start! Expected: {MAX_LIVES}, Actual: {lives}"


@pytest.mark.positive
@pytest.mark.case_id("GMP-002")
def test_player_changes_lanes_left_and_right(started_run: Run) -> None:
    """GMP-002 Moving right then left twice walks the character across all three lanes"""
    with step("1. Move right"):
        started_run.player.move_right()
        started_run.character.verify_lane(LANE_RIGHT)
    with step("2. Move left back to the middle"):
        started_run.player.move_left()
        started_run.character.verify_lane(LANE_MIDDLE)
    with step("3. Move left to the left lane"):
        started_run.player.move_left()
        started_run.character.verify_lane(LANE_LEFT)


@pytest.mark.negative
@pytest.mark.case_id("GMP-003")
def test_player_cannot_leave_the_track(started_run: Run) -> None:
    """GMP-003 A move past either outer lane is ignored (ChangeLane keeps the lane in 0..2)"""
    with step("1. Go to the left lane, press left again at the edge, then right once"):
        started_run.player.move_left()
        started_run.character.verify_lane(LANE_LEFT)
        started_run.player.move_left()
        started_run.player.move_right()
    with step("2. The character is in the middle lane, so the extra left move was ignored"):
        # Had the edge move been accepted (lane -1), the right move would end in lane 0, not 1.
        started_run.character.verify_lane(LANE_MIDDLE)
    with step("3. Go to the right lane, press right again at the edge, then left once"):
        started_run.player.move_right()
        started_run.character.verify_lane(LANE_RIGHT)
        started_run.player.move_right()
        started_run.player.move_left()
    with step("4. The character is in the middle lane, so the extra right move was ignored"):
        started_run.character.verify_lane(LANE_MIDDLE)


@pytest.mark.positive
@pytest.mark.case_id("GMP-004")
def test_player_jumps(started_run: Run, driver: GameDriver) -> None:
    """GMP-004 Jump input makes the character jump"""
    with step("1. Slow the game down so the short jump can be observed"):
        driver.set_time_scale(SLOW_MOTION)
    with step("2. Jump"):
        started_run.player.jump()
        started_run.character.wait_until_jumping(ACTION_TIMEOUT)
    with step("3. The jump ends by itself (its length is a distance) and the character runs on"):
        started_run.character.wait_until_landed(ACTION_END_TIMEOUT)
        assert started_run.track.is_moving(), "Failed to compare TrackManager.isMoving! Expected: True"


@pytest.mark.positive
@pytest.mark.case_id("GMP-005")
def test_player_slides(started_run: Run, driver: GameDriver) -> None:
    """GMP-005 Slide input makes the character slide"""
    with step("1. Slow the game down so the short slide can be observed"):
        driver.set_time_scale(SLOW_MOTION)
    with step("2. Slide"):
        started_run.player.slide()
        started_run.character.wait_until_sliding(ACTION_TIMEOUT)
    with step("3. The slide ends by itself (its length is a distance) and the character runs on"):
        started_run.character.wait_until_slide_ends(ACTION_END_TIMEOUT)
        assert started_run.track.is_moving(), "Failed to compare TrackManager.isMoving! Expected: True"
