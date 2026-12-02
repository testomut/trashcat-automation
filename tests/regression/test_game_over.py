"""End of a run: losing the last life, the "another chance" popup, the game-over screen and what follows.

Mixed strategy, stated per step: the last life is removed through the component (setup: crashing into
obstacles on purpose depends on track layout and timing); everything after it is real taps on the game UI.
"""

from __future__ import annotations

import pytest

from core.driver import GameDriver
from fixtures.game import Run
from models.trashcat import MAX_LIVES, START_LANE
from screens.death_popup_screen import DeathPopupScreen
from screens.game_over_screen import GameOverScreen
from screens.main_menu_screen import MainMenuScreen
from utils.steps import step

pytestmark = [pytest.mark.e2e, pytest.mark.regression, pytest.mark.positive]


def _lose_last_life(run: Run) -> None:
    with step("setup: turn invincibility off and remove all lives (component)"):
        run.character.set_invincible(False)
        run.character.set_life(0)


@pytest.mark.ui
@pytest.mark.case_id("REG-010")
def test_losing_all_lives_offers_another_chance(started_run: Run, death_popup: DeathPopupScreen) -> None:
    """REG-010 Losing the last life stops the run and shows the another-chance popup"""
    _lose_last_life(started_run)
    with step("1. The another-chance popup is shown"):
        death_popup.verify_displayed()
    with step("2. The track has stopped"):
        assert not started_run.track.is_moving(), "Failed to compare TrackManager.isMoving! Expected: False"


@pytest.mark.ui
@pytest.mark.user_input
@pytest.mark.case_id("REG-011")
def test_game_over_then_run_again(
    started_run: Run, death_popup: DeathPopupScreen, game_over: GameOverScreen, driver: GameDriver
) -> None:
    """REG-011 Game over screen opens from the popup and Run again starts a fresh run"""
    with step("setup: run some distance first, so a reset is visible"):
        started_run.track.wait_until_distance_grows(30.0)
        previous_distance = started_run.track.get_distance()
    _lose_last_life(started_run)
    with step("1. Tap game over in the popup"):
        death_popup.verify_displayed()
        death_popup.press_game_over()
    with step("2. Game over screen is shown"):
        game_over.verify_displayed()
    with step("3. Tap run again: a new run starts"):
        game_over.press_run_again()
        started_run.track.wait_until_moving()
        driver.set_time_scale(0.0)  # freeze at the start, before the new run picks anything up
        started_run.hud.verify_displayed()
    with step("4. Its state is reset (TrackManager.Begin, CharacterInputController.Init on a non-rerun start)"):
        state = {
            "lives": started_run.character.get_life(),
            "lane": started_run.character.get_lane(),
            "coins": started_run.character.get_coins(),
        }
        expected = {"lives": MAX_LIVES, "lane": START_LANE, "coins": 0}
        assert state == expected, f"Failed to compare new-run state! Expected: {expected}, Actual: {state}"
        distance, speed = started_run.track.get_distance(), started_run.track.get_speed()
        min_speed = started_run.track.get_speed_limits()[0]
        assert distance < previous_distance, (
            f"Failed to compare distance after Run again! Expected: < {previous_distance:.1f} (reset), "
            f"Actual: {distance:.1f}"
        )
        assert speed < min_speed + 1, (
            f"Failed to compare speed after Run again! Expected: about minSpeed {min_speed}, Actual: {speed:.2f}"
        )


@pytest.mark.ui
@pytest.mark.user_input
@pytest.mark.case_id("REG-012")
def test_game_over_back_to_main_menu(
    started_run: Run, death_popup: DeathPopupScreen, game_over: GameOverScreen, main_menu: MainMenuScreen
) -> None:
    """REG-012 Game over screen leads back to a ready main menu"""
    _lose_last_life(started_run)
    with step("1. Go to the game over screen"):
        death_popup.verify_displayed()
        death_popup.press_game_over()
        game_over.verify_displayed()
    with step("2. Tap the main menu button"):
        game_over.press_main_menu()
    with step("3. Main menu is ready for a new run"):
        main_menu.verify_displayed()
        main_menu.wait_until_ready()
