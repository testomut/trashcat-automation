# Test coverage matrix

The status columns are kept honest. **Implemented** means the code exists and passes ruff and mypy.
**Executed** means the test ran against a real TrashCat build, and the column gives its result. Planned items
have no code yet.

Executed on 2026-12-02 against a Windows development build of TrashCat (Unity 2021.3.45f2) instrumented with
**AltTester Unity SDK 1.8.2**, Python driver AltTester-Driver 1.8.2. SDK 2.3.0 was built too but not run, because
AltTester Server 2.x needs a licence key (see KnownLimitations).

Run history:
1. The first 38 tests passed in two full passes.
2. With the game-rule tests added, a full run gave 47 of 48 passed. The failure was GMP-024: the cat had picked
   up the random Score2Multiplier power-up, which doubles the multiplier. The check was fixed, and passed 3 more
   runs.
3. After the review changes (natural post-hit invincibility in GMP-020, deterministic x2 in the new GMP-025,
   premium spend and process restart in STA-003, continuous FPS windows, both lane edges, jump and slide end,
   reset state after Run again), 2026-12-02:
   - **Run A**, normal order, full: 52 of 53. GMP-024 failed because the game paused itself: the failure
     screenshot shows the pause menu, and no window had focus at that moment. This is the focus-loss limitation
     (KnownLimitations), not a game or test defect; the diagnostics now say so in the report.
   - **Run B**, reversed order, full: 53 of 53. It ran in two parts: the first part (36 tests) was stopped by a
     low-memory kill of the shell, and the remaining 17 were run again in reverse order.
   - **Run C**, every changed test file a third time: 19 of 19.
   - **Run D**, normal order, full, clean: **53 of 53** (23 unit + 30 e2e) in 11.5 min. The Allure report is
     from this run.
   - Every test passed in normal and in reversed order, so no test depends on the order. Changed tests passed
     in 4 runs each (A, B, C, D), GMP-024 in 3.

| ID | Area | Check | Strategy | Implemented | Executed |
|---|---|---|---|---|---|
| SMK-000 | Smoke | Driver reaches the instrumented game | connection | yes | **passed** |
| SMK-001 | Smoke / UI | Start screen elements shown | UI | yes | **passed** |
| SMK-002 | Smoke / UI | Start button opens a ready main menu | user input (tap) | yes | **passed** |
| GMP-001 | Gameplay | Run starts in the middle lane with 3 lives | component check | yes | **passed** |
| GMP-002 | Gameplay | Left/right moves through all lanes | user input (keys/swipe) | yes | **passed** |
| GMP-003 | Gameplay (negative) | A move past either outer lane (left and right) is ignored | user input | yes | **passed** x4 |
| GMP-004 | Gameplay | Jump input makes the character jump; the jump ends by itself and the run continues | user input, slow motion | yes | **passed** x4 |
| GMP-005 | Gameplay | Slide input makes the character slide; the slide ends by itself and the run continues | user input, slow motion | yes | **passed** x4 |
| GMP-010 | Gameplay | Distance and score grow while running | component check | yes | **passed** |
| GMP-011 | UI | HUD distance matches TrackManager | UI vs component | yes | **passed** |
| GMP-012 | UI | HUD score matches TrackManager | UI vs component | yes | **passed** |
| GMP-020 | Game rules (negative) | A hit costs exactly one life; the game's own post-hit invincibility (m_Invincible, ~2 s game time) protects through the whole window; nothing outside the window is counted | real collision; no test cheat in the checked interval | yes | **passed** x4 |
| GMP-021 | Game rules | An invincible character runs through a barrier with all lives | real collision + component setup | yes | **passed** |
| GMP-022 | Game rules | Jumping clears a low barrier (half a jump before it) | user input (key), real collision | yes | **passed** |
| GMP-023 | Game rules | Sliding passes under a high barrier | user input (key), real collision | yes | **passed** |
| GMP-024 | Game rules | Speed starts at minSpeed, grows 0.2/s of game time, caps at maxSpeed; plain multiplier formula at max speed (any random x2 is waited out) | component + Time.time | yes | **passed** x3 (1 run interrupted by a focus-loss pause, see history) |
| GMP-025 | Game rules | Shop purchase of x2 (coins -750, owned +1), chosen in the menu, used from the HUD: multiplier doubles, then returns to the plain value after 10 s of game time (save isolated) | user input (taps) end to end | yes | **passed** x4 |
| REG-001 | Pause | Pause shows menu, hides HUD, stops track, timeScale 0 | user input (tap) | yes | **passed** |
| REG-002 | Pause | Resume continues the run | user input | yes | **passed** |
| REG-003 | Pause | Exit returns to a ready main menu | user input | yes | **passed** |
| REG-004 | Pause | Distance and score do not change over 3 s of pause | user input + observation window | yes | **passed** |
| REG-010 | End of run | Losing all lives shows the another-chance popup | component setup + UI | yes | **passed** |
| REG-011 | End of run | Game over, then Run again starts a fresh run: 3 lives, middle lane, 0 coins, distance and speed reset | component setup + taps | yes | **passed** x4 |
| REG-012 | End of run | Game over, then back to main menu | component setup + taps | yes | **passed** |
| STA-001 | Data / state | Popup premium count equals PlayerData.premium | UI vs static data | yes | **passed** |
| STA-002 | Data / state | Coins picked up in a run are added to PlayerData and read back from save.bin by the game (save isolated) | real run + PlayerData.Create() | yes | **passed** x4 |
| STA-003 | Data / state | Coins earned and 3 premium spent on a second life survive closing and restarting the game process (save isolated) | real run + premium tap + process restart | yes | **passed** x4 |
| PRF-001 | Performance | Back-to-back ~1 s FPS windows over 10 s: average >= 90%, slowest >= 75% of targetFrameRate; sampled frame <= 250 ms | measurement | yes | **passed** x4 (D: avg 30.0, slowest window 29.9 FPS, max sampled frame 33 ms) |
| PRF-002 | Performance | Run! tap to movement <= budget | measurement | yes | **passed** (4.8 s) |
| PRF-003 | Performance | Endurance (PERF_ENDURANCE_S, default 120 s): back-to-back windows, same budgets, last third within 10% of first third | measurement | yes | **passed** x4 (D: 80 windows, avg 29.9, slowest 29.1 FPS, max sampled frame 34 ms) |
| Unit (23) | Framework | waits (incl. hold, hold_while and fail-fast on assertions), screens, components, settings, adapter errors, input routing, session | offline | yes | **23 passed** |

## Planned (no code yet)

| Area | Check | Note |
|---|---|---|
| Gameplay | Coin pickup increases coins and the HUD | needs a seed whose first segment has coins in the start lane |
| Store | Buying an item with enough coins / refused without | needs save reset through `PlayerData` |
| State | Highscore entry saved after a run with a name | needs the leaderboard name entry flow |
| Settings, leaderboard, missions | Open/close, values persist | UI only |
| Mobile | Same suites with `TRASHCAT_PLATFORM=android` (swipes), background/foreground pause | needs an Android build and device |
