# Conductor

## What it is

`tools/conductor.py` and its skill (`.agents/skills/conductor/`) run each PROGRESS.md step from
chat: a fresh branch from main, the change and its test, a pull request, green CI, then a
handover card with the dev build, the run in the evaluator, and each check marked built, missing,
broken or not assessed. After you merge, it checks prod.

## Why it's there

The same loop for every step, so nothing is skipped: you never get a red build, and every step
ends with something you can play or open. The card says plainly what was not checked.

## See it work

There is no planted run: the conductor runs in chat, not in CI. Its handover card links each step's
run in the evaluator, and refuses a check marked anything but built, missing, broken or not
assessed, so a step can't be reported as "done" without saying how.

## Your part

Ask for the next step, read the card, play the build, and merge or ask for fixes.

## How to check it

`python3 -m unittest tests.test_conductor`: the card, its marks, and repos with and without a game.
