"""State preparation and isolation through Unity globals and components (setup/teardown only).

GameState.Pause sets two process-wide globals, `Time.timeScale = 0` and `AudioListener.pause = true`, and
Pause() returns early while `AudioListener.pause` is true. Reloading a scene does not reset either, so a test
that ends paused (or fails while paused) would break the next one. Every run starts from known globals.
"""

from __future__ import annotations

import logging
import statistics
import time
from dataclasses import dataclass, field

from core.driver import GameDriver
from models.game import By, Locator, by_path
from models.trashcat import Components, StaticTypes

log = logging.getLogger(__name__)

_PAUSE_MENU = by_path("//UICamera/Game/PauseMenu")
_GAME_STATE = Locator(By.COMPONENT, Components.GAME_STATE.name)


@dataclass
class FrameStats:
    windows: list[float] = field(default_factory=list)  # FPS per back-to-back window
    frame_times: list[float] = field(default_factory=list)  # sampled single-frame times, seconds

    @property
    def average_fps(self) -> float:
        return statistics.fmean(self.windows)

    @property
    def min_fps(self) -> float:
        return min(self.windows)

    def percentile_fps(self, pct: float) -> float:
        ordered = sorted(self.windows)
        return ordered[max(0, int(len(ordered) * pct / 100) - 1)]

    def summary(self) -> str:
        return (
            f"windows={len(self.windows)} avg={self.average_fps:.1f} min={self.min_fps:.1f} "
            f"p5={self.percentile_fps(5):.1f} max_sampled_frame_ms={max(self.frame_times) * 1000:.0f}"
        )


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
        """Average frames per second over one wall-clock window, from Unity's own Time.frameCount."""
        return self.sample_frames(window_s, window_s).average_fps

    def sample_frames(self, duration_s: float, window_s: float = 1.0) -> FrameStats:
        """Back-to-back frame-rate windows over `duration_s` (each window starts where the last one ended, so
        no time goes unmeasured), plus one Time.unscaledDeltaTime sample per window.

        What AltTester can and cannot give: Time.frameCount makes every window's average exact, so a slow
        second shows up as a low window. Individual frame times are only sampled (one frame per window, the
        frame that happens to answer the read); a single long frame between samples is not seen. Per-frame
        timing would need a recorder inside the game build.
        """
        stats = FrameStats()
        frames, start = self.get_frame_count(), time.monotonic()
        end = start + duration_s
        while time.monotonic() < end:
            time.sleep(window_s)  # the measurement window itself
            now_frames, now = self.get_frame_count(), time.monotonic()
            stats.windows.append((now_frames - frames) / (now - start))
            stats.frame_times.append(float(self.driver.get_static_property(StaticTypes.TIME, "unscaledDeltaTime")))
            frames, start = now_frames, now
        return stats
