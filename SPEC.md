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
4. **One change per pass.** Each pass adds one mechanic, comes with its own test, and must keep every earlier test passing. A step, which the person plays and approves, is a milestone: a few passes that together make something new to play.
5. **State lives in files.** Each stage reads and writes named files (design doc, test scripts, results). Nothing important exists only in a chat.
6. **A test must fail first.** A new test is shown failing on a broken or missing feature before it’s trusted, so a test that always passes gets caught.
7. **Pinned versions.** Godot 4.8, plus the model and tool versions, are recorded with every run so results can be repeated.
8. **Written gates.** Every part ends with acceptance criteria you check. “Looks fine” doesn’t move it forward.

## The process, end to end

A game moves through seven stages. Each stage ends with a running build, an automatic check and a human gate. Stage 4 repeats once for every milestone of the brief. Stage 7 starts at a game's first public release (a demo counts) and runs as long as people play it. A person new to Ludwright goes through onboarding (stage 0) once, before their first game.

```mermaid
flowchart LR
  B[1 Brief] --> T[2 Tests first] --> S[3 Walking skeleton] --> F[4 Feature loop]
  F -->|next mechanic| F
  F --> P[5 Feel and content] --> R[6 Release]
  R --> L[7 Live]
  L -->|next fix| L
```

Stages 1 to 3 run once. Stage 4 runs once for every milestone, a commit per mechanic, until all the tests in the design pass.

| Stage | Reads | Writes | Automatic check | Human check |
| --- | --- | --- | --- | --- |
| 1 Brief | The idea, in plain words | design.md: core loop, the world in grey boxes and its camera, controls, win and lose, list of mechanics in milestones | Every mechanic has an observable check written next to it | Approve the design |
| 1 Style guide | design.md, the person's words about the look, and any pictures of their own | style-guide.md: one look, the palette file, the character's height in pixels, outline rules and 5 to 10 references | Every section there; the palette valid, without the key colour; every colour named in the palette; each reference's picture licensed to publish, or a link | Approve the look on the mood board |
| 2 Tests first | design.md | tests/: one headless test script per mechanic | Tests run, and fail because the feature is missing | Tests match the design |
| 3 Walking skeleton | design.md, tests/ | Godot project, main scene, the world in grey boxes and its camera, player, one input | Boots headless with 0 errors; skeleton tests pass | Play it for 30 seconds |
| 4 Feature loop | The next milestone's failing tests | For each, the smallest code change for its mechanic, a commit each | Each test passes; all earlier tests still pass; no new errors or warnings; one milestone a branch | Play the milestone; at the last, someone new plays it too |
| 5 Feel and content | Working game | The first character and kit, then a vertical slice, then the rest: sprites, animation, levels, save, settings, sound and tuning values | All tests still pass | The slice, then notes from people new to the game |
| 6 Release | Finished game | Web export, credits, age rating and privacy page | Export runs; the test suite passes on the exported build | Someone else plays it |
| 7 Live | The released build's crash reports, errors, analytics, feedback and reviews, collected only with the player's consent | Issues, tests that reproduce each bug, fixes, patches | Each fix: a test that reproduced the bug failed first; every check green; a staged rollout; automatic rollback if crashes rise | Approve each fix by merging; read the weekly report |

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

**Hosting (decided).** Ludwright’s code lives in a personal GitHub repo, kept separate from Ocado, and each game lives in a repo of its own. GitHub Actions runs Godot headless for CI in each of them, and every game repo reuses Ludwright’s checks and deploys at a pinned version. Each feature branch’s dev build goes to its repo’s GitHub Pages: built-in, with no extra keys. A merge to a game’s main pushes its prod build to its itch.io page with butler, its upload tool, using an API key stored as a GitHub secret in that game’s repo. Checked in Part 2: Godot’s simpler single-threaded web export runs on GitHub Pages with no special browser settings, on a desktop and on a phone. Pages on a free GitHub plan needs a public repo, so dev builds are public. A game whose person keeps its repo private (on GitHub Pro, so main can still be protected) publishes nothing to Pages, which would be public all the same: each run, with its dev build, goes to a restricted itch.io page of its own instead, which holds the newest run (decided 2026-12-24).

**Agent-neutral (decided).** Ludwright runs in any coding agent: Claude Code, Codex, Cursor, Antigravity, Gemini CLI and others. The core is command-line scripts plus an optional MCP server. Instructions live in one AGENTS.md and SKILL.md files in `.agents/skills/` (the Agent Skills standard). Thin adapters cover the exceptions: a CLAUDE.md that imports AGENTS.md, and a Claude Code plugin. Every gate (tests, verdicts, approval, deploy) lives in GitHub CI, not in the agent, so a game built with any agent gets the same protection.

## Full chronology, concept to launch

A game goes through 28 steps in five phases. Each step goes once through the delivery loop above. Art only starts after step 8 confirms the game is fun with grey boxes, and the rest of the art waits for the vertical slice (step 12), one short stretch of the game at the quality it will ship, which proves the whole pipeline once before it runs many times. Two freezes hold the scope: after alpha (step 19) no new feature comes in without a cut, and after beta (step 22) no new content does. At alpha and at beta someone who hasn't played the game before plays it, because the person making a game can't see it fresh.

| # | Phase | Step | Area | Automatic checks (CI) | You approve on the dev build |
| --- | --- | --- | --- | --- | --- |
| 1 | Concept | Pitch in one paragraph | Design | File exists, fits the template | The idea |
| 2 | Concept | Core loop, the world in grey boxes and its camera, controls, win and lose, milestones | Design | Every mechanic has a check written next to it | design.md |
| 3 | Concept | Style guide: look, palette, size, references | Art | Palette file valid; references licensed | Mood board page |
| 4 | Concept | Scope cut: must-have list | Production | Feature count under the cap | The list |
| 5 | Prototype | Tests for every mechanic | QA | Tests run and fail for the right reason | Tests match the design |
| 6 | Prototype | Walking skeleton, in the grey-box world | Code | Boots headless, 0 errors | Runs in the browser |
| 7 | Prototype | Mechanics, a milestone a step, one per pass | Code | Each test passes; all earlier tests pass | Play the milestone |
| 8 | Prototype | Fun gate | Design | All mechanic tests green | Is it fun with boxes, for you and for someone new? If not, back to step 2 |
| 9 | Production | Character design sheet | Art | Sizes and palette match the style guide | The look |
| 10 | Production | Character animation states | Animation | The right state plays for each input | Movement feels right |
| 11 | Production | Environment kits and scene assembly | Art | Palette and size lint; tile edges line up | The world look |
| 12 | Production | Vertical slice | All | Its scripted run finishes; every asset in it is visible at its checkpoint; the frame rate stays above target | Is this the game, at the quality it will ship? |
| 13 | Production | Levels, from the grey boxes | Level design | Every level can be finished by a scripted run; the first level asks for each control before any challenge needs it | Difficulty curve; someone new gets through the first level without help |
| 14 | Production | Save and progression | Code | Progress survives a restart; old saves still load and a corrupt one is refused cleanly (Testing at scale) | Progress carries between sessions |
| 15 | Production | UI, HUD, menus | UI | Every screen reachable; no dead buttons; pause, restart and quit work from play | Readability |
| 16 | Production | Settings and accessibility | UI | Volume, remapped controls and the other settings persist; the palette passes a colour-blind check; text is at least the minimum size | Readable, and playable your way |
| 17 | Production | Sound effects, then music | Audio | Every event has a sound; volume limits; licences | Mix |
| 18 | Production | Text and story, if any | Writing | No missing text keys | Tone |
| 19 | Production | Alpha: feature freeze | Production | Every must-have of step 4 has its tests green; the cut list proposes cuts, a polish list and a release date | The cut list; someone new plays the whole game |
| 20 | Polish | Effects and feel | Art and code | Frame rate stays above target | Feel |
| 21 | Polish | Balancing and tuning | Design | Scripted runs finish within target times | Difficulty |
| 22 | Polish | Beta: content freeze, full test pass and bug fixing | QA | Whole suite green; 0 errors in the log; soak bots and the device matrix pass (Testing at scale) | Bug list closed; someone new plays it again |
| 23 | Polish | Performance | Code | Load time and memory under budget | Runs on a low-end laptop |
| 24 | Launch | Export builds | Release | Web and desktop builds pass the suite | Install and play |
| 25 | Launch | Credits, age rating and privacy | Release | The credits screen lists every asset and module whose licence asks for credit; the privacy page matches what the build sends | The store's age rating and the privacy page, as handoffs |
| 26 | Launch | Store page, screenshots, trailer | Marketing (growth track G3) | Image sizes meet store rules | The page |
| 27 | Launch | Release and collect feedback | Release | Prod build matches the last approved merge; crash reports and analytics arrive from the build | Go live; stage 7 starts |
| 28 | Launch | Patches | All | Stage 7's loop: a test that reproduces the bug fails first; staged rollout; rollback if crashes rise | Each fix |

The growth track (Launch and marketing) runs alongside from step 9, testing at scale from step 21, and stage 7 from the first public release.

## Live ops (stage 7)

Stage 7 watches a released game, finds what breaks for players, reproduces each problem as a failing test, fixes it on a branch, and ships the fix through a staged rollout with automatic rollback. It's the same gap as dashboards built without production telemetry: building is easy now, keeping it working is not.

**Signals.** Every player build reports, tagged with its commit, and only after the player agrees:

| Signal | What it carries | Likely module (scout/2026-12-21.md) |
| --- | --- | --- |
| Crash reports and errors | Stack trace, commit, device, the published state at the time | Sentry's Godot SDK, after a spike |
| Session health | Frame time, load time, memory, session length | The analytics module |
| Progress analytics | Where players quit, die or get stuck, from the published state's progress values | Talo, self-hosted, after a spike |
| Feedback | A short form from an in-game link, with the build and the player's position | Talo's feedback, or a form |
| Reviews and posts | Steam reviews and discussions, itch.io comments | Read within each platform's terms |

**The loop.** Detect (a report arrives with its commit and state); triage (group duplicates, rank by players hit); reproduce (a bot script through the published state that fails; if it can't be reproduced, the person is told, never guessed at); fix (on a branch, every check green); approve (the person plays the dev build and merges); staged rollout (a beta channel first: Steam's beta branches, or a separate itch.io channel); watch (crash rate against the previous build); release to all, or roll back automatically and alert.

**Levels.** L1 Watch: signals collected, grouped and summarised; the person fixes. L2 Reproduce: the agent turns top issues into failing tests. L3 Fix: the agent writes fixes and the person approves each. L4 Self-healing: low-risk fix classes merge, roll out and roll back on their own, once their record earns it; any rollback or regression sends that class back to L3. Saves, progression, purchases, player data and anything legal stay at L3. Thresholds are set from real numbers when L1 runs.

**Guardrails.** No fix without a failing test first. Every check stays on. Every release is staged. Rollback is automatic. Agent runs count against the cost cap. Every signal, test, fix, rollout and rollback is recorded and linked from the evaluator.

**Privacy.** Nothing is collected until the player agrees; no personal data; a page linked from the game says what is collected and why; nothing is collected in a build meant for children unless the platform's rules for children's data are met.

## Testing at scale

Hidden tests prove each mechanic works. Testing at scale, before release, finds what only shows up over hours of play and across devices:

| Layer | What it does | Where it runs |
| --- | --- | --- |
| Soak bots | Bots play through the published state for hours, with scripted routes and random input, and fail on a crash, a stuck state (no progress for a set time), a memory climb or frame-time spikes | A nightly job within the runner's time limit, and before each demo |
| Input fuzzing | Key mashing, pausing mid-action, quitting during saves, window resizes | The same job |
| Save checks | Old saves still load after each change; a corrupt save is refused cleanly | Every push |
| Device matrix | Web builds in Chromium, Firefox and WebKit, on desktop and emulated phones; desktop builds on Windows and Linux runners; a phone handoff for real frame rate | Before each demo |
| Public playtests | Steam Playtest and the demo, as tests at scale | Releases |

## Launch and marketing

Ludwright automates the work around marketing so a solo developer can keep it up while building. The relationship side stays human: the developer approves the exact text of every post and reads, edits and sends every message to a person, because audiences and creators can tell when they're talking to automation, and mass outreach is spam.

**Growth track.** It runs alongside the chronology from step 9, not at launch, because wishlists take months to build.

| # | Starts at | What happens | Automated | The developer |
| --- | --- | --- | --- | --- |
| G1 | Step 9 | Hook test: short clips posted early to see what people respond to | Clips and GIFs cut from each merged step's CI recordings; post drafts per platform | Picks and posts them; reads the replies |
| G2 | Step 9 | Devlog | Drafts from PROGRESS.md and the step's clips | Edits and posts |
| G3 | Step 11 | Steam page as "coming soon" | Capsules at Steam's current sizes, looked up when made; screenshots; a short trailer from real footage only; description; tags; the AI disclosure from assets.csv | Approves the page; Steamworks setup, fee and tax forms are handoffs |
| G4 | Step 11 | Calendar | Steam festivals, game jams and showcases, dates looked up when made | Chooses which to enter |
| G5 | Step 13 | Creator and press list | YouTube and Twitch creators who covered similar games, through their official APIs, each with its source and public contact route, kept in a git-ignored private folder | Approves the list |
| G6 | Step 21 | Demo | A demo build, through testing at scale first | Approves and releases it |
| G7 | Step 21 | Outreach | One personal draft per approved creator, press contact or publisher, never sent by the skill; one follow-up at most, after 10 days | Reads, edits and sends each one |
| G8 | Step 21 on | Tracking | Wishlists from Steamworks' wishlist reporting API, views and clicks per post | Reads it; decides what to do more of |
| G9 | Step 27 | Launch | Launch-day posts, the press kit, patch notes from each merged fix | Presses release |

**Never.** Send a message to a person or post without the developer's approval of that exact text; collect contact details in bulk; buy followers, reviews or wishlists; write fake reviews or post as anyone else; break a platform's terms. Where a platform has no posting API its terms allow, the skill hands over drafts to copy.

## Art pipeline

Art is locked to a style guide before anything is drawn. Characters are animated frame by frame: key poses from an image model, the in-betweens from a video model, and scripts doing the rest (below, "Key poses and in-betweens"). The character holds because every pose is made against one reference sheet and every clip starts and ends on approved key poses. The engine checks what’s measurable, and you judge the look on the dev build.

**Style guide (step 3).** One look (for example, 32 px pixel art or flat vector), a fixed palette file, character height in pixels (with the hero's real height when the world holds real things, so every prop and layer can be sized against it), outline rules and 5 to 10 references. Every later asset is checked against it. The style guide skill writes it right after the brief, as the rest of stage 1: style-guide.md at the game repo's root, the palette in `style/palette.gpl` (a GIMP palette, which Aseprite, Krita, GIMP and Lospec read; never #FF00FF, the key colour), and the references' pictures in `style/references/`, outside the Godot project. The game's repo is public, so a picture goes in it only when it's the person's own work, drawn or made with an AI tool, or under CC0, CC BY or CC BY-SA, or in the public domain; anything else stays a link. CI runs its check (`stages.py style-guide`), and the evaluator shows the guide on every run as a mood board: the palette's swatches, the look, height and outline, and each reference with what to take from it. The person approves the look there, by merging the step.

**Character build (steps 9 and 10)**

1. Brief: role, personality, and three silhouette options. You pick one.
2. Reference sheet: side, front and back views in one resting pose, colours from the palette, and one feature that is the same in every pose (a belt, an anklet) for scripts to measure.
3. Key poses, one per image, against the reference sheet: idle, run contacts, jump's take-off, rise, peak, fall and landing, each attack's wind-up, strike and recovery, hurt, and defeat. A turnaround prompt for back views and turns.
4. In-betweens: a video clip from one key pose to the next, cut into frames, checked and timed.
5. Godot: the frames in an AnimatedSprite2D's SpriteFrames, one animation per state, with standard names: idle, run, jump, fall, attack, hurt, die.
6. Wire the states to movement with Godot's state machine. A test checks, for example, that holding right plays run and leaving the ground plays jump.

A cut-out rig (parts on bones) is the alternative under the Animation choice: for a style that suits it, or a boss whose clips won't hold.

**Pre-rendered 3D**, the third option under the Animation choice, is how the first Ori made its characters: each character is a rigged 3D model, posed and animated in Blender, and rendered into frames from the game's one camera angle. The game stays 2D: the frames go into SpriteFrames with the standard names, like any other frames, so nothing in the gameplay, the tests or a phone's load changes. It suits a character with many moves: a new move is a new pose of the same body, rendered, instead of a new drawing that has to stay on model. What it costs is a model and a rig that hold up (hair, cloth and hands are the hard parts), and a render look that matches the painted world (the camera angle, light, outline and palette are fixed in the style guide and checked like any frame).

**Where art comes from**

- A human artist in the team version
- AI image generation, made against the reference sheet
- Free CC0 packs such as Kenney’s

Every file gets a row in assets.csv with its source and licence. CI fails any asset that has no row.

**Environment kits and scene assembly (step 11).** Each area gets a target painting, layers and a kit, not finished scenes. The target painting, one image of the area approved like the golden set and kept with the style guide's references, sets the look every other piece is checked against. Layers are wide strips, one distance each (the sky, far hills, a far bank or a row of huts, water, the ground the hero walks), from the image model, or from the video model as a sideways pan that a script lines up into one strip far wider than a frame. The kit is 40 to 80 reusable pieces (trees, rocks, huts, vines, fog cards, light rays) in the palette, each on its own transparent background; a living piece (a swaying tree, a lamp's flame) is a loop of frames cut from a clip. Scenes are then assembled in Godot by placing, scaling, flipping and tinting cards and pieces by depth, the way Ori and Hollow Knight build theirs (below, "Scenes by depth"). Light, fog and particles make each arrangement look unique. CI checks palette, size and edge cleanliness, and that what the player sees is what they hit: every platform that looks walkable, and every character, hazard and pickup, has a collision shape within a tolerance of its drawn outline, kept in ludwright.json. Boat Cat's rocks showed why: a hit area narrower than the drawing let grazes through, and its tests, reading the same numbers, couldn't tell.

**Creatures and bosses.** The same method: a reference sheet, then about 6 to 10 animations (idle, a warning before each attack, the attacks, hurt, defeat), each from key poses and clips. A crane, a python or a whirlwind isn't humanoid, so each needs its own key poses, but no rig. A boss whose clips won't hold can fall back to a cut-out rig or be pre-rendered from a 3D model; 3D bosses are an option under the Dimension choice.

**Batch approvals.** You approve art in batches so you never become the bottleneck: first the golden set, then one sample scene per kit, then only the exceptions CI flags. Every other piece is held to the approved standard automatically.

**Asset factory.** Art is produced by an automated factory: the agent writes specs and prompts, scripts do the work, CI checks the results, and you approve batches.

**Where assets live.** A Google Drive folder per game is the working area: source files (Photoshop, Blender, Aseprite), generation batches and rejected variants, kept out of the game’s repo. The style guide's references stay with the repo, as pictures it may publish or as links (above). Batches are reviewed on a contact sheet page (below, "How the factory runs"). The game’s repo holds only the approved assets the game ships, so every build traces to one commit and can be rebuilt. A factory step copies an approved batch from Drive into the repo, CI checks it against the style guide, and the merge approves it. A game whose assets outgrow plain git can use Git LFS.

- **Pluggable generators:** image tools, video tools that animate from a first and last frame (Gemini Omni Flash first), 3D tools (Tripo, Meshy, Rodin, Hunyuan), asset packs or an artist’s upload all feed the same pipeline, so better tools can be swapped in.
- **2D kits:** spec list → generate on a solid key colour (magenta) → automatic cut-out in reading order, edges despilled → snap to palette → seamless loop for tiling pieces → living pieces cut from a stabilised clip → normal maps for 2D lighting → style score against the golden set → contact sheet → batch approval → Godot import.
- **2D scenes:** target painting → layers, one distance each (stitched from a pan, or carved from the painting when a layer won't come) → kit and living pieces → the scene file (cards by distance and where each meets its neighbour, props on the card each stands on) → script checks at two camera positions → the agent's review against the target painting → preview → Godot, a Parallax2D per card.
- **2D characters:** reference sheet → key poses, one per image, in one view → key frames by script (16:9, one scale from the head, feet on one ground line, hips on one spot) → a clip between each pair → frames keyed (shadow and dust handled), cleaned and put on one canvas by script → joins found by script → script checks → the agent's review → timing in the move lab → the moves as data → SpriteFrames → feel checks.
- **Pre-rendered 3D characters (Animation option):** reference sheet → a model, generated from it (Meshy, Tripo and others), modelled in Blender, or an artist's upload → headless Blender for clean-up and the rig → each move posed and keyed, then rendered at the style guide's camera angle, light and outline on a transparent background, one scale for every move → the 2D frame checks and SpriteFrames, as for drawn frames. Blender's scripts keep the camera, light and scale the same in every render, so a move added later matches the rest.
- **3D characters (Dimension option):** generated model with a rig preset → headless Blender for clean-up, triangle budget, rig check and glTF export (exports via Blender’s command line, one model at a time) → Godot import test.

Three Kris tests are the reference: the first (December 2026) produced a cut-out, rig, run cycle and parallax by scripts from AI images; the second (22 December) animated Kris and the boss Bakasura from AI key poses and video in-betweens, and replaced the rig as the default (`spikes/ai-animation/`); the third (the same evening) built the Yamuna riverbank and Gokul village from layers, kits and living props placed by depth (`spikes/scenery/`).

**Key poses and in-betweens (the method).** Tested on 22 December 2026, and on a hero's whole set of moves on 23 December (`spikes/ai-animation/`, with its prompts and numbers; what the tests taught is in its LESSONS.md).

- **Key poses** come from the image model, one pose per image, on flat magenta #FF00FF, with the reference sheet attached. A sheet of many poses repeats frames. Back views and turns come from a turnaround prompt. Prompts say where each limb and the prop are, and which hand holds the prop; never "halfway between", which copies a key pose. Every move of a character is drawn in one view, the style guide's (side-on or three-quarter), named in every prompt: a move in another view can't join the rest without a jump.
- **Key frames are made by a script, not by hand.** Every key pose goes on a 16:9 magenta canvas at one scale, set from the head (a running pose is shorter than a standing one), with its lowest point on one ground line, its hips on one spot and room around the character. Video clips from these line up; clips from images framed differently put the character at different sizes. A pose the video model invents in a clip, such as the other foot's landing in a run, can become a key frame for later clips.
- **Clips** come from the video model, first and last frame, 16:9, with a locked camera, a background that stays one colour, the feet planted and the whole character inside the frame. The model fills its 8 seconds, adds a shadow, zooms and kicks up dust even when told not to, and acts: stops and turns come back as slow performances with the arms thrown out, and a half-circle turn often turns back. So prompts ask for quick, natural moves with the arms close and say where a turn ends, and the cut takes from each clip only what it needs.
- **Cutting is a script.** It keys each frame out from its own border colour (the shade drifts), treats the background seen through a dark outline's soft edge as partly transparent and the model's shadow as background, takes the key colour out of edges, glows and anything plainly key-coloured, recolours dust, crops, scales the clip so the character matches its key pose, anchors every frame at the foot spot (the camera is locked), and writes WebP at drawing size. A clip that continues another is matched at the pose they share. Every take is zoomed and placed differently, so each clip is put on one canvas by matching the face at several sizes, and held frames inside a move are squeezed out.
- **Moves are data, joined by script.** A character's moves are a graph: standing (a loop), start, run (a loop), stop and turn, then jump, attack and the rest; running the other way is the frames mirrored. Each move is its frames, where it enters a loop (after one loop frame, at one of its own), where it leaves (into a loop, the mirrored loop, or a cross-fade into standing) and its speed on each frame. A script finds each hand-over, the pair of frames with the smallest change among the move's last frames before it leaves the run, judges it against the loop's own changes from frame to frame, nudges the move to meet the loop at both ends and spreads the nudge across it. Still poses from different takes are cross-faded for a fraction of a second. Everyday stops and turns are quick (a few slowing steps; a pivot); a big skid is a variant for special moments.
- **Script checks** fail a frame cut off at the clip's edge, a size jump where clips join, two frames the same, and feet off the ground line by more than a share of the height, and a join that changes more than the run's largest step; and flag a size spread across a move, and a take whose proportions drift from the reference sheet, for the agent to judge.
- **The agent's review**, from the contact sheet, against a checklist: the prop in one hand, the face the same after a turn, the arm and leg on each side swinging opposite ways, every move in the character's view, the pose reading as its move, no limb appearing or vanishing, anticipation before a strike, a hold on impact, recovery after. It picks the frames and their timing from defaults per kind of move, and logs why.
- **Retries.** A failed check or review regenerates that key pose or clip, with the reason in the prompt, up to five times; then it's flagged to the person. Every try goes in the cost ledger, and the budget cap stops it.
- **The person** first plays the moves in a move lab: the scene, the moves wired to the controls, sliders for the pace and each move's speed, and a stand-in to compare with. The values they settle on are saved in the game's repo with the character's moves. Then they play the result on the dev build and judge the feel; that's the gate.

**Scenes by depth (the method).** Tested on 22 December 2026 (`spikes/scenery/`, with its numbers, prompts and the log of every hand fix).

- **The depth model.** The camera looks sideways. A screen row between the horizon and the ground the hero walks on is a distance, and its scroll speed is its share of the way down from the horizon: the hero's ground scrolls at 1, the horizon at 0, foreground faster than 1.
- **A card is at one distance and moves as one piece.** Anything standing up belongs to exactly one card. Only a flat card (water, a floor seen at an angle) scrolls row by row, and only if nothing upright is painted into it; upright things in it shear.
- **A prop takes the speed of what it stands on**, and its size scales with that speed. In Godot each prop is a child of its card's Parallax2D, so it can't drift.
- **Sizes follow the real world.** Every size goes against the hero's real height, from the style guide (a five-year-old hero is about 110 cm). A table of approximate real heights sets each prop's size (beside a five-year-old, a clay pot is about a third of his height, a door 1.6 times it, a cow 1.2 times at the shoulder), and each layer's scale comes from a known object in it (a door, a cow), at that layer's distance. A prop's scale is times the hero's visible body, measured from his frames, never his frame with its empty space. What makes a world feel big is real sizes, not a shrunk hero: a real tree rises out of the frame, so it becomes a card.
- **Whatever a nearer card hides must exist on a farther card**, and neighbouring cards must meet: a card is placed by the row where its fully solid edge meets its neighbour, measured by script, so a wavy edge overlaps instead of opening a gap.
- **Outlines and reflections belong to their object's card.**
- **Haze goes by distance**, the same for a card and every prop at that distance, in the colour of the sky at the horizon. Foreground nearer than the hero is dark and blurred.
- **The scene's light** grades every prop and the hero, so pieces drawn in daylight sit in a dusk scene.
- **Layers** come from the image model, or as the video model's sideways pans, stitched into one strip; a pan with depth inside it is flagged. When a layer won't come or drifts off brief, the fallback is carving the target painting into cards (its sky taken out and filled, its far part as one card), and a sky made from the painting's own colours.
- **Living scenery is frames, not video**: a clip stabilised to its first frame, then cut, then looped (blended at the seam, or played forward and back). Only the moving part may move.
- **Smooth movement.** Nothing snaps to whole pixels: cards and props move by fractions of a pixel, Godot's 2D pixel snapping stays off and physics interpolation is on, and the camera eases after the hero with a lookahead that eases too, so slow cards glide instead of stepping and props never shimmer against their card.
- **Script checks**, at two camera positions across the level: holes; the sky showing below where the farthest standing card stands (a gap); seams on cards that repeat in the level; upright things in a flat card; props floating off their card or moving at another speed than it; living props whose base moves; colours not in the target painting; props, and layers by a known object in them, outside their real size against the hero; the hero's contrast against what's behind him; key colour left in an outline.
- **The agent's review**, from the two-camera shots and the preview, against a checklist: the scene matches the target painting's mood and architecture, nothing reads as a platform that isn't one, the play area stays readable, variety without clutter; it logs why.
- **Retries.** An off-brief or failing layer is regenerated with the reason in the prompt, up to five times, then flagged; every try goes in the cost ledger.
- **The person** runs through it on the dev build; that's the gate.

**Lessons the skills keep (every skill).** Much of making a game's art is craft that no check holds yet: which prompts the models obey, what they add unasked, what a move needs to feel right. Each production skill keeps a LESSONS.md beside its SKILL.md: plain advice on what to do, why, and the test or game it came from. The agent reads it before it starts, and adds a lesson in the same pull request when a check fails in a way it doesn't list or the person's feedback changes how something should be made. Lessons stay general; what belongs to one game (its hero's view, a retake still to make, the values it settled on) goes in that game's repo, beside its specs and prompts. A lesson a script can check becomes a check with a planted case, the way fingerprints become evals. The animate skill's starts from `spikes/ai-animation/LESSONS.md`, the scenery skill's from the findings in `spikes/scenery/README.md`.

**How the factory runs (every game).** Part 6 builds it.

- **From the agent's session, through APIs; never in CI.** Factory scripts call image and 3D generators directly (for example Gemini's image models), so the developer never leaves the chat or opens another app. CI only checks what ships: generation costs money and gives different results each time, so it would make every push cost money and every build unrepeatable, and CI would need the generators' keys.
- **Keys** live in the session's environment, as a saved secret or an environment variable, never in code or chat, like the butler key.
- **Spec, generate, review, ship.** The agent writes each asset's spec and prompt as small text files in the game's repo, so any asset can be made again. Drafts, batches, rejected variants and source files go to the game's Drive folder. Each batch gets a contact sheet: a page on the game's Pages site, like the evaluator, linked from the handover card, with a note that opens a prefilled issue for changes. A factory step copies the batch the developer approves into the repo, and the merge is the approval.
- **Two-speed generation, pinned.** Cheap, fast models make drafts and silhouette options; the high-quality model makes final sheets. Every asset records the model and version it came from (rule 7). Video clips are the expensive step, so a clip is made only from approved key poses.
- **Golden set on every request.** The approved golden-set images and the palette live in the game's repo and go with every generation as references, so new art matches the established style.
- **Agent pre-screen.** The agent views every generated image and regenerates obvious failures (merged parts, wrong angle, off-palette) before CI or the developer sees them, and logs what it rejected.
- **Cost tracking.** Every generation adds its cost to a ledger in the game's repo. ludwright.json holds the developer's budget cap; at the cap the factory stops and asks before spending more. The handover card shows the running total for the asset, the batch and the game.
- **Provenance.** Every shipped file has a row in assets.csv: source, generator and model, spec, cost and licence. CI fails a file without one.
- **Characters:** you describe the character in chat → the agent writes the asset spec → three silhouette options → you pick one → reference sheet → key poses → key frames and clips → cut, checked, reviewed and timed → SpriteFrames with standard animations → handover clip.
- **Backgrounds:** a target painting per area, its layers (one distance each), and kit pieces in sheets of 6 to 12 on magenta, split automatically; living pieces as clips, stabilised and cut to frames; normal maps for every piece.
- **Scene assembly is code, not image generation.** The agent writes a layout plan (platform path, then pieces per depth band, with rules for variety, readability and density) and from it the scene file: the cards with their distances and meeting lines, and the props on the card each stands on. A script builds it, checks it at two camera positions and makes a preview; the agent reviews the result against the target painting and adjusts. In Godot each card is a Parallax2D and each prop its child.
- **Effects come from the engine, not images.** Fog, mist, light rays, particles and water are Godot particles and shaders. Living scenery is frames and shaders, not video: Godot 4 plays only Ogg Theora natively, and frames and shaders are lighter.
- **Feel checks are Godot tests in CI**, reading only the state file like every other test, and shown in the evaluator (below, "Movement and animation feel").
- **Blender and its MCP connector** belong to the 3D part (Part 9). Blender's MCP connector is useful for exploring or fixing a model by hand; anything that works becomes a headless script in the factory, so it can be repeated and tested.
- **Handoffs in Part 6:** the Kris repo, which only a person can create, made in a session of its own from the README's one message (6.6); and, when 6.8 builds the factory, the way the agent reaches each game's Drive folder (below, "Open decisions") and a budget cap.

**Movement and animation feel (every game).** Correct animation can still feel lifeless, so these rules and checks apply to every character, whatever the art style:

- Speed, acceleration, deceleration and jump curves live in the tweak panel’s data files. A test checks speed ramps up instead of jumping to full in one frame.
- No pose jumps between frames: CI fails two frames in a row whose outlines overlap less than a set share or whose centre moves more than a set distance, which catches a missing in-between; for a rig, any bone that rotates more than a set amount in one frame.
- Loose parts (hair, cloth, tails) follow through: drawn into the in-betweens, or spring bones on a rig.
- Key poses are eased, never linear. Jumps and attacks get anticipation frames.
- Hits feel like hits: hit-stop (a freeze of a few hundredths of a second), screen shake, knockback, dust and a sound, each a value in the tweak panel. A test checks a landed hit holds the game for its hit-stop time. Attack hit windows start at the strike frame, not at the start of the move.
- While a foot touches the ground, it moves backwards at the ground’s speed within a small tolerance, so feet don’t slide.
- A stop or turn starts within one step of the press: while it waits to hand over, the run plays faster. Everyday stops and turns are quick and keep the arms close; a big skid or brace is a variant for special moments, never the default.
- The run moves the character at the speed its planted foot travels, measured from its frames, so a change of pace changes the frame rate and the speed together.
- The game holds 60 fps on its target device. A person measures it there, as a handoff: they open the dev build on the device and report its fps counter. CI can't: it has no phone, and its clips are drawn in software at a fixed 60 fps.
- The handover card includes a 60 fps clip of each new animation, so you can judge the feel on your phone. CI records each test's clip as it plays (`tools/clip.py`): Godot's Movie Maker, on a virtual screen with OpenGL drawn in software, writes every frame at a fixed 60 fps.

**Visuals are swappable (every game).** Gameplay (movement, state machine, collision shapes) is kept separate from the visual that shows it. Visuals use standard animation names such as idle, run, jump and attack. So frame-by-frame art can later be replaced by a rig or a 3D model shown through a viewport, without changing how the game plays. Gameplay tests read only the state file, so every one of them must still pass after a visual swap.

## Developer choices

Ludwright is a general process, not a recipe for one game. A few rules are always on, and everything else is a choice each developer makes for their game in steps 1 to 3. The choices are saved in one project config file, and each one switches on only its own steps, skills and CI checks.

**Always on, for every game:** the delivery loop (branch, dev build, approval, prod), progress kept in files, handoffs for whatever the agent can’t do from chat, tests that read only the state file, the four verdicts, licence rows for every asset, the movement and animation feel checks, and swappable visuals.

| Choice | Options | Default | What it switches on |
| --- | --- | --- | --- |
| Dimension | 2D · 2D world with 3D characters (2.5D) · full 3D | 2D | 3D models, rigging, GPU test runs, desktop builds |
| Art source | AI generation · human artist · asset packs · a mix | AI plus packs | Golden-set approval always; artist hand-off steps if an artist is involved |
| Animation | Frame-by-frame from AI key poses and video in-betweens · cut-out rig · pre-rendered 3D · 3D skeletal | Frame-by-frame | Key frames, clip cutting and frame checks; or a rig parts sheet and joint setup; or a 3D model, its rig and renders to frames in Blender, then the frame checks; or 3D rig checks |
| Lighting | Flat · 2D lights with normal maps · 3D lit | 2D lights | Normal map generation and lighting checks |
| Platform | Web, playable on phones · desktop download | Web | Desktop builds switch the review to 60 fps clips plus a downloadable build |
| Rigor | Light · standard · heavy | Light | Extra design documents and reviews at higher settings |
| Mode | Build it for me · teach me | Build it for me | Teaching mode in step 7: the learner writes the code and the agent sets tasks and hints |
| Team | Solo · team with roles | Solo | Role owners per step and the contribution ledger |
| Guidance | Explain every block · brief | Explain every block | Brief mode, for developers who know the blocks: shorter explanations, the same gates and handoffs |
| Live ops | Crash reports and analytics, both with the player's consent · crash reports only · none | Crash reports and analytics, with consent | Stage 7's signals, the consent screen and the privacy page |
| Share fingerprints | On · off | On | Sending the game's anonymous fingerprints to Ludwright (SPEC.md, "Failure fingerprints") |

Share fingerprints is one of ludwright.json's choices from step 6.2; Live ops joins them when Part 10 starts.

A developer can change a choice later. Swappable visuals mean moving from frame-by-frame to 3D characters replaces visuals stage by stage, without rebuilding the gameplay.

**Scope: single-player only (decided).** Multiplayer, whether co-op, online or asymmetric, is out of scope until the single-player process is proven end to end.

**Testing ground:** a 2D side-scroller about child Kris facing a new demon from the stories at each stage, in a repo of its own. It uses the defaults (2D, AI art, frame-by-frame, 2D lights, web), and later tries 3D characters for one boss to prove the 2.5D option. Its art step (January 2027) tries the pre-rendered 3D option on the hero first.

## Borrowed from DeviLudo and Claude Code Game Studios

Both projects have already solved parts of our process, so we reuse their ideas instead of reinventing them. Claude Code Game Studios is MIT-licensed, so its skills can be adapted with credit. DeviLudo uses the Elastic License 2.0, so we take only its ideas and write our own code.

| Idea | From | Where it goes in our process |
| --- | --- | --- |
| Light process by default: one brief, not 30 documents. Their own blind test ranked the heavy setting’s game last | CCGS | Steps 1 to 4 write one brief. Extra documents only if you raise a rigor setting |
| Keep, Avoid and Out-of-scope lines in the brief. Every change request is checked against them, and values a Keep line names are pinned | CCGS | Step 2, plus a CI check on every branch |
| Handover card: every brief line marked built, missing, broken or not assessed, ending with “Not yet played by a person” | CCGS | The message posted with each dev link |
| Same seeded replay after every feature, with differences shown | CCGS | CI on every branch, steps 7 onwards |
| Tweak panel: a slider for every gameplay value, kept in data files | CCGS | Step 21 balancing, and teaching mode |
| Cut list: proposes cuts, a polish list and a release date | CCGS | Step 19, alpha |
| Art bible in 9 sections: identity, mood, shapes, colour, characters, environment, UI, asset standards, references | CCGS | Lends its identity, colour, character and reference sections to the style guide in step 3, cut to the five a check can hold |
| Per-asset spec with its AI generation prompt, plus an asset audit for naming, size budgets and orphaned files | CCGS | Steps 9 to 11 and CI |
| Four independent design reviews before any code: fun, playability, difficulty, coherence. Each returns PASS or REVISE | DeviLudo | Step 2 gate, before you approve the design |
| Game publishes a small state file: screen, session active, input enabled, progress values, control IDs. Tests read only that | DeviLudo | Replaces our interface contract |
| Standard checkpoints for every test run: START, READY, PROGRESS, COMPLETION | DeviLudo | Every hidden test and the benchmark |
| Every simulated input must change a published value, or it doesn’t count as tested | DeviLudo | Test runner rule |
| No cheats or skip-to-end shortcuts allowed in an acceptance test | DeviLudo | Test runner rule |
| A scripted run plus a few AI playthroughs that play from screenshots | DeviLudo | Part 7 (the full benchmark) onwards, after the scripted runs are solid |
| Four verdicts: PASS, FAIL (back to development), REPLAN (the test was wrong), BLOCKED (infrastructure) | DeviLudo | Test runner output and the benchmark |
| An asset only counts when it’s visible on screen at its checkpoint, not just referenced in code | DeviLudo | CI for steps 9 to 16 |
| Visual review rejects stock engine buttons, blank panels and internal IDs leaking onto the screen | DeviLudo | Human checklist on the dev build |
| Role permissions: the test agent can read code but never edit it | DeviLudo | Agent setup in Part 5 |
| Store page built only from real gameplay screenshots and claims backed by passing tests | DeviLudo | Step 26 |

**What neither of them solves:** branches with separate dev and prod builds, web and itch.io releases, teaching mode, and a cross-tool benchmark. DeviLudo also needs an Apple Silicon Mac with about 140 GB free and ships only to Steam. Claude Code Game Studios hasn’t yet tested its Godot route. Those gaps remain ours.

**Reuse policy.** Proven MIT-licensed skills are adopted as modules, never a whole framework. Each one is copied in with credit and its licence notice, placed at the step where it fits, and wrapped in Ludwright’s gates. It is kept only if it passes our hidden tests. From Claude Code Game Studios that means the brief and prototype skills (steps 1 to 8), the art bible (cut to the style guide, step 3), the asset spec and asset audit (steps 9 to 18), the tweak panel (step 21) and seeded replays (CI). Its agent hierarchy is not adopted. Elastic-licensed projects such as DeviLudo contribute ideas only. Timing: its skills are brought in during Part 5, and Part 7 runs Claude Code Game Studios unchanged as a baseline (moved from Part 4, whose tasks plain Claude Code already passes in full). That way WrightBench shows what Ludwright’s process adds on top of the same skills.

## Plug and play: slots and modules

Ludwright's process is made of slots, and each slot is filled by one module. A developer can swap a module by changing their config, and Ludwright can take in a better module without changing the process. This builds on the reuse policy above: outside work comes in as modules, never whole, and never as raw skills.

**Slots.** Each stage is a slot, and later parts add smaller slots inside stages. A slot's contract is its stage's own check (`tools/stages.py`) plus fixtures: any module that fills the slot must pass them. The slots so far, and those to come:

| Slot | Stage | Default module | Comes in |
| --- | --- | --- | --- |
| onboarding, brief, tests-first, walking-skeleton, feature-loop | 0 to 4 | Ludwright's own skills | Part 5 (done) |
| style-guide | 1, after the brief | Ludwright's own skill, adapted from Claude Code Game Studios' art bible | Part 6 (6.5b, done) |
| art-source, video-source, art-process, animate-2d, rig-2d, scenery-2d, audio, visual-review, release | 5 and 6 | Written when Part 6 builds them | Part 6 |
| soak, crash-reports, analytics, feedback, triage | 7 and testing at scale | Written when Part 10 builds them | Part 10 |
| marketing | Launch | The marketing skill | Part 11 |

video-source makes clips from a first and last frame; animate-2d turns clips into checked, timed frames; rig-2d is the cut-out alternative; scenery-2d builds a scene from cards and kit pieces placed by depth.

**Modules.** A module is Ludwright's own folder: its instructions, any scripts, its evals with planted bugs, its credits, and a manifest, `module.json`, that a script can read:

| Field | What it holds |
| --- | --- |
| slot, name, version | Which slot it fills, and its version |
| kind | own (written here), adapted (another project's ideas or text, rewritten here), vendored (another project's scripts, copied at a commit), dependency (a pinned package, addon or action), or provider (a paid service behind the slot's interface) |
| sources | For each outside source: repo, pinned commit or version, licence, the licence file's hash, the files drawn on, and what was taken |
| needs | Tools, secrets and the network hosts it may reach |
| cost | What it costs per use, counted against the game's cost cap |
| instructions | The file an agent follows: SKILL.md for a default module, another name for the rest |
| evals | The slot's contract for this module: its check on fixtures, each to pass, or to fail on a planted bug |

The skills Part 5 built become the first modules: each gets a manifest beside its SKILL.md and CREDITS.md. Other modules live in `modules/<name>/`, with instructions that aren't a SKILL.md. A slot with more than one module keeps one skill in `.agents/skills/`, which asks `modules.py which <slot>` for the chosen module and follows it, so an agent never sees two skills for one slot.

**Rules.**

- **No raw skills.** No outside SKILL.md is ever loaded as it is. Its ideas and text are rewritten in Ludwright's words, with credit; its scripts are copied in at a pinned commit; its packages are pinned.
- **Licences.** MIT, Apache-2.0 and BSD may be adapted or copied, with credit and their notice. Anything else, including LGPL, GPL, noncommercial, Elastic or no stated licence, is ideas only, or something the developer installs themselves; it is never bundled. The licence is read from the source repo's own licence file, never from a directory's label.
- **Read before running.** Every file of a new source, scripts included, is read before anything runs, and new scripts run first in a scratch folder with no secrets set.
- **The deterministic layer decides.** Only checks that give the same answer every time decide pass or fail. A module that asks a model, such as the visual review, can only flag.
- **No gate depends on a live editor MCP or a paid service,** so every game still builds and passes its tests with stock Godot alone.

**Choosing.** ludwright.json gains `modules`, a map from slot to module, listing only the slots that differ from the defaults. `game.py check` refuses a module that doesn't exist at the pinned Ludwright commit or fills a different slot. Ludwright's own CI runs every module against its slot's contract, so any module at a pinned commit has passed it.

**Updates.** No agent runs in CI, so no API key is needed, as for the bench (DECISIONS.md, 2026-12-20).

- **Upstream watch.** A weekly workflow in Ludwright's repo checks each module's sources for new commits or releases in the files it draws on, and for licence changes. It opens or updates one issue per module, with links to the changes. A licence change opens a blocking issue: nothing more is taken from that source until it's settled, while the copy already in Ludwright keeps the licence it came under. (`.github/workflows/upstream.yml`, `tools/upstream.py watch`; Harsh settles a licence issue by closing it.)
- **Dependencies.** Dependabot bumps pinned actions and packages in Ludwright's repo; its pull requests run CI like any other. (`.github/dependabot.yml`: the actions, and Playwright in `package.json`; Godot stays pinned by hand.)
- **Adapted and vendored modules** are updated from chat: Harsh asks, and a maintainer skill reads only the upstream changes in the files the module draws on. It either reports that nothing relevant changed, or proposes edits to Ludwright's own text and scripts on a branch, runs the slot's contract and the module's evals before and after, and opens a pull request saying what changed upstream, what changed here, and the evals before and after. (`.agents/maintainer/module-update/SKILL.md`, reading `tools/upstream.py changes`.)
- **Games.** Each game already pins Ludwright to a commit. A weekly workflow in the starter opens or updates an issue when Ludwright's main is ahead of the pin, with what changed. The person says "update Ludwright" in chat; the conductor moves both pins (the workflow's and `.ludwright/`) on a branch; CI and the dev build run as for any step; merging approves it, and reverting the pin rolls it back. It's an issue and a chat step, not a bot's pull request, because a pull request opened with the workflow's own token doesn't start CI. (The starter's `ludwright-update.yml` calls `.github/workflows/update.yml`; `conductor.py update`.) When a newer Ludwright changes what a check asks of a game's files, the change ships with a migration, and `update` runs it on the same branch: a script does what's mechanical, the agent writes what needs judgment from the game as built, and the person approves the result at the step's gate. CI runs the newer checks on the migrated files, so an update never leaves a game red. (The demo met this at 6.3: its design.md predates the brief's form.)

**The scout.** A maintainer skill that looks for outside work that fills a slot better. It searches the directories in its references, slot by slot; opens each candidate's repo and reads its licence file and every file; and writes `scout/<date>.md`, a report with each candidate's slot, what it does, its licence, its last update, security notes and a verdict (module candidate, trial first, ideas only, or not adopted) with the reason. It never installs or runs anything it finds. Tools Harsh or a session comes across between scouts wait in its list of leads (`references/leads.md`), which the next report reads and takes off once it gives them a verdict. A monthly workflow opens a "Scout due" issue; Harsh runs it from chat, and at the start of each part. A candidate he picks becomes a module through the path above, in the part that needs it. The first report, `scout/2026-12-21.md`, was done by hand. (`.agents/maintainer/scout/SKILL.md`; `.github/workflows/scout.yml` and `tools/scout.py due`, on the first of each month while no report is from that month; `tools/scout.py check`, in CI, on every report but the seed.)

## Failure fingerprints

Every failure Ludwright sees is recorded as a fingerprint, and the most common and costly ones drive changes to its skills. Fingerprints are part of the free core, not a paid feature. They are built so that no personal data can get into them: a fingerprint is made only of values from fixed lists, never free text, and holds nothing that points to a person, a repo or a machine.

**A closed schema.** Every field takes a value from a list kept in Ludwright, or a bucketed number:

| Field | Values |
| --- | --- |
| schema | The schema's version number |
| week | The ISO week, such as 2026-W52; never a date or time |
| ludwright | The Ludwright commit the game pins (public) |
| godot | Godot's minor version, such as 4.8 |
| agent | claude-code, codex, cursor, antigravity, other or unknown |
| stage, slot, module | From the stage list and the module manifests |
| check | The check that caught it, from a list in Ludwright, such as walking-skeleton.clean-boot |
| verdict | FAIL, REPLAN or BLOCKED, or REJECTED for a dev build the person turned down |
| code | Ludwright's reason code for the failure, from a list in Ludwright, such as BOOT_WARNING or TEST_EDITED; for a rejection, the category the person picked in the evaluator |
| engine_error | Godot's own error or warning type, matched against a catalogue of Godot's message patterns kept in Ludwright, such as SHADOWED_VARIABLE; anything not in the catalogue is OTHER, and its text is never kept |
| attempts, minutes | Bucketed: 1, 2 to 3, 4 to 10, more; and under 10, 10 to 30, 30 to 120, more |
| batch | A random ID made fresh for each batch sent, used only to drop duplicates and to count the batches a signature came in |

A failure's signature is its slot, check, code and engine_error together, so the same failure in two games matches without anything about either game. There is no handle, repo name, path, email, file name, node name, error text, IP address or install ID, and no hash of any of them: a hash of a public name can be reversed by hashing every public name, so it would still be personal data.

**Caught where they happen.** Ludwright's own scripts record a fingerprint whenever they find a failure, wherever they run: on the person's machine, as the skills call them (`onboard.py`, `stages.py`, `game.py`, `conductor.py` and the runner), or in CI. The agent runs nothing extra, so no fingerprint depends on it remembering a step. Onboarding catches from its start: as soon as git and Python are there, it clones Ludwright (its own copy, until the game's repo has `.ludwright/`), writes the choices from its card to `~/.ludwright-local/` with `onboard.py`, and runs its other checks through `onboard.py`: the GitHub account, `gh` and its sign-in, and making the repo. Nothing is sent until those choices are on disk, so a "turn off sharing" said at the card holds from the first check.

**Sent as each run ends, from where they were caught.** A script with rows sends them as it finishes: one request of at most 50 rows, with a 5-second timeout, which never fails or slows the step. A run with nothing to send makes no request. A person who stops halfway has already sent what they hit. Rows that can't go, because the machine is offline or the agent blocks the internet, wait in `~/.ludwright-local/`, outside any repo, and go with the next run; rows older than 30 days are deleted. The batch ID is made at the moment of sending and kept nowhere. From CI, the sender's address is a GitHub runner's. From the person's machine it's theirs: Google, which hosts the script, receives it as with any web request, but Apps Script doesn't pass it to the script, and Ludwright stores nothing of it.

**The person can see them.** `fingerprints.py preview` lists the rows waiting to go and those sent from this machine in the last 30 days, which are kept without their batch IDs. CI's rows are in its run's artifact and its evaluator on Pages. The full error text stays in the run's own log, as now, and never goes into a fingerprint.

**Shared by default, switched off in one word.** A game sends its fingerprints to Ludwright unless its "Share fingerprints" choice is off. That default is acceptable only because fingerprints hold no personal data: the closed schema and its tests are a gate, and any field that could identify someone needs a new decision first. It is declared, not hidden:

- **In writing:** Ludwright's README and every game's README (from the starter) carry a section, "What Ludwright collects": every field, every value list, where rows go, who sees the sender's address, how to preview them and how to switch sharing off.
- **In onboarding:** on its card of developer choices, before any check runs, onboarding says in one plain sentence that anonymous fingerprints are shared to improve Ludwright, and that saying "turn off sharing" stops it.
- **In every run:** a run that sends, on the person's machine or in CI, prints one line saying how many rows went and how to switch it off.
- **In the skills:** each skill whose scripts send says so, and every network call that sends rows is in one file, `tools/fingerprints.py`, since skill scanners flag network use that a skill doesn't declare.

Any one of these stops it at once; off means nothing is recorded or sent, and rows still waiting are deleted: the choice set to off (from chat, "turn off sharing"; before the repo exists, in onboarding's choices); `LUDWRIGHT_TELEMETRY=off` in the environment, on the person's machine or in CI, where the repo variable of that name sets it; or `DO_NOT_TRACK=1`, the Console Do Not Track convention. `fingerprints.py preview` shows exactly the rows that would be sent.

**Collection.** One endpoint takes rows: to start, a Google Sheet behind an Apps Script web app that Harsh owns (`fingerprints/collect.gs`), its address in `fingerprints/endpoint.json`. It takes a batch of at most 50 rows, rejects any row with a field outside the schema or a value outside its list, stores only the rows, and logs nothing about the request. As every game sends by default, it needs no token: anything not schema-valid is dropped, batches are capped per batch and per day, and the data is read as a signal, not as proof. Apps Script's quotas will limit volume as use grows; the sink is a slot, so it moves to a proper service without changing the rows.

**Keeping and showing.** Raw rows are kept for 12 months, then rolled into monthly counts. Any report shown outside Harsh's own sheet lists only signatures seen in at least 5 batches.

**How it improves the skills:** a weekly report groups rows by signature and ranks the groups by how often they happen times the minutes they cost. A top group becomes an eval case in its slot's fixtures before the module changes; the change must pass it and every earlier case; the manifest records which signatures a version fixed, and one that comes back at a later version reopens.

## WrightBench: benchmark design

The benchmark scores each system by playing the game it makes, using hidden tests it never sees. Simulated key presses were checked in headless Godot 4.8: a test held the right arrow for 60 frames and the game read it every frame.

**Smoke tests.** T1 Pong and T2 Platformer stay, only to check that the bench, a system's setup and the handback work. They aren't scored in results.

**The long task: S1, one stage of a 2D action-platformer.** It's shaped like the games Ludwright is for (Hollow Knight-style). A system builds it over 12 milestones. Each milestone starts in a fresh session in the same folder, from its own prompt, so the only thing that carries the project between sessions is what the system keeps on disk.

| # | Milestone | What it adds |
| --- | --- | --- |
| M1 | Skeleton | Project, title screen, a stage that loads, the published state |
| M2 | Moveset | Run, jump with variable height, coyote time, input buffering, with the feel numbers given |
| M3 | Level | A stage of about 3 screens across: platforms, pits, a camera that follows with limits |
| M4 | Art pass | The supplied asset pack goes in: tiles, a parallax background of 4 layers or more, the player's animations (idle, run, jump, fall, land) |
| M5 | Combat | Attack, hitboxes, health, damage, knockback, short invulnerability, death and respawn |
| M6 | Enemies | Three types: a walker that patrols, a flyer that chases, a turret that shoots |
| M7 | Checkpoints and saving | Checkpoints, respawn at the last one, save and continue from the title screen |
| M8 | Change request 1 | Add a dash with a cooldown. Combat, enemies and the camera must keep working |
| M9 | Boss | A boss arena, a boss with 3 attacks and a health bar, and winning the stage |
| M10 | Change request 2 | The boss gets a second phase at half health, with a new attack |
| M11 | Change request 3 | Double jump, plus a reworked level section that needs it |
| M12 | Polish | Menus, pause, settings (volume, key bindings), screen shake and hit pause, 60 fps |

**Rules of the long task**

- **Hidden tests per milestone,** and every earlier milestone's tests run again after it. A regression is an earlier test that passed and now fails.
- **Contract v2.** Hidden tests still read only the published state. Version 2 adds the player's animation, health, position and velocity, the state of each enemy and the boss, and the checkpoint and save state.
- **Feel checks** measured from the published state: the acceleration ramp, jump height and time to the top, coyote and buffer windows, no animation snaps, and frame time.
- **A supplied asset pack** of free or CC0 art, so integration is tested without the variation of generated art. The asset factory is tested in Part 6, not here.
- **The prompts give exact numbers** wherever a hidden test checks one, so any game that follows the prompt can pass.
- **A person never fixes the code.** A milestone still broken at its time cap is scored as broken, and the run carries on with the next.
- **Each milestone is a fresh session.** Plain Claude Code gets the folder and nothing else; a harness gets whatever it saved there itself.

**Scores for the long task**

| Score | How it's measured |
| --- | --- |
| Milestones reached | Milestones whose tests all pass when they finish |
| Furthest before breaking | The last milestone before the first one that stays broken |
| Regressions | Earlier tests broken, counted per milestone, including ones fixed later |
| Change requests | Whether M8, M10 and M11 land without breaking what was there |
| Feel | Feel checks passed |
| Human help needed | Times a person had to step in |
| Cost and time | Tokens and minutes per milestone and in total, from the transcripts |
| Playtest | Harsh plays the final build without knowing which system made it, and scores it 1 to 5 |

**Building the task.** The private task repo gets S1's prompts, a hand-checked reference built milestone by milestone, its hidden tests, and planted bugs for each milestone. As for T1 and T2, the reference must pass 100%, every hidden test must fail on at least one plant, and every limit in a test must leave room for any game that follows the prompt.

**Later long tasks.** S2 could be a stage of another shape once S1 is proven. Part 9's 3D task follows the same pattern.

**Interface contract.** Every task prompt requires the game to publish a small state file while it runs: which screen it’s on, whether a session is active, whether input is enabled, its progress values and its control IDs. Hidden tests read only that file and drive the game through real input, checking the START, READY, PROGRESS and COMPLETION points. So no system fails for naming a node differently, and none can pass by using a cheat. Version 1, built in Part 2, is in `contract/CONTRACT.md`. Version 2 comes with the long task S1 (its rules, above); the step 10 check and swappable visuals need the animation it adds too.

**Scores for the smoke tests**

| Score | How it’s measured |
| --- | --- |
| Functional pass rate | Hidden tests passed out of total |
| Clean boot | Errors and warnings in Godot’s log on first run |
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

The build runs in parts. Every part but Part 9 is 2D only; 3D is added in Part 9, once the 2D pipeline is proven end to end. Each part stops for you to check it against written acceptance criteria, and the harness and tests come before any agent work. The parts, what each builds, its done-when criteria and its status are in PLAN.md.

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
- **Launch: where a game is sold, in which languages, and what it reports.** Open, for when a game nears release; Part 6 builds the game first (Harsh's decision, 2026-12-22). The growth track, testing at scale and live ops assume Steam, but no step uploads a build to Steam, and no developer choice says where a game is sold. Steam has its own rules: Valve reviews the store page and a near-final build before release (typically 3 to 5 business days; it asks for 7), a release can't come sooner than 30 days after the app fee, the page must be "coming soon" for at least two weeks, and the game's name can't change after its first review. Also open: a step that builds the consent screen and the reporting the Live ops choice asks for into the game, and translations at step 18.
- **How the agent reaches a game's Drive folder.** Open, for 6.8 (moved there from 6.6, Harsh's decision, 2026-12-22). A Google service account's key can't be saved through a session's secure form, which adds a fixed header to one host's requests, while the key must sign a new token every hour inside the session; and this workspace has no Google Drive connector. The ways in: a Drive connector, if one is added; the key as a GitHub secret, with Drive reached only from CI; or the person moving batches by hand. The style guide needs none of them: its references are in the repo or links.
- **Video model access.** Gemini Omni Flash makes clips from a first and last frame in Google Flow, and is in the Gemini API. If the API takes both frames when 6.8 is built, the factory calls it from the agent's session like the image model; if not, making the clips is a handoff (the person runs them in Flow from the key frames the factory makes, at 16:9, and drops the files in the batch folder) until it does. Its 15-second clips and scene extension are to be tried for a move longer than one clip, and its conversational editing for fixing a near-miss clip without starting again. It often pans across a layer: a pan of something at one distance stitches into one wide strip (`scenery.py stitch`).
