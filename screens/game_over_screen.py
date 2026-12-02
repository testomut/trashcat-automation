"""Game-over screen (GameOverState): run again or go back to the loadout."""

from __future__ import annotations

from models.game import by_path
from screens.base_screen import BaseScreen


class GameOverScreen(BaseScreen):
    ROOT = by_path("//UICamera/GameOver")
    RUN_AGAIN_BUTTON = by_path("//UICamera/GameOver/RunButton")
    LOADOUT_BUTTON = by_path("//UICamera/GameOver/Loadout")

    required = (ROOT, RUN_AGAIN_BUTTON, LOADOUT_BUTTON)

    def press_run_again(self) -> None:
        self.driver.tap(self._wait(self.RUN_AGAIN_BUTTON))

    def press_main_menu(self) -> None:
        self.driver.tap(self._wait(self.LOADOUT_BUTTON))
