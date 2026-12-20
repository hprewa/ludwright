# Ludwright and WrightBench

- **Ludwright**: a gated process for making Godot 4.8 games with agents, one step at a time.
- **WrightBench**: a benchmark that scores agent systems by playing the games they make, using hidden tests.

Games made with Ludwright live in repos of their own; this one holds the platform and the benchmark harness.

Start with `AGENTS.md` (how to work here), then `SPEC.md` (what we build and why), `PLAN.md` (the
parts, in order) and `PROGRESS.md` (where we are, step by step). `DECISIONS.md` logs every
non-obvious choice. `spikes/` holds the headless physics and input probes that proved Godot runs
in the cloud workspace:

```
godot --headless -s spikes/probe.gd        # exit 0: player landed and moved
godot --headless -s spikes/input_probe.gd  # exit 0: held right arrow was read
```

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

## CI

Every push to every branch runs `.github/workflows/tests.yml`, in the godot-ci image
(`barichello/godot-ci:4.8`, pinned by digest), as two jobs:

- `ludwright`: Ludwright's own checks (`tools/ci.sh`). The Godot binary must be the official 4.8
  build (version and SHA-512, `tools/check_godot.sh`); then the tests of the runner and the tools
  run, then the probes through the runner. `results/` is kept as the `ludwright-results` artifact.
  One of the tests fails if a game or a game asset lands in this repo (`tests/test_no_game.py`):
  a Godot project or scene outside `tests/fixtures/`, an image, sound, model, font or video file
  anywhere, or a `ludwright.json` at the root. Then the DECISIONS.md gate (below, "Process gates").
- `game`: the game workflow (below), on the test fixture `tests/fixtures/game_repo`, a frozen copy
  of the demo laid out as a game repo, with deploy off: its tests, web export and browser checks
  run, and nothing is published. A game repo calls the workflow at a pinned commit; this repo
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
- `tests`: hidden tests, run headless by the runner (`contract/CONTRACT.md`).
- `web_tests`: the same plans, played in a browser by `tools/check_web.js`.
- `itch`: the game's itch.io page. Without it there is no prod.

Every job checks Ludwright out into `.ludwright/` at the pinned commit, so a game runs the scripts
of the version it pins, and moves to a newer Ludwright by changing that commit. Godot skips
folders whose names start with a dot, so `.ludwright/` never gets into the game. The jobs:

- `tests`: checks that `DECISIONS.md` only grew at the bottom (below, "Process gates"), the
  pinned Godot and `ludwright.json`, then runs the game's tests through the runner. `results/` is
  kept as the `results` artifact.
- `web`: exports the game with Godot's single-threaded Web export (`tools/export_web.sh`) to
  `build/web/`, with `build.txt` naming the branch and commit.
- `dev`: plays each web test on the export in headless Chromium, with the keyboard and on an
  emulated phone by touch, publishes it (below), waits until Pages serves this commit, and plays
  the live page the same two ways.
- `prod`: on the default branch, after `dev` passes, if `ludwright.json` names an itch.io page:
  publishes the same build there (below).

Ludwright's own CI calls the workflow with two inputs a game repo leaves alone: `path`, the game
repo's folder inside the checkout (default `.`), and `deploy` (default `true`), which publishes to
Pages and itch.io. The demo, https://github.com/hprewa/ludwright-demo, is a game repo set up this
way; its README shows how to run its tests locally.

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
is in the run's summary, and `https://<owner>.github.io/<repo>/` lists every branch's build. For
the demo: https://hprewa.github.io/ludwright-demo/. This repo publishes none.

## Prod builds

When a pull request is merged into `main` and its dev build passes, the `prod` job pushes the same
build to the game's itch.io page with butler (`tools/push_itch.sh`): the `html5` channel, tagged
with the commit. It waits until itch.io serves that build. The demo's page is
https://hprewa.itch.io/ludwright-demo. The butler key is the game repo's GitHub Actions secret
`BUTLER_API_KEY` and never appears in the code. This repo has no prod.

## Conductor

Each PROGRESS.md step runs through the same loop from chat: the conductor skill
(`.agents/skills/conductor/SKILL.md`) with its helper `tools/conductor.py` (`next`, `start`, `pr`,
`status`, `handover`, `prod`), run from the root of the repo the step is in: this one, or a game
repo, where it also gives the dev link and checks prod. It finds the repo from git's `origin`. The
step's branch records it in PROGRESS.md, so Harsh's merge both approves and records it, and in a
game repo then publishes prod. CI checks that record
(`tests/test_project_files.py`): every done step has an evidence line, and "Now" names the next
step.

## Skills

Skills live in `.agents/skills/`, one folder each, in the Agent Skills format (agentskills.io),
an open standard shared by coding agents. Claude Code reaches them through symlinks in
`.claude/skills/`; AGENTS.md lists them for agents that don't load skills. `tests/test_skills.py`
checks each skill against the standard's rules and checks that both routes reach it.

## State contract

Hidden tests read only a JSON state file the game publishes, drive it with real keys and check
START, READY, PROGRESS and COMPLETION; web tests play the same plan in a browser. See
`contract/CONTRACT.md`. A game publishes its state with `contract/wright_state.gd`, and its tests
extend `contract/wright_test.gd`. The demo, in its own repo, is the smallest game that keeps it;
`tests/fixtures/game_repo` is a frozen copy of it, which Ludwright's own tests and CI run.

## Licence

MIT: see `LICENSE`. Each game made with Ludwright lives in its own repo, under a licence its developer chooses.
