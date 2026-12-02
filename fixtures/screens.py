from __future__ import annotations

import pytest

from config.settings import Settings
from core.driver import GameDriver
from screens.main_menu_screen import MainMenuScreen
from screens.start_screen import StartScreen


@pytest.fixture
def start_screen(driver: GameDriver, settings: Settings) -> StartScreen:
    return StartScreen(driver, settings.wait_timeout)


@pytest.fixture
def main_menu(driver: GameDriver, settings: Settings) -> MainMenuScreen:
    return MainMenuScreen(driver, settings.wait_timeout)
