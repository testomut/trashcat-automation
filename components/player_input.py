"""How a real player steers. The game reads arrow keys on standalone builds and swipes on touch devices
(CharacterInputController.Update, `#if UNITY_EDITOR || UNITY_STANDALONE`), so tests use the input the target
platform actually reads. Both go through AltTester input, which the game's `Input` calls resolve to."""

from __future__ import annotations

from abc import ABC, abstractmethod

from core.driver import GameDriver
from models.game import Key, Vector2


class PlayerInput(ABC):
    def __init__(self, driver: GameDriver) -> None:
        self.driver = driver

    @abstractmethod
    def move_left(self) -> None: ...

    @abstractmethod
    def move_right(self) -> None: ...

    @abstractmethod
    def jump(self) -> None: ...

    @abstractmethod
    def slide(self) -> None: ...


class KeyboardInput(PlayerInput):
    def move_left(self) -> None:
        self.driver.press_key(Key.LEFT)

    def move_right(self) -> None:
        self.driver.press_key(Key.RIGHT)

    def jump(self) -> None:
        self.driver.press_key(Key.UP)

    def slide(self) -> None:
        self.driver.press_key(Key.DOWN)


class SwipeInput(PlayerInput):
    """Swipes from the screen centre. The game's threshold is 1% of screen width; 20% is far above it."""

    SWIPE_FRACTION = 0.2

    def _swipe(self, dx: float, dy: float) -> None:
        size = self.driver.screen_size()
        centre = Vector2(size.x / 2, size.y / 2)
        end = Vector2(centre.x + dx * size.x * self.SWIPE_FRACTION, centre.y + dy * size.y * self.SWIPE_FRACTION)
        self.driver.swipe(centre, end)

    def move_left(self) -> None:
        self._swipe(-1, 0)

    def move_right(self) -> None:
        self._swipe(1, 0)

    def jump(self) -> None:
        self._swipe(0, 1)  # Unity screen Y grows upwards

    def slide(self) -> None:
        self._swipe(0, -1)


def input_for(platform: str, driver: GameDriver) -> PlayerInput:
    return SwipeInput(driver) if platform == "android" else KeyboardInput(driver)
