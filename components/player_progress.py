"""The player's saved progress: `PlayerData.instance` (Assets/Scripts/PlayerData.cs), written to
`<persistentDataPath>/save.bin` by PlayerData.Save().

`reload_from_disk` calls the game's own PlayerData.Create(), which re-reads save.bin into the existing instance
when the file exists. So "is it saved?" is answered by the game reading its file back, not by parsing the
binary format in the test.
"""

from __future__ import annotations

from core.driver import GameDriver
from models.trashcat import StaticTypes


class PlayerProgress:
    def __init__(self, driver: GameDriver) -> None:
        self.driver = driver

    def get_coins(self) -> int:
        return int(self.driver.get_static_property(StaticTypes.PLAYER_DATA, "instance.coins"))

    def get_premium(self) -> int:
        return int(self.driver.get_static_property(StaticTypes.PLAYER_DATA, "instance.premium"))

    def reload_from_disk(self) -> None:
        self.driver.call_static(StaticTypes.PLAYER_DATA, "Create")
