# Test coverage matrix

The status columns are kept honest. **Implemented** means the code exists and passes ruff and mypy.
**Executed** means the test ran against a real TrashCat build, and the column gives its result. Planned items
have no code yet.

Executed on 2026-12-02 against a Windows development build of TrashCat (Unity 2021.3.45f2) instrumented with
**AltTester Unity SDK 1.8.2**, Python driver AltTester-Driver 1.8.2. The run included two full passes of all 38
tests, with an Allure report from the first. SDK 2.3.0 was built too but not run, because AltTester Server 2.x needs a
licence key (see KnownLimitations).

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
| REG-001 | Pause | Pause shows menu, hides HUD, stops track, timeScale 0 | user input (tap) | yes | **passed** |
| REG-002 | Pause | Resume continues the run | user input | yes | **passed** |
| REG-003 | Pause | Exit returns to a ready main menu | user input | yes | **passed** |
| REG-010 | End of run | Losing all lives shows the another-chance popup | component setup + UI | yes | **passed** |
| REG-011 | End of run | Game over, then Run again starts a new run | component setup + taps | yes | **passed** |
| REG-012 | End of run | Game over, then back to main menu | component setup + taps | yes | **passed** |
| STA-001 | Data / state | Popup premium count equals PlayerData.premium | UI vs static data | yes | **passed** |
| PRF-001 | Performance | Average FPS while running >= 90% of the game's targetFrameRate (30) | measurement | yes | **passed** (29.8 FPS) |
| PRF-002 | Performance | Run! tap to movement <= budget | measurement | yes | **passed** (4.8 s) |
| Unit (18) | Framework | waits, screens, settings, adapter errors, input routing, session | offline | yes | **18 passed** (driver 2.3.0 and 1.8.2) |

## Planned (no code yet)

| Area | Check | Note |
|---|---|---|
| Gameplay | Coin pickup increases coins and the HUD | needs a seed whose first segment has coins in the start lane |
| Gameplay | Collision costs one life when not invincible | needs a reliable obstacle in the lane; seed-dependent |
| Store | Buying an item with enough coins / refused without | needs save reset through `PlayerData` |
| State | Fresh save after `PlayerData.NewSave()`, highscore saved after a run | needs reading `save.bin` or `PlayerData` fields |
| Settings, leaderboard, missions | Open/close, values persist | UI only |
| Mobile | Same suites with `TRASHCAT_PLATFORM=android` (swipes), background/foreground pause | needs an Android build and device |
