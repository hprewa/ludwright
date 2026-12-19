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
python3 -m unittest discover tests       # the runner's own tests (run real Godot)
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

GitHub Actions (`.github/workflows/tests.yml`) runs `tools/ci.sh` on every push to every branch.
It runs inside the godot-ci image (`barichello/godot-ci:4.8`, pinned by digest), checks that the
Godot binary is the official 4.8 build (version and SHA-512), runs the runner's tests, then runs the
probes and the demo through the runner. `results/` is kept as the run's `results` artifact. Run the
same thing locally with `GODOT=$(tools/get_godot.sh) tools/ci.sh`.

## Dev builds

After the tests pass, CI exports every game in `games/` that has an `export_presets.cfg`, using
Godot's single-threaded Web export (`tools/export_web.sh`). It plays the export in headless Chromium
(`tools/check_web.js`, the same four checkpoints, read from `window.wrightState`; once with the
keyboard, once on an emulated phone holding a finger on the game) and publishes it
to the `gh-pages` branch under `dev/<branch>/` (`tools/deploy_pages.sh`). Then it plays the live
page as well. The dev link is
`https://hprewa.github.io/ludwright/dev/<branch, with / as ->/`, and is shown in the run's summary.
https://hprewa.github.io/ludwright/ lists every branch's build.

## Prod builds

When a pull request is merged into `main` and its dev build passes, CI pushes the same web build to
itch.io with butler (`tools/push_itch.sh`). It goes to the `html5` channel, tagged with the commit,
and CI waits until itch.io serves that build. A game opts in with `games/<game>/itch_target`, one
line naming its page as `<user>/<game>`. Every branch's CI checks those files offline. The butler
key is the GitHub Actions secret `BUTLER_API_KEY` and never appears in the code.

## Conductor

Each PROGRESS.md step runs through the same loop from chat: the conductor skill
(`.agents/skills/conductor/SKILL.md`) with its helper `tools/conductor.py` (`next`, `start`, `pr`,
`status`, `handover`, `prod`). The step's branch records it in PROGRESS.md, so Harsh's merge both
approves and records it, and then publishes prod. CI checks that record
(`tests/test_project_files.py`): every done step has an evidence line, and "Now" names the next
step.

## Skills

Skills live in `.agents/skills/`, one folder each, in the Agent Skills format (agentskills.io),
an open standard shared by coding agents. Claude Code reaches them through symlinks in
`.claude/skills/`; AGENTS.md lists them for agents that don't load skills. `tests/test_skills.py`
checks each skill against the standard's rules and checks that both routes reach it.

## State contract

Hidden tests read only a JSON state file the game publishes, drive it with real keys and check
START, READY, PROGRESS and COMPLETION. See `contract/CONTRACT.md`. `games/contract_demo` is the
smallest game that keeps it:

```
python3 -m runner.run contract/demo_test.gd --project games/contract_demo
```

## Licence

MIT: see `LICENSE`. Each game made with Ludwright lives in its own repo, under a licence its developer chooses.
