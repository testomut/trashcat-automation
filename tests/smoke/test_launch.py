"""Launch flow: Start scene -> main menu. Driven by real taps on UI buttons (user input), the scene is loaded
directly only to give every test the same starting point."""

from __future__ import annotations

import pytest

from screens.main_menu_screen import MainMenuScreen
from screens.start_screen import StartScreen
from utils.steps import step

pytestmark = [pytest.mark.e2e, pytest.mark.smoke, pytest.mark.ui, pytest.mark.positive]


@pytest.mark.case_id("SMK-001")
def test_start_screen_is_displayed(start_screen: StartScreen) -> None:
    """SMK-001 Start screen shows logo, start button, start text and Unity link"""
    with step("1. Open the Start scene"):
        start_screen.open()
    with step("2. Check the start screen elements"):
        start_screen.verify_displayed()


@pytest.mark.user_input
@pytest.mark.case_id("SMK-002")
def test_start_button_opens_main_menu(start_screen: StartScreen, main_menu: MainMenuScreen) -> None:
    """SMK-002 Tapping start opens the main menu and the run button becomes ready"""
    with step("1. Open the Start scene"):
        start_screen.open()
    with step("2. Tap the start button"):
        start_screen.press_start()
    with step("3. Main menu is shown and ready to run"):
        main_menu.verify_displayed()
        main_menu.wait_until_ready()
