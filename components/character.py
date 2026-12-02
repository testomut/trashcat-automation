"""The player character: `CharacterInputController` on the `PlayerPivot` object.

Reads are component-level checks (what the game believes happened). Writes (`set_*`) are test setup only and
are named so a reader sees at once that a test prepared state instead of playing for it.
"""

from __future__ import annotations

from typing import Any

from core.driver import GameDriver
from core.waits import wait_until
from models.game import By, GameObject, Locator, by_name
from models.trashcat import Components


class Character:
    PIVOT = by_name("PlayerPivot")

    def __init__(self, driver: GameDriver, timeout: float) -> None:
        self.driver = driver
        self.timeout = timeout

    def _pivot(self) -> GameObject:
        return self.driver.wait_for(self.PIVOT, self.timeout)

    def _get(self, member: str) -> Any:
        return self.driver.get_property(self._pivot(), Components.CHARACTER_INPUT, member)

    # --- reads ------------------------------------------------------------------------------------------
    def get_lane(self) -> int:
        # m_CurrentLane is protected; AltTester reflection reads NonPublic members (confirmed on the live build).
        return int(self._get("m_CurrentLane"))

    def get_life(self) -> int:
        return int(self._get("currentLife"))

    def get_max_life(self) -> int:
        return int(self._get("maxLife"))

    def get_coins(self) -> int:
        return int(self._get("coins"))

    def get_jump_length(self) -> float:
        return float(self._get("jumpLength"))

    def get_slide_length(self) -> float:
        return float(self._get("slideLength"))

    def get_z(self) -> float:
        return self.driver.refresh(self._pivot()).world.z

    def is_hit_invincible(self) -> bool:
        """The game's own post-hit invincibility (CharacterCollider.m_Invincible, set for 2 s of game time by
        SetInvincible after a non-fatal hit). Not the test cheat (CheatInvincible)."""
        collider = self.driver.find(Locator(By.COMPONENT, Components.CHARACTER_COLLIDER.name))
        return bool(self.driver.get_property(collider, Components.CHARACTER_COLLIDER, "m_Invincible"))

    def is_jumping(self) -> bool:
        return bool(self._get("isJumping"))

    def is_sliding(self) -> bool:
        return bool(self._get("isSliding"))

    # --- polling checks ---------------------------------------------------------------------------------
    def verify_lane(self, expected: int) -> None:
        actual = wait_until(
            self.get_lane, lambda lane: lane == expected, timeout=self.timeout, description=f"lane {expected}"
        )
        assert actual == expected, f"Failed to compare lane! Expected: {expected}, Actual: {actual}"

    def wait_until_jumping(self, timeout: float) -> None:
        wait_until(self.is_jumping, timeout=timeout, interval=0.05, description="isJumping")

    def wait_until_sliding(self, timeout: float) -> None:
        wait_until(self.is_sliding, timeout=timeout, interval=0.05, description="isSliding")

    def wait_until_landed(self, timeout: float) -> None:
        wait_until(self.is_jumping, lambda jumping: not jumping, timeout=timeout, description="jump to end")

    def wait_until_slide_ends(self, timeout: float) -> None:
        wait_until(self.is_sliding, lambda sliding: not sliding, timeout=timeout, description="slide to end")

    # --- setup (component strategy; never replaces the user input under test) ---------------------------
    def set_invincible(self, value: bool) -> None:
        self.driver.call_method(self._pivot(), Components.CHARACTER_INPUT, "CheatInvincible", [str(value).lower()])

    def set_life(self, value: int) -> None:
        self.driver.set_property(self._pivot(), Components.CHARACTER_INPUT, "currentLife", value)
