"""Pause menu of a run (GameState.Pause / Resume / QuitToLoadout).

`Resume` is both the button and its child text, so the button is addressed by path.
"""

from __future__ import annotations

from models.game import by_path
from screens.base_screen import BaseScreen


class PauseMenuScreen(BaseScreen):
    MENU = by_path("//UICamera/Game/PauseMenu")
    RESUME_BUTTON = by_path("//UICamera/Game/PauseMenu/Resume")
    EXIT_BUTTON = by_path("//UICamera/Game/PauseMenu/Exit")

    required = (MENU, RESUME_BUTTON, EXIT_BUTTON)

    def is_displayed(self) -> bool:
        return bool(self.driver.find_all(self.MENU))

    def press_resume(self) -> None:
        self.driver.tap(self._wait(self.RESUME_BUTTON))

    def press_exit(self) -> None:
        self.driver.tap(self._wait(self.EXIT_BUTTON))

    def verify_hidden(self) -> None:
        self.driver.wait_for_absent(self.MENU, self.timeout)
