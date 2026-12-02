# Architecture

## Layers

```text
tests/*            what is checked: numbered steps, one case ID each, no tool calls, no waits
  |
fixtures/*         dependency injection: settings -> driver -> screens/components -> started_run
  |
screens/*          Screen Objects: locators + domain actions (verify_displayed, press_*, get_*)
components/*       Component Objects: Character, Track, PlayerInput (keyboard or swipe),
                   ObstacleCourse (brings the character to a chosen obstacle), PlayerProgress (saved data)
services/*         GameSession (pause globals, frame counter), GameProcess (restart the game)
  |
core/driver.py     GameDriver: abstract, tool-independent interface (no game knowledge)
core/alttester_driver.py   the only module that imports `alttester`
core/waits.py      wait_until: polling with timeout, reports last value and last error
models/*           Locator, GameObject, Key, Component; TrashCat names verified in its sources
```

## Rules the code follows

- **Driver has no business logic.** `GameDriver` knows objects, components, input, scenes and time scale. It
  does not know what a lane, a run or a pause is. Swapping AltTester for another tool means one new class.
- **Composition over inheritance.** A test gets a `Run(character, track, hud, player)` built by fixtures, not
  a deep page hierarchy. `BaseScreen` holds only `required` locators and a wait helper.
- **Platform input is a strategy.** `PlayerInput` has two implementations; `input_for(settings.platform)`
  picks the one the game reads on that platform (arrow keys on standalone, swipes on touch).
- **Two test strategies, kept apart by name.**
  - *User input*: taps on UI buttons, key presses, swipes. These are what the tests exercise.
  - *Component level*: `set_*` methods (`set_invincible`, `set_life`, `set_seed`) and the `GameSession`
    service. These are setup only. Each use is labelled "setup" in the step name, so the report shows where
    a test prepared state instead of playing for it.
- **No fixed sleeps.** Every wait is `wait_until` on a condition. The single `time.sleep` in the code is the
  measurement window of the frame-rate probe.
- **Exceptions are the framework's own.** AltTester errors become `GameConnectionError`,
  `ObjectNotFoundError`, `GameWaitTimeoutError` or `GameDriverError`. Tests and screens never import
  `alttester`.
- **Failure diagnostics are automatic.** A hook in `fixtures/diagnostics.py` saves a screenshot and
  `state.json` (current scene, loaded scenes) for every failed e2e test and attaches both to Allure.

## Lifecycle of one e2e test

1. Session: `game_driver` connects once per process. On teardown it always disconnects (`try/finally`).
2. Test: `driver` hands out the connection and restores `Time.timeScale = 1` afterwards.
3. `started_run` resets the pause globals, reloads `Main`, sets a fixed track seed, taps **Run!** and waits for
   `TrackManager.isMoving`. If a focus loss paused the run during the countdown, it resumes and logs a warning.
4. The test acts through `run.player` and the screens, and checks through components and screens.
5. Teardown resets the pause globals again, even if the test failed.

## Why names are paths in places

`GameOver`, `Resume` and `Loadout` each name two objects in the `Main` scene, for example the popup button
and the game-over canvas. Those locators use full hierarchy paths, which were resolved from
`Assets/Scenes/Main.unity`.
