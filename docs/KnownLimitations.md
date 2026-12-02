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

- AltTester has no FPS, memory or CPU API.
  - PRF-001 computes the average FPS from Unity's `Time.frameCount` over a wall-clock window. It does not see
    frame-time spikes.
  - Memory and CPU are not measured.
- The game caps itself at 30 FPS: `MusicPlayer.Start` sets `Application.targetFrameRate = 30`. The FPS budget is
  therefore relative: 90% of the target, read live from `Application.targetFrameRate`. An absolute 30 would sit
  exactly on the cap. The first live run measured 30.1 FPS, which is how this was found.
- Wall-clock timings include the AltTester round trip, a few milliseconds per call.
- Budgets are assumptions, set with `PERF_MIN_FPS_RATIO` and `PERF_MAX_RUN_START_S`.

## Component access

- Two reads relied on AltTester reflection details: the protected field `m_CurrentLane`, and the dotted static
  path `PlayerData.instance.premium`. Both were confirmed on the live build with SDK 1.8.2.
- `TrackManager` is an inactive object while the main menu is shown. Setting the seed before a run therefore
  looks it up with `include_inactive=True`. The first live run found this: every run-based test failed in setup
  until it was fixed.

## Not covered

Store, leaderboard, missions, settings, coin pickup, collisions, Android. These are listed as planned in
TestCoverageMatrix.md.
