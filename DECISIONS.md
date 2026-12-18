# Decisions

Append-only. Newest at the bottom. Each entry: date, decision, why.

- 2026-12-18: Engine is Godot 4.8 stable. Why: free, open source, text-based scene and script files agents can edit, and it runs headless for automated tests (proven).
- 2026-12-18: 2D only for Parts 1 to 7; 3D added in Part 8. Why: 2D tests are cheaper and more reliable; 3D needs a modelling pipeline and GPU rendering for screenshots.
- 2026-12-18: Delivery follows the OcaDash pattern: feature branch, CI, dev build, human approval, merge to prod, all from chat.
- 2026-12-18: Dev builds on GitHub Pages; prod on itch.io via butler on merge to main. Why: Pages is built in and needs no keys; itch.io is where players are.
- 2026-12-18: Reuse godot-ci for export and deploy instead of building it.
- 2026-12-18: Light process by default (one brief, not many documents). Why: Claude Code Game Studios' own blind test ranked its heavy setting's game last.
- 2026-12-18: Tests read only a state file the game publishes (idea from DeviLudo), with START, READY, PROGRESS, COMPLETION checkpoints; no cheats allowed in acceptance tests.
- 2026-12-18: Existing game-dev benchmarks found (GameDevBench, WebGameBench, 3AGameFactory-GameBench, MirageML Bench). Our benchmark's angle is comparing agent systems and processes (not just models) on building and then safely changing a Godot game, scored by hidden play tests, regressions, human help needed and cost. Consider reusing GameDevBench tasks (Apache-2.0) for single-step coverage.
- 2026-12-18: Names: Ludwright (platform) and WrightBench (benchmark). Why: no existing product found under either; LudBench rejected because two benchmarks named LudoBench (2026) are one letter away. Still to check: domain, GitHub org, itch.io page.
- 2026-12-18: Repo is `hprewa/ludwright` (private), default branch `main`. Work goes on a `claude/...` branch with a pull request to `main`; Harsh does every merge, the same practice as whybench. Why: prod only changes through a merge Harsh approved.
- 2026-12-18: The test runner is Python 3, standard library only (`runner/run.py`). Why: nothing to install beside Godot, and it is the same language as whybench.
- 2026-12-18: Pass means Godot exits 0 before the timeout. On timeout the runner kills Godot's whole process group. With no project given, Godot runs in an empty temp folder so a stray project.godot can't change the result.
- 2026-12-18: `tools/get_godot.sh` downloads Godot 4.8 into `.godot-bin/` and checks it against the release's SHA512-SUMS.txt. `results/` and `.godot-bin/` stay out of git; a results file to keep gets committed on purpose.
- 2026-12-18: Each run gets one outcome: pass, fail, crash or timeout. A crash is a negative exit code (the signal; Godot 4.8 aborts with SIGABRT, -6) or Godot's `handle_crash:` line in the log. Why: a crash and a hang need different fixes, so the record says which happened. The verdicts in 2.5 are built on top of these outcomes.
- 2026-12-18: A GDScript runtime error (such as calling a method on null) does not stop Godot: the script stops at that line, the test never quits, and it shows up as a timeout. Counting `SCRIPT ERROR` lines in the log is left for the clean-boot check.
- 2026-12-18: State contract v1 (contract/CONTRACT.md). The game writes JSON once per physics frame to `$WRIGHT_STATE`, with screen, session_active, input_enabled, progress, and controls (each control ID with its key names). Why: tests can press the game's real keys without knowing its node or action names.
- 2026-12-18: Hidden tests run inside the same Godot process as the game (`-s` plus the project's main scene), but read only the state file. The base test `contract/wright_test.gd` enforces checkpoint order and frame limits, and fails any key press that changes no published value within 30 frames.
- 2026-12-18: A test's READY check should require that nothing has moved yet, so progress can only come from the key. Why: without it, a game that moves by itself passed PROGRESS (caught by the `moves by itself` planted bug).
- 2026-12-18: Verdicts sit on top of outcomes. FAIL: the game is wrong (a failed check, a crash or a timeout). REPLAN: the test is wrong (it did not load, or it prints `VERDICT REPLAN`, for example a plan with no checkpoints or an unknown checkpoint name). BLOCKED: the setup is wrong (Godot, the test or project.godot missing; Godot's "Invalid project path"). Exit codes 0 PASS, 1 FAIL, 2 BLOCKED, 3 REPLAN. BLOCKED runs are written to the results file too.
- 2026-12-18: A hang is FAIL even though a test that never quits would look the same. Why: with the base test's frame limits, a contract test always quits, so a hang points at the game.
