# Brief

## What it is

Stage 1 of a game: `design.md`, its one-page brief. The brief skill (`.agents/skills/brief/`)
writes it from your idea and one round of questions: the core loop, the world in grey boxes and
its camera, the controls, how you win and lose, the values the game publishes for its tests, each mechanic with the check a test will
use and the milestone it's built in, and what to keep, what to avoid and what to leave out. `tools/stages.py brief` checks it.

## Why it's there

Everything after it is built from it: a test for each mechanic, from its check; a skeleton that
publishes its values; then the mechanics, in its order. An idea in your head can't be tested, but
a mechanic whose check names a number a test can watch, such as `progress.lives`, can. Keep,
Avoid and Out of scope keep the game the one you asked for, and small enough to finish.

## See it work

There is no planted run yet: the demo's `design.md` was written before the brief had this shape,
and moves to it when the demo next updates its Ludwright. To watch the check catch a mistake, in
a game repo with a `design.md`, empty one mechanic's check and run
`python3 .ludwright/tools/stages.py brief`: it fails with "it has no check" and the row. Ludwright's
own tests plant 19 such mistakes.

## Your part

Answer the questions, or say "you pick". Read the brief, check each line marked *(guessed)*, and
approve it by merging its step, or say what to change.

## How to check it

`python3 -m unittest tests.test_stages`: the fixture's brief passes, each planted mistake fails for
its reason, the skill's example passes, and its template fails until it's filled.
