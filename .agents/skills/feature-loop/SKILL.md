---
name: feature-loop
description: "Stage 4 of making a game with Ludwright, repeated once for every milestone of the brief: on one branch, for each of the milestone's pending tests in turn, make the smallest change to the game that passes it, in a commit of its own, keep every earlier test passing with no error or warning in any run, never edit a test, and hand over a card that marks each line of the brief built, missing, broken or not assessed. Use once the walking skeleton is approved, or when someone asks for a game's next mechanic or feature."
license: "MIT. Parts are adapted from Claude Code Game Studios, also MIT; CREDITS.md has its notice"
---

# Stage 4: Feature loop

The fourth stage of every game (SPEC.md, "The process, end to end"), and the one that repeats: once
for every milestone of the brief, until no test is pending. Each step is one milestone, on one
branch: for each of its pending tests in turn, the smallest change to the game that passes it, in a
commit of its own, with every earlier test still passing; then one dev build the person plays
before they merge it. Small passes keep every change easy to see, to test and to undo; a gate per
milestone, not per mechanic, keeps the person's turns to the moments there is something new to
play. Boat Cat's first real run (Ludwright's step 5.6) took ten pull requests for ten mechanics, one
gate each, which is too many turns for a bigger game.

In a game repo, Ludwright sits in `.ludwright/` at the commit the game pins, so this skill's files
are under `.ludwright/.agents/skills/feature-loop/`.

**This stage's module.** This skill is the feature-loop slot's default module (SPEC.md, "Plug and play").
In a game repo, run `python3 .ludwright/tools/modules.py which feature-loop` first: when it names another
file, the game's ludwright.json chose another module for this slot, so follow that file instead
of this one.

**Failure fingerprints.** This stage's check (`stages.py feature-loop`) and `game.py test` record each
problem they find as an anonymous failure fingerprint: a row of codes from fixed lists, with
nothing about the game or the person (README.md, "What Ludwright collects"). They send what waits
as they end, while the game's "share fingerprints" choice is on, and say so in one line; every
network call that sends them is in `tools/fingerprints.py`. There is nothing to run for it. If the
person says "turn off sharing", run `python3 .ludwright/tools/fingerprints.py off` and commit
ludwright.json.

## Reads and writes

- Reads: `design.md`, above all the row of the mechanic being built, Controls, Published state, and
  Keep and Avoid; `ludwright.json`, for the game's folder and the `"pending"` list; the next pending
  test and its web twin, to see what they look for; the tests in `"tests"`, which must keep passing;
  the game's code; and the example, `references/example.diff`: Boat Cat's first pass, the change
  to its skeleton (`.ludwright/tests/fixtures/boat_cat_skeleton/`) that passes the test of sliding
  right.
- Writes: the game's code, in its folder, for one mechanic; and ludwright.json's lists, as tests
  pass. Never a test, and never `design.md`: the builder reads tests and never edits them. A test
  that looks wrong goes back to stage 2, and a brief that can't be built to stage 1, each a step of
  its own that the person approves.

## Explain as you go

The person may be a teenager making a first game. Unless `ludwright.json` has
`"guidance": "brief"`, or they ask for short answers:

- Before the first pass, say what the loop is: one mechanic at a time, each built, checked and
  played before the next, like adding one piece to a working machine and trying it each time.
- When you pick the test, say what it checks, in the brief's words, and where it fails now: "the
  test holds the right arrow and waits for the cat to move; the game has no right arrow yet".
- Say why the change is the smallest that passes: what changed is easy to see, and if something
  breaks, there's one place to look.
- Say once why a test is never edited to pass: a test changed to fit the game proves nothing. The
  test is the brief's promise, written before the code, and the person approved it.
- When you show it, say what's new to play, and what still isn't there: the card lists both.

Use plain words, and give any game-making word a one-line meaning the first time.

## Steps

1. **Start where the last pass left off.** `python3 .ludwright/tools/stages.py feature-loop` must
   pass at the step's start: it lists the pending tests, each with the checkpoint it fails at. If
   nothing is pending, every mechanic is built and stage 4 is done: say so.
2. **Pick the milestone**: the first whose tests are still pending, in design.md's order (its
   mechanics' last cell), unless the person names another. Its pending tests are this step's, in
   the brief's order, one pass each: steps 3 to 6 for each, a commit after each pass. The check
   fails a branch that builds mechanics of two milestones, or a later milestone before an earlier
   one is done. If the person asks for a mechanic at a time, give them that.
3. **Read the test and where it fails.** Its plan, the checkpoint it fails at and why (the check
   says, as in "the game publishes no key for control move_right"), and its twin: the same plan in
   a browser, with the key and, on a phone, by touch. Never edit either. If the test can't pass
   for a game that does what the brief says, stop and say why: fixing the test is a stage 2 step
   of its own, which the person approves, and this pass waits for it.
4. **Make the smallest change that passes it**, in the game's code: only what this mechanic needs,
   with the brief's values (a value a Keep line names stays as it says), and each control by its
   key and its touch or mouse way from Controls, since the web twin plays it on a phone too. Nothing
   else: no other mechanic, no art, sound or polish (those come in stage 5), and nothing an earlier
   test counts on. A hit is what the person sees: when things touch, the game uses the sizes they
   are drawn at, from the brief's world, so a rock that grazes the boat on screen costs a life (in
   Boat Cat's run, a hit area narrower than the boat let grazes through, and the tests, reading the
   same numbers, couldn't tell).
5. **Run the test, then move it.** `python3 .ludwright/runner/run.py tests/<name>_test.gd --project
   game` (with the game's folder) until it passes; then move it from `"pending"` to `"tests"`, and
   its twin from nowhere to `"web_tests"`. A pending test that passes now besides moves too: say so.
6. **Run the check** (below) until it passes, and `python3 .ludwright/tools/game.py test`, which
   runs every test in `"tests"` the way CI does. Commit the pass, then start the milestone's next
   pending test at step 3, until none of the milestone's is left.
7. **Ship the step** the conductor's way (`.ludwright/.agents/skills/conductor/SKILL.md`): commit,
   push, the pull request, and green CI, which plays the twins in a browser and publishes the dev
   build.
8. **Hand it over** (the gate, below), and stop. The next milestone starts when the person asks
   for it.

**Boat Cat's first pass**, the example. After the skeleton, the first pending test in the brief's
order is `slide_right_test.gd`, for "Holding `move_right` slides the cat right". It fails at
PROGRESS: the game publishes no key for control move_right. The smallest change,
`references/example.diff`, puts `move_right` in the input map with the right arrow, and in `main.gd`
slides the cat right while the right arrow, or a finger or the mouse on the right half, is held: the
same way, and the same speed, as sliding left. The test and its twin move to `"tests"` and
`"web_tests"`, and the check passes: 4 of the brief's 8 mechanics built, and the 4 fish tests still
failing at their checkpoints.

## The check

`python3 .ludwright/tools/stages.py feature-loop` reads design.md, ludwright.json and the tests,
boots the game alone for its first 2 seconds, runs every test in `"tests"` in real time, then each
pending test fast. It prints "Feature loop check passed" with how many of the brief's mechanics are
built, or one line per problem. It fails when:

- a rule of the walking skeleton check is broken: the tests as stage 2 left them, a main scene, a
  clean boot, every value of the brief and a control published, each test of a START or READY
  mechanic passing from `"tests"`, and every other pending test failing at a checkpoint
- a test in `"tests"` fails: the one this pass built, or an earlier one
- the game prints an error or a warning in any run: the boot, a test in `"tests"`, or a pending
  test. The problem names the run and its log, under `results/logs/features/` or
  `results/logs/pending/`
- the branch changes the game and a test too, against where it started on main: a pass reads the
  tests and never edits them. The problem says how to put the tests back. A branch that changes
  only the tests is a step of its own, and passes, saying so

Then it says whether the tests are as main has them, lists the tests that pass and the pending ones
with where each fails, and marks each line of the brief for the handover card:

- `built`: the mechanic's tests are in `"tests"` and pass; "new in this step" when one of them
  wasn't in `"tests"` where the branch started
- `broken`: one of them fails, and why
- `missing`: its test is still pending
- `not assessed`: each Keep and Avoid line, which a person's play checks

For Boat Cat's first pass, that's "built" for its title, play, sliding left and sliding right (new
in this step), "missing" for the four fish mechanics, and "not assessed" for its two Keep lines and
its Avoid line. Nothing goes to `results/results.jsonl`. A game repo's CI runs this check,
`stages.py ci`, once a test of a START or READY mechanic is in `"tests"`: from the skeleton on, as a
skeleton is the loop's first pass. In Ludwright's own repo, the command is
`python3 tools/stages.py feature-loop <the game repo's folder>`.

## The gate

The person plays the milestone: stage 4's human check, once a milestone. Post the handover card with
`python3 .ludwright/tools/conductor.py handover`: the dev link, the pull request, CI, and a row for
each line of the brief, marked built, missing, broken or not assessed, as the check in CI's run
marked them, then where the milestones stand ("Milestone 2 of 3 is built: ..."), ending "Not yet
played by a person". Add a `--line` for anything else the person
should know, such as a value the brief didn't give and you chose. Ask: "Play the dev build and try
<the milestone's mechanics, in the brief's words>. Does it work the way you pictured? Say what's
off, or approve it."

The last milestone's gate is the fun gate (SPEC.md's chronology, step 8): the whole game, played
with grey boxes. Besides the person, someone who hasn't seen the game plays it, because whoever
makes a game can't see it fresh: give the person handoff "Have someone new play it" from
`references/handoffs.md`, and put what they report in the step's record. A fix they ask for goes on the same branch, checked again. Their merge is the approval.
With nobody to ask, as in a bench run, the card stays "Not yet played by a person".

## Credit

Steps 2 to 8 adapt Claude Code Game Studios' prototype skill (at abc0de7): its one feature a
pass, and its handover card, which marks every line of the brief built, missing, broken or not
assessed and ends "Not yet played by a person". Both are MIT-licensed; CREDITS.md says what came
from where, and has the licence notice. Ludwright's changes: the next feature is the next pending
test, written and approved in stage 2, not one named in the sitting; the check, not a replay and a
screenshot, says when it's done; the builder never writes or edits a test; and each milestone is a
step with its own branch, dev build and merge.
