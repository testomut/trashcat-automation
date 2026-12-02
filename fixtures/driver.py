"""Connection fixtures. One AltTester connection per pytest worker process (session scope).

A worker is NOT an isolated game: every xdist worker connecting to the same server talks to the same app
unless each worker gets its own instance and app_name (see docs/KnownLimitations.md). Until that exists,
run e2e tests with -n 0.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest

from config.settings import Settings
from core.alttester_driver import AltTesterDriver
from core.driver import GameDriver


@pytest.fixture(scope="session")
def settings() -> Settings:
    return Settings.from_env()


@pytest.fixture(scope="session")
def game_driver(settings: Settings) -> Iterator[GameDriver]:
    driver = AltTesterDriver(
        host=settings.alt_host,
        port=settings.alt_port,
        app_name=settings.app_name,
        connect_timeout=settings.connect_timeout,
    )
    driver.connect()
    try:
        yield driver
    finally:
        driver.disconnect()


@pytest.fixture
def driver(game_driver: GameDriver) -> Iterator[GameDriver]:
    """Per-test handle; restores time scale so one test's slow-motion never leaks into the next."""
    yield game_driver
    if game_driver.is_connected:
        game_driver.set_time_scale(1.0)
