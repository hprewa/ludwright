# Verdicts

## What it is

Every run ends with one word, which says what to do next:

| Verdict | Meaning | Next |
| --- | --- | --- |
| PASS | The test passed | Carry on |
| FAIL | The game is wrong: a check failed, it crashed, or it hung | Fix the game |
| BLOCKED | The run couldn't happen: Godot, the test or the game is missing | Fix the setup |
| REPLAN | The test is wrong, not the game | Fix the test or the plan |

## Why it's there

"It failed" isn't enough to act on. Fixing the game when the test is wrong wastes a step, and so
does rewriting a test when Godot is missing. The verdict sends the work to the right place.

## See it work

Planted bug `unknown-checkpoint` (`plant.py unknown-checkpoint`): the test asks for a checkpoint
called FINISHED, which the contract doesn't have. [Open its run in the evaluator](https://hprewa.github.io/ludwright-demo/evaluator/#run=50618606144).
You'll see REPLAN, not FAIL: "unknown checkpoint FINISHED (use START, READY, PROGRESS,
COMPLETION)". The game is fine; the test needs fixing.

## Your part

When you read a run, start from its verdict: FAIL means the game, REPLAN the test, BLOCKED the setup.

## How to check it

`python3 -m unittest tests.test_verdicts`: a planted case for each verdict and each way to get it.
