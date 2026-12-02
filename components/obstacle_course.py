"""Brings the character up to a chosen obstacle so a test can act at the right moment.

How it works, and why:
- The run starts invincible (setup). The course fast-forwards (time scale 2) until an obstacle of the wanted
  kind is ahead and nothing else that could hit the character lies between them.
- It then slows down (5 m/s real pace), freezes the game (time scale 0) about 15 m before the target, checks
  in the frozen state that nothing else is in the way, and only then turns invincibility off.
- `freeze_at` creeps forward in tiny steps to an exact distance. Jump and slide lengths are measured in
  distance, not time (CharacterInputController: m_JumpStart = worldDistance), so input given while frozen
  starts the jump exactly at that point, whatever the AltTester latency. From then on the
  outcome depends on the game alone: the test's input (jump, slide, nothing) and the game's collision rules.
- Distances are always "obstacle z minus character z" from one pair of reads. The game moves the world back
  to the origin every ~100 m (TrackManager floating origin), so absolute z values are never compared over time.
"""

from __future__ import annotations

from dataclasses import dataclass

from components.character import Character
from components.track import Track
from core.driver import GameDriver
from core.exceptions import GameWaitTimeoutError
from core.waits import wait_until
from models.game import By, GameObject, Locator, by_path
from models.trashcat import Obstacles

FAST_FORWARD = 2.0
APPROACH_REAL_SPEED = 5.0  # m per real second while closing in (time scale = this / game speed)
CREEP = 0.05  # time scale for one creep step: runs only for the duration of one AltTester call
LANE_OFFSET = 1.5  # obstacle x per lane in the live build (lanes at -1.5, 0, 1.5)
SEARCH_DISTANCE_M = 80.0  # how far ahead the target is looked for
SLOW_DOWN_DISTANCE_M = 30.0  # slow motion starts once the target is closer than this...
FREEZE_DISTANCE_M = 15.0  # ...the game is frozen about this far before it, and invincibility dropped
MIN_HANDOVER_DISTANCE_M = 8.0  # stopped closer than this, the jump/slide point may already be passed


PAUSE_MENU = by_path("//UICamera/Game/PauseMenu")


class RunPausedError(AssertionError):
    """The run stopped being a run: a pause is not a "not yet" for a wait, so it ends the wait at once."""


@dataclass(frozen=True)
class Target:
    obj: GameObject
    distance: float


class ObstacleCourse:
    def __init__(self, driver: GameDriver, character: Character, track: Track, timeout: float) -> None:
        self.driver = driver
        self.character = character
        self.track = track
        self.timeout = timeout

    def _all_obstacles(self) -> list[GameObject]:
        return self.driver.find_all(Locator(By.NAME, Obstacles.NAME_PART), contains=True)

    def locate(self, obj: GameObject) -> GameObject | None:
        """The obstacle's current state, or None once the game released it (on impact or segment cleanup).
        Looked up in the obstacle list by id: a direct By.ID lookup of these runtime instances (negative
        instance ids) is not found by AltTester 1.8.2, seen on the live build."""
        return next((o for o in self._all_obstacles() if o.id == obj.id), None)

    def distance_to(self, obj: GameObject) -> float:
        current = self.locate(obj)
        if current is None:
            raise LookupError(f"{obj.name} (id {obj.id}) is no longer in the scene")
        return current.world.z - self.character.get_z()

    def _blocking_ahead(self) -> list[tuple[float, GameObject]]:
        """Obstacles ahead that can hit the character in its current lane, nearest first."""
        char_z = self.character.get_z()
        lane_x = (self.character.get_lane() - 1) * LANE_OFFSET
        found = []
        for o in self._all_obstacles():
            distance = o.world.z - char_z
            all_lane = o.name.startswith(Obstacles.ALL_LANE)
            if distance > -1.0 and (all_lane or abs(o.world.x - lane_x) < 1.0):
                found.append((distance, o))
        return sorted(found, key=lambda pair: pair[0])

    def _verify_not_paused(self) -> None:
        if self.driver.find_all(PAUSE_MENU):
            raise RunPausedError(
                "Run is paused (pause menu shown) while approaching an obstacle; most likely the game window lost "
                "focus on the test machine (GameState.OnApplicationFocus), see docs/KnownLimitations.md"
            )

    def _next_is_target(self, kind: str, lo: float, hi: float) -> Target | None:
        self._verify_not_paused()
        blocking = self._blocking_ahead()
        if blocking and blocking[0][1].name.startswith(kind) and lo < blocking[0][0] <= hi:
            return Target(blocking[0][1], blocking[0][0])
        return None

    def approach(self, kind: str, *, search_timeout: float = 120.0, attempts: int = 5) -> GameObject:
        """Run invincible until `kind` is the next obstacle in the lane, then freeze the game (time scale 0) in
        front of it with invincibility off. Returns the target; the game stays frozen until `resume` or
        `freeze_at`.

        Each AltTester 1.8 call takes 0.2-0.4 s of real time while the game keeps running, so decisions that
        depend on positions are made with the game frozen, where reads are exact.
        """
        for _ in range(attempts):
            self.character.set_invincible(True)
            self.driver.set_time_scale(FAST_FORWARD)
            far = wait_until(
                lambda: self._next_is_target(kind, SLOW_DOWN_DISTANCE_M, SEARCH_DISTANCE_M),
                lambda t: t is not None,
                timeout=search_timeout,
                interval=0.05,
                description=f"{kind} as the next obstacle {SLOW_DOWN_DISTANCE_M}-{SEARCH_DISTANCE_M} m ahead",
            )
            assert far is not None
            self.driver.set_time_scale(APPROACH_REAL_SPEED / self.track.get_speed())
            try:
                self.wait_until_within(far.obj, FREEZE_DISTANCE_M)
            except (GameWaitTimeoutError, LookupError):
                continue
            self.driver.set_time_scale(0.0)
            near = self._next_is_target(kind, MIN_HANDOVER_DISTANCE_M, FREEZE_DISTANCE_M + 5)
            if near is None or near.obj.id != far.obj.id:
                continue  # overshot, or something else is in the way: take the next one
            self.character.set_invincible(False)
            return near.obj
        raise GameWaitTimeoutError(f"Could not stop in front of a {kind} in {attempts} attempts")

    def freeze_at(self, obj: GameObject, distance: float, tolerance: float) -> float:
        """With the game frozen, creep forward in small steps until `obj` is `distance` +- `tolerance` metres
        ahead; return the exact distance. The game stays frozen."""
        current = self.distance_to(obj)
        for _ in range(200):
            if current <= distance + tolerance:
                break
            self.driver.set_time_scale(CREEP)
            self.driver.set_time_scale(0.0)
            current = self.distance_to(obj)
        assert distance - tolerance <= current <= distance + tolerance, (
            f"Failed to stop at {distance:.2f} +- {tolerance:.2f} m before {obj.name}; stopped at {current:.2f} m"
        )
        return current

    def resume(self, time_scale: float = 0.5) -> None:
        self.driver.set_time_scale(time_scale)

    def wait_until_within(self, obj: GameObject, distance: float) -> float:
        return wait_until(
            lambda: self.distance_to(obj),
            lambda d: d <= distance,
            timeout=self.timeout * 3,
            interval=0.02,
            description=f"{obj.name} within {distance:.2f} m",
        )

    def is_passed_or_hit(self, obj: GameObject, margin: float) -> bool:
        current = self.locate(obj)
        if current is None:  # released by the game: an impact (Obstacle.Impacted) or cleaned up behind us
            return True
        return current.world.z - self.character.get_z() < -margin or not self.track.is_moving()

    def wait_until_passed(self, obj: GameObject, margin: float = 1.0) -> None:
        """Wait until the character is `margin` metres past the obstacle, or it was hit (a hit stops the track
        and releases the obstacle), then freeze the game. Barriers often come in pairs ~9.5 m apart; freezing
        right away keeps the next one out of the result, so a test judges exactly one obstacle."""
        wait_until(
            lambda: self.is_passed_or_hit(obj, margin),
            timeout=self.timeout,
            interval=0.05,
            description=f"character to pass {obj.name}",
        )
        self.driver.set_time_scale(0.0)
