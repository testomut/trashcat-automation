"""GameDriver implementation on top of the AltTester Python driver (package `AltTester-Driver`).

This is the only module that imports `alttester`. It translates framework types to AltTester calls and
AltTester exceptions to framework exceptions; it holds no game logic.
"""

from __future__ import annotations

import inspect
import logging
from pathlib import Path
from typing import Any

import alttester
from alttester import exceptions as alt_exc

from core.driver import GameDriver
from core.exceptions import GameConnectionError, GameDriverError, GameWaitTimeoutError, ObjectNotFoundError
from models.game import By, Component, GameObject, Key, Locator, Vector2, Vector3

log = logging.getLogger(__name__)

_BY = {
    By.NAME: alttester.By.NAME,
    By.PATH: alttester.By.PATH,
    By.ID: alttester.By.ID,
    By.TAG: alttester.By.TAG,
    By.LAYER: alttester.By.LAYER,
    By.COMPONENT: alttester.By.COMPONENT,
    By.TEXT: alttester.By.TEXT,
}


class AltTesterDriver(GameDriver):
    def __init__(
        self,
        host: str,
        port: int,
        app_name: str = "__default__",
        connect_timeout: float = 60,
        command_timeout: float | None = None,
        enable_logging: bool = False,
    ) -> None:
        self._host = host
        self._port = port
        self._app_name = app_name
        self._connect_timeout = connect_timeout
        self._command_timeout = command_timeout
        self._enable_logging = enable_logging
        self._alt: alttester.AltDriver | None = None

    # --- connection -------------------------------------------------------
    def connect(self) -> None:
        if self._alt is not None:
            return
        try:
            self._alt = alttester.AltDriver(**self._driver_kwargs())
        except alt_exc.ConnectionError as exc:
            raise GameConnectionError(
                f"Cannot reach an instrumented app at {self._host}:{self._port} (app_name={self._app_name!r}). "
                f"SDK 2.x: is AltTester Desktop/Server running? SDK 1.x: is the game itself running? "
                f"Is the build port the same? Cause: {exc}"
            ) from exc
        if self._command_timeout is not None:
            self._alt.set_command_response_timeout(self._command_timeout)

    def _driver_kwargs(self) -> dict[str, Any]:
        """Driver 2.x connects through AltTester Server and needs app_name; driver 1.8.x connects straight to the
        game (SDK in server mode) and has no app_name. Only the constructor differs between the two lines."""
        kwargs: dict[str, Any] = {
            "host": self._host,
            "port": self._port,
            "enable_logging": self._enable_logging,
            "timeout": self._connect_timeout,
        }
        if "app_name" in inspect.signature(alttester.AltDriver.__init__).parameters:
            kwargs["app_name"] = self._app_name
        return kwargs

    def disconnect(self) -> None:
        alt, self._alt = self._alt, None
        if alt is not None:
            try:
                alt.stop()
            except Exception:  # a dead socket on teardown must not mask the test result
                log.warning("AltDriver.stop() failed", exc_info=True)

    @property
    def is_connected(self) -> bool:
        return self._alt is not None

    @property
    def _d(self) -> alttester.AltDriver:
        if self._alt is None:
            raise GameConnectionError("GameDriver is not connected; call connect() first")
        return self._alt

    # --- objects ----------------------------------------------------------
    @staticmethod
    def _wrap(native: Any) -> GameObject:
        return GameObject(
            name=native.name,
            id=native.id,
            enabled=native.enabled,
            screen=Vector2(native.x, native.y),
            world=Vector3(native.worldX, native.worldY, native.worldZ),
            native=native,
        )

    def find(self, locator: Locator, *, include_inactive: bool = False) -> GameObject:
        try:
            return self._wrap(self._d.find_object(_BY[locator.by], locator.value, enabled=not include_inactive))
        except alt_exc.NotFoundException as exc:
            raise ObjectNotFoundError(f"No object found by {locator}") from exc

    def find_all(self, locator: Locator, *, contains: bool = False) -> list[GameObject]:
        finder = self._d.find_objects_which_contain if contains else self._d.find_objects
        return [self._wrap(o) for o in finder(_BY[locator.by], locator.value)]

    def wait_for(self, locator: Locator, timeout: float) -> GameObject:
        try:
            return self._wrap(self._d.wait_for_object(_BY[locator.by], locator.value, timeout=timeout))
        except alt_exc.WaitTimeOutException as exc:
            raise GameWaitTimeoutError(f"Object {locator} did not appear within {timeout}s") from exc

    def wait_for_absent(self, locator: Locator, timeout: float) -> None:
        try:
            self._d.wait_for_object_to_not_be_present(_BY[locator.by], locator.value, timeout=timeout)
        except alt_exc.WaitTimeOutException as exc:
            raise GameWaitTimeoutError(f"Object {locator} still present after {timeout}s") from exc

    def refresh(self, obj: GameObject) -> GameObject:
        return self.find(Locator(By.ID, str(obj.id)))

    def get_text(self, obj: GameObject) -> str:
        return str(self._native(obj).get_text())

    # --- components -------------------------------------------------------
    def get_property(self, obj: GameObject, component: Component, prop: str) -> Any:
        return self._guard(
            lambda: self._native(obj).get_component_property(component.name, prop, component.assembly)
        )

    def set_property(self, obj: GameObject, component: Component, prop: str, value: Any) -> None:
        self._guard(
            lambda: self._native(obj).set_component_property(component.name, prop, component.assembly, value)
        )

    def call_method(
        self, obj: GameObject, component: Component, method: str, params: list[Any] | None = None
    ) -> Any:
        return self._guard(
            lambda: self._native(obj).call_component_method(
                component.name, method, component.assembly, parameters=params or []
            )
        )

    def call_static(self, type_: Component, method: str, params: list[Any] | None = None) -> Any:
        return self._guard(
            lambda: self._d.call_static_method(type_.name, method, type_.assembly, parameters=params or [])
        )

    def get_static_property(self, type_: Component, prop: str) -> Any:
        return self._guard(lambda: self._d.get_static_property(type_.name, prop, type_.assembly))

    def set_static_property(self, type_: Component, prop: str, value: Any) -> None:
        self._guard(lambda: self._d.set_static_property(type_.name, prop, type_.assembly, value))

    # --- input --------------------------------------------------------------
    def tap(self, obj: GameObject) -> None:
        self._native(obj).tap()

    def tap_at(self, point: Vector2) -> None:
        self._d.tap((point.x, point.y))

    def swipe(self, start: Vector2, end: Vector2, duration: float = 0.1) -> None:
        self._d.swipe((start.x, start.y), (end.x, end.y), duration=duration)

    def press_key(self, key: Key, duration: float = 0.1) -> None:
        self._d.press_key(alttester.AltKeyCode[key.value], duration=duration)

    def screen_size(self) -> Vector2:
        width, height = self._d.get_application_screensize()
        return Vector2(float(width), float(height))

    # --- scenes and time ----------------------------------------------------
    def current_scene(self) -> str:
        return str(self._d.get_current_scene())

    def loaded_scenes(self) -> list[str]:
        return list(self._d.get_all_loaded_scenes())

    def load_scene(self, name: str) -> None:
        self._guard(lambda: self._d.load_scene(name))

    def wait_for_scene(self, name: str, timeout: float) -> None:
        try:
            self._d.wait_for_current_scene_to_be(name, timeout=timeout)
        except alt_exc.WaitTimeOutException as exc:
            raise GameWaitTimeoutError(
                f"Scene {name!r} not current after {timeout}s (current: {self.current_scene()!r})"
            ) from exc

    def set_time_scale(self, scale: float) -> None:
        self._d.set_time_scale(scale)

    def get_time_scale(self) -> float:
        return float(self._d.get_time_scale())

    # --- diagnostics --------------------------------------------------------
    def screenshot(self, path: Path) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._d.get_png_screenshot(str(path))
        return path

    # --- helpers ------------------------------------------------------------
    @staticmethod
    def _native(obj: GameObject) -> Any:
        if obj.native is None:
            raise GameDriverError(f"{obj.name!r} was not created by AltTesterDriver")
        return obj.native

    @staticmethod
    def _guard(call: Any) -> Any:
        try:
            return call()
        except alt_exc.AltException as exc:
            raise GameDriverError(f"{type(exc).__name__}: {exc}") from exc
