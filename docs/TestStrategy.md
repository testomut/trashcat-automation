# Test strategy

## Scope

TrashCat is an endless runner. The risk is concentrated in four places:

- the run start
- player controls
- the end of a run (lives, the another-chance popup, game over)
- what the game shows compared with what it stores

The suites follow that order.

| Suite | Marker | What it answers | Runs |
|---|---|---|---|
| Unit | (none) | Does the framework itself behave: waits, screens, input routing, error mapping? | every commit, offline |
| Smoke | `smoke` | Can we connect, see the start screen and reach a ready main menu? | first in every e2e run; a failure stops the pipeline |
| Gameplay | `gameplay` | Do controls work, does the run progress, does the HUD show the game's values? | after smoke |
| Regression | `regression` | Pause, resume, exit, losing all lives, game over, run again, back to menu | after smoke |
| State | `state` | Does displayed data agree with `PlayerData`? | with regression |
| Performance | `performance` | Average frame rate while running, time from Run! to movement | with regression, budgets from env |

Polarity markers (`positive`, `negative`) and strategy markers (`user_input`, `component`) let any slice run on
its own, for example `pytest --run-e2e -m "gameplay and negative"`.

## Expected results come from the game's sources

Every expected value has a source in the TrashCat code, cited in a docstring or comment. Some examples:

- the start lane is 1 (`k_StartingLane`)
- there are 3 lives (`maxLife`)
- the HUD distance is `floor(worldDistance) + "m"`

When a test asserts something the sources do not state, the line is marked `# ASSUMPTION:`.

## Stability rules

- Waits poll a condition and report the last value seen. Nothing waits a fixed time "for the game".
- Randomness is controlled where the game allows it: a fixed `trackSeed` before every run, and invincibility in
  tests that are not about collisions. Determinism is still partial (see KnownLimitations).
- Short actions (jump, slide) are observed in slow motion (`Time.timeScale = 0.3`). This changes speed, not
  behaviour, and is restored after every test.
- Values that change every frame are compared with readings taken just before and just after
  (`before <= HUD <= after`), never with "equal at the same moment".
- Isolation: every run starts from a reloaded `Main` with the process-wide pause globals reset, and teardown
  resets them even on failure.
- No retries. A test that fails is reported as failed, with a screenshot and the scene state.

## What is deliberately not automated here

- Exact obstacle avoidance over a long run. Obstacle layout depends on frame timing even with a seed. The
  official example's avoidance loop is not copied because it sorts an unfiltered list and swallows errors.
- Store purchases, the leaderboard and missions. These are candidates for the next iteration (see the coverage
  matrix).
- Visual correctness (rendering, animation). This needs image comparison, which is not in scope for this PoC.
