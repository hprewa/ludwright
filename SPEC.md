# Ludwright and WrightBench — Part 1 spec

Dec 18, 2026 · @Harsh

## Summary

The platform is called Ludwright, and the benchmark WrightBench. Part 1 sets the foundations: the build process with a human gate at each stage, the benchmark design, and the build plan. Apart from one feasibility test, no code exists yet. You review this before Part 2 starts.

**What’s already proven**

- Godot 4.8 stable (the latest release) was downloaded from the official GitHub release, its SHA-512 checksum checked, and it runs headless in the cloud workspace.
- A test script built a floor and a player in code, ran 120 physics frames, then checked that the player had landed and moved right. It passed (exit code 0) in about 2.2 seconds.
- So every check in this plan can be an automatic pass or fail result from the real engine, with no screen and no LLM judging.

**Who it’s for:** beginners learning to make games. The teaching layer is what sets it apart, but the benchmark also scores tools that build games for you, because those are what it competes with.

## Rules that stop a weak scaffold

A weak scaffold is many stages stubbed out with nothing really working end to end. These rules force the opposite: one thin slice that is real, then deepened.

1. **Tests before agents.** The benchmark harness and hidden tests exist before any agent code. Every later part is measured, not eyeballed.
2. **The engine decides, the LLM explains.** Pass or fail comes from Godot runs and its error log. An agent saying “done” counts for nothing.
3. **Walking skeleton first.** The smallest full loop (idea, project, run, test, report) works before any stage gets more detailed.
4. **One change per step.** Each step adds one mechanic, comes with its own test, and must keep every earlier test passing.
5. **State lives in files.** Each stage reads and writes named files (design doc, test scripts, results). Nothing important exists only in a chat.
6. **A test must fail first.** A new test is shown failing on a broken or missing feature before it’s trusted, so a test that always passes gets caught.
7. **Pinned versions.** Godot 4.8, plus the model and tool versions, are recorded with every run so results can be repeated.
8. **Written gates.** Every part ends with acceptance criteria you check. “Looks fine” doesn’t move it forward.

## The process, end to end

A game moves through six stages. Each stage ends with a running build, an automatic check and a human gate. Stage 4 repeats once for every mechanic.

```mermaid
flowchart LR
  B[1 Brief] --> T[2 Tests first] --> S[3 Walking skeleton] --> F[4 Feature loop]
  F -->|next mechanic| F
  F --> P[5 Feel and content] --> R[6 Release]
```

Stages 1 to 3 run once. Stage 4 runs once for every mechanic until all the tests in the design pass.

| Stage | Reads | Writes | Automatic check | Human check |
| --- | --- | --- | --- | --- |
| 1 Brief | The idea, in plain words | design.md: core loop, controls, win and lose, list of mechanics | Every mechanic has an observable check written next to it | Approve the design |
| 2 Tests first | design.md | tests/: one headless test script per mechanic | Tests run, and fail because the feature is missing | Tests match the design |
| 3 Walking skeleton | design.md, tests/ | Godot project, main scene, player, one input | Boots headless with 0 errors; skeleton tests pass | Play it for 30 seconds |
| 4 Feature loop | Next failing test | The smallest code change for that mechanic | That test passes; all earlier tests still pass; no new errors or warnings | Play the new mechanic |
| 5 Feel and content | Working game | Sprites, animation, sound, tuning values | All tests still pass | Playtest notes |
| 6 Release | Finished game | Web export | Export runs; the test suite passes on the exported build | Someone else plays it |

**Teaching mode** reuses the same stages. In stage 4 the learner writes the change, and the agent’s job is to set the task, run the tests, and give hints, without writing the answer. Stages 1 to 3 stay agent-led so a beginner gets something playable on day one.

## Delivery workflow: dev, approve, prod

Every step ships the way OcaDash does: one feature branch, a dev build you play, your approval, then a merge that publishes prod. You drive all of it from the chat console. Claude Code runs git, CI and the deploys.

```mermaid
flowchart LR
  A[Ask in chat] --> BR[Feature branch] --> CI[CI checks] --> DV[Dev build: GitHub Pages]
  DV --> AP{You approve?}
  AP -->|no: fix on same branch| BR
  AP -->|yes| M[Merge to main: prod build to itch.io]
  M -->|next step| A
```

1. You ask for the next step in chat. A conductor skill reads the plan and progress files and opens a feature branch for that one step.
2. The agent builds the change along with its test.
3. CI runs on the branch: every headless test (old and new), a clean boot with no errors, an asset check (size, palette, licence file), and a successful export.
4. If CI fails, the agent fixes it on the same branch. You never see a red build.
5. A dev build is published to a private dev link.
6. Chat posts the dev link, what changed and a short checklist. You play it, then reply “approve” or with fixes.
7. On approval, the merge request goes into main, CI runs again on main, and the prod build is published.
8. The progress file gets ticked off, the decision is logged, and the next step starts.

Prod only ever changes through a merge, so every live version can be traced back to a step you approved.

**State files**, the same as the OcaDash conductor:

- PLAN.md: the agreed chronology
- PROGRESS.md: which step we’re on, updated every step
- DECISIONS.md: an append-only log so mistakes aren’t repeated
- design.md and style-guide.md: the game’s own rules

A new chat session picks up from PROGRESS.md.

**Hosting (decided).** Code lives in a personal GitHub repo, kept separate from Ocado, and GitHub Actions runs Godot headless for CI. Each feature branch’s dev build goes to GitHub Pages: built-in, with no extra keys. A merge to main pushes the prod build to itch.io with butler, its upload tool, using an API key stored as a GitHub secret. To check in Part 2: Godot’s simpler web export (no special browser settings) runs on GitHub Pages.

## Full chronology, concept to launch

A game goes through 23 steps in five phases. Each step goes once through the delivery loop above. Art only starts after step 8 confirms the game is fun with grey boxes.

| # | Phase | Step | Area | Automatic checks (CI) | You approve on the dev build |
| --- | --- | --- | --- | --- | --- |
| 1 | Concept | Pitch in one paragraph | Design | File exists, fits the template | The idea |
| 2 | Concept | Core loop, controls, win and lose | Design | Every mechanic has a check written next to it | design.md |
| 3 | Concept | Style guide: look, palette, size, references | Art | Palette file valid; references licensed | Mood board page |
| 4 | Concept | Scope cut: must-have list | Production | Feature count under the cap | The list |
| 5 | Prototype | Tests for every mechanic | QA | Tests run and fail for the right reason | Tests match the design |
| 6 | Prototype | Walking skeleton | Code | Boots headless, 0 errors | Runs in the browser |
| 7 | Prototype | Mechanics, one per pass | Code | That test passes; all earlier tests pass | Play the new mechanic |
| 8 | Prototype | Fun gate | Design | All mechanic tests green | Is it fun with boxes? If not, back to step 2 |
| 9 | Production | Character design sheet | Art | Sizes and palette match the style guide | The look |
| 10 | Production | Character rig and animation states | Animation | The right state plays for each input | Movement feels right |
| 11 | Production | Environment: tiles, backgrounds, props | Art | Palette and size lint; tile edges line up | The world look |
| 12 | Production | Levels | Level design | Every level can be finished by a scripted run | Difficulty curve |
| 13 | Production | UI, HUD, menus | UI | Every screen reachable; no dead buttons | Readability |
| 14 | Production | Sound effects, then music | Audio | Every event has a sound; volume limits; licences | Mix |
| 15 | Production | Text and story, if any | Writing | No missing text keys | Tone |
| 16 | Polish | Effects and feel | Art and code | Frame rate stays above target | Feel |
| 17 | Polish | Balancing and tuning | Design | Scripted runs finish within target times | Difficulty |
| 18 | Polish | Full test pass and bug fixing | QA | Whole suite green; 0 errors in the log | Bug list closed |
| 19 | Polish | Performance | Code | Load time and memory under budget | Runs on a low-end laptop |
| 20 | Launch | Export builds | Release | Web and desktop builds pass the suite | Install and play |
| 21 | Launch | Store page, screenshots, trailer | Marketing | Image sizes meet store rules | The page |
| 22 | Launch | Release and collect feedback | Release | Prod build matches the last approved merge | Go live |
| 23 | Launch | Patches | All | Same loop as step 7 | Each fix |

## Art pipeline

Art is locked to a style guide before anything is drawn. Characters are built as cut-out rigs, so the character can’t drift between images. The engine checks what’s measurable, and you judge the look on the dev build.

**Style guide (step 3).** One look (for example, 32 px pixel art or flat vector), a fixed palette file, character height in pixels, outline rules and 5 to 10 reference images. Every later asset is checked against it.

**Character build (steps 9 and 10)**

1. Brief: role, personality, and three silhouette options. You pick one.
2. Side view and colours from the palette. This becomes the reference sheet.
3. Split into parts (head, body, upper and lower arms and legs), each a transparent image with a set pivot point.
4. Rig in Godot: the parts are joined with bones, so moving a bone moves the part.
5. Animate the states in Godot’s animation tool: idle, run, jump, fall, hurt, die.
6. Wire the states to movement with Godot’s state machine. A test checks, for example, that holding right plays run and leaving the ground plays jump.

Frame-by-frame sprite sheets are the alternative when a pixel-art style really needs them. They mean more drawing and a higher risk of the character drifting with AI.

**Where art comes from**

- A human artist in the team version
- AI image generation, made against the reference sheet
- Free CC0 packs such as Kenney’s

Every file gets a row in assets.csv with its source and licence. CI fails any asset that has no row.

**Environment (step 11).** Tiles on a fixed grid, background layers that scroll at different speeds for depth, and props, all from the same palette. CI checks tile sizes and palette colours.

## Borrowed from DeviLudo and Claude Code Game Studios

Both projects have already solved parts of our process, so we reuse their ideas instead of reinventing them. Claude Code Game Studios is MIT-licensed, so its skills can be adapted with credit. DeviLudo uses the Elastic License 2.0, so we take only its ideas and write our own code.

| Idea | From | Where it goes in our process |
| --- | --- | --- |
| Light process by default: one brief, not 30 documents. Their own blind test ranked the heavy setting’s game last | CCGS | Steps 1 to 4 write one brief. Extra documents only if you raise a rigor setting |
| Keep, Avoid and Out-of-scope lines in the brief. Every change request is checked against them, and values a Keep line names are pinned | CCGS | Step 2, plus a CI check on every branch |
| Handover card: every brief line marked built, missing, broken or not assessed, ending with “Not yet played by a person” | CCGS | The message posted with each dev link |
| Same seeded replay after every feature, with differences shown | CCGS | CI on every branch, steps 7 onwards |
| Tweak panel: a slider for every gameplay value, kept in data files | CCGS | Step 17 balancing, and teaching mode |
| Cut list: proposes cuts, a polish list and a release date | CCGS | Between steps 15 and 16 |
| Art bible in 9 sections: identity, mood, shapes, colour, characters, environment, UI, asset standards, references | CCGS | Replaces the short style guide in step 3 |
| Per-asset spec with its AI generation prompt, plus an asset audit for naming, size budgets and orphaned files | CCGS | Steps 9 to 11 and CI |
| Four independent design reviews before any code: fun, playability, difficulty, coherence. Each returns PASS or REVISE | DeviLudo | Step 2 gate, before you approve the design |
| Game publishes a small state file: screen, session active, input enabled, progress values, control IDs. Tests read only that | DeviLudo | Replaces our interface contract |
| Standard checkpoints for every test run: START, READY, PROGRESS, COMPLETION | DeviLudo | Every hidden test and the benchmark |
| Every simulated input must change a published value, or it doesn’t count as tested | DeviLudo | Test runner rule |
| No cheats or skip-to-end shortcuts allowed in an acceptance test | DeviLudo | Test runner rule |
| A scripted run plus a few AI playthroughs that play from screenshots | DeviLudo | Part 6 onwards, after the scripted runs are solid |
| Four verdicts: PASS, FAIL (back to development), REPLAN (the test was wrong), BLOCKED (infrastructure) | DeviLudo | Test runner output and the benchmark |
| An asset only counts when it’s visible on screen at its checkpoint, not just referenced in code | DeviLudo | CI for steps 9 to 13 |
| Visual review rejects stock engine buttons, blank panels and internal IDs leaking onto the screen | DeviLudo | Human checklist on the dev build |
| Role permissions: the test agent can read code but never edit it | DeviLudo | Agent setup in Part 5 |
| Store page built only from real gameplay screenshots and claims backed by passing tests | DeviLudo | Step 21 |

**What neither of them solves:** branches with separate dev and prod builds, web and itch.io releases, teaching mode, and a cross-tool benchmark. DeviLudo also needs an Apple Silicon Mac with about 140 GB free and ships only to Steam. Claude Code Game Studios hasn’t yet tested its Godot route. Those gaps remain ours.

## WrightBench: benchmark design

The benchmark scores each system by playing the game it makes, using hidden tests it never sees. Simulated key presses were checked in headless Godot 4.8: a test held the right arrow for 60 frames and the game read it every frame.

**Task ladder**

| Task | What the system must do | What it tests |
| --- | --- | --- |
| T1 Pong | Two paddles, ball, score, first to 5 wins | Can it build a complete small game |
| T2 Platformer | Run, jump, coins, a pit that kills, a flag that wins | Physics, collisions, game state |
| T3 Top-down shooter | 8-way movement, chasing enemies, health, waves | Several systems working together |
| T4 Change request | Add a double jump to a working T2, without breaking it | Small safe changes to existing code (the key skill) |
| T5 Bug fix | Find and fix a planted bug in T2, such as a wrong collision layer | Debugging from symptoms |
| T6 Animation | Character with idle, run and jump animations switching correctly | Animation state handling |

**Interface contract.** Every task prompt requires the game to publish a small state file while it runs: which screen it’s on, whether a session is active, whether input is enabled, its progress values and its control IDs. Hidden tests read only that file and drive the game through real input, checking the START, READY, PROGRESS and COMPLETION points. So no system fails for naming a node differently, and none can pass by using a cheat.

**Scores**

| Score | How it’s measured |
| --- | --- |
| Functional pass rate | Hidden tests passed out of total |
| Clean boot | Errors and warnings in Godot’s log on first run |
| No regressions | In T4 and T5, earlier tests still passing |
| Human help needed | Times a person had to step in before tests went green |
| Cost and time | Tokens, pounds and minutes per task |
| Code health | Script errors from Godot’s own check, plus file and function size |

**Systems to test**

- **Baseline:** Claude Code with no Godot tools
- **Claude Code + Godot AI** (MCP connector to a live editor)
- **Godogen** (skills that build a whole Godot game from a description)
- **Claude Code Game Studios** (49-agent template, in Godot mode)
- **DeviLudo** (open-source design, development and test agents; validates exported games with real input)
- **Godot Agent Loop** (MCP loop that builds, plays and verifies Godot games)
- **Summer Engine:** a desktop app, so it likely needs manual runs on your machine
- **Ludwright,** once built

For Part 2’s delivery loop, reuse godot-ci, the open-source template that exports Godot games and deploys them to GitHub Pages and itch.io, instead of building that plumbing from scratch.

**Harness.** Each task folder holds the prompt, the hidden tests and a reference solution. A runner copies a fresh folder, starts the system, then runs the hidden tests in headless Godot and appends one line of results to a log file. Each system runs every task 3 times to show how much results vary. The same model is used wherever a system allows it.

## Build plan

The build runs in eight parts. Parts 1 to 7 are 2D only; 3D is added in Part 8, once the 2D pipeline is proven end to end. Each part stops for you to check it against written acceptance criteria. The harness and tests come before any agent work.

| Part | What gets built | Done when | You check |
| --- | --- | --- | --- |
| 1 Spec | This doc, plus headless physics and input probes | Probes pass in Godot 4.8 (done) | The plan, below |
| 2 Harness core | Test runner (launches Godot headless, injects input, reads the log, writes results), plus the delivery loop: repo, CI, dev and prod web hosting, and the conductor’s state files | Runs the probes and returns structured pass or fail; a crashing game and a hanging game are both caught and reported; one dummy step goes branch, dev link, approve, prod from chat | Run it once; read one results file |
| 3 T1 and T2 tests | Hand-written reference Pong and platformer, plus hidden tests | References pass 100%; every test fails on at least one planted bug (5 per task) | Play both references in the browser |
| 4 Baseline runs | Plain Claude Code on T1 and T2, 3 runs each | Results table with logs that can be rerun | Do the scores match what you see when you play? |
| 5 Pipeline v1 | Stages 1 to 4 as Claude Code skills | Beats or matches the baseline on T1 and T2 with less human help | Watch one full run |
| 6 Full benchmark | T3 to T6, plus the other systems | All systems scored on all tasks | Results and write-up |
| 7 Teaching mode | Learner writes code in stage 4; agent sets tasks and hints | A beginner finishes T1 without the agent writing the game code | A real beginner tries it |
| 8 3D level | 3D art pipeline (modelling in Blender, AI model generation such as Tripo or Meshy, rigging, animation), checks for camera, lighting and performance, a T7 3D platformer task in the benchmark, and test runs on a machine with a GPU | T7 reference passes 100%; a rigged 3D character plays the right animation for each input; the 3D web build holds its target frame rate; screenshots render reliably in CI | Play the 3D build; judge the character and camera |

## Part 1 review checklist

Tick these off, or comment on the ones you’d change. Part 2 starts once they’re settled.

- [ ] The eight rules are the right guardrails
- [ ] The six stages and their gates make sense
- [ ] The task ladder (T1 to T6) is the right difficulty spread
- [ ] The interface contract is a fair rule for the hidden tests
- [ ] The list of systems to test is complete
- [ ] Part 2’s scope and done-when criteria are clear

## Open decisions

- **Who’s the learner?** Teens and adult hobbyists need different task sizes and a different teaching tone. This shapes T1 and Part 7.
- **2D only to start?** Decided: 2D for Parts 1 to 7, 3D in Part 8. Godot is strongest in 2D, and 2D tests are cheaper and more reliable. 3D needs a modelling pipeline and GPU rendering for screenshots.
- **Budget per benchmark round.** 6 systems × 6 tasks × 3 runs is about 108 runs, so the cost per run needs a cap before Part 4.
- **Where runs happen.** Most systems can run in the cloud workspace. Summer Engine and anything that needs a live editor window may have to run on your own machine.
- **Open source or not.** A public benchmark builds credibility, but it should be built on your own time and equipment, kept apart from Ocado work.
