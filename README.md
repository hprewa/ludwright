# Ludwright and WrightBench

- **Ludwright**: a gated process for making Godot 4.8 games with agents, one step at a time.
- **WrightBench**: a benchmark that scores agent systems by playing the games they make, using hidden tests.

Start with `SPEC.md` (the plan), then `PROGRESS.md` (where we are). `DECISIONS.md` logs every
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
python3 -m runner.run spikes/probe.gd    # prints the JSON line; exit 0 pass, 1 fail, 2 no Godot
python3 -m unittest discover tests       # the runner's own tests (run real Godot)
```

A test passes when Godot exits with code 0 before the timeout (`--timeout`, default 60 s).
Every run gets one `outcome`: `pass`, `fail` (Godot exited with another code), `crash` (Godot was
killed by a signal or its crash handler ran) or `timeout` (Godot was killed at the timeout).
`tests/fixtures/` holds a failing test, a crashing game and a hanging game that prove each one.

Each record has: `test`, `project`, `passed`, `outcome`, `exit_code`, `timed_out`, `timeout_s`,
`duration_s`, `result` (the last `RESULT ...` line the test printed), `checkpoints` (reached, in
order), `failed_checkpoint`, `log`, `state` (the game's last published state), `godot`
(version) and `started_at`.

## State contract

Hidden tests read only a JSON state file the game publishes, drive it with real keys and check
START, READY, PROGRESS and COMPLETION. See `contract/CONTRACT.md`. `games/contract_demo` is the
smallest game that keeps it:

```
python3 -m runner.run contract/demo_test.gd --project games/contract_demo
```
