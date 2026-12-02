# Phase 1: analysis of the game, tools and environment

Date: 2026-12-02. Sources were cloned to `../trashcat-refs/` (outside this repo, not committed):

| Repo | Commit / state | Used for |
|---|---|---|
| `alttester/trashcat` (master, `--recurse-submodules`) | Unity 2021.3.45f2, SDK submodule at `12eef6a` | game code, scenes, build scripts |
| `alttester/AltTester-Unity-SDK` (submodule) | `AltRunner.VERSION = "2.3.0"`, GPL-3.0 | SDK and bundled Python binding |
| `alttester/EXAMPLES-Python-Android-AltTrashCat` | pins `AltTester-Driver==2.2.5` | official page objects |
| `hjsblogger/testmuai-alttester-unity-game-automation` | pytest + TestMu cloud | second reference |

Nothing below is invented: every object, component and method name was found in the sources at the place listed.

## 1. What the game is

TrashCat is Unity's "Endless Runner" sample with the tutorial removed. Scenes: `Start`, `Main`, `Shop`
(`SampleScene` is unused). `Main` runs a state machine (`GameManager` with `LoadoutState`, `GameState`,
`GameOverState`, `TutorialState`).

### Verified GameObject names

| Name | Scene | Role |
|---|---|---|
| `StartButton`, `StartText`, `LogoImage`, `UnityURLButton` | Start | start screen |
| `StoreButton`, `OpenLeaderboard`, `SettingButton`, `MissionButton`, `CharName`, `ThemeZone` | Main | main menu (Loadout) |
| `//UICamera/Loadout/StartButton` (+ `/Text`) | Main | run button; text becomes `"Run!"` when ready |
| `pauseButton`, `Resume`, `Exit` | Main | HUD pause and pause menu |
| `PlayerPivot` | Main | carries `CharacterInputController` |
| `TrackManager` | Main | carries `TrackManager` |
| `GameOver`, `Premium Button`, `PremiumOwnCount` | Main | "another chance" popup |

### Verified component API (assembly `Assembly-CSharp`)

`CharacterInputController`: `currentLife`, `maxLife`, `coins`, `premium`, `isJumping`, `isSliding`,
`Jump()`, `Slide()`, `ChangeLane(int)`, `CheatInvincible(bool)`, `IsCheatInvincible()`, `UseInventory()`.

`TrackManager`: `score`, `multiplier`, `worldDistance`, `speed`, `speedRatio`, `isMoving`, `trackSeed`
(get/set), `invincible`, `currentZone`, static `instance`.

`PlayerData` (static `instance`): `coins`, `premium`, `consumables`, `characters`, `themes`, `highscores`,
`tutorialDone`, `licenceAccepted`, volumes; static `NewSave()`, `Create()`; instance `Save()`, `Read()`,
`InsertScore()`. Saved to `Application.persistentDataPath + "/save.bin"`.

## 2. Findings that shape the framework

1. **Input differs per platform.** `CharacterInputController.Update` reads arrow keys under
   `UNITY_EDITOR || UNITY_STANDALONE` and touch swipes otherwise. So user-input tests use `press_key` on
   Windows/macOS builds and `swipe` on Android. The swipe threshold is 1% of screen width.
2. **AltTester input reaches the game.** The SDK ships a global-namespace `Input` class
   (`Runtime/Input/Input.cs`) that wraps `UnityEngine.Input` and returns AltTester's simulated keys and touches
   when `AltInput.UseCustomInput` is on. TrashCat scripts have no namespace, so `Input.GetKeyDown` resolves to
   it. Key presses and swipes from tests therefore go through the game's real input path.
3. **Determinism is partial.** `TrackManager.Begin()` calls `Random.InitState(trackSeed)` when
   `trackSeed != -1`, only on a non-rerun start, so the seed must be set before the run begins. Segment and
   obstacle spawning still depends on distance and frame timing, so the same seed gives a similar, not
   identical, track. Precise mechanic checks will use component state (lanes, `isJumping`) instead of exact
   obstacle positions.
4. **Reset is safe.** `PlayerData.NewSave()` sets `tutorialDone = true` and starts with "Trash Cat" + "Day".
   `LicenceDisplayer` is not attached in any scene, so a fresh save shows no licence popup.
5. **Focus loss pauses the run.** `GameState.OnApplicationFocus(false)` and `OnApplicationPause(true)` call
   `Pause()`. `runInBackground: 1` keeps the player ticking, but alt-tabbing on a build agent pauses the game.
   CI must run the game in a session where nothing steals focus. This also gives a natural
   background/foreground test on Android.
6. **Invincibility exists** (`CheatInvincible`, `TrackManager.invincible`), so long-session and
   distance/score tests can run without dying by chance.

## 3. Versions and compatibility

| Component | Version | Note |
|---|---|---|
| Unity Editor | 2021.3.45f2 | `ProjectSettings/ProjectVersion.txt`; CI matrix also lists 2022.3, 2023.2, 6000.0 |
| AltTester Unity SDK | 2.3.0 | submodule pin |
| AltTester-Driver (PyPI) | **2.3.0**, pinned | matches the SDK; latest is 2.4.1, the official example's 2.2.5 is older than the SDK |
| AltTester Desktop / Server | 2.x | separate app; the server needs a licence key to start |
| Python | 3.12.10 local, `>=3.10` supported | driver needs `>=3.4` |
| pytest / xdist / timeout / allure-pytest | 8.4 / 3.8 / 2.4 / 2.16 | installed and working |

The bundled 2.3.0 driver's `_check_server_version` only recognises 2.2 and 1.0, so it logs a harmless
"Version mismatch" warning against a 2.3 server. This is an upstream bug, not a real mismatch.

## 4. Local environment (this machine, at the start of Phase 1)

Later in the day Unity 2021.3.45f2 and AltTester Desktop 2.4.1 were installed and the game was built. See
section 8 for the current state.

| Tool | State |
|---|---|
| Git, Python 3.12, pip, Node | present |
| adb 1.0.41 | present, **no device attached** |
| Java | 1.8 (Jenkins needs 17+, only if Jenkins runs locally) |
| Docker Desktop | present (option for a local Jenkins) |
| Unity Hub / Editor | **not installed** |
| AltTester Desktop | **not installed** |
| Jenkins, Allure CLI | not installed |

## 5. Constraints

- **No prebuilt binary.** `alttester/trashcat` has no release assets; its workflow runs only on AltTester's
  self-hosted runners. An instrumented build has to be produced locally with Unity, or supplied.
- **Local build must repeat two CI steps:** delete `Assets/AltTester-Unity-SDK/Assets/TextMesh Pro`
  (duplicate of the project's TMP), and run `AddressablesBuilder.BuildAddressablesForCurrentPlatform` before
  `BuildTrashCat.WindowsBuildFromCommandLine` (or the Android variant).
- **Port.** `BuildTrashCat` bakes port **13010** when `ALTSERVER_PORT` is not set at build time, but AltTester
  Desktop defaults to **13000**. Build with `ALTSERVER_PORT=13000` or set `ALTTESTER_PORT=13010`.
- **Licensing of connections** (AltTester Desktop docs, v2.3.3): Lite plan = 1 app + 1 driver, server accepts
  only `127.0.0.1` (Android needs `adb reverse tcp:13000 tcp:13000`); Pro = 2 concurrent connections; more must
  be bought. **Parallel xdist runs against several game instances are therefore not possible on Lite**, and
  need a paid plan with one connection per instance plus a distinct `app_name` per instance.
- **SDK licence:** GPL-3.0. A non-GPL SDK package exists for commercial builds (the CI workflow has a switch
  for it). Fine for this PoC; must be noted for any product use.

## 6. Risks

| Risk | Impact | Mitigation |
|---|---|---|
| Unity install + build takes hours, may hit compile errors on 2021.3.45f2 | blocks every e2e run | follow the CI script exactly; keep build notes in docs; Android build adds SDK/NDK |
| AltTester licence (Lite key needed to start the server) | blocks e2e | free Lite/trial account; key stays in Desktop, never in git |
| Focus loss pauses the game on Windows agents | flaky e2e in CI | dedicated interactive agent session; tests assert "not paused" before acting |
| Random track | flaky gameplay assertions | `trackSeed` before run, invincibility for non-collision tests, assert on component state |
| One connection per plan | no parallelism | sequential e2e (`-n 0`) by default; parallel only with N instances and N paid connections |
| Example code habits (sorting an unfiltered list in `avoid_obstacles`, `sleep(0.1)` loops, swallowing every exception) | hidden defects | not copied; polling with reported last value/error in `core/waits.py` |
| Performance metrics: AltTester has no FPS/memory API | over-claiming | only what can be read: time scale, scene load time measured client-side, component values; FPS needs a test-only component in the build (documented, not assumed) |

## 7. Implementation plan

| Phase | Deliverable | Needs a running game |
|---|---|---|
| 1 | this document | no |
| 2 | `GameDriver` ABC, `AltTesterDriver`, waits, config, fixtures, connection probe, Start/Main screens, offline unit tests, ruff/mypy | no (written); **yes to execute e2e** |
| 3 | first smoke test executed against a real build (SMK-000..002) | yes |
| 4 | gameplay screen + components (HUD, character, track), smoke run/end/restart, jump/slide/lane, lives, coins, score, distance | yes |
| 5 | pause, game over, store, settings, leaderboard; save/reset/state isolation via `PlayerData` | yes |
| 6 | Allure on failure (screenshot, scene, character state, object coordinates), Jenkinsfile | partly |
| 7 | performance probes that the tools really support; Android (background/foreground, resolutions) if a device exists | yes + device |
| 8 | refactor, README, Architecture, TestStrategy, TestCoverageMatrix, KnownLimitations, Licensing, AIUsage | no |

## 8. Status of tests

This section first recorded that the smoke tests were implemented but not yet executed. They have since been
executed. The current, maintained status of every test is in [TestCoverageMatrix.md](TestCoverageMatrix.md).
In short, all 29 e2e tests and 19 unit tests passed on a live Windows build with AltTester SDK 1.8.2, and the
run history is in that file.
