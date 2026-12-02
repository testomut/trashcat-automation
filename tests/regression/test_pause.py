"""Pause menu: pause stops the run, resume continues it, exit returns to the main menu (GameState.Pause,
Resume, QuitToLoadout). All actions are taps on the game's buttons."""

from __future__ import annotations

import pytest

from core.driver import GameDriver
from core.waits import hold
from fixtures.game import Run
from screens.main_menu_screen import MainMenuScreen
from screens.pause_menu_screen import PauseMenuScreen
from utils.steps import step

pytestmark = [
    pytest.mark.e2e, pytest.mark.regression, pytest.mark.ui, pytest.mark.user_input, pytest.mark.positive,
]


@pytest.mark.case_id("REG-001")
def test_pause_stops_the_run(started_run: Run, pause_menu: PauseMenuScreen, driver: GameDriver) -> None:
    """REG-001 Pause shows the pause menu, hides the HUD and stops the track"""
    with step("1. Tap pause"):
        started_run.hud.press_pause()
    with step("2. Pause menu is shown and the HUD is hidden"):
        pause_menu.verify_displayed()
        started_run.hud.verify_hidden()
    with step("3. The track has stopped and game time is frozen"):
        assert not started_run.track.is_moving(), "Failed to compare TrackManager.isMoving! Expected: False"
        scale = driver.get_time_scale()
        assert scale == 0, f"Failed to compare time scale while paused! Expected: 0, Actual: {scale}"


@pytest.mark.case_id("REG-002")
def test_resume_continues_the_run(started_run: Run, pause_menu: PauseMenuScreen) -> None:
    """REG-002 Resume hides the pause menu and the character keeps running"""
    with step("1. Pause"):
        started_run.hud.press_pause()
        pause_menu.verify_displayed()
    with step("2. Tap resume"):
        pause_menu.press_resume()
    with step("3. HUD is back and the distance grows again"):
        pause_menu.verify_hidden()
        started_run.hud.verify_displayed()
        started_run.track.wait_until_distance_grows(5.0)


@pytest.mark.case_id("REG-003")
def test_exit_from_pause_returns_to_main_menu(
    started_run: Run, pause_menu: PauseMenuScreen, main_menu: MainMenuScreen
) -> None:
    """REG-003 Exit in the pause menu ends the run and opens a ready main menu"""
    with step("1. Pause"):
        started_run.hud.press_pause()
        pause_menu.verify_displayed()
    with step("2. Tap exit"):
        pause_menu.press_exit()
    with step("3. Main menu is shown and ready for a new run"):
        main_menu.verify_displayed()
        main_menu.wait_until_ready()


@pytest.mark.case_id("REG-004")
def test_distance_and_score_frozen_while_paused(started_run: Run, pause_menu: PauseMenuScreen) -> None:
    """REG-004 While paused, distance and score do not change"""
    with step("1. Let the run make progress, then pause"):
        started_run.track.wait_until_distance_grows(5.0)
        started_run.hud.press_pause()
        pause_menu.verify_displayed()
    with step("2. Remember distance and score"):
        frozen = (started_run.track.get_distance(), started_run.track.get_score())
    with step("3. Over 3 s of pause, neither changes"):
        hold(
            lambda: (started_run.track.get_distance(), started_run.track.get_score()),
            lambda now: now == frozen,
            duration=3.0,
            description=f"(distance, score) == {frozen} while paused",
        )
