"""Shop scene, loaded additively over Main by the main menu's store button (LoadoutState.GoToStore).

Consumable entries are spawned at runtime (ShopItemList.Populate) as `ItemEntry(Clone)` with a `Name` text
(Consumable.GetConsumableName, e.g. "x2"), a `BuyButton` and the owned count in `Icon/Count`. Buying calls
ShopItemList.Buy: coins -= price, PlayerData.Add(type), PlayerData.Save().
"""

from __future__ import annotations

from models.game import Locator, by_path
from screens.base_screen import BaseScreen


def _item(name: str, tail: str) -> Locator:
    return by_path(f"//*[@text={name}]/{tail}")


class ShopScreen(BaseScreen):
    CLOSE_BUTTON = by_path("//Canvas/Background/Button")
    ITEM_TAB = by_path("//Canvas/Background/TabsSwitch/Item")

    required = (CLOSE_BUTTON, ITEM_TAB)

    def get_owned(self, item: str) -> int:
        return int(self.driver.get_text(self._wait(_item(item, "../../Icon/Count"))))

    def press_buy(self, item: str) -> None:
        self.driver.tap(self._wait(_item(item, "../PriceButtonZone/BuyButton")))

    def press_close(self) -> None:
        self.driver.tap(self._wait(self.CLOSE_BUTTON))
