# Failure fingerprints

## What it is

Whenever one of Ludwright's scripts finds a failure (a stage check's problem, a test that fails, a
step onboarding can't finish, a dev build you turned down), it records a failure fingerprint: one
row of values from fixed lists, such as the slot, the check that caught it, Ludwright's reason code
for it (BOOT_WARNING, TEST_EDITED, ...) and Godot's own error type, with how many tries and minutes
it has cost so far. Never the error's text, a name, a path or anything else about you or your game.
The script sends what's waiting as it ends, to a collection script Ludwright's maintainer reads,
and says so in one line. `tools/fingerprints.py` makes the rows and is the only file that sends
them; README.md's "What Ludwright collects" lists every field and value.

## Why it's there

Ludwright gets better by seeing where its skills fail people, and a failure that costs many people
many minutes is the next thing to fix. Two games that hit the same failure send the same row, so
the rows can be counted without knowing anything about either game. They hold only codes, so no
personal data can get in: the schema is closed, its lists are in `fingerprints/`, and the
collection script drops any row with a field or value outside them.

## See it work

There is no planted run: the demo was onboarded before sharing was one of its choices, so it shares
nothing, and its evaluator shows "None" under each run's failure fingerprints. In a game that
shares, fail a stage check on purpose, then run `python3 .ludwright/tools/fingerprints.py preview`:
the row is there, exactly as it will be sent, and the next run's line says it went. In CI, each
run's evaluator page lists the rows its tests job recorded.

## Your part

Nothing: it is on unless you turned it off at onboarding. To stop it, say "turn off sharing" (your
agent runs `python3 .ludwright/tools/fingerprints.py off` and commits ludwright.json), or set
`LUDWRIGHT_TELEMETRY=off` or `DO_NOT_TRACK=1`, on your machine or as a variable in your repo's
settings for CI. When you turn a dev build down, say which of the evaluator's reasons it was
(controls, looks, ...): your agent records it with `conductor.py reject`.

## How to check it

`python3 .ludwright/tools/fingerprints.py preview` shows whether sharing is on and why, the rows
waiting to go, and those sent from your machine in the last 30 days. Here, `python3 -m unittest
tests.test_fingerprints` follows rows from a failing check to a stand-in endpoint, checks no name,
path, email, token or error text gets in, and that each switch stops it; `node
tests/collect_gs_test.js` runs the collection script.
