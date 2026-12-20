# State contract

## What it is

A game publishes a small JSON state every frame (`contract/wright_state.gd`): which screen it's
on, whether play and input are on, and its progress. Tests read only that, and check four
checkpoints in order: START (the state is valid), READY (play can begin), PROGRESS (input changed
something) and COMPLETION (the goal is reached). `contract/CONTRACT.md` has the rules.

## Why it's there

Tests that read pixels or a game's insides break whenever the art or the code changes. The
contract is a promise between the game and its tests that stays the same, so any game can be
tested the same way, headless and in a browser.

## See it work

Planted bug `no-progress-state` (`plant.py no-progress-state`): the game stops publishing its
progress. [Open its run in the evaluator](https://hprewa.github.io/ludwright-demo/evaluator/#run=50618609401). You'll see FAIL at the very first
checkpoint, "START not reached within 60 frames": the game runs, but without a valid state no
test can trust anything it reports. Open "Final state the game published" to see what's missing.

## Your part

When you ask for a new game or mechanic, say what winning and progress mean: they become what
the game publishes and what its tests check.

## How to check it

`GODOT=$(tools/get_godot.sh) python3 -m unittest tests.test_state_contract`.
