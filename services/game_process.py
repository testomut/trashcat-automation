"""Starts and stops the game process, for tests about what survives a restart.

Windows standalone only. With SDK 1.8.x the game hosts the AltTester server itself, so after a restart the
driver reconnects straight to the new process; with SDK 2.x it reconnects through AltTester Server.
"""

from __future__ import annotations

import logging
import subprocess
import sys
from pathlib import Path

from core.driver import GameDriver
from core.waits import wait_until
from models.trashcat import StaticTypes

log = logging.getLogger(__name__)

SW_SHOWNOACTIVATE = 4  # Win32 ShowWindow: show in its most recent size and position, do not activate
WINDOW_ARGS = ["-screen-fullscreen", "0", "-screen-width", "1280", "-screen-height", "720"]


class GameProcess:
    def __init__(self, exe: Path, driver: GameDriver, timeout: float) -> None:
        self.exe = exe
        self.driver = driver
        self.timeout = timeout

    def stop(self) -> None:
        self.driver.disconnect()
        # /T also ends child processes (UnityCrashHandler). Exit code 128 = no such process, which is fine.
        result = subprocess.run(
            ["taskkill", "/IM", self.exe.name, "/F", "/T"], capture_output=True, text=True, check=False
        )
        log.info("taskkill %s -> %s", self.exe.name, result.returncode)
        wait_until(
            lambda: self.exe.name.lower() not in _running_images(),
            timeout=self.timeout,
            description=f"{self.exe.name} to exit",
        )

    def start(self) -> None:
        # Show the window without activating it: a game window that holds focus pauses itself on any later
        # focus change (GameState.OnApplicationFocus), which would interrupt the following tests.
        startupinfo = None
        if sys.platform == "win32":
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            startupinfo.wShowWindow = SW_SHOWNOACTIVATE
        subprocess.Popen([str(self.exe), *WINDOW_ARGS], cwd=self.exe.parent, startupinfo=startupinfo)
        self.driver.connect()  # the driver keeps retrying until its connect timeout
        wait_until(
            lambda: self.driver.get_static_property(StaticTypes.PLAYER_DATA, "instance.coins") is not None,
            timeout=self.timeout,
            description="PlayerData to be loaded after start",
        )

    def restart(self) -> None:
        self.stop()
        self.start()


def _running_images() -> str:
    return subprocess.run(["tasklist"], capture_output=True, text=True, check=False).stdout.lower()
