# Ludwright and WrightBench — Part 1 spec

Dec 18, 2026 · @Harsh · updated Dec 19, 2026

## Summary

The platform is called Ludwright, and the benchmark WrightBench. Part 1 sets the foundations: the build process with a human gate at each stage, the benchmark design, and the build plan. This file is the source of truth for what we build and why. PLAN.md has the order of the work, and PROGRESS.md says where it stands.

**What’s already proven**

- Godot 4.8 stable (the latest release) was downloaded from the official GitHub release, its SHA-512 checksum checked, and it runs headless in the cloud workspace.
- A test script built a floor and a player in code, ran 120 physics frames, then checked that the player had landed and moved right. It passed (exit code 0) in about 2.2 seconds.
- So every check in this plan can be an automatic pass or fail result from the real engine, with no screen and no LLM judging.

**Who it’s for:** teenage beginners learning to make games come first. Advanced developers can use it too, with the explanations turned down (the Guidance choice). The teaching layer is what sets it apart, but the benchmark also scores tools that build games for you, because those are what it competes with.

## What Ludwright is (decided)

Ludwright is a set of skills and scripts that a person adds to their own coding agent to make games. Everything runs on their own accounts: their agent, their GitHub and their itch.io. It isn’t a hosted service.

- **One repo per game.** Each game gets a GitHub repo of its own. Its code, assets, project files, dev builds and itch.io page all belong to that repo, under a licence its developer picks. The Ludwright repo holds only the platform (skills, scripts, CI, docs) and the WrightBench harness. No game and no game assets ever go into it; its own tests use tiny Godot projects with no assets.
- **Onboarding (stage 0).** Once per person, before stage 1, the agent sets up what the loop needs and explains each piece as it goes: a repo for their first game with the agent connected to it, dev builds on GitHub Pages, prod on itch.io with its upload key stored as a GitHub secret, and the developer choices below. Onboarding ends when a hello-world change has gone branch, dev link, merge, itch.io on their own accounts. Every later game starts the same way, with a new repo. Because teens come first, a handoff that needs an adult, such as paying for an AI tool, goes to a parent or guardian, and onboarding suggests a handle rather than a real name, since repos and builds are public.
- **Chat first.** The person talks to their agent, and the agent does every task it can from chat: files, git, tests, pull requests, and checks of the dev and prod pages. CI runs the builds and the deploys.
- **Handoffs for the rest.** Some tasks only a person can do: making an account, verifying an email, storing a secret, changing a setting the agent can’t reach, trying a build on their own phone, and approving a step by merging it. For each one the agent writes a handoff: what’s needed and why, numbered steps with exact links, what they should see when it worked, and what to reply. A secret never goes through chat. The handoff is recorded in PROGRESS.md, and when the person reports back, the agent checks the result itself before it continues.
- **Every block explained.** Each block of the process (a script, a check, a file the process relies on) comes with what it is, why it’s there, how to see it work and what the person’s part is. Advanced developers can turn the explanations down with the Guidance choice. The gates and handoffs stay the same.
- **Progress in files.** Every project keeps its plan, progress and decisions in files (see Delivery workflow), so any session, in any agent, picks up where the last one stopped.

Setting up this repo in Part 2 went through each of these handoffs for real: creating the repo, installing the agent’s GitHub app, making the repo public so Pages works on a free plan, turning Pages on, verifying the itch.io email and storing the butler key. They are the first draft of onboarding.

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

A game moves through six stages. Each stage ends with a running build, an automatic check and a human gate. Stage 4 repeats once for every mechanic. A person new to Ludwright goes through onboarding (stage 0) once, before their first game.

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

Every step ships the way OcaDash does: one feature branch, a dev build you play, your approval, then a merge that publishes prod. You drive all of it from chat. Your coding agent runs git and opens the pull request; GitHub CI runs the checks and the deploys.

```mermaid
flowchart LR
  A[Ask in chat] --> BR[Feature branch] --> CI[CI checks] --> DV[Dev build: GitHub Pages]
  DV --> AP{You approve?}
  AP -->|no: fix on same branch| BR
  AP -->|yes: you merge the pull request| M[main: prod build to itch.io]
  M -->|next step| A
```

1. You ask for the next step in chat. A conductor skill reads the plan and progress files and opens a feature branch for that one step.
2. The agent builds the change along with its test.
3. CI runs on the branch: every headless test (old and new), a clean boot with no errors, an asset check (size, palette, licence file), and a successful export.
4. If CI fails, the agent fixes it on the same branch. You never see a red build.
5. A dev build is published to the branch’s own dev link on GitHub Pages.
6. Chat posts the handover card: the dev link, the pull request, what changed and a short checklist, ending “Not yet played by a person”. You play it, then reply with fixes, or approve by merging the pull request.
7. The merge is the approval. CI runs again on main, publishes the prod build, and the agent checks that itch.io serves the merged commit.
8. The step’s branch has already ticked it in the progress file and logged its decisions, so the merge records them too. The next step starts when you ask for it.

Prod only ever changes through a merge, so every live version can be traced back to a step you approved.

**Project files**, the same as the OcaDash conductor. Every game repo keeps them, and so does the Ludwright repo for its own build:

- AGENTS.md: how agents work in the project, for every agent (CLAUDE.md only imports it)
- PLAN.md: the agreed chronology (for a game, its steps from the chronology below; for the Ludwright repo, the build plan’s parts)
- PROGRESS.md: where we are, every step with its evidence, and what waits on whom; updated every step
- DECISIONS.md: an append-only log so mistakes aren’t repeated
- design.md and style-guide.md: the game’s own rules (game repos only)
- the project config file, `ludwright.json`: where the game, its tests and its itch.io page are, then the game’s settings and developer choices (game repos only)

A new chat session, in any agent, picks up from PROGRESS.md.

**Hosting (decided).** Ludwright’s code lives in a personal GitHub repo, kept separate from Ocado, and each game lives in a repo of its own. GitHub Actions runs Godot headless for CI in each of them, and every game repo reuses Ludwright’s checks and deploys at a pinned version. Each feature branch’s dev build goes to its repo’s GitHub Pages: built-in, with no extra keys. A merge to a game’s main pushes its prod build to its itch.io page with butler, its upload tool, using an API key stored as a GitHub secret in that game’s repo. Checked in Part 2: Godot’s simpler single-threaded web export runs on GitHub Pages with no special browser settings, on a desktop and on a phone. Pages on a free GitHub plan needs a public repo, so dev builds are public.

**Agent-neutral (decided).** Ludwright runs in any coding agent: Claude Code, Codex, Cursor, Antigravity, Gemini CLI and others. The core is command-line scripts plus an optional MCP server. Instructions live in one AGENTS.md and SKILL.md files in `.agents/skills/` (the Agent Skills standard). Thin adapters cover the exceptions: a CLAUDE.md that imports AGENTS.md, and a Claude Code plugin. Every gate (tests, verdicts, approval, deploy) lives in GitHub CI, not in the agent, so a game built with any agent gets the same protection.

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
| 11 | Production | Environment kits and scene assembly | Art | Palette and size lint; tile edges line up | The world look |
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

**Environment kits and scene assembly (step 11).** The pipeline generates a kit for each area, not finished scenes: about 40 to 80 reusable pieces (trees, rocks, huts, vines, fog cards, light rays) in one palette, each on its own transparent background. Scenes are then assembled in Godot by placing, scaling, flipping and tinting kit pieces across 10 or more depth layers, the way Ori and Hollow Knight build theirs. Light, fog and particles make each arrangement look unique. CI checks palette, size, edge cleanliness and that platforms which look walkable have matching collision.

**Creatures and bosses.** Bosses default to 2D cut-out rigs, each needing its own rig (a crane, a python or a whirlwind isn’t humanoid) and about 6 to 10 animations: idle, attacks, hurt, defeat. 3D bosses are an option under the Dimension choice.

**Batch approvals.** You approve art in batches so you never become the bottleneck: first the golden set, then one sample scene per kit, then only the exceptions CI flags. Every other piece is held to the approved standard automatically.

**Asset factory.** Art is produced by an automated factory: the agent writes specs and prompts, scripts do the work, CI checks the results, and you approve batches.

**Where assets live.** A Google Drive folder per game is the working area: source files (Photoshop, Blender, Aseprite), generation batches, rejected variants and references, kept out of the game’s repo. Batches are reviewed on a contact sheet page (below, "How the factory runs"). The game’s repo holds only the approved assets the game ships, so every build traces to one commit and can be rebuilt. A factory step copies an approved batch from Drive into the repo, CI checks it against the style guide, and the merge approves it. A game whose assets outgrow plain git can use Git LFS.

- **Pluggable generators:** image tools, 3D tools (Tripo, Meshy, Rodin, Hunyuan), asset packs or an artist’s upload all feed the same pipeline, so better tools can be swapped in.
- **2D kits:** spec list → generate on a solid key colour (magenta) → automatic cut-out and clean-up → snap to palette → seamless loop for tiling pieces → normal maps for 2D lighting → style score against the golden set → contact sheet → batch approval → Godot import.
- **2D characters:** reference sheet → rig parts sheet → automatic split into parts → agent proposes joints, factory renders test poses to verify them → Godot skeleton scene with standard animations → feel checks.
- **3D characters (Dimension option):** generated model with a rig preset → headless Blender for clean-up, triangle budget, rig check and glTF export (exports via Blender’s command line, one model at a time) → Godot import test.

The Kris exploration (December 2026) is the reference: cut-out, rig, run cycle and parallax were all produced by scripts from AI images.

**How the factory runs (every game).** Part 6 builds it.

- **From the agent's session, through APIs; never in CI.** Factory scripts call image and 3D generators directly (for example Gemini's image models), so the developer never leaves the chat or opens another app. CI only checks what ships: generation costs money and gives different results each time, so it would make every push cost money and every build unrepeatable, and CI would need the generators' keys.
- **Keys** live in the session's environment, as a saved secret or an environment variable, never in code or chat, like the butler key.
- **Spec, generate, review, ship.** The agent writes each asset's spec and prompt as small text files in the game's repo, so any asset can be made again. Drafts, batches, rejected variants and source files go to the game's Drive folder. Each batch gets a contact sheet: a page on the game's Pages site, like the evaluator, linked from the handover card, with a note that opens a prefilled issue for changes. A factory step copies the batch the developer approves into the repo, and the merge is the approval.
- **Two-speed generation, pinned.** Cheap, fast models make drafts and silhouette options; the high-quality model makes final sheets. Every asset records the model and version it came from (rule 7).
- **Golden set on every request.** The approved golden-set images and the palette live in the game's repo and go with every generation as references, so new art matches the established style.
- **Agent pre-screen.** The agent views every generated image and regenerates obvious failures (merged parts, wrong angle, off-palette) before CI or the developer sees them, and logs what it rejected.
- **Cost tracking.** Every generation adds its cost to a ledger in the game's repo. ludwright.json holds the developer's budget cap; at the cap the factory stops and asks before spending more. The handover card shows the running total for the asset, the batch and the game.
- **Provenance.** Every shipped file has a row in assets.csv: source, generator and model, spec, cost and licence. CI fails a file without one.
- **Characters:** you describe the character in chat → the agent writes the asset spec → three silhouette options → you pick one → reference sheet and rig parts sheet → automatic cut-out, split, proposed joints, test poses → Godot skeleton scene with standard animations → handover clip.
- **Backgrounds:** kit pieces are generated in sheets of 6 to 12 on magenta and split automatically. A few hero backdrops cover far layers and key moments. Normal maps are generated for every piece.
- **Scene assembly is code, not image generation.** The agent writes a layout plan (platform path, then pieces per depth band, with rules for variety, readability and density). A script places the pieces and builds the parallax layers. The agent screenshots the result, reviews it and adjusts.
- **Effects come from the engine, not images.** Fog, mist, light rays, particles and water are Godot particles and shaders.
- **Feel checks are Godot tests in CI**, reading only the state file like every other test, and shown in the evaluator (below, "Movement and animation feel").
- **Blender and its MCP connector** belong to the 3D part (Part 9). Blender's MCP connector is useful for exploring or fixing a model by hand; anything that works becomes a headless script in the factory, so it can be repeated and tested.
- **Handoffs when Part 6 starts:** a Google service account that the developer shares each game's Drive folder with, its key saved as a secret in the session's environment through the secure form; a budget cap; and the Kris repo, which only a person can create.

**Movement and animation feel (every game).** Correct animation can still feel lifeless, so these rules and checks apply to every character, whatever the art style:

- Speed, acceleration, deceleration and jump curves live in the tweak panel’s data files. A test checks speed ramps up instead of jumping to full in one frame.
- Every change between animation states has a blend time. CI fails any bone that rotates more than a set amount in one frame, which catches snapping.
- Loose parts (hair, cloth, tails) use spring bones for follow-through.
- Key poses are eased, never linear. Jumps and attacks get anticipation frames.
- While a foot touches the ground, it moves backwards at the ground’s speed within a small tolerance, so feet don’t slide.
- The game holds 60 fps on its target device.
- The handover card includes a 60 fps clip of each new animation, so you can judge the feel on your phone.

**Visuals are swappable (every game).** Gameplay (movement, state machine, collision shapes) is kept separate from the visual that shows it. Visuals use standard animation names such as idle, run, jump and attack. So a cut-out rig can later be replaced by frame-by-frame art or a 3D model shown through a viewport, without changing how the game plays. Gameplay tests read only the state file, so every one of them must still pass after a visual swap.

## Developer choices

Ludwright is a general process, not a recipe for one game. A few rules are always on, and everything else is a choice each developer makes for their game in steps 1 to 3. The choices are saved in one project config file, and each one switches on only its own steps, skills and CI checks.

**Always on, for every game:** the delivery loop (branch, dev build, approval, prod), progress kept in files, handoffs for whatever the agent can’t do from chat, tests that read only the state file, the four verdicts, licence rows for every asset, the movement and animation feel checks, and swappable visuals.

| Choice | Options | Default | What it switches on |
| --- | --- | --- | --- |
| Dimension | 2D · 2D world with 3D characters (2.5D) · full 3D | 2D | 3D models, rigging, GPU test runs, desktop builds |
| Art source | AI generation · human artist · asset packs · a mix | AI plus packs | Golden-set approval always; artist hand-off steps if an artist is involved |
| Animation | Cut-out rig · frame-by-frame · 3D skeletal | Cut-out rig | Rig parts sheet and joint setup, frame consistency checks, or 3D rig checks |
| Lighting | Flat · 2D lights with normal maps · 3D lit | 2D lights | Normal map generation and lighting checks |
| Platform | Web, playable on phones · desktop download | Web | Desktop builds switch the review to 60 fps clips plus a downloadable build |
| Rigor | Light · standard · heavy | Light | Extra design documents and reviews at higher settings |
| Mode | Build it for me · teach me | Build it for me | Teaching mode in step 7: the learner writes the code and the agent sets tasks and hints |
| Team | Solo · team with roles | Solo | Role owners per step and the contribution ledger |
| Guidance | Explain every block · brief | Explain every block | Brief mode, for developers who know the blocks: shorter explanations, the same gates and handoffs |

A developer can change a choice later. Swappable visuals mean moving from a cut-out rig to 3D characters replaces visuals stage by stage, without rebuilding the gameplay.

**Scope: single-player only (decided).** Multiplayer, whether co-op, online or asymmetric, is out of scope until the single-player process is proven end to end.

**Testing ground:** a 2D side-scroller about child Kris facing a new demon from the stories at each stage, in a repo of its own. It uses the defaults (2D, AI art, cut-out rig, 2D lights, web), and later tries 3D characters for one boss to prove the 2.5D option.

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
| A scripted run plus a few AI playthroughs that play from screenshots | DeviLudo | Part 7 (the full benchmark) onwards, after the scripted runs are solid |
| Four verdicts: PASS, FAIL (back to development), REPLAN (the test was wrong), BLOCKED (infrastructure) | DeviLudo | Test runner output and the benchmark |
| An asset only counts when it’s visible on screen at its checkpoint, not just referenced in code | DeviLudo | CI for steps 9 to 13 |
| Visual review rejects stock engine buttons, blank panels and internal IDs leaking onto the screen | DeviLudo | Human checklist on the dev build |
| Role permissions: the test agent can read code but never edit it | DeviLudo | Agent setup in Part 5 |
| Store page built only from real gameplay screenshots and claims backed by passing tests | DeviLudo | Step 21 |

**What neither of them solves:** branches with separate dev and prod builds, web and itch.io releases, teaching mode, and a cross-tool benchmark. DeviLudo also needs an Apple Silicon Mac with about 140 GB free and ships only to Steam. Claude Code Game Studios hasn’t yet tested its Godot route. Those gaps remain ours.

**Reuse policy.** Proven MIT-licensed skills are adopted as modules, never a whole framework. Each one is copied in with credit and its licence notice, placed at the step where it fits, and wrapped in Ludwright’s gates. It is kept only if it passes our hidden tests. From Claude Code Game Studios that means the brief and prototype skills (steps 1 to 8), the art bible, asset spec and asset audit (steps 9 to 15), the tweak panel (step 17) and seeded replays (CI). Its agent hierarchy is not adopted. Elastic-licensed projects such as DeviLudo contribute ideas only. Timing: its skills are brought in during Part 5, and Part 7 runs Claude Code Game Studios unchanged as a baseline (moved from Part 4, whose tasks plain Claude Code already passes in full). That way WrightBench shows what Ludwright’s process adds on top of the same skills.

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

**Interface contract.** Every task prompt requires the game to publish a small state file while it runs: which screen it’s on, whether a session is active, whether input is enabled, its progress values and its control IDs. Hidden tests read only that file and drive the game through real input, checking the START, READY, PROGRESS and COMPLETION points. So no system fails for naming a node differently, and none can pass by using a cheat. Version 1, built in Part 2, is in `contract/CONTRACT.md`. Version 2 adds each character’s current animation, which T6, the step 10 check and swappable visuals need.

**Scores**

| Score | How it’s measured |
| --- | --- |
| Functional pass rate | Hidden tests passed out of total |
| Clean boot | Errors and warnings in Godot’s log on first run |
| No regressions | In T4 and T5, earlier tests still passing |
| Human help needed | Times a person had to step in before tests went green |
| Cost and time | Tokens and minutes per task, from the session's transcript |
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

**Harness.** Each task folder holds the prompt, the hidden tests and a reference solution. The bench makes a fresh starter folder with only the prompt and the state contract. Harsh runs the system on it by hand, in a fresh Claude Code on his subscription in a user area of its own that can't see the task repo, then hands back the folder and the session's transcript. The bench runs the hidden tests on it, headless and in a browser, and appends one line of results to a log file. Each system runs every task 3 times to show how much results vary. The same model is used wherever a system allows it.

## Build plan

The build runs in parts. Parts 1 to 8 are 2D only; 3D is added in Part 9, once the 2D pipeline is proven end to end. Each part stops for you to check it against written acceptance criteria, and the harness and tests come before any agent work. The parts, what each builds, its done-when criteria and its status are in PLAN.md.

## Part 1 review checklist

Tick these off, or comment on the ones you’d change. Part 2 starts once they’re settled. Harsh ticked them all on 2026-12-20, at Part 2’s gate.

- [x] The eight rules are the right guardrails
- [x] The six stages and their gates make sense
- [x] The task ladder (T1 to T6) is the right difficulty spread
- [x] The interface contract is a fair rule for the hidden tests
- [x] The list of systems to test is complete
- [x] Part 2’s scope and done-when criteria (PLAN.md) are clear

## Open decisions

- **Who’s the learner?** Decided: teenage beginners first, advanced developers too. Task sizes, starting with T1, and the teaching tone in Part 8 are set for teens.
- **2D only to start?** Decided: 2D for Parts 1 to 8, 3D in Part 9 (Part 8 until the production pipeline got Part 6). Godot is strongest in 2D, and 2D tests are cheaper and more reliable. 3D needs a modelling pipeline and GPU rendering for screenshots.
- **Budget per benchmark round.** Decided: no API key and no pay-per-run cost. Every Claude Code system runs on Harsh's Claude subscription, each run in a fresh instance in a user area of its own, so runs are capped by time, not money, and cost is scored as tokens and minutes from each session's transcript.
- **Where runs happen.** Decided for Part 4, and kept for later runs: on Harsh's machine, in a fresh, isolated user area per run, by hand; this workspace makes the starter folders and scores what comes back. Summer Engine and anything that needs a live editor window may have to run on your own machine.
- **Open source or not.** Decided: the Ludwright repo is public, because Pages needs it on a free plan, and MIT-licensed (LICENSE), the same as Claude Code Game Studios. The benchmark should still be built on your own time and equipment, kept apart from Ocado work.
- **Where the production pipeline goes.** Decided: a new Part 6, before the full benchmark, so the whole process runs end to end, and Ludwright is scored with it, before systems are compared (T6 is an animation task). It builds the asset factory, the feel checks and the Kris testing ground; "How the factory runs", under "Art pipeline", says how. The full benchmark, teaching mode and the 3D level become Parts 7, 8 and 9.
- **Which agent Ludwright is benchmarked in.** Decided: Claude Code, with the same model as the baseline. Other agents can be extra rows later.
- **Where WrightBench’s tasks live.** Decided: in a private repo of their own. Each task folder holds a reference game and hidden tests; in the public Ludwright repo the tests wouldn’t be hidden (a system under test could read them, and they could leak into future models’ training data), and the reference games are games, which don’t belong in the Ludwright repo. The Ludwright repo keeps only the harness. Part 3 creates the repo, and Ludwright’s CI reads it with a read-only token.
