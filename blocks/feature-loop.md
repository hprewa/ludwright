# Feature loop

## What it is

Stage 4 of a game, one step for each milestone of the brief, one pass for each mechanic in it. The
feature-loop skill (`.agents/skills/feature-loop/`) takes the milestone's tests still pending, one
at a time, makes the smallest change to the game that passes each, in a commit of its own, and
moves it into `tests`; you play the milestone once. `tools/stages.py feature-loop` checks the pass:
everything the walking skeleton check needs, every test in `tests` passing, no error or warning in
any run, the tests as main has them, and one milestone on the branch, the next. Then it marks each line of the brief built, missing, broken
or not assessed, and the conductor puts those marks on the handover card.

## Why it's there

A game built one mechanic at a time stays playable after every pass. Each change is small enough
to see, and when something breaks, there's one place to look. The tests were written and approved
before the code, so they're the brief's promise: a builder who edited a test to make it pass would
prove nothing, and the check stops that. Every earlier test runs again in every pass, so a new
mechanic that breaks an old one is caught the day it happens, not at the end.

## See it work

There is no planted run yet: no game repo is in stage 4 until a game goes through stage 3. To
watch the check, lay out Boat Cat's first pass the way `tests/test_stages.py`'s `boat_cat_pass()`
does: its skeleton (`tests/fixtures/boat_cat_skeleton/`) on main, and the skill's example
(`references/example.diff`) on a branch. Run `python3 .ludwright/tools/stages.py feature-loop`: it
passes, with 4 of the brief's 8 mechanics built. Now change the `-` in the line that slides the
cat left to a `+` and run it again: it fails, saying "slide_left_test.gd fails at PROGRESS",
because a pass must keep every earlier test passing. Ludwright's own tests plant 6 such mistakes.

## Your part

Play the dev build and try the new mechanic, the one the handover card marks "new in this step".
The card also says what's still missing. If the new mechanic doesn't work the way you pictured,
say what's off, and it's fixed on the same branch. Approve it by merging the step. Then ask for the
next one, until nothing is missing.

## How to check it

`python3 -m unittest tests.test_stages` (with Godot 4.8 in `GODOT`): the fixture game passes and
its brief's lines are marked built; Boat Cat's first pass passes on its own branch, with sliding
right marked "new in this step"; and each planted mistake fails for its reason: a test left pending
that passes, a twin left out of `web_tests`, an earlier test broken, a warning in play, an error
only a pending test reaches, and a test edited along with the game.
