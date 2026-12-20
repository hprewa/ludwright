# Progress

Where the whole project stands, step by step. Read "Now" first. Every step's branch updates this
file before its pull request, so Harsh's merge approves the step and records it at once. Under
each done step, an indented line gives its evidence. Items that name Harsh are his to do.
PLAN.md has what each part builds; DECISIONS.md has the reasons.

## Now

- Last step: 2.16 Block cards (PR #20).
- Next step: none of ours. The demo moves its pin to 2.16's merge, which brings the evaluator's fixes.
- Waiting on Harsh: 2.17, Part 2's gate: open a run in the evaluator, judge it, and read the block cards (blocks/README.md). Also the Part 1 review checklist in SPEC.md, and one open decision at the end of SPEC.md: where the production pipeline goes.
- Prod: this repo has none. The demo's, https://hprewa.itch.io/ludwright-demo, served 7f88b9e (the merge of its step 1.3) when last checked, on 2026-12-20.
- Dev builds: none from this repo. The demo's: https://hprewa.github.io/ludwright-demo/.
- Runs: none published from this repo. The demo's, with its planted runs: https://hprewa.github.io/ludwright-demo/evaluator/.
- Block cards: blocks/README.md.

## Part 1: Spec

Status: done. Harsh's review checklist in SPEC.md is still open.

- [x] Process, chronology, art pipeline, delivery workflow and benchmark design written (SPEC.md)
  - 2026-12-18, in the kickoff. Updated 2026-12-19 in 2.10 from Harsh's new spec: asset factory, feel rules, developer choices, agent-neutral, single-player scope, the locked process.
- [x] Headless physics probe passes in Godot 4.8 (spikes/probe.gd)
  - Exit 0 in about 2.2 s. CI runs it again on every push (tools/ci.sh).
- [x] Headless input probe passes in Godot 4.8 (spikes/input_probe.gd)
  - A held right arrow is read on every frame. CI runs it again on every push.
- [ ] Harsh ticks the Part 1 review checklist

## Part 2: Harness core and delivery loop

Status: in progress. Done when, and Harsh's gate: PLAN.md.

- [x] 2.1 Create the GitHub repo; commit SPEC.md, CLAUDE.md, PROGRESS.md, DECISIONS.md, spikes/
  - PR #1, merged 2026-12-18. hprewa/ludwright, default branch main. The repo was empty, so one starting commit (README and .gitignore) went straight to main to create it.
- [x] 2.2 Test runner: launch Godot headless with a timeout, run one test script, capture exit code and log, write one JSON line of results
  - PR #2, merged 2026-12-18. runner/run.py, Python standard library only. tests/test_runner.py.
- [x] 2.3 Prove the runner catches failure cases: a test that fails, a game that crashes, a game that hangs (timeout)
  - PR #3, merged 2026-12-18. Planted fixtures in tests/fixtures/ give the outcomes fail, crash and timeout. tests/test_failure_cases.py.
- [x] 2.4 State-file contract: a minimal game that publishes screen, session_active, input_enabled and progress values; a test reads it at START, READY, PROGRESS, COMPLETION
  - PR #4, merged 2026-12-18. contract/CONTRACT.md (v1), contract/wright_test.gd, games/contract_demo. Six planted bugs, each caught at its checkpoint (tests/test_state_contract.py).
- [x] 2.5 Verdict types in results: PASS, FAIL, REPLAN, BLOCKED
  - PR #5, merged 2026-12-18. PASS exits 0, FAIL 1, BLOCKED 2 and REPLAN 3, each with a one-line reason. tests/test_verdicts.py.
- [x] 2.6 CI: GitHub Actions runs the runner on every branch (reuse godot-ci)
  - PR #6, merged 2026-12-18. .github/workflows/tests.yml in the godot-ci image, pinned by digest; Godot's version and SHA-512 checked on every run. First green run: 50350859792.
- [x] 2.7 Dev build: web export of each branch to GitHub Pages; confirm single-threaded export runs there
  - PRs #7 and #8, merged 2026-12-18. Each branch is published to dev/<branch>/ on the gh-pages branch and played in Chromium, locally and live, with crossOriginIsolated=false (run 50367637684). #7 was merged before its live check had passed; #8 finished the step. The repo was made public so Pages works on a free plan.
- [x] 2.8 Prod: merge to main pushes to itch.io with butler (needs Harsh's itch.io page and API key as a GitHub secret)
  - PRs #9 and #10, merged 2026-12-18. butler pushes main's web build to hprewa/ludwright-demo, channel html5, tagged with the commit. The first push failed until Harsh verified his itch.io email. #10 reads butler status by its VERSION column. Prod served 0c449c0 (build #2768365).
- [x] 2.9 Conductor: a skill and helper that take one step from chat through branch, dev link, approval and itch.io
  - PR #11, merged 2026-12-18. .claude/skills/conductor/SKILL.md and tools/conductor.py (next, start, pr, status, handover, prod). tests/test_conductor.py. Prod served c252448.
- [x] 2.9a Dummy step, run by the conductor from chat: the demo's win screen says "You win! Delivered by the conductor."
  - PR #12, merged 2026-12-19. Harsh played the first handover on his phone and found no keyboard and an arrow that drew as an empty box. The fix added touch controls, scaling to the screen, words instead of symbols, and a CI check that plays each build on an emulated phone, locally and live. Prod served bc62f29 (run 50416683465).
- [x] 2.10 Lock the process: what Ludwright is, onboarding, chat first with handoffs, and the project files (AGENTS.md, PLAN.md, a detailed PROGRESS.md)
  - PR #13, merged 2026-12-19; prod served 3b11e68. SPEC.md now comes from Harsh's 2026-12-19 spec, plus the locked process. AGENTS.md is the one instruction file (CLAUDE.md imports it). PLAN.md holds the parts. This file gained Now and evidence lines, and tests/test_project_files.py makes CI check both.
- [x] 2.10a Game repos, licence, benchmark agent and learner decided: every game gets its own repo and this one holds none; MIT; Ludwright is benchmarked in Claude Code; teens first
  - PR #14, merged 2026-12-19; prod served 4aad2e9. Harsh's answers to 2.10's open decisions. LICENSE (MIT). SPEC.md, PLAN.md, AGENTS.md and README.md updated for a repo per game and for teens. Part 2 gains 2.12 and 2.13 to move the demo into its own repo; the later steps become 2.14 to 2.17.
- [x] 2.11 Agent-neutral skills layout: the conductor skill moves to .agents/skills/ (the Agent Skills standard), Claude Code reaches it through a thin adapter, and a test checks every skill is valid and reachable from the adapter
  - PR #15, merged 2026-12-19; prod served fd812ec. The conductor skill moved to .agents/skills/conductor/. Claude Code reaches it through a relative symlink, .claude/skills/conductor, which its docs allow for project skills; AGENTS.md lists the skills for other agents. tests/test_skills.py checks the standard's rules and both routes, and agrees with the standard's reference validator (skills-ref 0.1.1) on 12 planted cases. It found the conductor's description was invalid YAML (an unquoted ': '), now quoted.
- [x] 2.12 Game repos, part 1: Ludwright's checks and deploys become reusable CI that any game repo calls at a pinned version, with its own config file (where the game is, its itch.io page); this repo's CI calls it the same way and gets the same results
  - PR #16, merged 2026-12-19; prod served bd25498, the first through the game workflow (run 50550270611). The checks and deploys are now one reusable workflow, .github/workflows/game.yml, which a game repo calls at a pinned Ludwright commit. Its ludwright.json names the game, its tests, its web tests and its itch.io page; tools/game.py reads it and says what to fix. Every job checks Ludwright out into .ludwright/ at that commit. This repo's CI is Ludwright's own job, then the same workflow for the demo. tests/test_game_config.py runs the demo from a game repo that isn't Ludwright, with a planted failing test, and catches 19 planted config mistakes. tools/check_web.js now plays any game's web test; the demo's plan moved to contract/demo_web.js. One game per repo, so a dev build is the game itself, at dev/<branch>/.
- [x] 2.13 Game repos, part 2: the demo moves to its own repo, hprewa/ludwright-demo, with its project files, and goes branch, dev link, merge, itch.io from there; this repo stops deploying games, and its CI fails if a game or a game asset lands here
  - PR #17, merged 2026-12-20; main's run green (50603352198), with no prod. Harsh turned this repo's Pages off (the site answers 404) and reports he deleted its BUTLER_API_KEY, which the workspace can't read. The demo's repo: its step 1.1 (hprewa/ludwright-demo#1, merged 2026-12-20) brought the game, its two tests, ludwright.json, a CI file pinning Ludwright at bd25498 and its own project files (AGENTS.md, PLAN.md, PROGRESS.md, DECISIONS.md, design.md, style-guide.md). Its CI was the first call of the game workflow from another repo: GitHub named hprewa/ludwright@bd25498 to it. Harsh turned its Pages on, played the dev build and merged; prod served 1e039b4, the demo repo's merge (run 50572614391). The conductor ran that step from the demo's repo: it now finds the repo from git's origin and works in any repo with a PROGRESS.md. This repo: the demo, ludwright.json and the demo's tests are gone; tests/fixtures/game_repo is a frozen copy laid out as a game repo, which the tests and CI's game job run, with the workflow's new inputs path and deploy (off), so this repo publishes nothing. The publisher moved to contract/wright_state.gd. tests/test_no_game.py fails on a Godot project or scene outside tests/fixtures/, any game asset, or a root ludwright.json; on main before this step it names the demo's four files.
- [x] 2.14 Process gates in CI, for this repo and every game repo: DECISIONS.md may only grow at the bottom, and main only takes merges whose checks are green (a GitHub ruleset)
  - PR #18. tools/gates.py: `decisions` fails CI when DECISIONS.md changed anywhere but the bottom since the branch started from main (on main, since the commit before the merge); it runs in this repo's ludwright job and in the game workflow's tests job, so in every game repo, which now needs a DECISIONS.md (the fixture has one). `ruleset` reads the rules GitHub applies to main and, with --apply, creates the ruleset: no deletion, no force-push, pull requests only, and the checks game / tests, game / web, game / dev (and here ludwright) must pass; not strict, so branches never need main merged in. tests/test_gates.py: an append passes; an edited, deleted or inserted old line fails, naming the line, on a branch and in a merge to main; a game repo's own file is checked in its folder. Before this step, main had no rules (`gates.py ruleset` listed all four gaps). Merged 2026-12-20; main's run green (50608496385). Harsh added the ruleset in GitHub's settings, since the workspace can't write them, here and in the demo's repo (its step 1.2, hprewa/ludwright-demo#2, merged; prod served 0de0ad3); `gates.py ruleset` passes in both. Also recorded Harsh's answers: WrightBench's tasks in a private repo, and assets worked on in Google Drive with only approved ones in the game's repo.
- [x] 2.15 Evaluator for reading runs: a page on a repo's Pages site with every CI run in a table with filters, and for each run the verdict, reason, checkpoint timeline, final state, the log with errors highlighted, a screenshot and a play link; a note on a run opens a prefilled GitHub issue
  - PR #19. tools/evaluator/index.html is the page: a table of runs filtered by verdict and branch and searched, and per run its verdict and why, links to the CI run, commit, dev build (saying whether it's this run's) and Ludwright version, and per test and web play the checkpoint timeline, final state, log with errors and checkpoints highlighted, and screenshot; a note opens a prefilled issue. It builds everything from text nodes, so nothing in a log runs as code. tools/record_run.py writes a run's data from results/ and web/; the game workflow's new record job runs it after every run, passed or not, through tools/record_pages.sh, which publishes to gh-pages under runs/ only after tools/check_evaluator.js has played the page and found the run as recorded. The dev job now keeps each web play's output next to its screenshot, in web/. tests/test_record_run.py (9 tests: timelines, copied evidence, verdict order, a job that failed before any test, the index on a re-run) fails on a planted bug that drops failing tests and one that sorts oldest first. Locally, on the fixture: a passing run (12 checkpoints, 2 screenshots) and a planted never-wins run (FAIL, COMPLETION not reached, error highlighted) both checked; checked as PASS, the never-wins run fails the check ("filtering by PASS hides run 1002"). Publishing was tried against a local stand-in for gh-pages: two runs, newest first. This repo's CI records and checks the fixture's run without publishing; the first published run is the demo's, once it pins 2.15. The handover card links the run in the evaluator. Merged 2026-12-20; main's run green (50614413224). The demo's step 1.3 (hprewa/ludwright-demo#3) moved its pin to 55224b8: its run was the first published (https://hprewa.github.io/ludwright-demo/evaluator/#run=50614499615, PASS, 20 checkpoints, 4 screenshots), and check_evaluator.js passed on the live page too. Harsh opened an issue from a note (hprewa/ludwright-demo#4, prefilled with the run, verdict and note). Merged; prod served 7f88b9e (run 50615195568).
- [x] 2.16 Block cards: one page per block built so far (runner, verdicts, state contract, CI, dev builds, prod, conductor, game repos, evaluator) saying what it is, why it's there, how to see it work (its planted bug failing, opened in the evaluator), the person's part, and how to check it
  - PR #20. blocks/ has the nine cards and an index, each with What it is, Why it's there, See it work, Your part and How to check it; tests/test_blocks.py checks the sections, the index, and that each plant is on its block's card with a run (it fails on a card missing a section and on a card naming the wrong plant). tools/plant.py has seven planted bugs; tests/test_plant.py checks each gives its verdict here (hang FAIL, unknown-checkpoint REPLAN, no-progress-state FAIL at START, never-wins FAIL at COMPLETION, web-only PASS headless, missing-test stops the config check, old-decision-edited rewrites an old line), and fails when the plant tool doesn't write. Each plant ran on a demo branch claude/planted-<name>, never merged, and each run is in the demo's evaluator: hang 50619218315, unknown-checkpoint 50618606144, no-progress-state 50618609401, never-wins 50618612473, web-only 50618616328 (hidden test PASS, first browser play FAIL at PROGRESS), old-decision-edited 50619221347, missing-test 50619223813; check_evaluator.js passes on each, on the live page. Prod and the conductor have no plant: their cards say why. The planted runs found that 2.15's record job refused runs with no error line to highlight (a run stopped before any test, a hung game), so they were never published: a failed log now ends with a [Ludwright] line saying why, and the check asks for it only when a failed test or play has a log (a page without it fails the check). The hang, old-decision-edited and missing-test branches were re-run with Ludwright at this branch's 740c8bf for that. The check also makes sure each screenshot loads (it fails on a missing one), and the record step shows its output when it fails. This PR's first CI run then failed its record job on a page error, "Failed to fetch": the page asks the dev build's build.txt whether it is still the run's build, and a host it can't reach (this repo's Pages are off) threw instead of answering "no build there now". 2.15's run passed only because its check ended sooner. Reproduced with a dev URL nothing serves: the old page fails the check, the fixed one passes.
- [ ] 2.17 Gate: Harsh opens a run in the evaluator, judges it, and reads the block cards

## Later parts

Not started. A part's steps are written here when it starts; PLAN.md has what each part builds.

- Part 3: T1 and T2 tests
- Part 4: Baseline runs
- Part 5: Pipeline v1 (onboarding, then stages 1 to 4)
- Part 6: Full benchmark
- Part 7: Teaching mode
- Part 8: 3D level
