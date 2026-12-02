"""Coins and premium currency changed in a run are credited, saved, and survive a restart of the game.

Rules (Assets/Scripts): CharacterCollider.OnTriggerEnter adds every picked coin to both the run counter
(CharacterInputController.coins) and the player's total (PlayerData.instance.coins); the another-chance popup
spends 3 premium for a second life (GameState.PremiumForLife: premium -= 3, then SecondWind); leaving a run
through the pause menu calls PlayerData.Save() (GameState.QuitToLoadout); at start the game reads save.bin
(PlayerData.Create).

Both balances are changed by game actions (running over coins, tapping the premium button), so the restart
check compares values that are known to differ from the starting save. The save file is isolated: backed up
before and restored after each test.
"""

from __future__ import annotations

import pytest

from components.character import Character
from components.player_progress import PlayerProgress
from components.track import Track
from core.driver import GameDriver
from core.waits import wait_until
from models.trashcat import PREMIUM_FOR_SECOND_LIFE
from screens.death_popup_screen import DeathPopupScreen
from screens.game_screen import GameScreen
from screens.main_menu_screen import MainMenuScreen
from screens.pause_menu_screen import PauseMenuScreen
from services.game_process import GameProcess
from services.game_session import GameSession
from services.save_data import SaveData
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
    isolated_save: SaveData,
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
    isolated_save: SaveData,
    menu_with_disk_state: int,
    driver: GameDriver,
    session: GameSession,
    main_menu: MainMenuScreen,
    character: Character,
    track: Track,
    game_screen: GameScreen,
    pause_menu: PauseMenuScreen,
    death_popup: DeathPopupScreen,
    progress: PlayerProgress,
    game_process: GameProcess,
) -> None:
    """STA-003 Coins earned and premium spent in a session are still so after the game is closed and restarted"""
    coins_start, premium_start = menu_with_disk_state, progress.get_premium()
    assert premium_start >= PREMIUM_FOR_SECOND_LIFE, (
        f"BLOCKED: the save needs >= {PREMIUM_FOR_SECOND_LIFE} premium for a second life, has {premium_start}"
    )
    with step(f"1. Run and pick up at least {COINS_TO_COLLECT} coins"):
        _run_and_collect_coins(driver, session, main_menu, character, track, game_screen, pause_menu)
        pause_menu.press_resume()
    with step(f"2. Lose the last life (component setup), buy a second life for {PREMIUM_FOR_SECOND_LIFE} premium"):
        character.set_invincible(False)
        character.set_life(0)
        death_popup.verify_displayed()
        death_popup.press_premium()
        wait_until(track.is_moving, timeout=20, description="run to continue after the second life")
        character.set_invincible(True)
    with step("3. Leave through the pause menu (the game saves); both balances changed"):
        game_screen.press_pause()
        pause_menu.verify_displayed()
        pause_menu.press_exit()
        main_menu.wait_until_ready()
        coins, premium = progress.get_coins(), progress.get_premium()
        assert coins > coins_start, f"Failed to compare coins! Expected: > {coins_start}, Actual: {coins}"
        assert premium == premium_start - PREMIUM_FOR_SECOND_LIFE, (
            f"Failed to compare premium after a second life! Expected: {premium_start - PREMIUM_FOR_SECOND_LIFE}, "
            f"Actual: {premium}"
        )
    with step("4. Close the game process and start it again"):
        game_process.restart()
    with step("5. The restarted game has the same coins and premium"):
        main_menu.open()
        main_menu.wait_until_ready()
        after = (progress.get_coins(), progress.get_premium())
        assert after == (coins, premium), (
            f"Failed to compare progress after restart! Expected: (coins, premium) = {(coins, premium)}, "
            f"Actual: {after}"
        )
