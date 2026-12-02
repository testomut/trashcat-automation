# TrashCat test automation (PoC)

Automated tests for the Unity game [TrashCat](https://github.com/alttester/trashcat), an endless runner, built
with AltTester, Python and pytest. The tests cover:

- smoke
- gameplay controls and progress
- pause, game over and run again
- data consistency
- runtime performance probes

A Jenkins pipeline and Allure reports are included.

**Allure report of the last full run (53/53: 23 unit + 30 e2e): https://testomut.github.io/trashcat-automation/**

| Document | What it covers |
|---|---|
| [Architecture](docs/Architecture.md) | layers, the GameDriver abstraction, how a test runs |
| [Test strategy](docs/TestStrategy.md) | suites, user-input vs component strategy, stability rules |
| [Coverage matrix](docs/TestCoverageMatrix.md) | every case, **implemented vs executed** |
| [Known limitations](docs/KnownLimitations.md) | focus pause, one connection on Lite, determinism, metrics |
| [Licensing](docs/Licensing.md) | GPL SDK, keys kept out of git |
| [AI usage](docs/AIUsage.md) | how an AI assistant was used and the rules it followed |
| [Phase 1 analysis](docs/Phase1-Analysis.md) | analysis of the game sources, tools and risks |

## Layout

```text
core/        GameDriver interface, AltTesterDriver (only module importing alttester), waits, exceptions
models/      tool-independent types (Locator, GameObject, Key) and names verified in the TrashCat sources
screens/     screen objects: start, main menu, HUD, pause menu, another-chance popup, game over
components/  Character, Track, PlayerInput (arrow keys on standalone, swipes on Android)
services/    setup and isolation through Unity globals (pause flags, frame counter)
fixtures/    pytest fixtures: connection, screens, a started run, failure diagnostics
config/      settings from environment / .env
tests/unit/        offline tests of the framework itself (no game needed)
tests/smoke, gameplay, regression, performance/   e2e tests (need a running game)
scripts/     build of an AltTester-instrumented Windows player
Jenkinsfile  checkout, install, static analysis, build, start game + AltTester, smoke, regression, Allure
```

## Run

```bash
python -m venv .venv
.venv/Scripts/pip install -r requirements-dev.txt     # Windows; .venv/bin/pip elsewhere
cp .env.example .env

.venv/Scripts/ruff check . && .venv/Scripts/mypy .
.venv/Scripts/pytest                                   # offline: unit tests run, e2e tests are skipped

# e2e: AltTester Desktop running (server on 13000) and the instrumented TrashCat.exe started
.venv/Scripts/pytest --run-e2e -m smoke --alluredir=allure-results
.venv/Scripts/pytest --run-e2e -m "gameplay or regression or performance" --alluredir=allure-results
npx allure-commandline generate allure-results --clean --single-file -o allure-report
```

To build the instrumented game, use Unity 2021.3.45f2 and
[`scripts/build_trashcat_windows.sh`](scripts/build_trashcat_windows.sh). The script repeats the game's own CI
steps and does not change the game's code.

Run e2e tests sequentially and do not switch windows during the run. One AltTester Lite connection drives one
game, and the game pauses itself when focus changes. A test that fails on a paused game says so in its report.

## Status

See the [coverage matrix](docs/TestCoverageMatrix.md) for each case. Summary:

| | Count | State |
|---|---|---|
| Offline unit tests | 23 | executed: **23 passed** |
| e2e tests (smoke 3, gameplay 14, regression 10, performance 3) | 30 | executed on a live Windows build: **30 passed** in the final full run; every test also passed in reversed order, changed tests 3+ times (run history in the matrix) |

The gameplay and regression suites check the game's rules, not only that the tool can drive it:
- a collision costs exactly one life, and the game's own post-hit invincibility protects for its whole window;
- a jump clears a low barrier and a slide passes under a high one, both against real collisions, with a
  negative control;
- speed grows by the game's formula, and the x2 power-up bought in the shop doubles the multiplier for 10 s;
- pause freezes distance and score;
- collected coins are credited and saved; coins and spent premium survive a restart of the game (save file isolated);
- frame rate is measured in back-to-back ~1 s windows (average, slowest window); a 2-minute endurance run
  (marker `long`) shows no degradation.

The executed runs use **AltTester SDK 1.8.2**, which needs no licence because its server runs inside the game.
SDK 2.x needs an AltTester Server licence key, which has been requested. The framework supports both lines and
only the driver constructor differs. See [Known limitations](docs/KnownLimitations.md).

```bash
# SDK 1.8.2 path used for the executed runs
scripts/build_trashcat_windows_sdk1.sh            # swaps SDK 2.3.0 -> 1.8.2 (backup kept; --restore undoes it)
python -m venv .venv-sdk1 && .venv-sdk1/Scripts/pip install -r requirements-sdk1.txt
# start TrashCat.exe (it listens on 13000 itself), then:
.venv-sdk1/Scripts/python -m pytest --run-e2e --alluredir=allure-results
```
