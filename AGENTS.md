# Working on Ludwright and WrightBench

Instructions for any coding agent in this repo: Claude Code (CLAUDE.md imports this file),
Codex, Cursor, Antigravity, Gemini CLI and others.

This repo builds two things:

1. **Ludwright**: skills and scripts that a person adds to their own coding agent to make a
   Godot 4.8 game one gated step at a time, from chat. Beginners come first; advanced
   developers can use it too.
2. **WrightBench**: a benchmark that scores agent systems by playing the games they make, using
   hidden tests.

Games never live here. Each game made with Ludwright has its own repo, with its own assets,
project files, dev builds and itch.io page. This repo holds only the platform and the WrightBench
harness; its tests use tiny Godot projects with no assets, in `tests/fixtures/`. A game repo
uses Ludwright through its game workflow and a `ludwright.json` saying where the game, its tests
and its itch.io page are (README.md, "Game repos"). The demo, https://github.com/hprewa/ludwright-demo,
is the first. CI fails if a game or a game asset lands here (`tests/test_no_game.py`).

Harsh owns the repo and approves every step by merging its pull request.

## Start of every session

1. `PROGRESS.md`, the "Now" section: the last step, the next one, and what waits on Harsh.
2. `PLAN.md`: the parts in order, with their done-when criteria.
3. The newest entries, at the bottom, of `DECISIONS.md`.
4. `SPEC.md`: the source of truth for what we build and why. Read it in full before your first
   step in a session.

Then do only the next open step (`python3 tools/conductor.py next`). Never jump ahead to a later
step or part.

## Project files

| File | What it holds | When it changes |
| --- | --- | --- |
| `AGENTS.md` | How agents work here (this file) | When the way of working changes |
| `SPEC.md` | What we build and why | Only in a step Harsh approves, with a DECISIONS.md line |
| `PLAN.md` | The parts in order: what each builds, done when, what Harsh checks, status | A part's status when it starts or ends; anything else only in a step Harsh approves, with a DECISIONS.md line |
| `PROGRESS.md` | Now; every step with its state and evidence | In every step |
| `DECISIONS.md` | Every non-obvious choice, dated, with why. Append-only | Whenever a choice is made |
| `README.md` | How to run each block | When a command changes |

## Keep the record up to date

Every step's branch updates these before its pull request, so Harsh's merge approves the step
and records it at once:

- **PROGRESS.md.** Tick the step and put one indented evidence line under it: what was built,
  how it was proven (tests, CI run, dev link) and the pull request. Rewrite "Now": last step,
  next step, what waits on Harsh, prod. When you have checked the previous step's merge and
  prod, add them to its evidence line. CI fails a done step with no evidence line, and a "Now"
  whose next step isn't the conductor's (`tests/test_project_files.py`).
- **DECISIONS.md.** One dated line for every non-obvious choice, with why. Never edit or delete
  an old line: to change a decision, add a new one that says what it replaces. CI fails if an
  old line changes (`tools/gates.py decisions`).
- **PLAN.md.** The part's status when a part starts or ends. A new part's steps go into
  PROGRESS.md in the step that starts it.
- **README.md.** Any command that changed.

Evidence lines are indented so the conductor's parser skips them. Don't name Harsh in an open
step's own line: the conductor treats items that name him as his to do.

## Skills

Skills live once, in `.agents/skills/<name>/SKILL.md`, and follow the Agent Skills standard
(agentskills.io). Claude Code finds each one through a symlink,
`.claude/skills/<name>` → `../../.agents/skills/<name>`. In an agent that doesn't load skills,
read the skill's SKILL.md when its task comes up, and follow it.

| Skill | Use it to |
| --- | --- |
| `conductor` (`.agents/skills/conductor/SKILL.md`) | Run the next PROGRESS.md step through branch, pull request, CI, dev link, Harsh's merge and the prod check |
| `onboarding` (`.agents/skills/onboarding/SKILL.md`) | Stage 0, once per person, then once per game: the game's own repo with the agent connected, dev builds on GitHub Pages, prod on itch.io with its key stored as a GitHub secret, and the developer choices in ludwright.json, handing off what only the person can do, until a hello-world change has gone branch, dev link, merge, itch.io, and pass its check (`tools/onboard.py check`) |
| `brief` (`.agents/skills/brief/SKILL.md`) | Stage 1 of a game: turn an idea into design.md, the one-page brief, and pass its check (`tools/stages.py brief`) |
| `style-guide` (`.agents/skills/style-guide/SKILL.md`) | Stage 1 of a game, after the brief: style-guide.md, the game's look, palette file, character height, outline and 5 to 10 licensed references, shown as a mood board, and pass its check (`tools/stages.py style-guide`) |
| `tests-first` (`.agents/skills/tests-first/SKILL.md`) | Stage 2 of a game: a headless test and its web twin for each mechanic of design.md, pending until it's built, and pass its check (`tools/stages.py tests-first`) |
| `walking-skeleton` (`.agents/skills/walking-skeleton/SKILL.md`) | Stage 3 of a game: its first code, the Godot project with the player, one control and the published state, booting clean and passing the tests of its START and READY mechanics, and pass its check (`tools/stages.py walking-skeleton`) |
| `feature-loop` (`.agents/skills/feature-loop/SKILL.md`) | Stage 4 of a game, once per mechanic: the next pending test, the smallest change to the game that passes it, every earlier test still passing with no error or warning, the tests never edited, and pass its check (`tools/stages.py feature-loop`), which marks each line of the brief for the handover card |

Maintainer skills are for work on Ludwright itself, never a game's. They live in
`.agents/maintainer/<name>/SKILL.md`, with a symlink `.claude/skills/<name>` →
`../../.agents/maintainer/<name>`, and the plugin doesn't ship them.

| Maintainer skill | Use it to |
| --- | --- |
| `module-update` (`.agents/maintainer/module-update/SKILL.md`) | Update an adapted or vendored module from its outside source, when Harsh asks or the weekly watch's issue is open: read only the upstream changes in the files it draws on (`tools/upstream.py changes`), then say nothing relevant changed or propose Ludwright's own edits on a branch, with the module's evals before and after, and a pull request |
| `scout` (`.agents/maintainer/scout/SKILL.md`) | Look for outside work that fills a slot better, at the start of each part and when the monthly "Scout due" issue is open: read each candidate's licence file and every file without installing or running anything, and write `scout/<date>.md`, which `tools/scout.py check` checks, in a pull request |

A new skill gets its folder, its symlink and a row here. CI checks all three, and the
standard's rules (`tests/test_skills.py`). Outside this repo, Claude Code gets the same skills as
a plugin, from `.claude-plugin/` (README.md, "Make a game with Ludwright"): those in
`.agents/skills/`. Other agents read them from GitHub, or from `.ludwright/` in a game repo.

## How a step runs: the conductor

Run each step with the conductor skill (`.agents/skills/conductor/SKILL.md`) and its helper
`tools/conductor.py`: find the step,
branch, build the change with its test, push, open the pull request, wait for green CI, post
the handover card with the dev link, and after Harsh merges, check that prod serves the merge.

- One step per branch, named `claude/part<id>-<words>`, made from the latest `main`.
- Every step ends with a dev build or a runnable result that Harsh checks.
- At the start of each part, before its first step, run the scout (`.agents/maintainer/scout/SKILL.md`)
  for the slots the part builds, unless a report from this month already covers them.
- At the end of each part, stop for its gate: Harsh checks the part against PLAN.md's criteria.

## Git rules

- **Never merge.** Don't run `git merge`, merge or rebase other branches into the working
  branch, or merge pull requests. Commit and push to the working branch only; Harsh does every
  merge. If a push is rejected because the remote has new commits, stop and say so.
- **A merge link every time.** After every push, make sure an open pull request from the
  working branch to `main` exists (open one if not) and give Harsh its link.
- **Start fresh after a merge.** Once the branch's pull request is merged, restart the branch
  from the latest `main` before new work.
- **Keep it simple.** When something is replaced, delete the old code and docs rather than
  leaving them behind with pointers.
- **main takes green merges only.** A GitHub ruleset lets main change only through a pull
  request whose checks passed (README.md, "Process gates"); `python3 tools/gates.py ruleset`
  checks it.

## Chat first, then handoffs

Do everything you can from chat yourself. When the work needs something only Harsh can do (an
account, a verified email, a secret, a setting you can't reach, a check on his own phone, or the
approving merge), hand it off:

1. Say what's needed and why, in a sentence or two.
2. Give numbered steps with exact links and the exact names of buttons and fields.
3. Say what he should see when it has worked.
4. Say what to reply: "done", or a value that isn't secret. Never ask for a secret in chat:
   secrets go straight into GitHub secrets or the service's own form.
5. Add the handoff to "Waiting on Harsh" in PROGRESS.md's Now.
6. When he reports back, check it yourself (an API call, a CI run, a page load) before you
   continue, then take it off the list.

## Explain every block

Users are beginners first. When a step adds or changes a block (a script, a check, a file the
process relies on), say in plain words what it is, why it's there, how to see it work, and what
Harsh's part in it is, if any. Advanced developers can ask for brief mode: shorter explanations,
the same gates and handoffs.

## Rules that stop a weak scaffold (from SPEC.md)

1. Tests before agents. The harness and hidden tests exist before any agent code.
2. The engine decides, the LLM explains. Pass or fail comes from Godot runs and its log, never
   from an agent saying "done".
3. Walking skeleton first: the smallest full loop works end to end before any stage gets detail.
4. One change per step, with its own test; every earlier test must keep passing.
5. State lives in files, not in chat.
6. A new test must be shown failing on a broken or missing feature before it is trusted.
7. Pinned versions: Godot 4.8 stable. Record model and tool versions with every run.
8. Written gates: each part has "done when" criteria in PLAN.md. "Looks fine" doesn't move it
   forward.

## Environment

- Godot 4.8 stable runs headless: `godot --headless --path <project> -s <script.gd>`.
  `tools/get_godot.sh` downloads it into `.godot-bin/`, checks it against the release's
  SHA512-SUMS.txt (the exact file name: the mono build has its own line) and prints its path.
- What CI runs headless, run locally: `GODOT=$(tools/get_godot.sh) tools/ci.sh`. It includes the
  fixture game repo's tests, run the way the game workflow runs a game's, and a clip of one
  (`tests/test_clip.py`), which needs what the game workflow's clip job installs: Xvfb, Mesa's
  OpenGL and ffmpeg (its `apt-get install` line in `.github/workflows/game.yml`).
- `spikes/probe.gd` builds a floor and a player in code, runs 120 physics frames and exits 0 if
  the player landed and moved. `spikes/input_probe.gd` holds the right arrow through
  `Input.parse_input_event` and exits 0 if the game read it.
- README.md says how each block runs: the runner, CI, dev builds, prod, the evaluator, the
  conductor and the state contract. `blocks/` has a card per block for a person: what it is, why
  it's there, how to see it work, their part and how to check it. A new block gets a card, and
  if CI can show it failing, a plant in the fixture's `plants.json` (read by `tools/plant.py`) and a run of it linked
  from the card. Every game repo, WrightBench's tasks included, lists its planted bugs in its own `plants.json`.

## Hosting

- Code: `hprewa/ludwright` on GitHub, a personal repo kept separate from any employer work.
  Public, because GitHub Pages needs that on a free plan. Each game has a repo of its own.
- CI: GitHub Actions running Godot headless in the godot-ci image (barichello/godot-ci), pinned
  by digest. Reuse godot-ci rather than writing export plumbing. Every game repo calls
  Ludwright's game workflow (`.github/workflows/game.yml`) at a pinned commit; this repo calls
  it too, in the same commit, on its test fixture `tests/fixtures/game_repo`, with deploy off.
- Dev builds, in each game repo: GitHub Pages, one per branch, at
  `https://<owner>.github.io/<repo>/dev/<branch, with / as ->/` (the demo's:
  `https://hprewa.github.io/ludwright-demo/dev/...`). Godot's single-threaded web export, so no
  special headers are needed. This repo publishes none. Every build must be playable on a phone too: touch controls and scaling to
  the screen, checked by CI on an emulated phone.
- Evaluator, in each game repo: every CI run, passed or not, recorded on the same Pages site at
  `https://<owner>.github.io/<repo>/evaluator/`, checked before it is published. Read a run
  there, not in the raw results.
- A private game repo, on GitHub Pro so main can still be protected, publishes nothing to Pages,
  which would be public all the same: CI puts each run, with its dev build, on a restricted
  itch.io page of its own, which `ludwright.json` names as `"dev_itch"` and which holds the newest
  run; every run stays in GitHub Actions. The onboarding skill's handoff "Keep the repo private"
  sets it up.
- Prod, in each game repo: a merge to `main` pushes the web build to the itch.io page the repo's
  `ludwright.json` names (the demo's: https://hprewa.itch.io/ludwright-demo) with butler. The key
  lives in the game repo's GitHub secret `BUTLER_API_KEY`, never in code or chat. This repo has
  no prod.

## Licences

- Ludwright: MIT (`LICENSE`). Each game's repo has its own licence, chosen by its developer.
- Claude Code Game Studios: MIT. Skills may be adapted with credit.
- DeviLudo: Elastic License 2.0. Take ideas only; write our own code.
- GameDevBench: Apache-2.0. Its tasks may be reused with attribution.
