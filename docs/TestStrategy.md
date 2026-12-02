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

## Game rules, not tool features

The gameplay and regression suites check the game's own rules, each with its source in the game code:

| Rule | Where in the game | Test |
|---|---|---|
| A collision costs exactly one life, then 2 s of invincibility | `CharacterCollider.OnTriggerEnter` | GMP-020 |
| Invincibility (cheat) ignores obstacles | `CharacterCollider.OnTriggerEnter`, `CheatInvincible` | GMP-021 |
| A low barrier is cleared by a jump, a high one by a slide | `AllLaneObstacle` prefabs, `Jump`/`Slide` | GMP-022, GMP-023 |
| Speed +0.2/s of game time up to maxSpeed; multiplier from speed | `TrackManager.Update` | GMP-024 |
| Pause freezes the run | `GameState.Pause` | REG-001, REG-004 |
| Coins go to the run and to the player's total, saved on leaving | `CharacterCollider`, `GameState.QuitToLoadout`, `PlayerData` | STA-002, STA-003 |

The collision tests use real collisions. The character is brought to the target obstacle invincible and
fast-forwarded. The game is then slowed to 5% speed and invincibility is switched off, so the game's collision
rules decide the outcome.

GMP-020 is the negative control for GMP-022 and GMP-023: the same barrier, without the jump, costs a life. A
passing jump test therefore means the jump avoided a real collision, not that no collision was possible. This
control caught a real problem in the first version of these tests. An AltTester 1.8 lookup by id silently
failed, the "distance to the barrier" was never measured, and the jump test passed for the wrong reason.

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
