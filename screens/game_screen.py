"""Main scene in its Game state: the HUD of a running game (Assets/Scripts/GameManager/GameState.cs).

HUD texts are written by GameState.UpdateUI: CoinText = coins, ScoreText = score, MultiplierText = "x N",
DistanceText = floor(worldDistance) + "m". Paths are used because several names repeat in the scene.
"""

from __future__ import annotations

import re

from models.game import by_path
from screens.base_screen import BaseScreen


def _int_in(text: str) -> int:
    match = re.search(r"-?\d+", text)
    if match is None:
        raise ValueError(f"no number in HUD text {text!r}")
    return int(match.group())


class GameScreen(BaseScreen):
    PAUSE_BUTTON = by_path("//UICamera/Game/WholeUI/pauseButton")
    SCORE_TEXT = by_path("//UICamera/Game/WholeUI/ScoreZone/ScoreLabel/ScoreText")
    MULTIPLIER_TEXT = by_path("//UICamera/Game/WholeUI/ScoreZone/ScoreLabel/ScoreText/MultiplierText")
    COIN_TEXT = by_path("//UICamera/Game/WholeUI/CoinZone/CoinText")
    DISTANCE_TEXT = by_path("//UICamera/Game/WholeUI/DistanceZone/DistanceText")
    INVENTORY_BUTTON = by_path("//UICamera/Game/WholeUI/Inventory")

    required = (PAUSE_BUTTON, SCORE_TEXT, COIN_TEXT, DISTANCE_TEXT)

    def get_score_text(self) -> int:
        return _int_in(self.driver.get_text(self._wait(self.SCORE_TEXT)))

    def get_coin_text(self) -> int:
        return _int_in(self.driver.get_text(self._wait(self.COIN_TEXT)))

    def get_distance_text(self) -> int:
        return _int_in(self.driver.get_text(self._wait(self.DISTANCE_TEXT)))

    def press_inventory(self) -> None:
        """Uses the consumable taken into the run (CharacterInputController.UseInventory)."""
        self.driver.tap(self._wait(self.INVENTORY_BUTTON))

    def press_pause(self) -> None:
        self.driver.tap(self._wait(self.PAUSE_BUTTON))

    def verify_hidden(self) -> None:
        self.driver.wait_for_absent(self.PAUSE_BUTTON, self.timeout)
