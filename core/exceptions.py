"""Framework exceptions. Tests and screens catch these, never the automation tool's own exceptions."""


class GameDriverError(Exception):
    """Base class for every error raised by a GameDriver implementation."""


class GameConnectionError(GameDriverError):
    """The driver could not connect to (or lost) the AltTester Server / instrumented app."""


class ObjectNotFoundError(GameDriverError):
    """No GameObject matched the locator."""


class GameWaitTimeoutError(GameDriverError):
    """A polled condition did not become true in time."""
