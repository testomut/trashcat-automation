# Known limitations

## AltTester version used for the executed runs

- AltTester 2.x has a licence gate. The 2.x SDK connects to AltTester Server inside AltTester Desktop, and the
  server starts only with a licence key.
  - The Pro trial refuses free email addresses.
  - AltTester Lite is free for individuals, but it is issued by request. A request was sent on 2026-12-02.
- The executed runs therefore use SDK 1.8.2. Its server runs inside the game: the game listens on port 13000 itself,
  and no licence is needed.
  - The SDK comes from the official `alttester/AltTester-Unity-SDK` repository history, commit `e27fe1e7`.
  - `scripts/build_trashcat_windows_sdk1.sh` swaps the SDK and moves everything it replaces to a backup.
    `--restore` puts it back.
  - It also replaces the game's editor build script, `BuildTrashCat.cs`, which is written against the 2.x API,
    with `scripts/unity/BuildTrashCatSdk1.cs`. Game code is unchanged.
- The framework is the same for both lines. The two drivers differ only in the `AltDriver` constructor: 1.8.2 has
  no `app_name`. `AltTesterDriver` checks the signature and passes `app_name` only to 2.x.
  - Unit tests pass with both drivers.
  - The SDK 2.3.0 build is kept in `trashcat-refs/TrashCatBuild-sdk2.3.0` for a run once a key arrives.

## Environment

- **Focus loss pauses the game.** `GameState.OnApplicationFocus(false)` calls `Pause()`, so the game pauses
  whenever another window takes focus.
  - E2E runs need an interactive desktop session where nothing steals focus. A Jenkins agent must run as a
    logged-in user, not as a service.
  - Setup resumes a run paused this way and logs a warning. Tests never do this.
  - During this work, typing in the IDE while a test ran paused the game twice. The long-session test reported
    it directly ("paused around FPS window 3 (focus loss...)") instead of measuring FPS on a paused game.
  - In the review run A (2026-12-02), GMP-024 failed on a run paused this way while no window had focus. The
    next three runs, with the PC left alone, passed. A focus-loss failure is environmental: it is reported, not
    retried.
- **Restart test.** STA-003 closes and restarts `TrashCat.exe` (`TRASHCAT_EXE`, Windows only) and skips with
  the blocker when the path is not set.
- **One AltTester connection on Lite.** Lite allows one app and one driver, and accepts connections only from
  127.0.0.1.
  - E2E tests run sequentially (`-n 0`).
  - `pytest-xdist` workers connected to one server would drive the same game, not isolated ones.
  - Running in parallel needs N game instances, each with its own `app_name`, and N paid connections.
- **The build must be instrumented.** The game must be built with the AltTester SDK, and the build bakes in its
  port.
  - `scripts/build_trashcat_windows.sh` sets `ALTSERVER_PORT=13000`. Without it the build uses 13010.
- **Driver version warning.** AltTester-Driver 2.3.0 logs "Version mismatch" against a 2.3 server. Its version
  check only knows 2.2 and 1.0, so this is an upstream bug and harmless.

## Determinism

- `trackSeed` is applied only on a non-rerun start (`TrackManager.Begin`).
- Segment spawning also depends on distance and frame timing, so the same seed gives a similar track, not an
  identical one.
- Checks therefore use component state (lane, `isJumping`, lives), not exact obstacle positions.
- REG-011 "Run again" starts a rerun, so that second run is not seeded.

## Measurements

What is and is not measured:

| Metric | How | Limit |
|---|---|---|
| Average FPS per ~1 s window | `Time.frameCount` delta over wall-clock time, back-to-back windows | exact per window; windows have no gaps |
| Slowest window (minimum FPS over ~1 s) | min of the windows | a dip shorter than a window is averaged in |
| Frame time | `Time.unscaledDeltaTime`, one frame sampled per window | **sampled**: a single long frame between two samples is not seen |
| True per-frame minimum FPS, frame-time percentiles | not measured | needs a recorder inside the build (e.g. a test-only component logging every frame) |
| Memory, CPU, GPU | not measured | no API in AltTester; needs Unity Profiler or OS counters |

- AltTester has no FPS, memory or CPU API.
  - PRF-001 and PRF-003 compute FPS from Unity's `Time.frameCount` in back-to-back windows (table above). A
    spike shorter than a window is averaged in; the sampled frame time catches it only if that frame is sampled.
  - Memory and CPU are not measured.
- The game caps itself at 30 FPS: `MusicPlayer.Start` sets `Application.targetFrameRate = 30`. The FPS budget is
  therefore relative: 90% of the target, read live from `Application.targetFrameRate`. An absolute 30 would sit
  exactly on the cap. The first live run measured 30.1 FPS, which is how this was found.
- Wall-clock timings include the AltTester round trip: with SDK 1.8.2 a call takes about 0.2-0.4 s, so a ~1 s
  window is closer to 1.5 s (the 120 s endurance run gave 80 windows). FPS per window is still exact, because it
  is frames divided by the window's own measured length.
- Budgets are assumptions, set with `PERF_AVG_FPS_RATIO`, `PERF_MIN_FPS_RATIO`, `PERF_MAX_SAMPLED_FRAME_S`,
  `PERF_MAX_DEGRADATION` and `PERF_MAX_RUN_START_S`; durations with `PERF_SHORT_S` and `PERF_ENDURANCE_S`.

## AltTester 1.8.2 specifics found on the live build

- **Latency.** Every call takes 0.2-0.4 s of real time. Timing-critical steps (jump and slide at a barrier)
  therefore run at time scale 0.05, which lands the input within a fraction of a metre.
- **No direct lookup of runtime instances by id.** `By.ID` does not find obstacle instances, which have
  negative instance ids. `ObstacleCourse` finds them in the obstacle list by id instead.
- **Static writes report an error.** `set_static_property` on `PlayerData.instance.coins` changes the value but
  returns "Specified cast is not valid". No test relies on it: the save test lets the game re-read its own file
  with `PlayerData.Create()`.
- **Floating origin.** The game moves the world back to the origin about every 100 m. Distances are always read
  as obstacle minus character from the same moment, never as absolute positions over time.
- **Scene values override script defaults.** The live build runs with minSpeed 10, maxSpeed 30, jumpLength 6 and
  slideLength 7, where the scripts default to 5, 10, 2 and 2. Tests read these from the game.

## Component access

- Two reads relied on AltTester reflection details: the protected field `m_CurrentLane`, and the dotted static
  path `PlayerData.instance.premium`. Both were confirmed on the live build with SDK 1.8.2.
- `TrackManager` is an inactive object while the main menu is shown. Setting the seed before a run therefore
  looks it up with `include_inactive=True`. The first live run found this: every run-based test failed in setup
  until it was fixed.

## Test data isolation

- Runs change the save file: coins, premium, power-ups and purchases are written to `save.bin`.
- Tests that check saved values (STA-002, STA-003, GMP-025) back the file up and restore it afterwards. The
  running game then re-reads it (`isolated_save` fixture). After GMP-025 the save was verified to be back at its
  pre-test coins and power-ups.
- Other tests do not depend on saved values. They still add coins to the save during a session.
- During development, one manual experiment wrote 12345 coins into the game's memory, and a later run saved
  them. The local test save has had a large coin balance since then. No test depends on the absolute balance,
  and GMP-025 asserts a precondition of at least 750 coins.

## Jenkins

- The Jenkinsfile selects the SDK line (`ALTTESTER_SDK`): 1.8.2 installs `requirements-sdk1.txt` and starts only
  the game; 2.3.0 installs `requirements.txt` and also starts AltTester Desktop. `RUN_LONG` adds the endurance
  and restart tests.
- It has **not** been executed on a Jenkins instance, and its syntax has not been checked by a Jenkins linter.
  Docker was not running on the development machine, and the e2e stages need a Windows agent with an
  interactive desktop.

## Not covered

Leaderboard, missions, settings, the store beyond buying x2 (other items, refusal without enough coins),
power-ups other than x2 (magnet, invincibility, life), patrolling obstacles (rat), Android. These are listed as planned in
TestCoverageMatrix.md.
