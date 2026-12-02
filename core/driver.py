"""GameDriver: the only interface screens, components and services use to talk to the game.

It is a thin transport layer: find, read, call, input, scenes, screenshots. No TrashCat knowledge lives here,
so business logic stays in screens/ and services/, and the automation tool can be swapped in one place.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from models.game import Component, GameObject, Key, Locator, Vector2


class GameDriver(ABC):
    # --- connection -------------------------------------------------------
    @abstractmethod
    def connect(self) -> None: ...

    @abstractmethod
    def disconnect(self) -> None: ...

    @property
    @abstractmethod
    def is_connected(self) -> bool: ...

    # --- objects ----------------------------------------------------------
    @abstractmethod
    def find(self, locator: Locator, *, include_inactive: bool = False) -> GameObject:
        """Return the first enabled object (or any, with include_inactive) or raise ObjectNotFoundError."""

    @abstractmethod
    def find_all(self, locator: Locator, *, contains: bool = False) -> list[GameObject]:
        """Return every enabled match (empty list if none). `contains` matches a substring of the value."""

    @abstractmethod
    def wait_for(self, locator: Locator, timeout: float) -> GameObject:
        """Wait until an object is present or raise GameWaitTimeoutError."""

    @abstractmethod
    def wait_for_absent(self, locator: Locator, timeout: float) -> None: ...

    @abstractmethod
    def refresh(self, obj: GameObject) -> GameObject:
        """Read the object again (positions, enabled state) by its id."""

    @abstractmethod
    def get_text(self, obj: GameObject) -> str: ...

    # --- components -------------------------------------------------------
    @abstractmethod
    def get_property(self, obj: GameObject, component: Component, prop: str) -> Any: ...

    @abstractmethod
    def set_property(self, obj: GameObject, component: Component, prop: str, value: Any) -> None: ...

    @abstractmethod
    def call_method(
        self, obj: GameObject, component: Component, method: str, params: list[Any] | None = None
    ) -> Any: ...

    @abstractmethod
    def call_static(self, type_: Component, method: str, params: list[Any] | None = None) -> Any: ...

    @abstractmethod
    def get_static_property(self, type_: Component, prop: str) -> Any: ...

    @abstractmethod
    def set_static_property(self, type_: Component, prop: str, value: Any) -> None: ...

    # --- input --------------------------------------------------------------
    @abstractmethod
    def tap(self, obj: GameObject) -> None: ...

    @abstractmethod
    def tap_at(self, point: Vector2) -> None: ...

    @abstractmethod
    def swipe(self, start: Vector2, end: Vector2, duration: float = 0.1) -> None: ...

    @abstractmethod
    def press_key(self, key: Key, duration: float = 0.1) -> None: ...

    @abstractmethod
    def screen_size(self) -> Vector2: ...

    # --- scenes and time ----------------------------------------------------
    @abstractmethod
    def current_scene(self) -> str: ...

    @abstractmethod
    def loaded_scenes(self) -> list[str]: ...

    @abstractmethod
    def load_scene(self, name: str) -> None: ...

    @abstractmethod
    def wait_for_scene(self, name: str, timeout: float) -> None: ...

    @abstractmethod
    def set_time_scale(self, scale: float) -> None: ...

    @abstractmethod
    def get_time_scale(self) -> float: ...

    # --- diagnostics --------------------------------------------------------
    @abstractmethod
    def screenshot(self, path: Path) -> Path: ...
