"""Coins collected in a run are credited to the player and survive saving and a game restart.

Rules (Assets/Scripts): CharacterCollider.OnTriggerEnter adds every picked coin to both the run counter
(CharacterInputController.coins) and the player's total (PlayerData.instance.coins); leaving a run through the
pause menu calls PlayerData.Save() (GameState.QuitToLoadout); at start the game reads save.bin
(PlayerData.Create).

The coins are collected by really running (invincible, fast-forward); the run is left with real taps.
"""

from __future__ import annotations

import pytest

from components.character import Character
from components.player_progress import PlayerProgress
from components.track import Track
from core.driver import GameDriver
from core.waits import wait_until
from screens.game_screen import GameScreen
from screens.main_menu_screen import MainMenuScreen
from screens.pause_menu_screen import PauseMenuScreen
from services.game_process import GameProcess
from services.game_session import GameSession
from utils.steps import step

pytestmark = [pytest.mark.e2e, pytest.mark.regression, pytest.mark.state, pytest.mark.positive]

COINS_TO_COLLECT = 5


def _run_and_collect_coins(
    driver: GameDriver,
    session: GameSession,
    main_menu: MainMenuScreen,
    character: Character,
    track: Track,
    game_screen: GameScreen,
    pause_menu: PauseMenuScreen,
) -> int:
    """Start a run, collect at least COINS_TO_COLLECT coins, pause and return the run's coin count."""
    main_menu.press_run()
    track.wait_until_moving()
    character.set_invincible(True)  # setup: collisions are not under test here
    driver.set_time_scale(2.0)
    wait_until(
        character.get_coins,
        lambda coins: coins >= COINS_TO_COLLECT,
        timeout=60,
        description=f"at least {COINS_TO_COLLECT} coins picked up",
    )
    driver.set_time_scale(1.0)
    game_screen.press_pause()
    pause_menu.verify_displayed()
    return character.get_coins()


@pytest.fixture
def menu_with_disk_state(session: GameSession, main_menu: MainMenuScreen, progress: PlayerProgress) -> int:
    """Main menu ready, PlayerData re-read from save.bin; returns the saved coin total."""
    session.reset_globals()
    main_menu.open()
    main_menu.wait_until_ready()
    progress.reload_from_disk()
    return progress.get_coins()


@pytest.mark.case_id("STA-002")
def test_collected_coins_are_credited_and_saved(
    menu_with_disk_state: int,
    driver: GameDriver,
    session: GameSession,
    main_menu: MainMenuScreen,
    character: Character,
    track: Track,
    game_screen: GameScreen,
    pause_menu: PauseMenuScreen,
    progress: PlayerProgress,
) -> None:
    """STA-002 Coins picked up in a run are added to the player's total and written to the save file"""
    saved_before = menu_with_disk_state
    with step(f"1. Run and pick up at least {COINS_TO_COLLECT} coins, then pause"):
        run_coins = _run_and_collect_coins(driver, session, main_menu, character, track, game_screen, pause_menu)
    with step("2. The player's total grew by exactly the run's coins"):
        total = progress.get_coins()
        assert total == saved_before + run_coins, (
            f"Failed to compare coin total! Expected: {saved_before} + {run_coins} = {saved_before + run_coins}, "
            f"Actual: {total}"
        )
    with step("3. Leave the run through the pause menu (the game saves)"):
        pause_menu.press_exit()
        main_menu.wait_until_ready()
    with step("4. The game reads its save file back with the same total"):
        progress.reload_from_disk()
        reloaded = progress.get_coins()
        assert reloaded == total, f"Failed to compare saved coins! Expected: {total}, Actual: {reloaded}"


@pytest.mark.long
@pytest.mark.case_id("STA-003")
def test_progress_survives_game_restart(
    menu_with_disk_state: int,
    driver: GameDriver,
    session: GameSession,
    main_menu: MainMenuScreen,
    character: Character,
    track: Track,
    game_screen: GameScreen,
    pause_menu: PauseMenuScreen,
    progress: PlayerProgress,
    game_process: GameProcess,
) -> None:
    """STA-003 Coins earned in a session are still there after the game is closed and started again"""
    with step(f"1. Run, pick up at least {COINS_TO_COLLECT} coins and leave through the pause menu"):
        _run_and_collect_coins(driver, session, main_menu, character, track, game_screen, pause_menu)
        pause_menu.press_exit()
        main_menu.wait_until_ready()
        coins, premium = progress.get_coins(), progress.get_premium()
    with step("2. Close the game process and start it again"):
        game_process.restart()
    with step("3. The restarted game has the same coins and premium"):
        main_menu.open()
        main_menu.wait_until_ready()
        after = (progress.get_coins(), progress.get_premium())
        assert after == (coins, premium), (
            f"Failed to compare progress after restart! Expected: (coins, premium) = {(coins, premium)}, "
            f"Actual: {after}"
        )
