# Ludwright and WrightBench

- **Ludwright**: a gated process for making Godot 4.8 games with agents, one step at a time.
- **WrightBench**: a benchmark that scores agent systems by playing the games they make, using hidden tests.

Games made with Ludwright live in repos of their own; this one holds the platform and the benchmark harness.

Start with `AGENTS.md` (how to work here), then `SPEC.md` (what we build and why), `PLAN.md` (the
parts, in order) and `PROGRESS.md` (where we are, step by step). `DECISIONS.md` logs every
non-obvious choice. `blocks/` has a card per block built so far: what it is, why it's there, a
planted bug to see it catch, your part, and how to check it. `spikes/` holds the headless physics and input probes that proved Godot runs
in the cloud workspace:

```
godot --headless -s spikes/probe.gd        # exit 0: player landed and moved
godot --headless -s spikes/input_probe.gd  # exit 0: held right arrow was read
```

and `spikes/ai-animation/`, the 2026-12-22 test of animating with AI key poses and video
in-betweens: its results, prompts and `frames.py` (see its README). And `spikes/scenery/`, the
same evening's test of building scenes from layers, kits and living props placed by depth: the
Yamuna riverbank and Gokul village, with `scenery.py` and its checks (see its README).

## Make a game with Ludwright

Everything runs on your own accounts: your coding agent, your GitHub and your itch.io, all free to
start. Open your agent in a folder for your games, and send it one message:

```
Set me up to make games with Ludwright: read https://raw.githubusercontent.com/hprewa/ludwright/main/.agents/skills/onboarding/SKILL.md and follow it.
```

It goes through onboarding (below, "Stages"): your game's own repo, dev builds on GitHub Pages,
prod on itch.io and your developer choices, explaining each piece as it goes, and handing you,
step by step, what only you can do, like making an account or storing a key. It ends when a hello
world with your own greeting plays on your itch.io page. From then on, open the agent in the
game's folder and ask for the next step.

In Claude Code, Ludwright is also a plugin with all its skills. Install it (Claude Code 2.1.275 or
later), then start onboarding:

```
/plugin install ludwright --marketplace hprewa/ludwright
/ludwright:onboarding
```

On an older Claude Code, `/plugin marketplace add hprewa/ludwright`, then
`/plugin install ludwright@ludwright`. The plugin has no version, so each commit to main is its
next one, and `claude plugin update ludwright@ludwright` fetches it. In a game repo, the skills come
from `.ludwright/` at the commit the game pins, as its AGENTS.md says. `.claude-plugin/` holds the
plugin's two manifests; `tests/test_skills.py` checks them, and `claude plugin validate .` does too
where Claude Code is installed.

## What Ludwright collects

Ludwright shares anonymous failure fingerprints, to improve its skills (SPEC.md, "Failure
fingerprints"). When one of Ludwright's scripts finds a failure (a check, a test, a build the person
turned down), it records a row of values from fixed lists: never free text, and nothing that points
to a person, a repo or a machine. There is no handle, repo name, path, email, file name, node name,
error text, IP address or install ID in a row, and no hash of any of them. The lists are Ludwright's
`fingerprints/schema.json`, with every field's values, `codes.json`, its reason codes, and
`godot.json`, Godot's error types.

| Field | What it holds |
| --- | --- |
| `schema` | The schema's version: 1 |
| `week` | The ISO week, such as 2026-W52; never a date or a time |
| `ludwright` | The Ludwright commit the game pins, which is public; else unknown |
| `godot` | Godot's minor version, such as 4.8; else unknown |
| `agent` | claude-code, codex, cursor, antigravity, other or unknown |
| `stage` | The stage, 0 (onboarding) to 7 |
| `slot` | The stage's slot: onboarding, brief, style-guide, tests-first, walking-skeleton or feature-loop |
| `module` | The module that fills the slot, by its manifest's name |
| `check` | The check that caught it, such as walking-skeleton.clean-boot |
| `verdict` | FAIL, REPLAN or BLOCKED, or REJECTED for a dev build the person turned down |
| `code` | Ludwright's reason code, such as BOOT_WARNING or TEST_EDITED; for a rejection, the reason the person gave, such as REJECT_CONTROLS |
| `engine_error` | Godot's own error or warning type, such as NODE_NOT_FOUND; NONE when Godot gave none, and OTHER for a message not in the catalogue, whose text is never kept |
| `attempts` | How often this failure has come up in a row on this machine: 1, 2-3, 4-10 or more |
| `minutes` | Minutes since it first came up: under 10, 10-30, 30-120 or more |

Each batch sent also carries a `batch` ID: random, made at the moment of sending and kept nowhere on
the machine or in CI. The collection script keeps it with the rows, only to drop a batch sent twice
and to count the batches a failure came in.

**Where they go.** A script keeps its rows in `~/.ludwright-local/`, outside any repo, and sends
them as it ends: one request of at most 50, with a 5-second limit, which never fails or slows the
step. Rows that can't go wait for the next run, and rows older than 30 days are deleted. They go to
a Google Sheet behind an Apps Script web app (Ludwright's `fingerprints/collect.gs`) that only
Ludwright's maintainer can open: it checks every row against the schema, stores only the rows that
fit, and logs nothing about the request. Google, which hosts it, receives the sender's address, as
with any web request; Apps Script doesn't give it to the script, and Ludwright stores nothing of it.
From CI, the address is a GitHub runner's. Rows are kept for 12 months, then rolled into monthly
counts, and a report shown outside that sheet lists only failures seen in at least 5 batches.

**On by default, off in a word.** A game shares them when its ludwright.json's "share fingerprints"
choice is on, as onboarding writes it unless the person says otherwise, saying so on its card before
any check runs; a game onboarded before that choice existed shares nothing. A run that sends prints
one line saying how many rows went and how to stop it.
`python3 .ludwright/tools/fingerprints.py preview` shows the rows waiting to go, exactly as they
would be sent, and those sent from this machine in the last 30 days; CI's rows are in its run's
`results` artifact and on its evaluator page. Any one of these stops sharing at once, and deletes
the rows waiting:

- saying "turn off sharing" to the agent, which runs `python3 .ludwright/tools/fingerprints.py off`
  and commits ludwright.json, so CI stops too;
- `LUDWRIGHT_TELEMETRY=off` in the environment, or, for a game's CI, a variable of that name in its
  repo's settings;
- `DO_NOT_TRACK=1`, the Console Do Not Track convention, the same ways.

## Test runner

The runner starts Godot headless with a timeout, runs one test script, saves Godot's output as a
log and appends one JSON line to `results/results.jsonl`. Python 3 standard library only.

```
export GODOT=$(tools/get_godot.sh)       # downloads Godot 4.8 and checks its SHA-512
python3 -m runner.run spikes/probe.gd    # prints the JSON line; exit code by verdict, below
python3 -m unittest discover tests       # the tests of the runner and the tools (run real Godot)
```

Every run ends with one **verdict**, which says what to do next:

| Verdict | Meaning | Exit code |
| --- | --- | --- |
| `PASS` | The test passed | 0 |
| `FAIL` | The game is wrong, so back to development: a failed check, a crash, or still running at the timeout | 1 |
| `BLOCKED` | The run couldn't happen: Godot, the test or the project is missing | 2 |
| `REPLAN` | The test is wrong: it didn't load, or it reports itself wrong with a `VERDICT REPLAN` line | 3 |

`reason` says why in one line, for example `PROGRESS pressing move_right changed no published value`.
Under the verdict, `outcome` records what Godot did: `pass`, `fail` (another exit code), `crash`
(killed by a signal, or its crash handler ran) or `timeout` (killed at `--timeout`, default 60 s).
A BLOCKED run has no outcome. `tests/fixtures/` holds a planted case for each one.

Each record has: `test`, `project`, `verdict`, `reason`, `passed`, `outcome`, `exit_code`,
`timed_out`, `timeout_s`, `duration_s`, `result` (the last `RESULT ...` line the test printed),
`checkpoints` (reached, in order), `failed_checkpoint`, `log`, `state` (the game's last published
state), `godot` (version) and `started_at`. BLOCKED runs are recorded too.

The runner also measures a **clean boot**, `boot()`: the game run alone for its first 120 frames,
at a fixed 60 a second so they are 2 seconds of the game on any machine, counting the errors and
warnings in Godot's log. The bench scores it, and stage 3's check needs none (below, "Stages"). A
test can also run fast, `run_test(..., fast=True)`: at a fixed 60 frames a second, as fast as the
machine goes, and frame for frame the same game unless it reads the clock. The stage checks run
pending tests that way.

## CI

Every push to every branch runs `.github/workflows/tests.yml`, in the godot-ci image
(`barichello/godot-ci:4.8`, pinned by digest), as two jobs:

- `ludwright`: Ludwright's own checks (`tools/ci.sh`). The Godot binary must be the official 4.8
  build (version and SHA-512, `tools/check_godot.sh`); then the tests of the runner and the tools
  run, then the probes through the runner. `results/` is kept as the `ludwright-results` artifact.
  One of the tests fails if a game or a game asset lands in this repo (`tests/test_no_game.py`):
  a Godot project or scene outside `tests/fixtures/`, an image, sound, model, font or video file
  anywhere, or a `ludwright.json` at the root. One records a clip of the fixture game
  (`tests/test_clip.py`), so the job installs what the game workflow's `clip` job does. Then the
  DECISIONS.md gate (below, "Process gates").
- `game`: the game workflow (below), on the test fixture `tests/fixtures/game_repo`, a frozen copy
  of the demo laid out as a game repo, with deploy off: its tests, clips, web export and browser
  checks run, and nothing is published. A game repo calls the workflow at a pinned commit; this repo
  calls the copy in the same commit, so every change is checked the way a game will use it.

`tools/ci.sh` runs locally: `GODOT=$(tools/get_godot.sh) tools/ci.sh`.

## Game repos

Each game lives in a repo of its own. Its CI calls Ludwright's game workflow
(`.github/workflows/game.yml`) at a pinned Ludwright commit, and passes it the itch.io key:

```yaml
on:
  push:
    branches-ignore: [gh-pages]
  workflow_dispatch:
jobs:
  game:
    uses: hprewa/ludwright/.github/workflows/game.yml@<Ludwright commit>
    permissions:
      contents: write
    secrets:
      BUTLER_API_KEY: ${{ secrets.BUTLER_API_KEY }}
```

A `ludwright.json` at the repo's root says where things are; paths start at the root.
`python3 .ludwright/tools/game.py check` says what is wrong with one.

```json
{
  "game": "game",
  "tests": ["tests/game_test.gd"],
  "web_tests": ["tests/game_web.js"],
  "itch": "https://you.itch.io/your-game"
}
```

- `game`: the Godot project, the folder with `project.godot`. It needs a Web export preset.
- `tests`: the game's tests, run headless by the runner (`contract/CONTRACT.md`).
- `web_tests`: the same plans, played in a browser by `tools/check_web.js`.
- `itch`: the game's itch.io page. Without it there is no prod.
- `dev_itch`, for a private repo: a second itch.io page of its own, restricted, where each run
  goes in place of GitHub Pages (below).
- `pending`, once stage 2 has written the tests (below, "Stages"): the tests of mechanics not
  built yet, whose web twins stay out of `web_tests`. With it, `tests` and `web_tests` may be
  empty. The step that builds a mechanic moves its test to `tests` and its twin to `web_tests`.
- `person`, which onboarding writes: the handle of the person who makes the game and approves its
  steps by merging them. A handle, not a real name, since the repo is public. The conductor treats
  PROGRESS.md's items that name them as theirs to do.
- `choices`, which onboarding writes: the developer choices (SPEC.md, "Developer choices"), all
  ten, each at its default unless the person chose otherwise. "share fingerprints" may be missing,
  in a game onboarded before it was a choice: that game shares none ("What Ludwright collects").
  The check refuses an option Ludwright can't make yet, and says which part of its plan brings it.

Every job checks Ludwright out into `.ludwright/` at the pinned commit, so a game runs the scripts
of the version it pins, and moves to a newer Ludwright by changing that commit (below, "Updates").
Godot skips folders whose names start with a dot, so `.ludwright/` never gets into the game. The
jobs:

- `tests`: checks that `DECISIONS.md` only grew at the bottom (below, "Process gates"), the
  pinned Godot and `ludwright.json`, then runs the game's tests through the runner, and the stage
  checks that apply (below, "Stages"). `results/` is kept as the `results` artifact.
- `web`: exports the game with Godot's single-threaded Web export (`tools/export_web.sh`) to
  `build/web/`, with `build.txt` naming the branch and commit.
- `desktop`: exports the game for Windows and Linux, 64-bit (`tools/export_desktop.sh`), the
  builds Steam and itch.io's downloads take, each one file named after the project. A game with
  its own "Linux" or "Windows Desktop" preset is exported with it; otherwise Ludwright's
  (`tools/desktop_presets.cfg`) is added for the export only. The Linux build then boots headless
  for 300 frames and must publish the state contract's START fields with no error or warning. The
  default branch's builds are kept for 30 days as the `desktop` artifact, linked from the run's
  summary; a branch's are checked and not kept, since two builds a run would soon fill a private
  repo's artifact storage. Nothing publishes them yet: the Steam upload comes with the game's
  Steam app.
- `clip`: after `tests`, records a 60 fps clip of each test as it plays (`tools/clip.py`, below,
  "Clips"), kept as the `clips` artifact and linked from the run's summary. It judges nothing:
  the run's verdict and the merge don't wait on it.
- `dev`: plays each web test on the export in headless Chromium, with the keyboard and on an
  emulated phone by touch, publishes it (below), waits until Pages serves this commit, and plays
  the live page the same two ways.
- `devpage`: a private repo's, if `ludwright.json` names `dev_itch`: after `record`, pushes the
  run's site to that restricted page (below).
- `prod`: on the default branch, after `dev` passes, if `ludwright.json` names an itch.io page:
  publishes the same build there (below).

Ludwright's own CI calls the workflow with two inputs a game repo leaves alone: `path`, the game
repo's folder inside the checkout (default `.`), and `deploy` (default `true`), which publishes to
Pages and itch.io. The demo, https://github.com/hprewa/ludwright-demo, is a game repo set up this
way; its README shows how to run its tests locally.

A private game repo publishes nothing to Pages, deploy or not: a Pages site is public whatever
the repo's visibility, and a web build carries the game's scripts and art. When `ludwright.json`
names a restricted itch.io page as `dev_itch` (like `https://you.itch.io/your-game-dev`), each
run goes there instead: `record` puts the run, its dev build when `dev` passed, and a front page
linking both into a site of their own (`tools/record_run.py --dev-build`), checks it, and
`devpage` pushes that site with butler, with prod's key, and waits until itch.io serves it.
itch.io shows the front page in a frame, so the dev build plays inside the page. The page holds
the newest run only; every run stays in GitHub Actions. The handover card links the page. Without
`dev_itch`, the dev builds and runs are played and checked but not published, and the card says
so. Prod still goes to its itch.io page; leave that page in Draft and only you can open it. A
private repo's main can be protected only on a paid GitHub plan: the onboarding skill's handoff
"Keep the repo private" goes to GitHub Pro, turns Pages off and makes the restricted page, and
`onboard.py check` checks all three. WrightBench's task repo has no `dev_itch`, so its
reference games stay private.

## Process gates

Two gates hold for this repo and every game repo, whichever agent does the work
(`tools/gates.py`):

- **DECISIONS.md only grows at the bottom.** CI fails if any line that was there when the branch
  started changed, moved or went; on the default branch, if the merge changed one. A decision
  changes by a new line at the bottom saying what it replaces. Every repo needs a `DECISIONS.md`.
  `python3 tools/gates.py decisions` (in a game repo, `.ludwright/tools/gates.py`) runs it locally.
- **main takes green merges only.** A GitHub ruleset on the default branch: no deletion, no
  force-push, changes only through a pull request, and only when the checks have passed: the game
  workflow's `game / tests`, `game / web` and `game / dev`, and here also `ludwright`. Branches need
  not be updated with main first. `python3 tools/gates.py ruleset` says what main still allows;
  with `--apply` it creates or fixes the ruleset (needs admin on the repo).

## Dev builds

The `dev` job publishes each branch's build to the `gh-pages` branch under `dev/<branch>/`
(`tools/deploy_pages.sh`). Its link, `https://<owner>.github.io/<repo>/dev/<branch, with / as ->/`,
is in the run's summary, and `https://<owner>.github.io/<repo>/` lists every branch's build and
links the evaluator. For
the demo: https://hprewa.github.io/ludwright-demo/. This repo publishes none.

## Prod builds

When a pull request is merged into `main` and its dev build passes, the `prod` job pushes the same
build to the game's itch.io page with butler (`tools/push_itch.sh`): the `html5` channel, tagged
with the commit. It waits until itch.io serves that build. The demo's page is
https://hprewa.itch.io/ludwright-demo. The butler key is the game repo's GitHub Actions secret
`BUTLER_API_KEY` and never appears in the code. This repo has no prod.

## Evaluator

Every run of a game repo's CI, passed or not, is recorded for the evaluator, a page on the repo's
Pages site: `https://<owner>.github.io/<repo>/evaluator/`. It lists every run in a table, newest
first, with filters by verdict and branch and a search. Opening a run shows its verdict and why,
links to the CI run, the commit and the branch's dev build (saying whether that's still this
run's build), and for each test and each web play (keyboard and phone, local and live) its
checkpoint timeline, final state, log with the errors highlighted (a failed log ends with a line
marked `[Ludwright]` saying why, since a hung game's log just stops), and screenshot. Each test's
60 fps clip plays there too (below, "Clips"). Once the game has a style guide, each run shows it as
a mood board: the look, the palette as swatches, the character's height, the outline, and each
reference with what to take from it (below, "Stages"). A note on a run opens a GitHub issue in the
game's repo, prefilled with the run, its verdict and the note.

The game workflow's `record` job does it, after the other jobs (`tools/record_pages.sh`):
`tools/record_run.py` turns the runner's `results/`, the dev job's `web/` (each web play's
output and screenshot), the clip job's `clips/` and the game's style guide into
`runs/<run id>/run.json` and a line in `runs/index.json`. A reference picture is copied into
`references/`, named by its contents so it's stored once however many runs show it, and only
when its licence lets the site publish it. `tools/check_evaluator.js` opens the evaluator on that
site in headless Chromium and checks it shows the run as recorded: the row, the filter, the
verdict, the checkpoints, a highlighted error when it failed, the screenshots, the clips, the
mood board's colours and references, every picture and clip loading in the browser, and the
note's issue link. Only then is it pushed to the
`gh-pages` branch. With deploy off, as in this repo's CI, or in a private repo, it is recorded
into a new site, with the run's dev build beside it and a front page, and checked the same way,
the dev build included; a private repo's then goes to its restricted itch.io page (above), and
otherwise it isn't published. The handover card links the step's run in the evaluator. To try it locally:
`python3 tools/record_run.py <site> --run-id 1 --repo you/game --branch main --commit <sha>`
from a game repo's root after `python3 .ludwright/tools/game.py test`, then serve `<site>` and
open `evaluator/`.

## Clips

The game workflow's `clip` job records a 60 fps clip of each of the game's tests as the test plays
it (`tools/clip.py`), so a person can judge how the game moves without running it. Headless Godot
draws nothing, and with `--headless` Godot's Movie Maker stops before it writes a frame. So the
job runs each test on a virtual screen (Xvfb) with OpenGL drawn in software (Mesa's llvmpipe), on
CI's ordinary runner, with no GPU. Movie Maker writes every frame at a fixed 60 fps however long
each takes to draw, and ffmpeg makes the frames and their sound an H.264 MP4, which phones and
browsers play.

Each clip is checked: Godot wrote frames, the MP4 holds every one at 60 fps, the test passed while
it was recorded, and its frames aren't all the same, since a clip where nothing changes shows
nothing moving, or nothing drawn. A problem fails the job, which judges nothing else: the run's
verdict and the merge don't wait on it. The clips are kept as the run's `clips` artifact, linked
from the run's summary, and the `record` job keeps them with the run, whose page in the evaluator
plays them.

A clip shows the game at 60 fps on any machine, so it says nothing about how fast a device draws
it. A phone's frame rate is measured on the phone, as a handoff: the person opens the dev build
there and reports what its fps counter shows. The counter is still to come (SPEC.md, "Movement
and animation feel").

To try it, from a game repo's root with Xvfb, Mesa's OpenGL and ffmpeg installed (the clip job's
`apt-get install` line in `.github/workflows/game.yml`): `python3 .ludwright/tools/clip.py
record`. With a screen (`DISPLAY` set), Godot draws there instead. It writes `clips/`, which the
starter's `.gitignore` leaves out.

## Planted bugs

A planted bug is a known mistake put in a game on purpose, to show its tests catch it (rule 6: a
test must fail first). Each game repo lists its own in `plants.json`, at its root: what each
breaks, the exact text it changes in which file, what catches it (the hidden tests, the
ludwright.json check, the browser plays or the DECISIONS.md gate) and, for the tests, what the
first failing test should say. `tools/plant.py` reads it, from the game repo's root:

```
python3 .ludwright/tools/plant.py --list      # the plants
python3 .ludwright/tools/plant.py never-wins  # plant one; commit it on a branch of its own, never merged
python3 .ludwright/tools/plant.py check       # needs Godot
```

`check` runs the hidden tests on a fresh copy of the repo, then once per plant on a fresh copy with
that plant in. It passes only when the tests pass on the game as it is, every plant is caught and
says what it should, and every hidden test fails on at least one plant: a test no plant makes fail
may be one that never fails. Plants the browser plays or the DECISIONS.md gate catch are listed,
not run; CI shows them on a branch of their own. The game workflow's tests job runs `check`
whenever a game has a `plants.json`. `tests/fixtures/game_repo/plants.json` has the seven plants the
block cards show, one per block CI can show failing; `tests/test_plant.py` checks the check passes
on it and fails on a plant no test catches, a test no plant fails, a plant that says the wrong
thing, and a game that doesn't pass to begin with.

## Conductor

Each PROGRESS.md step runs through the same loop from chat: the conductor skill
(`.agents/skills/conductor/SKILL.md`) with its helper `tools/conductor.py` (`next`, `start`, `pr`,
`status`, `handover`, `prod`), run from the root of the repo the step is in: this one, or a game
repo, where it also gives the dev link, marks each line of the brief on the handover card as the
stage check in CI marked it, and checks prod. It finds the repo from git's `origin`. The step's
branch records it in PROGRESS.md, so the person's merge both approves and records it, and in a
game repo then publishes prod. The person is Harsh here, and in a game repo the handle its
ludwright.json names. CI checks that record (`tests/test_project_files.py`): every done step has
an evidence line, and "Now" names the next step.

## Skills

Skills live in `.agents/skills/`, one folder each, in the Agent Skills format (agentskills.io),
an open standard shared by coding agents. Claude Code reaches them through symlinks in
`.claude/skills/`; AGENTS.md lists them for agents that don't load skills. `tests/test_skills.py`
checks each skill against the standard's rules and checks that both routes reach it.

## Stages

A game goes through stages (SPEC.md, "The process, end to end"). Each is a skill with a check:
stages 1 to 4 in `tools/stages.py`, which the game's CI runs, so a stage is checked the same way
whichever agent did it; onboarding's in `tools/onboard.py`, run from chat, since it reads the
repo's settings on GitHub. In a game repo, the commands run from its root, with Ludwright in
`.ludwright/`.

| Stage | Skill | Writes | Its check |
| --- | --- | --- | --- |
| 0 Onboarding | `onboarding` | The game's repo and its first files, from Ludwright's starter: the project files, `ludwright.json` with the person and their choices, CI at a pinned Ludwright, and a hello world with its test | `python3 .ludwright/tools/onboard.py check` |
| 1 Brief | `brief` | `design.md`: the game's one-page brief | `python3 .ludwright/tools/stages.py brief` |
| 1 Style guide | `style-guide` | `style-guide.md`: the game's look, its palette in `style/palette.gpl`, the character's height, the outline and 5 to 10 references, shown as a mood board | `python3 .ludwright/tools/stages.py style-guide` |
| 2 Tests first | `tests-first` | `tests/`: a headless test and its web twin for each mechanic, listed as `pending` in `ludwright.json` | `python3 .ludwright/tools/stages.py tests-first` |
| 3 Walking skeleton | `walking-skeleton` | The game's first code: the Godot project, its main scene, the player, one control and the published state | `python3 .ludwright/tools/stages.py walking-skeleton` |
| 4 Feature loop | `feature-loop` | The game's code, one milestone of the brief a step: for each of its pending tests, the smallest change that passes it, a commit each, the test moving to `tests` | `python3 .ludwright/tools/stages.py feature-loop` |

Every stage's skill has the same frame, under its title "Stage <n>: <name>": **Reads and writes**;
**Explain as you go**, for a beginner unless they want it short; **Steps**; **The check**; **The
gate**, what the person approves by merging the step; and **Credit**, for what was adapted from
elsewhere. `tests/test_stages.py` checks the frame (onboarding's, `tests/test_onboarding.py`), and
plants mistakes in a brief and in a game's tests that the checks must catch.

Stage 0, onboarding, comes once per person, then once per game. Before the game's repo exists, it
runs `tools/onboard.py` from Ludwright's own copy in `~/.ludwright-local/ludwright`: `choices`
writes the developer choices from its card to `~/.ludwright-local/choices.json`, `github` says which
account `gh` is signed in as, and `repo` makes the game's repo, public with a README. Then, from the
repo's clone, `onboard.py files` writes a new game repo's first files from Ludwright's starter,
`tests/fixtures/starter/`: the project files with the game's names filled in, `ludwright.json`, CI
pinned at the Ludwright that runs it, and a hello world, a Godot project that says hello, with its
test and web twin; its greeting fades in over a second, so the clip CI records of the test shows
something move. `onboard.py pages` starts the `gh-pages` branch and turns Pages on, so the first
CI run's dev build goes live, and `onboard.py check` says which of the nine things onboarding sets
up are done, from the repo's files to itch.io serving main's commit (`onboard.py check pages`, one
of them). What only the person can do, from making accounts to storing the itch.io key, is in the
skill's `references/handoffs.md`. The hello world's test checks no mechanic of a brief, so stage 2
takes it out, with its twin.

The brief's shape is in `.agents/skills/brief/references/design-template.md`, with a finished
example beside it. Every mechanic has a check a test can see: a value the game publishes (the
state contract, below), in backticks, at one of the four checkpoints.

The style guide comes after the brief, still in stage 1, and before anything is drawn: every
later image is checked against it. `style-guide.md` has five sections: Look, one line that settles
how anything should look; Palette, each colour's role, with the colours in `style/palette.gpl`, a
GIMP palette that art tools read, never with #FF00FF, the asset factory's key colour; Character
height, in pixels, the size of the player's grey box; Outline; and References, 5 to 10, each with
the one thing to take from it. The game repo is public, so a reference's picture goes in
`style/references/` only under a licence that lets anyone publish it (own work, CC0, CC BY, CC BY-SA
or public domain); anything else stays a link. `style/` sits outside the Godot project, which never
imports it. The person approves the look on the evaluator's mood board. The template and an example,
Boat Cat's, are in `.agents/skills/style-guide/references/`.

Stage 2 writes a test for each mechanic before it's built: `<name>_test.gd`, whose
`# Checks:` line names the mechanic in design.md's words, and its web twin, `<name>_web.js`,
the same plan in a browser. Each stays in `pending` until its mechanic is built, and its check
runs each pending test on the game as it is: it must fail at a checkpoint, as a test of a missing
mechanic should, and never pass, stop on an error of its own, or be BLOCKED or REPLAN. The example
tests, for the brief's example, are in `.agents/skills/tests-first/references/example/`. Pending
tests run fast, at a fixed 60 frames a second but as fast as the machine goes, since only where
they fail matters; every other test runs in real time.

Stage 3 builds the walking skeleton: the smallest game that runs from its first screen into play,
with the player, one control and every value of the brief published. Its check boots the game
alone for its first 2 seconds, which must print no error and no warning (the clean boot the bench
measures too, `runner/run.py`'s `boot()`), then needs each test of a START or READY mechanic to
pass, from `tests`, and every test still pending to fail as in stage 2. Boat Cat's skeleton, the
example, is a test fixture, `tests/fixtures/boat_cat_skeleton/`, as Godot projects in this repo are.

Stage 4 builds the rest, one milestone of the brief a step: for each of its pending tests in turn,
the smallest change to the game that passes it, in a commit of its own, and the test moved to
`tests`, its twin to `web_tests`; the person plays the milestone once, at its gate. Its check holds the
walking skeleton check's rules and adds three: every test in `tests` passes, in real time; no run
prints an error or a warning, whether the boot, a test in `tests` or a pending test; and a branch
that changes the game leaves the tests as the default branch has them where it started, since the
builder reads tests and never edits them (a branch that changes only the tests is a step of its
own, which the person's merge approves). It then marks each line of the brief for the handover
card: a mechanic is built when its tests pass from `tests`, broken when one fails, and missing
while its test is pending, and each Keep and Avoid line is not assessed, since a person's play
checks those, and so is each piece of the brief's world. A branch builds one milestone, the next:
the check fails one that builds two, or skips ahead, and says where the milestones stand for the
card. The example, Boat Cat's first pass, is a change to the skeleton fixture:
`.agents/skills/feature-loop/references/example.diff`.

The game workflow's `tests` job runs `python3 .ludwright/tools/stages.py ci` after the tests, even
when they failed: the brief check once the game has a `design.md`, and the style guide check once
it has a `style-guide.md`, then the check of the furthest stage the game has reached, which holds
the earlier one's: the tests-first check once
`ludwright.json` has a `pending` list, and the feature loop check once a test of a START or READY
mechanic is in `tests`, as a walking skeleton is the loop's first pass. The conductor's `handover`
reads the brief's marks from that job's log, for the card. Each test plays once in that job:
`game.py test` keeps its runs in `results/runs.json` with a hash of the game and its tests, and the
feature loop check uses them while that hash still matches, rather than play every test again.

## Slots and modules

Each stage is a slot, filled by a module (SPEC.md, "Plug and play: slots and modules"). A module is
a folder with its instructions, its evals and a manifest, `module.json`. The stage skills are the
slots' default modules, each with its manifest beside its SKILL.md; other modules go in `modules/`.
`python3 tools/modules.py check`, in Ludwright's CI, reads every manifest, refuses one that adapts
or copies work under a licence other than MIT, Apache-2.0 or BSD, and runs each module's evals: the
slot's own check on fixtures, passing on the module's work and failing on a planted bug. A game
picks another module with `"modules": {"brief": "brief-standin"}` in its ludwright.json, which
`game.py check` refuses when that module isn't in the Ludwright the game pins or fills another
slot; each stage skill starts by asking `python3 .ludwright/tools/modules.py which <slot>` which
instructions to follow. `tests/fixtures/modules/` holds a stand-in brief module and three planted
ones for `tests/test_modules.py`.

## Updates

Changes reach Ludwright and its games without an agent in CI (SPEC.md, "Plug and play: slots and
modules", Updates). Each is a pull request a person merges. `tools/upstream.py` does the reading,
and `tests/test_updates.py` plants each case.

- **Upstream of the modules.** Each week, `.github/workflows/upstream.yml` runs `python3
  tools/upstream.py watch --issues`. For each source in the modules' manifests, it clones the
  source and reads the commits since the pin in the files the module draws on. It opens or updates
  one issue per module with changes, "Upstream changes for the <module> module", and closes it
  once the module has taken them. When a source's licence file is no longer the one recorded, it
  opens a blocking issue, "Licence changed upstream: <source>". Nothing more is taken from that
  source until Harsh settles it, by closing the issue as completed (the new licence allows it) or
  as not planned (it doesn't). `python3 tools/upstream.py changes <module>` prints the diff of the
  files drawn on since the pin, and nothing else. The maintainer skill `module-update`
  (`.agents/maintainer/module-update/SKILL.md`) takes it from there, in chat: it says nothing
  relevant changed, or proposes edits on a branch, with the module's evals before and after.
- **Dependencies.** Dependabot (`.github/dependabot.yml`) bumps the GitHub Actions the workflows
  pin, and Playwright, which `package.json` pins exactly and the game workflow installs with
  `npm ci`. Godot and its CI image stay pinned by hand (`tools/check_godot.sh`).
- **Games.** The starter gives each game `.github/workflows/ludwright-update.yml`. Each week, it
  calls `.github/workflows/update.yml` at the game's pin, which runs `python3
  .ludwright/tools/upstream.py behind --issue`. While Ludwright's main is ahead of the pin, the game
  has one issue, "Ludwright has updates", with each change as a line. The issue closes once the
  game pins main's newest commit. "update Ludwright" in chat runs `python3
  .ludwright/tools/conductor.py update`, which fetches Ludwright's main into `.ludwright/` and
  hands over to the newest commit's conductor. That conductor moves every pin of Ludwright in the
  game's workflows on a branch of their own, `claude/update-ludwright-<commit>`, and adds the
  starter's workflows the game lacks. CI and the dev build run on that branch like any step's.
  The person's merge approves the update; reverting that merge rolls it back. A game that pins a
  Ludwright from before `update` existed, like the demo, first checks `.ludwright/` out at
  Ludwright's main; its first update also adds the weekly check.

## Scout

The scout looks for outside work that could fill a slot better (SPEC.md, "Plug and play: slots
and modules", The scout). It's a maintainer skill, `.agents/maintainer/scout/SKILL.md`, run from
chat in this repo: at the start of each part, and when the "Scout due" issue is open.

- It searches the directories in its references, slot by slot, and reads each candidate's
  licence file, in the candidate's own repo, and every file. It never installs or runs anything.
- It writes `scout/<date>.md`, with a table of candidates per slot or stage: each one's slot,
  what it does, its licence with a link to the file read, its last update, security notes, and a
  verdict with its reason (module candidate, trial first, ideas only or not adopted). It opens a
  pull request for the report.
- `python3 tools/scout.py check`, in CI, refuses a report with a candidate missing any of those.
  It also refuses a slot SPEC.md doesn't name, and a module candidate unless its licence is MIT,
  Apache-2.0, BSD-2-Clause or BSD-3-Clause, by its SPDX id, or it is a service nothing is copied
  from.
- The first report, `scout/2026-12-21.md`, done by hand, is the skill's seed. Its directories are
  the skill's references, and the next report reads its candidates again. The check leaves it as
  it was written.
- On the first of each month, `.github/workflows/scout.yml` runs `python3 tools/scout.py due
  --issue`. While no report is from that month, one issue, "Scout due", says so. The report's
  pull request closes it, and so does the next run once a report from that month exists.
- A candidate Harsh picks becomes a module in the part that needs it, through the module path
  above. `tests/test_scout.py` plants each case.

## State contract

Hidden tests read only a JSON state file the game publishes, drive it with real keys and check
START, READY, PROGRESS and COMPLETION; web tests play the same plan in a browser. See
`contract/CONTRACT.md`. A game publishes its state with `contract/wright_state.gd`, and its tests
extend `contract/wright_test.gd`. The demo, in its own repo, is the smallest game that keeps it;
`tests/fixtures/game_repo` is a frozen copy of it, which Ludwright's own tests and CI run.

## WrightBench runs

`bench/` runs a system on a task and scores it (bench/README.md). A run starts with one prompt to
a fresh Claude Code, pointing at `bench/START.md`, which holds all of its setup; the tasks' prompts
are in `bench/tasks/`. `bench/handback.ps1` packs what the system made with its session's
transcript, on Windows, where runs happen; `bench/score.py` plays it with the task's hidden tests
from the private task repo, headless and in a browser, and reads the transcript for model, tokens,
minutes and the times a person stepped in.

## Licence

MIT: see `LICENSE`. Each game made with Ludwright lives in its own repo, under a licence its developer chooses.
