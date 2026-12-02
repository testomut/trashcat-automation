"""Reporting steps that work with or without Allure installed."""

from __future__ import annotations

import logging
import time
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

log = logging.getLogger("steps")

_allure_step: Any
try:
    import allure

    _allure_step = allure.step
except ImportError:  # the suite must run without allure-pytest installed
    _allure_step = None


@contextmanager
def step(name: str) -> Iterator[None]:
    started = time.monotonic()
    log.info("STEP %s", name)
    if _allure_step is None:
        yield
    else:
        with _allure_step(name):
            yield
    log.info("STEP %s done in %.2fs", name, time.monotonic() - started)
