from __future__ import annotations

import pytest

pytest_plugins = ["fixtures.driver", "fixtures.screens", "fixtures.game", "fixtures.diagnostics"]


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--run-e2e",
        action="store_true",
        default=False,
        help="run tests that need a running instrumented TrashCat build and AltTester Server",
    )


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    missing_ids = [
        item.nodeid
        for item in items
        if item.get_closest_marker("e2e") and len(list(item.iter_markers("case_id"))) != 1
    ]
    if missing_ids:
        raise pytest.UsageError("Every e2e test needs exactly one case_id marker:\n  " + "\n  ".join(missing_ids))

    if config.getoption("--run-e2e"):
        return
    skip_e2e = pytest.mark.skip(reason="needs a running game: pass --run-e2e")
    for item in items:
        if item.get_closest_marker("e2e"):
            item.add_marker(skip_e2e)
