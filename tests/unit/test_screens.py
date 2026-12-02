"""Offline checks of screen logic against FakeGameDriver: what each screen waits for, and that the run button
is never tapped before the game says it is ready."""

from __future__ import annotations

import pytest

from core.exceptions import GameWaitTimeoutError
from screens.main_menu_screen import MainMenuScreen
from screens.start_screen import StartScreen
from tests.unit.fakes import FakeGameDriver


@pytest.fixture
def fake() -> FakeGameDriver:
    return FakeGameDriver()


def test_start_screen_needs_every_required_object(fake: FakeGameDriver) -> None:
    for locator in StartScreen.required[:-1]:
        fake.add(locator)
    with pytest.raises(GameWaitTimeoutError, match="UnityURLButton"):
        StartScreen(fake, timeout=0.1).verify_displayed()


def test_start_screen_open_loads_start_scene(fake: FakeGameDriver) -> None:
    fake.scene = "Main"
    StartScreen(fake, timeout=0.1).open()
    assert ("load_scene", "Start") in fake.calls


def test_press_run_waits_for_ready_text_before_tapping(fake: FakeGameDriver) -> None:
    fake.add(MainMenuScreen.RUN_BUTTON)
    fake.add(MainMenuScreen.RUN_BUTTON_TEXT, texts=["Loading...", "Run!"])
    MainMenuScreen(fake, timeout=2).press_run()
    assert fake.calls == [("tap", "//UICamera/Loadout/StartButton")]


def test_press_run_never_taps_when_game_not_ready(fake: FakeGameDriver) -> None:
    fake.add(MainMenuScreen.RUN_BUTTON)
    fake.add(MainMenuScreen.RUN_BUTTON_TEXT, texts=["Loading..."])
    with pytest.raises(GameWaitTimeoutError, match="Run!"):
        MainMenuScreen(fake, timeout=0.3).press_run()
    assert fake.calls == [], f"Failed to compare input calls! Expected: [], Actual: {fake.calls}"
