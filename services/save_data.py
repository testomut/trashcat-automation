"""Isolation of the player's saved data (save.bin) for tests that change it.

Every run changes the save: picked coins go straight into PlayerData and are written on game over or on leaving
through the pause menu; the shop writes on every purchase. Tests that check saved values back the file up, and
restore it afterwards, then make the running game re-read it (PlayerData.Create reads save.bin when it exists),
so a test neither depends on nor leaves behind another test's progress.

Works when the game runs on this machine (standalone): the path comes from the game's own
Application.persistentDataPath.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from core.driver import GameDriver
from models.trashcat import StaticTypes

SAVE_FILE = "save.bin"  # PlayerData.Create: Application.persistentDataPath + "/save.bin"


class SaveData:
    def __init__(self, driver: GameDriver, backup_dir: Path) -> None:
        self.driver = driver
        self.backup_dir = backup_dir

    def save_path(self) -> Path:
        root = self.driver.get_static_property(StaticTypes.APPLICATION, "persistentDataPath")
        return Path(str(root)) / SAVE_FILE

    def backup(self) -> Path:
        source = self.save_path()
        if not source.is_file():
            raise FileNotFoundError(f"{source} is not reachable from the test machine (game not local?)")
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        target = self.backup_dir / SAVE_FILE
        shutil.copy2(source, target)
        return target

    def restore(self) -> None:
        shutil.copy2(self.backup_dir / SAVE_FILE, self.save_path())
        self.driver.call_static(StaticTypes.PLAYER_DATA, "Create")
