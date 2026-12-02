"""Tool-independent data types the framework passes around.

Screens, components and tests only see these types, so a second GameDriver implementation
(another automation tool) does not touch them.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class By(str, Enum):
    NAME = "name"
    PATH = "path"
    ID = "id"
    TAG = "tag"
    LAYER = "layer"
    COMPONENT = "component"
    TEXT = "text"


@dataclass(frozen=True)
class Locator:
    by: By
    value: str

    def __str__(self) -> str:
        return f"{self.by.value}={self.value!r}"


def by_name(value: str) -> Locator:
    return Locator(By.NAME, value)


def by_path(value: str) -> Locator:
    return Locator(By.PATH, value)


@dataclass(frozen=True)
class Vector2:
    x: float
    y: float


@dataclass(frozen=True)
class Vector3:
    x: float
    y: float
    z: float


@dataclass(frozen=True)
class GameObject:
    """Snapshot of a Unity GameObject at the moment it was found.

    Positions are not live: call GameDriver.refresh() to read them again.
    `native` keeps the tool's own handle so the driver can act on the object; nothing outside core/ touches it.
    """

    name: str
    id: int
    enabled: bool
    screen: Vector2
    world: Vector3
    native: Any = field(default=None, repr=False, compare=False)


@dataclass(frozen=True)
class Component:
    """A MonoBehaviour type as AltTester addresses it: type name plus the assembly it is compiled into."""

    name: str
    assembly: str = "Assembly-CSharp"


class Key(str, Enum):
    """Keys the game reads. TrashCat reads arrow keys in the Editor and standalone builds
    (CharacterInputController.Update, `#if UNITY_EDITOR || UNITY_STANDALONE`)."""

    LEFT = "LeftArrow"
    RIGHT = "RightArrow"
    UP = "UpArrow"
    DOWN = "DownArrow"
    ESCAPE = "Escape"
