# AI usage

This project was built with an AI coding assistant (Claude Code) under the author's direction. This file
records how the assistant was used and which rules kept its output trustworthy.

## What the assistant did

- Read the game sources, the AltTester SDK and the official examples before writing code. The scene paths were
  resolved by parsing `Assets/Scenes/Main.unity`, not guessed.
- Wrote the framework, tests, Jenkinsfile and docs, following the author's own pytest conventions:
  - numbered steps and case IDs
  - get/verify pairs and "Expected/Actual" messages
  - fixtures wired through `pytest_plugins`
- Ran ruff, mypy and the offline unit tests after every change, and fault-injected the waits and the adapter to
  prove the tests can fail.

## Rules applied

1. **Analyse before generating.** Every object, component and member name used by a test was found in the
   TrashCat or SDK sources first. Where a name appears twice in a scene, the locator is a full path.
2. **No invented APIs.** Driver calls were checked against the installed `alttester` 2.3.0 package. Two
   reflection details that only a live run can confirm are marked `# ASSUMPTION:`.
3. **No duplicated tests.** Each case ID checks one behaviour. Shared setup lives in fixtures, not in copied
   test code.
4. **No changes to the game code.** The build script repeats the game's own CI steps only.
5. **No secrets in git.** Licence keys stay in AltTester Desktop. `.env` is git-ignored.
6. **No claimed passes without a run.** TestCoverageMatrix.md has separate *Implemented* and *Executed*
   columns. A test is marked as executed only after it ran against a real build.
7. **Official example habits were reviewed, not copied.** The example sorts an unfiltered obstacle list, calls
   `sleep` in loops and catches broad exceptions. This framework does none of these.

## What a human decided

- Scope, priorities and the platform (Windows standalone first).
- The AltTester plan (Lite) and the Unity version (the project's own 2021.3.45f2, not a newer one).
- Whether and when to publish the repository.
