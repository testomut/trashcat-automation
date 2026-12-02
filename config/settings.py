"""Run settings, read once from environment variables (and an optional .env file). No secrets live here:
the AltTester licence key belongs to AltTester Desktop/Server, never to the test code."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    alt_host: str
    alt_port: int
    app_name: str
    connect_timeout: float
    wait_timeout: float
    platform: str
    artifacts_dir: Path
    game_exe: Path | None = None  # needed only by tests that restart the game (TRASHCAT_EXE)

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None) -> Settings:
        if env is None:
            load_dotenv(ROOT / ".env")
            env = dict(os.environ)
        platform = env.get("TRASHCAT_PLATFORM", "standalone").lower()
        if platform not in {"standalone", "android"}:
            raise ValueError(f"TRASHCAT_PLATFORM must be 'standalone' or 'android', got {platform!r}")
        return cls(
            alt_host=env.get("ALTTESTER_HOST", "127.0.0.1"),
            alt_port=int(env.get("ALTTESTER_PORT", "13000")),
            app_name=env.get("ALTTESTER_APP_NAME", "__default__"),
            connect_timeout=float(env.get("ALTTESTER_CONNECT_TIMEOUT", "60")),
            wait_timeout=float(env.get("TRASHCAT_WAIT_TIMEOUT", "20")),
            platform=platform,
            artifacts_dir=Path(env.get("ARTIFACTS_DIR", str(ROOT / "artifacts"))),
            game_exe=Path(env["TRASHCAT_EXE"]) if env.get("TRASHCAT_EXE") else None,
        )
