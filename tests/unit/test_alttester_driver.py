"""Offline checks of the AltTester adapter with the real `alttester` package: a missing server becomes a
framework GameConnectionError with a hint, and nothing is usable before connect()."""

from __future__ import annotations

import socket

import pytest

from core.alttester_driver import AltTesterDriver
from core.exceptions import GameConnectionError


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def test_connect_without_server_raises_framework_error() -> None:
    port = _free_port()
    driver = AltTesterDriver("127.0.0.1", port, connect_timeout=2)
    with pytest.raises(GameConnectionError, match=f"127.0.0.1:{port}"):
        driver.connect()
    assert not driver.is_connected


def test_calls_before_connect_fail_clearly() -> None:
    with pytest.raises(GameConnectionError, match="not connected"):
        AltTesterDriver("127.0.0.1", 13000).current_scene()
