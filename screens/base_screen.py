from __future__ import annotations

from core.driver import GameDriver
from models.game import GameObject, Locator


class BaseScreen:
    """A screen owns its locators and exposes domain actions (get_*/verify_*/press_*).

    `required` lists the objects whose presence means "this screen is shown"; verify_displayed waits for all.
    """

    required: tuple[Locator, ...] = ()

    def __init__(self, driver: GameDriver, timeout: float) -> None:
        self.driver = driver
        self.timeout = timeout

    def _wait(self, locator: Locator) -> GameObject:
        return self.driver.wait_for(locator, self.timeout)

    def verify_displayed(self) -> None:
        for locator in self.required:
            self._wait(locator)
