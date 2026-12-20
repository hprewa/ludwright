# Plan

The agreed order of work for Ludwright and WrightBench. SPEC.md says what we build and why;
PROGRESS.md says where we are, step by step. This file changes only through a pull request
Harsh merges, with a DECISIONS.md line saying why. The one exception is a part's status, which
the step that starts or finishes the part updates.

Each part ends at a written gate that Harsh checks. A part's steps are written into
PROGRESS.md when the part starts, and each step goes once through the delivery loop (SPEC.md,
"Delivery workflow"). Parts 1 to 8 are 2D only; 3D comes in Part 9.

## Parts

| Part | What gets built | Done when | Harsh checks | Status |
| --- | --- | --- | --- | --- |
| 1 Spec | SPEC.md, plus headless physics and input probes | Probes pass in Godot 4.8 | The plan: SPEC.md's review checklist | Done; review checklist open |
| 2 Harness core and delivery loop | Test runner (launches Godot headless, injects input, reads the log, writes results), plus the delivery loop: repo, CI, dev and prod web hosting, and the conductor. Then the locked process and its project files, the agent-neutral layout, game repos (Ludwright's CI reused by each game's own repo, and the demo moved into one), the process gates in CI, evaluator v1 and block cards | Runs the probes and returns structured pass or fail; a crashing game and a hanging game are both caught and reported; one dummy step goes branch, dev link, approve, prod from chat, in the demo's own repo; this repo holds no game; a person can open any run in the evaluator and see why it passed or failed | Open one run in the evaluator, judge it, and read the block cards | In progress |
| 3 T1 and T2 tests | Hand-written reference Pong and platformer, plus hidden tests | References pass 100%; every test fails on at least one planted bug (5 per task) | Play both references in the browser | Not started |
| 4 Baseline runs | Plain Claude Code, and Claude Code Game Studios unchanged, on T1 and T2, 3 runs each | Results table with logs that can be rerun | Do the scores match what you see when you play? | Not started |
| 5 Pipeline v1 | Onboarding (stage 0) and stages 1 to 4 as Agent Skills in `.agents/skills/`, with Claude Code Game Studios' brief and prototype skills adopted under the reuse policy; onboarding creates each game's repo and writes the developer choices into its config file | Beats or matches the baseline on T1 and T2 with less human help, measured in Claude Code; a new person is onboarded from chat, with handoffs only where the agent can't act | Watch one full run, onboarding included | Not started |
| 6 Production pipeline | Stages 5 and 6 for real games (SPEC.md, "Art pipeline"): the asset factory (2D kits and cut-out characters, pluggable generators, run from the agent's session through APIs), batch approval on a contact sheet page, cost tracking against a budget cap, the movement and animation feel checks as CI tests, and swappable visuals, proven on the first level of the Kris testing ground, in its own repo. It starts with a spike, because headless Godot draws nothing: can CI record the 60 fps clips without a GPU (Godot's Movie Maker with a software renderer), and is the frame rate on a phone measured by a handoff (you open the dev build on your phone and report its fps counter) or on a GPU runner? | A Kris level with an AI-made, rigged and animated character and an assembled scene passes its feel checks and ships to itch.io from its own repo; every shipped asset has its spec, model, cost and licence on record | Play the Kris level on your phone; judge the character, its feel and the scene | Not started |
| 7 Full benchmark | T3 to T6, plus the other systems | All systems scored on all tasks | Results and write-up | Not started |
| 8 Teaching mode | Learner writes code in stage 4; agent sets tasks and hints | A teenage beginner finishes T1 without the agent writing the game code | A real teenage beginner tries it | Not started |
| 9 3D level | 3D art pipeline (modelling in Blender, AI model generation such as Tripo or Meshy, rigging, animation), checks for camera, lighting and performance, a T7 3D platformer task in the benchmark, and test runs on a machine with a GPU | T7 reference passes 100%; a rigged 3D character plays the right animation for each input; the 3D web build holds its target frame rate; screenshots render reliably in CI | Play the 3D build; judge the character and camera | Not started |
