""""Another chance" popup shown when the last life is lost (GameState.OpenGameOverPopup).

`GameOver` is also the name of the game-over state canvas, so the popup button is addressed by path.
"""

from __future__ import annotations

from models.game import by_path
from screens.base_screen import BaseScreen


class DeathPopupScreen(BaseScreen):
    POPUP = by_path("//UICamera/Game/DeathPopup")
    GAME_OVER_BUTTON = by_path("//UICamera/Game/DeathPopup/GameOver")
    PREMIUM_BUTTON = by_path("//UICamera/Game/DeathPopup/ButtonLayout/Premium Button")
    PREMIUM_OWNED = by_path("//UICamera/Game/DeathPopup/PremiumDisplay/PremiumOwnCount")

    required = (POPUP, GAME_OVER_BUTTON, PREMIUM_BUTTON, PREMIUM_OWNED)

    def get_premium_owned(self) -> int:
        return int(self.driver.get_text(self._wait(self.PREMIUM_OWNED)))

    def press_premium(self) -> None:
        """Spends 3 premium for a second life (GameState.PremiumForLife); enabled only with >= 3 premium."""
        self.driver.tap(self._wait(self.PREMIUM_BUTTON))

    def press_game_over(self) -> None:
        self.driver.tap(self._wait(self.GAME_OVER_BUTTON))
