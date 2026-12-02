# Test coverage matrix

The status columns are kept honest. **Implemented** means the code exists and passes ruff and mypy.
**Executed** means the test ran against a real TrashCat build, and the column gives its result. Planned items
have no code yet.

Executed on 2026-12-02 against a Windows development build of TrashCat (Unity 2021.3.45f2) instrumented with
**AltTester Unity SDK 1.8.2**, Python driver AltTester-Driver 1.8.2. SDK 2.3.0 was built too but not run, because
AltTester Server 2.x needs a licence key (see KnownLimitations).

Run history:
1. The first 38 tests passed in two full passes.
2. With the game-rule tests added, the final full run gave 47 of 48 passed.
   - The one failure was GMP-024. At max speed the multiplier was 10, not 5, because the cat had picked up the
     Score2Multiplier power-up, which doubles it (`TrackManager.modifyMultiply`).
   - The test now reads whether that modifier is active. The fixed test passed in 3 more runs, and the Allure
     report includes the rerun: 48 of 48.
   - Whether the power-up was active in those 3 runs was not recorded, so the doubled branch of the check may
     not have been exercised yet.
3. The obstacle tests (GMP-020..023) also passed 3 full passes in a row on their own.

| ID | Area | Check | Strategy | Implemented | Executed |
|---|---|---|---|---|---|
| SMK-000 | Smoke | Driver reaches the instrumented game | connection | yes | **passed** |
| SMK-001 | Smoke / UI | Start screen elements shown | UI | yes | **passed** |
| SMK-002 | Smoke / UI | Start button opens a ready main menu | user input (tap) | yes | **passed** |
| GMP-001 | Gameplay | Run starts in the middle lane with 3 lives | component check | yes | **passed** |
| GMP-002 | Gameplay | Left/right moves through all lanes | user input (keys/swipe) | yes | **passed** |
| GMP-003 | Gameplay (negative) | Move past the edge is ignored | user input | yes | **passed** |
| GMP-004 | Gameplay | Jump input makes the character jump | user input, slow motion | yes | **passed** |
| GMP-005 | Gameplay | Slide input makes the character slide | user input, slow motion | yes | **passed** |
| GMP-010 | Gameplay | Distance and score grow while running | component check | yes | **passed** |
| GMP-011 | UI | HUD distance matches TrackManager | UI vs component | yes | **passed** |
| GMP-012 | UI | HUD score matches TrackManager | UI vs component | yes | **passed** |
| GMP-020 | Game rules (negative) | Running into a low barrier costs exactly one life, no second loss in the post-hit window | real collision, invincibility dropped before impact | yes | **passed** |
| GMP-021 | Game rules | An invincible character runs through a barrier with all lives | real collision + component setup | yes | **passed** |
| GMP-022 | Game rules | Jumping clears a low barrier (half a jump before it) | user input (key), real collision | yes | **passed** |
| GMP-023 | Game rules | Sliding passes under a high barrier | user input (key), real collision | yes | **passed** |
| GMP-024 | Game rules | Speed starts at minSpeed, grows 0.2/s of game time, caps at maxSpeed; multiplier = 1 + floor(ratio x step) | component + Time.time | yes | **passed** (after a fix, see below) |
| REG-001 | Pause | Pause shows menu, hides HUD, stops track, timeScale 0 | user input (tap) | yes | **passed** |
| REG-002 | Pause | Resume continues the run | user input | yes | **passed** |
| REG-003 | Pause | Exit returns to a ready main menu | user input | yes | **passed** |
| REG-004 | Pause | Distance and score do not change over 3 s of pause | user input + observation window | yes | **passed** |
| REG-010 | End of run | Losing all lives shows the another-chance popup | component setup + UI | yes | **passed** |
| REG-011 | End of run | Game over, then Run again starts a new run | component setup + taps | yes | **passed** |
| REG-012 | End of run | Game over, then back to main menu | component setup + taps | yes | **passed** |
| STA-001 | Data / state | Popup premium count equals PlayerData.premium | UI vs static data | yes | **passed** |
| STA-002 | Data / state | Coins picked up in a run are added to PlayerData and read back from save.bin by the game | real run + PlayerData.Create() | yes | **passed** |
| STA-003 | Data / state | Coins and premium survive closing and restarting the game process | real run + process restart | yes | **passed** |
| PRF-001 | Performance | Average FPS while running >= 90% of the game's targetFrameRate (30) | measurement | yes | **passed** (29.8 FPS) |
| PRF-002 | Performance | Run! tap to movement <= budget | measurement | yes | **passed** (4.8 s) |
| PRF-003 | Performance | 2-minute run (speed to max): FPS windows every 30 s, last within 10% of first, none below 90% of target | measurement | yes | **passed** (29.8-30.0 FPS over 2 min) |
| Unit (19) | Framework | waits (incl. hold and fail-fast on assertions), screens, settings, adapter errors, input routing, session | offline | yes | **19 passed** |

## Planned (no code yet)

| Area | Check | Note |
|---|---|---|
| Gameplay | Coin pickup increases coins and the HUD | needs a seed whose first segment has coins in the start lane |
| Store | Buying an item with enough coins / refused without | needs save reset through `PlayerData` |
| State | Highscore entry saved after a run with a name | needs the leaderboard name entry flow |
| Settings, leaderboard, missions | Open/close, values persist | UI only |
| Mobile | Same suites with `TRASHCAT_PLATFORM=android` (swipes), background/foreground pause | needs an Android build and device |
