"""Main scene in its Loadout state (Assets/Scripts/GameManager/LoadoutState.cs).

The run button exists before the character and theme databases finish loading; LoadoutState.Tick makes it
interactable and sets its text to "Run!" only then. Tapping earlier is ignored by the game, so readiness is
"text is Run!", polled, not a fixed sleep.
"""

from __future__ import annotations

from core.waits import wait_until
from models.game import By, Locator, by_name, by_path
from models.trashcat import RUN_BUTTON_READY_TEXT, Components, Scenes
from screens.base_screen import BaseScreen


class MainMenuScreen(BaseScreen):
    STORE_BUTTON = by_name("StoreButton")
    LEADERBOARD_BUTTON = by_name("OpenLeaderboard")
    SETTINGS_BUTTON = by_name("SettingButton")
    MISSIONS_BUTTON = by_name("MissionButton")
    RUN_BUTTON = by_path("//UICamera/Loadout/StartButton")
    RUN_BUTTON_TEXT = by_path("//UICamera/Loadout/StartButton/Text")
    CHARACTER_NAME = by_name("CharName")
    THEME_ZONE = by_name("ThemeZone")

    required = (
        STORE_BUTTON,
        LEADERBOARD_BUTTON,
        SETTINGS_BUTTON,
        MISSIONS_BUTTON,
        RUN_BUTTON,
        CHARACTER_NAME,
        THEME_ZONE,
    )

    def open(self) -> MainMenuScreen:
        self.driver.load_scene(Scenes.MAIN)
        self.driver.wait_for_scene(Scenes.MAIN, self.timeout)
        return self

    def get_run_button_text(self) -> str:
        return self.driver.get_text(self._wait(self.RUN_BUTTON_TEXT))

    def wait_until_ready(self) -> None:
        wait_until(
            self.get_run_button_text,
            lambda text: text == RUN_BUTTON_READY_TEXT,
            timeout=self.timeout,
            description=f"run button text to become {RUN_BUTTON_READY_TEXT!r} (databases loaded)",
        )

    def get_character_name(self) -> str:
        return self.driver.get_text(self._wait(self.CHARACTER_NAME))

    POWERUP_NEXT = by_path("//UICamera/Loadout/PowerupZone/ButtonRight")
    LOADOUT = by_path("//UICamera/Loadout")

    def press_store(self) -> None:
        self.driver.tap(self._wait(self.STORE_BUTTON))

    def press_next_powerup(self) -> None:
        self.driver.tap(self._wait(self.POWERUP_NEXT))

    def get_selected_powerup(self) -> int:
        """LoadoutState.m_PowerupToUse as the Consumable.ConsumableType number AltTester returns (0 = NONE)."""
        loadout = self.driver.find(Locator(By.COMPONENT, Components.LOADOUT_STATE.name), include_inactive=True)
        return int(self.driver.get_property(loadout, Components.LOADOUT_STATE, "m_PowerupToUse"))

    def press_run(self) -> None:
        self.wait_until_ready()
        self.driver.tap(self._wait(self.RUN_BUTTON))
