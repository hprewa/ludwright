# CI

## What it is

GitHub Actions runs the same checks on every push to every branch, through Ludwright's game
workflow (`.github/workflows/game.yml`): `game / tests`, `game / web`, `game / clip`,
`game / dev` and `game / record`, and on main `game / prod`. It also enforces the process
gates: DECISIONS.md may only grow at the bottom (`tools/gates.py decisions`), and main takes
merges only through a pull request whose checks are green (a GitHub ruleset, checked by
`tools/gates.py ruleset`).

## Why it's there

Checks on someone's own machine can be skipped or differ. CI runs them the same way every time,
where everyone can see them, and the ruleset means nothing reaches main without them. Rewriting
an old decision would hide why something was done, so the record only grows.

## See it work

Planted bug `old-decision-edited` (`plant.py old-decision-edited`): an old line of DECISIONS.md is
rewritten. [Open its run in the evaluator](https://hprewa.github.io/ludwright-demo/evaluator/#run=50619221347). You'll see FAIL, "the tests job
failure before any test ran": the gate stopped the run before anything else. The CI run link
shows the gate's own message, naming the changed line.

## Your part

Merge only green pull requests; the ruleset won't let you merge a red one anyway. Add your own
decisions at the bottom of DECISIONS.md.

## How to check it

`python3 -m unittest tests.test_gates`, and `python3 tools/gates.py ruleset` to read main's
rules back from GitHub.
