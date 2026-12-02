"""On a failed e2e test, collect what the driver can still tell us: screenshot and loaded scenes.

Every probe is best-effort: if the game died, collection fails quietly and the original failure stays the
reported one.
"""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Generator
from pathlib import Path
from typing import Any

import pytest

from core.driver import GameDriver
from models.game import by_path

log = logging.getLogger(__name__)

allure: Any
try:
    import allure
except ImportError:  # the suite must run without allure-pytest installed
    allure = None


def _safe_name(nodeid: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", nodeid)[-150:]


PAUSE_MENU = by_path("//UICamera/Game/PauseMenu")


def collect_failure_artifacts(driver: GameDriver, out_dir: Path) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    state: dict[str, Any] = {}
    probes: tuple[tuple[str, Any], ...] = (
        ("current_scene", driver.current_scene),
        ("loaded_scenes", driver.loaded_scenes),
        ("time_scale", driver.get_time_scale),
        # A paused run (pause menu shown) that no test step paused is almost always the game losing window focus
        # on the test machine (GameState.OnApplicationFocus): an environment event, see KnownLimitations.
        ("pause_menu_shown", lambda: bool(driver.find_all(PAUSE_MENU))),
    )
    for key, probe in probes:
        try:
            state[key] = probe()
        except Exception as exc:
            state[key] = f"<unavailable: {exc!r}>"
    (out_dir / "state.json").write_text(json.dumps(state, indent=2), encoding="utf-8")
    try:
        driver.screenshot(out_dir / "screenshot.png")
    except Exception as exc:
        log.warning("screenshot failed: %r", exc)
    return state


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo[None]) -> Generator[None, Any, None]:
    outcome = yield
    report = outcome.get_result()
    if report.when != "call" or not report.failed:
        return
    funcargs: dict[str, Any] = getattr(item, "funcargs", {})
    driver = funcargs.get("game_driver")
    if driver is None or not driver.is_connected:
        return
    settings = funcargs.get("settings")
    base = settings.artifacts_dir if settings else Path("artifacts")
    out_dir = base / "failures" / _safe_name(item.nodeid)
    state = collect_failure_artifacts(driver, out_dir)
    if state.get("pause_menu_shown") is True:
        report.sections.append(
            ("game state", "Game was PAUSED when the test failed (pause menu shown): likely focus loss")
        )
    if allure is not None:
        allure.attach(json.dumps(state, indent=2), "game state", allure.attachment_type.JSON)
        shot = out_dir / "screenshot.png"
        if shot.exists():
            allure.attach.file(str(shot), "screenshot", allure.attachment_type.PNG)
