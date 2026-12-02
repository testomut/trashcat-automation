"""In-memory GameDriver used to test screens and waits offline (no game, no AltTester)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from core.driver import GameDriver
from core.exceptions import GameWaitTimeoutError, ObjectNotFoundError
from models.game import By, Component, GameObject, Key, Locator, Vector2, Vector3


class FakeGameDriver(GameDriver):
    def __init__(self) -> None:
        self.objects: dict[Locator, GameObject] = {}
        self.texts: dict[int, list[str]] = {}  # successive get_text answers, last one repeats
        self.scene = "Start"
        self.calls: list[tuple[str, Any]] = []
        self._connected = False
        self._next_id = 1
        self.props: dict[tuple[int, str, str], Any] = {}  # (object id, component, member) -> value
        self.statics: dict[tuple[str, str], Any] = {}
        self._time_scale = 1.0

    def add(self, locator: Locator, *, texts: list[str] | None = None) -> GameObject:
        obj = GameObject(locator.value, self._next_id, True, Vector2(10, 20), Vector3(0, 0, 0))
        self._next_id += 1
        self.objects[locator] = obj
        if texts:
            self.texts[obj.id] = list(texts)
        return obj

    def connect(self) -> None:
        self._connected = True

    def disconnect(self) -> None:
        self._connected = False

    @property
    def is_connected(self) -> bool:
        return self._connected

    def find(self, locator: Locator, *, include_inactive: bool = False) -> GameObject:
        if locator not in self.objects:
            raise ObjectNotFoundError(str(locator))
        return self.objects[locator]

    def find_all(self, locator: Locator, *, contains: bool = False) -> list[GameObject]:
        return [o for loc, o in self.objects.items() if loc.by == locator.by and (
            locator.value in loc.value if contains else loc.value == locator.value)]

    def wait_for(self, locator: Locator, timeout: float) -> GameObject:
        if locator not in self.objects:
            raise GameWaitTimeoutError(f"{locator} not found")
        return self.objects[locator]

    def wait_for_absent(self, locator: Locator, timeout: float) -> None:
        if locator in self.objects:
            raise GameWaitTimeoutError(f"{locator} still present")

    def refresh(self, obj: GameObject) -> GameObject:
        return obj

    def get_text(self, obj: GameObject) -> str:
        queue = self.texts.get(obj.id, [""])
        return queue.pop(0) if len(queue) > 1 else queue[0]

    def get_property(self, obj: GameObject, component: Component, prop: str) -> Any:
        return self.props[(obj.id, component.name, prop)]

    def set_property(self, obj: GameObject, component: Component, prop: str, value: Any) -> None:
        self.calls.append(("set_property", (obj.name, component.name, prop, value)))
        self.props[(obj.id, component.name, prop)] = value

    def call_method(
        self, obj: GameObject, component: Component, method: str, params: list[Any] | None = None
    ) -> Any:
        self.calls.append(("call_method", (obj.name, component.name, method, params or [])))
        return None

    def call_static(self, type_: Component, method: str, params: list[Any] | None = None) -> Any:
        self.calls.append(("call_static", (type_.name, method, params or [])))
        return None

    def get_static_property(self, type_: Component, prop: str) -> Any:
        return self.statics[(type_.name, prop)]

    def set_static_property(self, type_: Component, prop: str, value: Any) -> None:
        self.calls.append(("set_static_property", (type_.name, prop, value)))
        self.statics[(type_.name, prop)] = value

    def tap(self, obj: GameObject) -> None:
        self.calls.append(("tap", obj.name))

    def tap_at(self, point: Vector2) -> None:
        self.calls.append(("tap_at", point))

    def swipe(self, start: Vector2, end: Vector2, duration: float = 0.1) -> None:
        self.calls.append(("swipe", (start, end)))

    def press_key(self, key: Key, duration: float = 0.1) -> None:
        self.calls.append(("key", key))

    def screen_size(self) -> Vector2:
        return Vector2(1920, 1080)

    def current_scene(self) -> str:
        return self.scene

    def loaded_scenes(self) -> list[str]:
        return [self.scene]

    def load_scene(self, name: str) -> None:
        self.calls.append(("load_scene", name))
        self.scene = name

    def wait_for_scene(self, name: str, timeout: float) -> None:
        if self.scene != name:
            raise GameWaitTimeoutError(name)

    def set_time_scale(self, scale: float) -> None:
        self._time_scale = scale

    def get_time_scale(self) -> float:
        return self._time_scale

    def screenshot(self, path: Path) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"\x89PNG fake")
        return path


def by(value: str, how: By = By.NAME) -> Locator:
    return Locator(how, value)
