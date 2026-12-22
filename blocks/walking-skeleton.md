# Walking skeleton

## What it is

Stage 3 of a game: its first code. The walking-skeleton skill (`.agents/skills/walking-skeleton/`)
builds the smallest version of the game that runs from end to end: the Godot project, its main
scene, the brief's world in grey boxes with its camera, the player as a plain shape, one control that moves it, and the state the tests read, with
every value the brief lists. `tools/stages.py walking-skeleton` checks it: the game boots clean,
the tests of its START and READY mechanics pass, and the tests still pending fail as they should.

## Why it's there

Every mechanic of stage 4 hangs on the skeleton, so it has to be right before any of them is
built, and small enough to see that it is. A clean boot is the first thing anyone sees of a game,
and the first thing the bench scores: the game's first 2 seconds, alone, with no error and no
warning in Godot's log. Publishing every value of the brief from the first frame means each
pending test can read the game and fail at its checkpoint, not stop on a value that isn't there.

## See it work

There is no planted run yet: no game repo has a skeleton until a game goes through stage 3. To
watch the check, take Boat Cat's skeleton, the skill's example (`tests/fixtures/boat_cat_skeleton/`,
with the brief's and the tests-first skill's examples, laid out the way `tests/test_stages.py`'s
`boat_cat()` does), give its `main.gd` a `_ready()` that calls `push_warning("hello")`, and run
`python3 .ludwright/tools/stages.py walking-skeleton`: it fails, saying "the game's first 2 seconds
print 1 warning: WARNING: hello", with the boot's log. Ludwright's own tests plant 11 mistakes in
the fixture game, a finished game whose one test checks its START and READY mechanics too.

## Your part

Play the dev build for 30 seconds: it starts on its first screen, play begins, and the one control
moves the player. Nothing else works yet, and the handover card says what. If it doesn't start or
move the way you pictured, say so. Approve it by merging the step.

## How to check it

`python3 -m unittest tests.test_stages` (with Godot 4.8 in `GODOT`): the fixture game passes, each
planted mistake fails for its reason, and Boat Cat's skeleton passes with the tests-first skill's
example tests: title and play pass, sliding left (its one control) passes too, and the 5 others
fail at their checkpoints. `python3 -m unittest tests.test_runner` checks the clean boot itself.
