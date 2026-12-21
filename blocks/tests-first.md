# Tests first

## What it is

Stage 2 of a game: before any mechanic is built, each one in `design.md` gets a test that will
say when it works. The tests-first skill (`.agents/skills/tests-first/`) writes, for each row of
the brief's "Mechanics and their checks", a headless test, `tests/<name>_test.gd`, whose
`# Checks:` line names the mechanic, and its web twin, `tests/<name>_web.js`, the same plan
played in a browser with keys and on a phone by touch. They wait in `ludwright.json`'s `pending`
list until their mechanic is built. `tools/stages.py tests-first` checks them.

## Why it's there

A test written after the code tends to check what the code does; written first, it checks what
the brief says. Each pending test is then the target of one step of stage 4, and "built" means
its test passes. A test that passes before its mechanic exists checks nothing, so the check runs
every pending test on the game as it is and needs it to fail, at a checkpoint: not on a mistake
in the test itself, which the runner alone would count as an ordinary failure.

## See it work

There is no planted run yet: no game repo has a pending test until a game goes through stage 2.
To watch the check, in a game repo with a pending test, make
the test pass something the game already does, or misspell a value in it (`state.progress.x.length()`),
and run `python3 .ludwright/tools/stages.py tests-first`: it says the test "passes, though it is
pending", or "has a script error at line" and the line. Ludwright's own tests plant 20 mistakes,
and run pending tests on the fixture game, which can't move back: the test of moving back fails
at PROGRESS, as it should.

## Your part

Read the table of tests the agent shows you: one per mechanic, with what it does, in the brief's
words. If a test doesn't play the way you'd play, say so. Approve them by merging the step.

## How to check it

`python3 -m unittest tests.test_stages` (with Godot 4.8 in `GODOT`): the fixture passes, each
planted mistake fails for its reason, pending tests that pass, break or stop on an error are
caught on the fixture game, and the skill's example tests, all pending, fail at START on a game
that isn't made yet.
