"""Speed rules of the run (Assets/Scripts/Tracks/TrackManager.cs, Update):

    if (m_Speed < maxSpeed) m_Speed += k_Acceleration * Time.deltaTime; else m_Speed = maxSpeed;
    m_Multiplier = 1 + floor((m_Speed - minSpeed) / (maxSpeed - minSpeed) * speedStep);
    then each modifyMultiply part (the Score2Multiplier power-up doubles it while active, see GMP-025)

minSpeed, maxSpeed and speedStep are read from the TrackManager in the scene: the live build sets 10 / 30 / 4,
not the script defaults 5 / 10 / 4. k_Acceleration (0.2 per second of game time) is a const, taken from the
source. Game time comes from Unity's Time.time, so the check is independent of how fast the test machine is.
"""

from __future__ import annotations

import pytest

from core.driver import GameDriver
from core.waits import hold, wait_until
from fixtures.game import Run
from models.trashcat import ACCELERATION_PER_S, SCORE2_DURATION_S, StaticTypes
from utils.steps import step

pytestmark = [pytest.mark.e2e, pytest.mark.gameplay, pytest.mark.positive]

ACCELERATION_TOLERANCE = 0.25  # reads are separate AltTester calls a few frames apart
FAST_FORWARD = 8.0


def _game_time(driver: GameDriver) -> float:
    return float(driver.get_static_property(StaticTypes.TIME, "time"))


@pytest.mark.case_id("GMP-024")
def test_speed_grows_by_game_rule_and_caps(started_run: Run, driver: GameDriver) -> None:
    """GMP-024 Speed starts at minSpeed, grows by 0.2/s of game time, stops at maxSpeed; multiplier follows it"""
    track = started_run.track
    min_speed, max_speed, step_count = track.get_speed_limits()

    with step(f"1. Speed is within [{min_speed}, {max_speed}] near the start"):
        speed = track.get_speed()
        assert min_speed <= speed < min_speed + 2, (
            f"Failed to compare speed at run start! Expected: [{min_speed}, {min_speed + 2}), Actual: {speed}"
        )
    with step(f"2. Over 5 s of game time speed grows by {ACCELERATION_PER_S}/s"):
        t1, v1 = _game_time(driver), track.get_speed()
        wait_until(lambda: _game_time(driver), lambda t: t >= t1 + 5.0, timeout=20, description="5 s of game time")
        t2, v2 = _game_time(driver), track.get_speed()
        rate = (v2 - v1) / (t2 - t1)
        assert abs(rate - ACCELERATION_PER_S) <= ACCELERATION_PER_S * ACCELERATION_TOLERANCE, (
            f"Failed to compare acceleration! Expected: {ACCELERATION_PER_S}/s "
            f"(+-{ACCELERATION_TOLERANCE:.0%}), Actual: {rate:.3f}/s"
        )
    with step("3. The score multiplier matches the speed"):
        doubled = track.has_multiplier_modifier()
        before, multiplier, after = track.get_speed(), track.get_multiplier(), track.get_speed()
        allowed = {track.expected_multiplier(before, doubled), track.expected_multiplier(after, doubled)}
        assert multiplier in allowed, (
            f"Failed to compare multiplier at speed {before:.2f}-{after:.2f}! "
            f"Expected: {allowed}, Actual: {multiplier}"
        )
    with step(f"4. Fast-forward (time scale {FAST_FORWARD}): speed reaches maxSpeed and stays there"):
        driver.set_time_scale(FAST_FORWARD)
        wait_until(track.get_speed, lambda v: v >= max_speed, timeout=60, description=f"speed {max_speed}")
        hold(track.get_speed, lambda v: v == max_speed, duration=2.0, description=f"speed == {max_speed}")
    with step(f"5. At maxSpeed, with no power-up active, the multiplier is 1 + speedStep = {1 + step_count}"):
        # A Score2 power-up picked up on the way doubles it for 10 s (covered by GMP-025); wait it out instead
        # of accepting either value, so this step always checks the plain formula.
        wait_until(
            track.has_multiplier_modifier,
            lambda active: not active,
            timeout=SCORE2_DURATION_S / FAST_FORWARD + 10,
            description="no multiplier power-up active",
        )
        multiplier = track.get_multiplier()
        assert multiplier == 1 + step_count, (
            f"Failed to compare multiplier at max speed! Expected: {1 + step_count}, Actual: {multiplier}"
        )
