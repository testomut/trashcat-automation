"""State preparation and isolation through Unity globals and components (setup/teardown only).

GameState.Pause sets two process-wide globals, `Time.timeScale = 0` and `AudioListener.pause = true`, and
Pause() returns early while `AudioListener.pause` is true. Reloading a scene does not reset either, so a test
that ends paused (or fails while paused) would break the next one. Every run starts from known globals.
"""

from __future__ import annotations

import logging
import time

from core.driver import GameDriver
from models.game import By, Locator, by_path
from models.trashcat import Components, StaticTypes

log = logging.getLogger(__name__)

_PAUSE_MENU = by_path("//UICamera/Game/PauseMenu")
_GAME_STATE = Locator(By.COMPONENT, Components.GAME_STATE.name)


class GameSession:
    def __init__(self, driver: GameDriver) -> None:
        self.driver = driver

    def reset_globals(self) -> None:
        self.driver.set_time_scale(1.0)
        self.driver.set_static_property(StaticTypes.AUDIO_LISTENER, "pause", False)

    def is_paused(self) -> bool:
        return bool(self.driver.find_all(_PAUSE_MENU))

    def resume_if_paused_by_focus_loss(self) -> bool:
        """Setup guard, not a check: GameState.OnApplicationFocus(false) pauses the run whenever another window
        takes focus on the test machine. That is an environment event, so setup undoes it and logs it loudly;
        tests about pausing never call this."""
        if not self.driver.find_all(_PAUSE_MENU):
            return False
        log.warning("Run was paused before the test acted (focus loss?); resuming through GameState.Resume")
        game_state = self.driver.find_all(_GAME_STATE)[0]
        self.driver.call_method(game_state, Components.GAME_STATE, "Resume")
        return True

    def get_target_frame_rate(self) -> int:
        """The game sets Application.targetFrameRate = 30 (MusicPlayer.Start), so 30 is a cap, not a floor."""
        return int(self.driver.get_static_property(StaticTypes.APPLICATION, "targetFrameRate"))

    def get_frame_count(self) -> int:
        return int(self.driver.get_static_property(StaticTypes.TIME, "frameCount"))

    def measure_frame_rate(self, window_s: float) -> float:
        """Average frames per second over a wall-clock window, from Unity's own Time.frameCount.

        The wait here is the measurement window itself, not a guess at when the game is ready. The value
        includes nothing about frame-time spikes; it is an average, and the AltTester round trip adds a small
        error at both ends (a few ms against a window of seconds).
        """
        start_frames, start_t = self.get_frame_count(), time.monotonic()
        time.sleep(window_s)
        end_frames, end_t = self.get_frame_count(), time.monotonic()
        return (end_frames - start_frames) / (end_t - start_t)

