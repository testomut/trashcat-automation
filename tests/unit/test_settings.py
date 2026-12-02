from __future__ import annotations

import pytest

from config.settings import Settings


def test_defaults_match_alttester_desktop_defaults() -> None:
    s = Settings.from_env({})
    assert (s.alt_host, s.alt_port, s.app_name, s.platform) == ("127.0.0.1", 13000, "__default__", "standalone")


def test_rejects_unknown_platform() -> None:
    with pytest.raises(ValueError, match="TRASHCAT_PLATFORM"):
        Settings.from_env({"TRASHCAT_PLATFORM": "ios"})
