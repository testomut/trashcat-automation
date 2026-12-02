"""The Score2Multiplier power-up, obtained and used deterministically through the game's own flow.

Rules (Assets/Scripts): the shop sells it as "x2" for 750 coins (ShopItemList.Buy: coins -= price,
PlayerData.Add, Save); the main menu takes one owned power-up into the run (LoadoutState.m_PowerupToUse,
consumed at run start); in the run the inventory button uses it (CharacterInputController.UseInventory);
while active it doubles the score multiplier (TrackManager.modifyMultiply), for `duration` = 10 s of game time
(ScoreMultiplier.prefab), after which the plain multiplier returns.

Every step a player does is real input (taps). The save file is isolated: the purchase is undone afterwards.
"""

from __future__ import annotations

import pytest

from components.character import Character
from components.player_progress import PlayerProgress
from components.track import Track
from config.settings import Settings
from core.driver import GameDriver
from core.waits import wait_until
from models.trashcat import SCORE2_DURATION_S, SCORE2_PRICE, SCORE2_SHOP_NAME, SCORE2_TYPE, StaticTypes
from screens.game_screen import GameScreen
from screens.main_menu_screen import MainMenuScreen
from screens.shop_screen import ShopScreen
from services.game_session import GameSession
from services.save_data import SaveData
from utils.steps import step

pytestmark = [pytest.mark.e2e, pytest.mark.gameplay, pytest.mark.user_input, pytest.mark.positive]

DURATION_TOLERANCE_S = 1.0  # two AltTester reads of Time.time, each a few frames apart


def _game_time(driver: GameDriver) -> float:
    return float(driver.get_static_property(StaticTypes.TIME, "time"))


def _verify_multiplier(track: Track, doubled: bool) -> None:
    before, multiplier, after = track.get_speed(), track.get_multiplier(), track.get_speed()
    allowed = {track.expected_multiplier(before, doubled), track.expected_multiplier(after, doubled)}
    assert multiplier in allowed, (
        f"Failed to compare multiplier (x2 active: {doubled}) at speed {before:.2f}-{after:.2f}! "
        f"Expected: {allowed}, Actual: {multiplier}"
    )


@pytest.fixture
def shop(driver: GameDriver, settings: Settings) -> ShopScreen:
    return ShopScreen(driver, settings.wait_timeout)


@pytest.mark.case_id("GMP-025")
def test_score2_power_up_doubles_multiplier_then_expires(
    isolated_save: SaveData,
    driver: GameDriver,
    session: GameSession,
    main_menu: MainMenuScreen,
    shop: ShopScreen,
    progress: PlayerProgress,
    character: Character,
    track: Track,
    game_screen: GameScreen,
) -> None:
    """GMP-025 A bought x2 power-up, used in a run, doubles the multiplier for 10 s, then it returns to normal"""
    with step("1. Open the shop from the main menu and buy x2"):
        session.reset_globals()
        main_menu.open()
        main_menu.wait_until_ready()
        coins_before = progress.get_coins()
        assert coins_before >= SCORE2_PRICE, f"BLOCKED: need {SCORE2_PRICE} coins, have {coins_before}"
        main_menu.press_store()
        shop.verify_displayed()
        owned_before = shop.get_owned(SCORE2_SHOP_NAME)
        shop.press_buy(SCORE2_SHOP_NAME)
        wait_until(
            lambda: shop.get_owned(SCORE2_SHOP_NAME),
            lambda owned: owned == owned_before + 1,
            timeout=5,
            description="x2 owned count +1",
        )
        coins_after = progress.get_coins()
        assert coins_after == coins_before - SCORE2_PRICE, (
            f"Failed to compare coins after buying x2! "
            f"Expected: {coins_before - SCORE2_PRICE}, Actual: {coins_after}"
        )
    with step("2. Close the shop and choose x2 for the next run"):
        shop.press_close()
        main_menu.wait_until_ready()
        for _ in range(8):  # LoadoutState.ChangeConsumable skips to the next owned type
            if main_menu.get_selected_powerup() == SCORE2_TYPE:
                break
            main_menu.press_next_powerup()
        selected = main_menu.get_selected_powerup()
        assert selected == SCORE2_TYPE, (
            f"Failed to compare selected power-up! Expected: {SCORE2_TYPE}, Actual: {selected}"
        )
    with step("3. Start the run (invincible, setup); the multiplier is plain"):
        main_menu.press_run()
        wait_until(
            lambda: not session.resume_if_paused_by_focus_loss() and track.is_moving(),
            timeout=20,
            description="run moving",
        )
        character.set_invincible(True)
        wait_until(track.has_multiplier_modifier, lambda active: not active, timeout=20, description="no x2 yet")
        _verify_multiplier(track, doubled=False)
    with step("4. Use the power-up from the HUD: the multiplier doubles"):
        game_screen.press_inventory()
        wait_until(track.has_multiplier_modifier, timeout=5, description="x2 to become active")
        started = _game_time(driver)
        _verify_multiplier(track, doubled=True)
    with step(f"5. After {SCORE2_DURATION_S:.0f} s of game time it ends and the plain multiplier is back"):
        wait_until(
            track.has_multiplier_modifier,
            lambda active: not active,
            timeout=SCORE2_DURATION_S + 15,
            description="x2 to expire",
        )
        lasted = _game_time(driver) - started
        _verify_multiplier(track, doubled=False)
        assert abs(lasted - SCORE2_DURATION_S) <= DURATION_TOLERANCE_S, (
            f"Failed to compare x2 duration! Expected: {SCORE2_DURATION_S} s (+-{DURATION_TOLERANCE_S}), "
            f"Actual: {lasted:.2f} s"
        )
