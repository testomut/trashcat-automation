"""Gameplay fixtures: components, in-run screens and a started run.

`started_run` gives every test the same starting point: Main reloaded, process-wide pause globals reset, a
fixed track seed, the run started by tapping "Run!" like a player, and the countdown over. Invincibility is
on by default so a random obstacle cannot end a test that is about something else; tests about lives and
game over switch it off.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

import pytest

from components.character import Character
from components.obstacle_course import ObstacleCourse
from components.player_input import PlayerInput, input_for
from components.player_progress import PlayerProgress
from components.track import Track
from config.settings import Settings
from core.driver import GameDriver
from core.waits import wait_until
from screens.death_popup_screen import DeathPopupScreen
from screens.game_over_screen import GameOverScreen
from screens.game_screen import GameScreen
from screens.main_menu_screen import MainMenuScreen
from screens.pause_menu_screen import PauseMenuScreen
from services.game_process import GameProcess
from services.game_session import GameSession
from services.save_data import SaveData
from utils.steps import step

TRACK_SEED = 20261202  # any fixed value != -1; makes obstacle choice repeatable, see docs/KnownLimitations.md


@dataclass(frozen=True)
class Run:
    character: Character
    track: Track
    hud: GameScreen
    player: PlayerInput


@pytest.fixture
def session(driver: GameDriver) -> GameSession:
    return GameSession(driver)


@pytest.fixture
def character(driver: GameDriver, settings: Settings) -> Character:
    return Character(driver, settings.wait_timeout)


@pytest.fixture
def track(driver: GameDriver, settings: Settings) -> Track:
    return Track(driver, settings.wait_timeout)


@pytest.fixture
def game_screen(driver: GameDriver, settings: Settings) -> GameScreen:
    return GameScreen(driver, settings.wait_timeout)


@pytest.fixture
def pause_menu(driver: GameDriver, settings: Settings) -> PauseMenuScreen:
    return PauseMenuScreen(driver, settings.wait_timeout)


@pytest.fixture
def death_popup(driver: GameDriver, settings: Settings) -> DeathPopupScreen:
    return DeathPopupScreen(driver, settings.wait_timeout)


@pytest.fixture
def game_over(driver: GameDriver, settings: Settings) -> GameOverScreen:
    return GameOverScreen(driver, settings.wait_timeout)


@pytest.fixture
def player(driver: GameDriver, settings: Settings) -> PlayerInput:
    return input_for(settings.platform, driver)


@pytest.fixture
def progress(driver: GameDriver) -> PlayerProgress:
    return PlayerProgress(driver)


@pytest.fixture
def game_process(driver: GameDriver, settings: Settings) -> GameProcess:
    if settings.game_exe is None:
        pytest.skip("BLOCKED: set TRASHCAT_EXE to the instrumented TrashCat.exe to run restart tests")
    return GameProcess(settings.game_exe, driver, settings.connect_timeout)


@pytest.fixture
def isolated_save(driver: GameDriver, settings: Settings, request: pytest.FixtureRequest) -> Iterator[SaveData]:
    """Back up save.bin before the test and restore it (and reload it into the game) afterwards."""
    save = SaveData(driver, settings.artifacts_dir / "save-backup" / request.node.name)
    try:
        save.backup()
    except FileNotFoundError as exc:
        pytest.skip(f"BLOCKED: {exc}")
    try:
        yield save
    finally:
        if not driver.is_connected:
            driver.connect()
        save.restore()


@pytest.fixture
def course(driver: GameDriver, character: Character, track: Track, settings: Settings) -> ObstacleCourse:
    return ObstacleCourse(driver, character, track, settings.wait_timeout)


@pytest.fixture
def started_run(
    session: GameSession,
    main_menu: MainMenuScreen,
    character: Character,
    track: Track,
    game_screen: GameScreen,
    player: PlayerInput,
    settings: Settings,
) -> Iterator[Run]:
    with step("setup: fresh Main scene, reset pause globals, fixed seed"):
        session.reset_globals()
        main_menu.open()
        main_menu.wait_until_ready()
        track.set_seed(TRACK_SEED)
    with step("setup: tap Run! and wait for the countdown to end"):
        main_menu.press_run()
        wait_until(
            lambda: not session.resume_if_paused_by_focus_loss() and track.is_moving(),
            timeout=settings.wait_timeout,
            description="TrackManager.isMoving after the countdown",
        )
        character.set_invincible(True)
        game_screen.verify_displayed()
    try:
        yield Run(character, track, game_screen, player)
    finally:
        session.reset_globals()
