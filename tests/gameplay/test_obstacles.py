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
from core.waits import hold, wait_until
from fixtures.game import Run
from models.trashcat import MAX_LIVES, POST_HIT_INVINCIBLE_S, Obstacles
from utils.steps import step

pytestmark = [pytest.mark.e2e, pytest.mark.gameplay]

JUMP_POINT = 0.5  # fraction of the jump length at which the barrier is passed (top of the arc)
SLIDE_POINT = 0.3  # fraction of the slide length: sliding is on well before the barrier
TOLERANCE = 0.08  # +- fraction of the length the frozen stop may miss by
ACTION_TIMEOUT = 5.0


def _verify_lives(run: Run, expected: int) -> None:
    lives = run.character.get_life()
    assert lives == expected, f"Failed to compare lives! Expected: {expected}, Actual: {lives}"


@pytest.mark.negative
@pytest.mark.case_id("GMP-020")
def test_collision_costs_exactly_one_life(started_run: Run, course: ObstacleCourse) -> None:
    """GMP-020 Running into an obstacle costs exactly one life"""
    with step("1. Bring the character to a low barrier without invincibility"):
        barrier = course.approach(Obstacles.LOW_BARRIER)
    with step("2. Run into it without jumping: one life is lost"):
        course.resume()
        course.wait_until_passed(barrier)
        wait_until(
            started_run.character.get_life,
            lambda lives: lives < MAX_LIVES,
            timeout=10,
            description="a life to be lost on impact",
        )
        _verify_lives(started_run, MAX_LIVES - 1)
    with step("3. No second life is taken by the same impact (checked past the post-hit window)"):
        started_run.character.set_invincible(True)  # setup: keep later obstacles out of the observation
        course.resume(1.0)
        hold(
            started_run.character.get_life,
            lambda lives: lives == MAX_LIVES - 1,
            duration=POST_HIT_INVINCIBLE_S + 1,
            description=f"lives == {MAX_LIVES - 1} after one impact",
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
