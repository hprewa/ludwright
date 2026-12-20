# Runner

## What it is

`runner/run.py` starts Godot headless (no window) with one test script and a time limit, saves
everything Godot prints as a log, and writes one line of results to `results/results.jsonl`: the
verdict, the reason, the checkpoints reached, the game's last state, the log's path.

## Why it's there

An agent saying "done" proves nothing. The runner plays the game the way a player would, with real
key presses, and records what happened. A game that freezes would block a check forever, so the
runner kills it at the time limit (60 s by default) and says so.

## See it work

Planted bug `hang` (`plant.py hang`): the game freezes forever once play starts.
[Open its run in the evaluator](https://hprewa.github.io/ludwright-demo/evaluator/#run=50619218315). You'll see FAIL, "still running after 60 s":
the timeline reaches START, READY and PROGRESS, then the log just stops; the runner killed Godot
instead of waiting, and the log's last line, marked as Ludwright's, says why.

## Your part

None day to day. When a run fails, open it in the evaluator and read the reason first.

## How to check it

`GODOT=$(tools/get_godot.sh) python3 -m unittest tests.test_failure_cases`: a passing game,
a failing test, a crash and a hang each give their own outcome. `tests/test_plant.py` checks
the `hang` plant fails the same way here.
