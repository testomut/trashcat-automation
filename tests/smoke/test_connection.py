"""Connection probe: proves the chain test -> AltTester Server -> instrumented TrashCat works before any
behaviour is tested. If this fails, every other e2e failure is noise."""

from __future__ import annotations

import pytest

from core.driver import GameDriver
from models.trashcat import Scenes
from utils.steps import step

pytestmark = [pytest.mark.e2e, pytest.mark.smoke]


@pytest.mark.case_id("SMK-000")
def test_driver_reaches_instrumented_game(driver: GameDriver) -> None:
    """SMK-000 The driver connects and the game reports one of its own scenes"""
    with step("1. Read the current scene"):
        scene = driver.current_scene()
        known = {Scenes.START, Scenes.MAIN, Scenes.SHOP}
        assert scene in known, (
            f"Failed to compare current scene! Expected one of: {sorted(known)}, Actual: {scene!r}"
        )
