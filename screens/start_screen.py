"""Start scene (Assets/Scenes/Start.unity): logo, "start" button, link to the Unity asset page.
StartButton.StartGame loads scene "main" (Assets/Scripts/UI/StartButton.cs)."""

from __future__ import annotations

from models.game import by_name
from models.trashcat import Scenes
from screens.base_screen import BaseScreen


class StartScreen(BaseScreen):
    START_BUTTON = by_name("StartButton")
    START_TEXT = by_name("StartText")
    LOGO = by_name("LogoImage")
    UNITY_URL_BUTTON = by_name("UnityURLButton")

    required = (START_BUTTON, START_TEXT, LOGO, UNITY_URL_BUTTON)

    def open(self) -> StartScreen:
        self.driver.load_scene(Scenes.START)
        self.driver.wait_for_scene(Scenes.START, self.timeout)
        return self

    def get_start_text(self) -> str:
        return self.driver.get_text(self._wait(self.START_TEXT))

    def press_start(self) -> None:
        self.driver.tap(self._wait(self.START_BUTTON))
