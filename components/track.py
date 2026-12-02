"""The running track: `TrackManager` on the `TrackManager` object (score, distance, speed, movement, seed)."""

from __future__ import annotations

import math
from typing import Any

from core.driver import GameDriver
from core.waits import wait_until
from models.game import GameObject, by_name
from models.trashcat import Components


class Track:
    MANAGER = by_name("TrackManager")

    def __init__(self, driver: GameDriver, timeout: float) -> None:
        self.driver = driver
        self.timeout = timeout

    def _manager(self) -> GameObject:
        return self.driver.wait_for(self.MANAGER, self.timeout)

    def _get(self, member: str) -> Any:
        return self.driver.get_property(self._manager(), Components.TRACK_MANAGER, member)

    def get_score(self) -> int:
        return int(self._get("score"))

    def get_distance(self) -> float:
        return float(self._get("worldDistance"))

    def get_speed(self) -> float:
        return float(self._get("speed"))

    def get_multiplier(self) -> int:
        return int(self._get("multiplier"))

    def has_multiplier_modifier(self) -> bool:
        """True while a power-up modifies the multiplier. The only one in the game is Score2Multiplier, which
        doubles it (Consumable/Types/Score2Multiplier.cs adds to TrackManager.modifyMultiply)."""
        return self._get("modifyMultiply") is not None

    def expected_multiplier(self, speed: float, doubled: bool) -> int:
        """TrackManager.Update: 1 + floor((speed - min) / (max - min) * speedStep), x2 per Score2 power-up."""
        lo, hi, steps = self.get_speed_limits()
        base = 1 + math.floor((speed - lo) / (hi - lo) * steps)
        return base * 2 if doubled else base

    def get_speed_limits(self) -> tuple[float, float, int]:
        """(minSpeed, maxSpeed, speedStep) as set on the TrackManager in the Main scene."""
        return float(self._get("minSpeed")), float(self._get("maxSpeed")), int(self._get("speedStep"))

    def get_speed_ratio(self) -> float:
        return float(self._get("speedRatio"))

    def is_moving(self) -> bool:
        return bool(self._get("isMoving"))

    def wait_until_moving(self, timeout: float | None = None) -> None:
        # A run starts after a countdown (TrackManager.WaitToStart); input before that is ignored by the game.
        wait_until(self.is_moving, timeout=timeout or self.timeout, description="TrackManager.isMoving")

    def wait_until_distance_grows(self, by: float, timeout: float | None = None) -> float:
        start = self.get_distance()
        return wait_until(
            self.get_distance,
            lambda d: d >= start + by,
            timeout=timeout or self.timeout,
            description=f"worldDistance to grow by {by} from {start:.1f}",
        )

    # --- setup ------------------------------------------------------------------------------------------
    def set_seed(self, seed: int) -> None:
        """Must run before the run begins: TrackManager.Begin calls Random.InitState(trackSeed) only then.
        Before a run the TrackManager object is inactive (seen on the live build), so it is looked up as such."""
        manager = self.driver.find(self.MANAGER, include_inactive=True)
        self.driver.set_property(manager, Components.TRACK_MANAGER, "trackSeed", seed)
