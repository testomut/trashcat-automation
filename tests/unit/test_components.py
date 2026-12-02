"""Offline checks of the gameplay layer with the fake driver: input routing per platform, lane polling, pause
recovery in setup, and frame-rate arithmetic."""

from __future__ import annotations

import pytest

from components.character import Character
from components.player_input import KeyboardInput, SwipeInput, input_for
from core.exceptions import GameWaitTimeoutError
from models.game import By, Key, Locator, by_path
from models.trashcat import Components, StaticTypes
from services.game_session import FrameStats, GameSession
from tests.unit.fakes import FakeGameDriver


def test_platform_selects_the_input_the_game_reads() -> None:
    driver = FakeGameDriver()
    assert isinstance(input_for("standalone", driver), KeyboardInput)
    assert isinstance(input_for("android", driver), SwipeInput)


def test_keyboard_input_presses_arrow_keys() -> None:
    driver = FakeGameDriver()
    keys = KeyboardInput(driver)
    keys.move_left()
    keys.jump()
    assert [c for c in driver.calls if c[0] == "key"] == [("key", Key.LEFT), ("key", Key.UP)]


def test_swipe_left_goes_left_from_the_centre() -> None:
    driver = FakeGameDriver()
    SwipeInput(driver).move_left()
    (_, (start, end)) = next(c for c in driver.calls if c[0] == "swipe")
    assert end.x < start.x
    assert end.y == start.y


def test_verify_lane_reports_expected_and_actual() -> None:
    driver = FakeGameDriver()
    pivot = driver.add(Character.PIVOT)
    driver.props[(pivot.id, Components.CHARACTER_INPUT.name, "m_CurrentLane")] = 1
    with pytest.raises(GameWaitTimeoutError, match="lane 2"):
        Character(driver, timeout=0.3).verify_lane(2)


def test_session_resumes_only_when_the_pause_menu_is_shown() -> None:
    driver = FakeGameDriver()
    session = GameSession(driver)
    assert session.resume_if_paused_by_focus_loss() is False
    driver.add(by_path("//UICamera/Game/PauseMenu"))
    driver.add(Locator(By.COMPONENT, Components.GAME_STATE.name))
    assert session.resume_if_paused_by_focus_loss() is True
    assert any(c[0] == "call_method" and c[1][2] == "Resume" for c in driver.calls)


def test_reset_globals_unpauses_audio_and_time() -> None:
    driver = FakeGameDriver()
    GameSession(driver).reset_globals()
    assert driver.statics[(StaticTypes.AUDIO_LISTENER.name, "pause")] is False
    assert driver.get_time_scale() == 1.0


def test_frame_stats_summary_uses_slowest_window() -> None:
    stats = FrameStats(windows=[30.0, 29.0, 18.0, 30.0], frame_times=[0.033, 0.05])
    assert stats.min_fps == 18.0
    assert stats.percentile_fps(5) == 18.0
    assert "max_sampled_frame_ms=50" in stats.summary()
