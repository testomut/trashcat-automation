"""Data shown by the game agrees with the saved player data (PlayerData.instance)."""

from __future__ import annotations

import pytest

from core.driver import GameDriver
from fixtures.game import Run
from models.trashcat import StaticTypes
from screens.death_popup_screen import DeathPopupScreen
from utils.steps import step

pytestmark = [pytest.mark.e2e, pytest.mark.regression, pytest.mark.state, pytest.mark.positive]


@pytest.mark.case_id("STA-001")
def test_another_chance_shows_owned_premium(
    started_run: Run, death_popup: DeathPopupScreen, driver: GameDriver
) -> None:
    """STA-001 The another-chance popup shows the premium currency the player owns"""
    with step("setup: remove all lives (component)"):
        started_run.character.set_invincible(False)
        started_run.character.set_life(0)
    with step("1. Read the premium count in the popup"):
        death_popup.verify_displayed()
        shown = death_popup.get_premium_owned()
    with step("2. It equals PlayerData.instance.premium"):
        # AltTester resolves the dotted static path "instance.premium" (confirmed on the live build).
        saved = int(driver.get_static_property(StaticTypes.PLAYER_DATA, "instance.premium"))
        assert shown == saved, f"Failed to compare premium in popup! Expected: {saved}, Actual: {shown}"
