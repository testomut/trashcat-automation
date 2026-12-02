# Licensing

| Component | Licence | Notes |
|---|---|---|
| This test framework | MIT (see `LICENSE` if added by the owner) | contains no game code |
| TrashCat game (`alttester/trashcat`) | no LICENSE file in the repo; derived from Unity's Endless Runner sample | not redistributed here: cloned and built locally only |
| AltTester Unity SDK 2.3.0 and 1.8.2 | GPL-3.0 | built into the test build of the game only; a commercial (non-GPL) SDK package exists for product builds |
| AltTester-Driver (PyPI) 2.3.0 and 1.8.2 | GPL-3.0 | used as a test dependency, not shipped with a product |
| AltTester Desktop / Server | proprietary, licence key per user | Lite plan: 1 app + 1 driver, localhost only |
| Unity Editor 2021.3.45f2 | Unity Personal | used to build the game |
| pytest, pytest-xdist, pytest-timeout, allure-pytest, python-dotenv, ruff, mypy | MIT / Apache-2.0 | dev and test tooling |

## Rules kept in this repo

- No licence keys, tokens or personal data in git. The AltTester key stays inside AltTester Desktop. `.env` is
  ignored and `.env.example` holds only non-secret defaults.
- No game binaries, builds or APKs in git (`.gitignore`: `builds/`, `*.apk`, `artifacts/*`).
- The game source code was not changed. The only build-time actions are the ones the game's own CI performs:
  - remove the duplicate TextMesh Pro folder from the SDK submodule
  - build Addressables
  - set `ALTSERVER_PORT`

  See `scripts/build_trashcat_windows.sh`. The SDK 1.8.2 build also replaces the editor-only build script, as
  described in KnownLimitations.md.

Before using the instrumented build in a commercial product, check the AltTester SDK licence. GPL-3.0 applies
to any build that contains it.
