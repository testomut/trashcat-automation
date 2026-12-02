"""Obstacle rules of the game, checked against real collisions on a running track.

Rules under test (Assets/Scripts/Characters/CharacterCollider.cs, OnTriggerEnter):
- hitting an obstacle costs exactly one life, followed by a short invincibility window (k_DefaultInvinsibleTime);
- while invincible (CheatInvincible), obstacles do not cost lives;
- a low barrier (ObstacleLowBarrier, spans every lane) is cleared by jumping;
- a high barrier (ObstacleHighBarrier, spans every lane) is cleared by sliding.

The ObstacleCourse fixture brings the character to the target obstacle invincible and fast, freezes the game
(time scale 0) in front of it and turns invincibility off, so the outcome is decided by the game's collision
rules. Jump and slide are pressed as real input while the game is frozen at an exact distance. Their length is
measured in distance, not time (CharacterInputController: m_JumpStart = worldDistance, length scaled by
1 + speedRatio), so the press point is a fraction of that length:
- jump: the barrier is passed at the top of the arc (height = sin(ratio * pi) * jumpHeight), so half a jump;
- slide: the slide must already be on when the barrier arrives, so 0.3 of a slide.
"""

from __future__ import annotations

import pytest

from components.obstacle_course import ObstacleCourse
from core.driver import GameDriver
from core.waits import hold_while
from fixtures.game import Run
from models.trashcat import MAX_LIVES, POST_HIT_INVINCIBLE_S, Obstacles, StaticTypes
from utils.steps import step

pytestmark = [pytest.mark.e2e, pytest.mark.gameplay]

JUMP_POINT = 0.5  # fraction of the jump length at which the barrier is passed (top of the arc)
SLIDE_POINT = 0.3  # fraction of the slide length: sliding is on well before the barrier
TOLERANCE = 0.08  # +- fraction of the length the frozen stop may miss by
ACTION_TIMEOUT = 5.0
WINDOW_TIME_SCALE = 0.25
WINDOW_TOLERANCE_S = 0.5


def _game_time(driver: GameDriver) -> float:
    return float(driver.get_static_property(StaticTypes.TIME, "time"))


def _verify_lives(run: Run, expected: int) -> None:
    lives = run.character.get_life()
    assert lives == expected, f"Failed to compare lives! Expected: {expected}, Actual: {lives}"


@pytest.mark.negative
@pytest.mark.case_id("GMP-020")
def test_collision_costs_exactly_one_life(started_run: Run, course: ObstacleCourse, driver: GameDriver) -> None:
    """GMP-020 An obstacle hit costs exactly one life; the game's own post-hit invincibility then protects"""
    with step("1. Bring the character to a low barrier without invincibility"):
        barrier = course.approach(Obstacles.LOW_BARRIER)
    with step("2. Run into it without jumping: exactly one life is lost (game frozen right after)"):
        course.resume()
        course.wait_until_passed(barrier)
        _verify_lives(started_run, MAX_LIVES - 1)
    with step("3. The game itself (not the test cheat) made the character invincible after the hit"):
        assert started_run.character.is_hit_invincible(), (
            "Failed to compare CharacterCollider.m_Invincible after a hit! Expected: True"
        )
    with step(f"4. Through the whole post-hit window ({POST_HIT_INVINCIBLE_S} s of game time) no life is lost"):
        # Slow motion makes the end of the window observable within ~0.1 s of game time; the game is frozen as
        # soon as the window ends, so obstacles after it (which may legitimately hit) are not part of the check.
        started = _game_time(driver)
        course.resume(WINDOW_TIME_SCALE)
        hold_while(
            started_run.character.is_hit_invincible,
            lambda: started_run.character.get_life() == MAX_LIVES - 1,
            timeout=POST_HIT_INVINCIBLE_S / WINDOW_TIME_SCALE + 10,
            description=f"lives == {MAX_LIVES - 1} while the post-hit window lasts",
        )
        driver.set_time_scale(0.0)
        window = _game_time(driver) - started
        _verify_lives(started_run, MAX_LIVES - 1)
    with step("5. The window ended after about its documented length"):
        assert window <= POST_HIT_INVINCIBLE_S + WINDOW_TOLERANCE_S, (
            f"Failed to compare post-hit invincibility length! Expected: <= {POST_HIT_INVINCIBLE_S} s "
            f"(+{WINDOW_TOLERANCE_S} s for reads), Actual: {window:.2f} s"
        )


@pytest.mark.positive
@pytest.mark.component
@pytest.mark.case_id("GMP-021")
def test_invincibility_prevents_life_loss(started_run: Run, course: ObstacleCourse) -> None:
    """GMP-021 An invincible character runs through an obstacle without losing a life"""
    with step("1. Bring the character to a low barrier"):
        barrier = course.approach(Obstacles.LOW_BARRIER)
    with step("2. Turn invincibility on (CheatInvincible) and run straight through"):
        started_run.character.set_invincible(True)
        course.resume()
        course.wait_until_passed(barrier)
    with step("3. The character is past the barrier, still running, with all lives"):
        current = course.locate(barrier)
        assert current is None or course.distance_to(barrier) < 0, "Failed to compare position! Expected: past it"
        assert started_run.track.is_moving(), "Failed to compare TrackManager.isMoving! Expected: True"
        # isMoving is the track's state, not time: it stays true while the game is frozen after the pass
        _verify_lives(started_run, MAX_LIVES)


@pytest.mark.positive
@pytest.mark.user_input
@pytest.mark.case_id("GMP-022")
def test_jump_clears_low_barrier(started_run: Run, course: ObstacleCourse) -> None:
    """GMP-022 Jumping at the right moment clears a low barrier without losing a life"""
    with step("1. Bring the character to a low barrier without invincibility"):
        barrier = course.approach(Obstacles.LOW_BARRIER)
        jump = started_run.character.get_jump_length() * (1 + started_run.track.get_speed_ratio())
    with step(f"2. Stop half a jump before the barrier ({JUMP_POINT * jump:.1f} m) and press jump"):
        course.freeze_at(barrier, JUMP_POINT * jump, tolerance=TOLERANCE * jump)
        started_run.player.jump()
        started_run.character.wait_until_jumping(ACTION_TIMEOUT)
    with step("3. The character is past the barrier with all lives"):
        course.resume()
        course.wait_until_passed(barrier)
        _verify_lives(started_run, MAX_LIVES)


@pytest.mark.positive
@pytest.mark.user_input
@pytest.mark.case_id("GMP-023")
def test_slide_passes_under_high_barrier(started_run: Run, course: ObstacleCourse) -> None:
    """GMP-023 Sliding at the right moment passes under a high barrier without losing a life"""
    with step("1. Bring the character to a high barrier without invincibility"):
        barrier = course.approach(Obstacles.HIGH_BARRIER)
        slide = started_run.character.get_slide_length() * (1 + started_run.track.get_speed_ratio())
    with step(f"2. Stop {SLIDE_POINT * slide:.1f} m ({SLIDE_POINT:.0%} of a slide) before the barrier, slide"):
        course.freeze_at(barrier, SLIDE_POINT * slide, tolerance=TOLERANCE * slide)
        started_run.player.slide()
        started_run.character.wait_until_sliding(ACTION_TIMEOUT)
    with step("3. The character is past the barrier with all lives"):
        course.resume()
        course.wait_until_passed(barrier)
        _verify_lives(started_run, MAX_LIVES)
