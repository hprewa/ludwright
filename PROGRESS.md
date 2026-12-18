# Progress

Updated after every step. Do only the first unchecked item.

## Part 1: Spec (done, awaiting Harsh's review checklist in SPEC.md)

- [x] Process, chronology, art pipeline, delivery workflow and benchmark design written (SPEC.md)
- [x] Headless physics probe passes in Godot 4.8 (spikes/probe.gd)
- [x] Headless input probe passes in Godot 4.8 (spikes/input_probe.gd)
- [ ] Harsh ticks the Part 1 review checklist

## Part 2: Harness core and delivery loop

Done when: the runner returns structured pass/fail for the probes; a crashing game and a hanging game are both caught and reported; one dummy step goes branch, dev link, approve, prod from chat.

- [x] 2.1 Create the GitHub repo; commit SPEC.md, CLAUDE.md, PROGRESS.md, DECISIONS.md, spikes/
- [x] 2.2 Test runner: launch Godot headless with a timeout, run one test script, capture exit code and log, write one JSON line of results
- [x] 2.3 Prove the runner catches failure cases: a test that fails, a game that crashes, a game that hangs (timeout)
- [x] 2.4 State-file contract: a minimal game that publishes screen, session_active, input_enabled and progress values; a test reads it at START, READY, PROGRESS, COMPLETION
- [x] 2.5 Verdict types in results: PASS, FAIL, REPLAN, BLOCKED
- [x] 2.6 CI: GitHub Actions runs the runner on every branch (reuse godot-ci)
- [x] 2.7 Dev build: web export of each branch to GitHub Pages; confirm single-threaded export runs there
- [x] 2.8 Prod: merge to main pushes to itch.io with butler (needs Harsh's itch.io page and API key as a GitHub secret)
- [x] 2.9 Conductor: a skill and helper that take one step from chat through branch, dev link, approval and itch.io
- [ ] 2.9a Dummy step, run by the conductor from chat: the demo's win screen says "You win! Delivered by the conductor."
- [ ] 2.10 Gate: Harsh runs it once and reads one results file
