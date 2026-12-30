---
name: tests-first
description: "Stage 2 of making a game with Ludwright: from design.md, write one headless test per mechanic that reads only the state the game publishes, and its web twin, before the mechanic is built. Lists them as pending in ludwright.json, and runs the tests-first check until each fails as it should on the game as it is. Use once the brief is approved, or when someone asks for a game's tests, or to fix them."
license: MIT
---

# Stage 2: Tests first

The second stage of every game (SPEC.md, "The process, end to end"): before any mechanic is
built, each one in `design.md` gets a test that will say when it works. A test written first
says what the brief says, and can't be bent to fit the code. Stage 3 builds a skeleton until the
START and READY tests pass; stage 4 then takes the pending tests one at a time, and each is the
target of one change.

In a game repo, Ludwright sits in `.ludwright/` at the commit the game pins, so this skill's files
are under `.ludwright/.agents/skills/tests-first/`.

**This stage's module.** This skill is the tests-first slot's default module (SPEC.md, "Plug and play").
In a game repo, run `python3 .ludwright/tools/modules.py which tests-first` first: when it names another
file, the game's ludwright.json chose another module for this slot, so follow that file instead
of this one.

**Failure fingerprints.** This stage's check (`stages.py tests-first`) and `game.py test` record each
problem they find as an anonymous failure fingerprint: a row of codes from fixed lists, with
nothing about the game or the person (README.md, "What Ludwright collects"). They send what waits
as they end, while the game's "share fingerprints" choice is on, and say so in one line; every
network call that sends them is in `tools/fingerprints.py`. There is nothing to run for it. If the
person says "turn off sharing", run `python3 .ludwright/tools/fingerprints.py off` and commit
ludwright.json.

## Reads and writes

- Reads: `design.md`, above all its Controls, Published state and Mechanics and their checks; the
  state contract, `.ludwright/contract/CONTRACT.md`, for the state file, the checkpoints and what
  a test and a web test can call; and the examples: `references/example/`, a test and a twin for
  each mechanic of the brief skill's example
  (`.ludwright/.agents/skills/brief/references/example-design.md`), and the fixture game's test,
  which checks a whole finished game (`.ludwright/tests/fixtures/game_repo/tests/`).
- Writes: `tests/<name>_test.gd` and its twin `tests/<name>_web.js` for each mechanic, any helper
  they share beside them, and the `"pending"` list in `ludwright.json`. Never the game, and never
  `design.md`: a mechanic the tests can't check goes back to the brief, stage 1.

## Explain as you go

The person may be a teenager making a first game. Unless `ludwright.json` has
`"guidance": "brief"`, or they ask for short answers:

- Before writing, say in two or three sentences what this stage is and why it comes before any
  code: each mechanic gets a test first, so "done" means its test passes, not that it looks right.
  The tests fail for now, because nothing is built yet: that is the point.
- When you show the tests, give each one line in the brief's words: what it does, the way a
  player would ("holds the left arrow and watches the cat slide to the end of the boat"), and what
  it checks.
- Explain the web twin once: the same test, played in a browser, with keys on a computer and a
  finger on a phone, because that's where people play the game.
- Explain "pending" once: a test waits on that list until its mechanic is built; until then CI
  checks it fails for the right reason, and the step that builds the mechanic moves it.

Use plain words, and give any game-making word a one-line meaning the first time.

## Steps

1. **Start from the approved brief.** `python3 .ludwright/tools/stages.py brief` must pass. If a
   mechanic's check can't be seen in the published state, or the tests would need a value
   Published state doesn't list, stop and say so: that is a change to the brief, made in stage 1
   and approved again. Never add a value the brief doesn't have.
2. **One headless test per row** of "Mechanics and their checks", in its order, named for the
   mechanic: `tests/<name>_test.gd` (lowercase words joined by `_`).
   - It starts `extends "../.ludwright/contract/wright_test.gd"`, then `# Checks: <the
     mechanic>`, with the mechanic's words copied exactly from the table, then a line saying what
     the test does.
   - **Its plan** starts at START and keeps the checkpoints' order, and stops at its mechanic's
     checkpoint: a test of a PROGRESS mechanic ends at PROGRESS. START is `valid_state`, within
     60 frames; READY waits for play to start.
   - **Its checks** are the row's check, written as code on `state`: `state.screen`,
     `state.progress.cat_x`. Nothing else: no looking at the game's nodes or variables, no calling
     its code, no skipping ahead. Check the brief's exact numbers, not "at least": a lose test
     that checks `misses >= 3` passes a game that ends at the fourth miss.
   - **Its input** is the controls Controls lists, by name: `press("move_left")` holds the key
     the game publishes for it, and `release("move_left")` lets go. A mechanic that names a
     control is tested by pressing it, by name, and every press must change some published value
     within 30 frames. A control the brief says is held before it acts gets the brief's time and a
     little room, never more: `press("flute", 120)` for one held for 1.5 s (90 frames).
   - **Steering.** A test that must play (chase a fish, dodge one) steers inside its check, which
     runs every frame. Steering that several tests share goes in a file they extend, as the
     example's `cat.gd` does.
   - **Time.** 60 frames is a second. Give each checkpoint room to be reached on a slow machine,
     but no more than the game needs: a pending test runs until its time runs out, and the runner
     stops any test after a minute in all.
3. **Its web twin**, `tests/<name>_web.js` beside it, plays the same plan in a browser: the same
   `// Checks:` line, the same checkpoints in the same order, and the same checks on the state
   `s`, with time in seconds. On a computer, `hold("move_left")` and `release("move_left")`; on a
   phone (`phone` is true) `touch(x, y)` holds a finger on the game, at fractions of its size,
   `slide(x, y)` drags it, for a control the brief plays by sliding a thumb, such as aiming, and
   `lift()` lifts it, so the twin plays the brief's touch controls. A check may be async, to steer
   while it waits. Input in a browser arrives a few frames late, a finger later than a key: a twin
   that steers lets go early, by as far as the thing moved since the last read (the example's
   `cat.js`). A twin reads the state every few frames, not every frame, so it never waits for a
   value that moves on its own to equal an exact number: a headless test can see a distance of 0
   on the first frame of play, but a twin may first read it at 87.5 once the river flows (Boat
   Cat's first run failed so in CI). It reads a range instead, such as less than a second's worth.
   A helper the twins share is a module beside them.
4. **List them as pending** in `ludwright.json`: each test in `"pending"`, its twin out of
   `"web_tests"`. Onboarding's hello world test, `tests/hello_test.gd`, checks no mechanic of the
   brief: take it out, with its twin, `tests/hello_web.js`, from the folder, `"tests"` and
   `"web_tests"`. Any other test already in `"tests"` stays there. Before anything is built, with
   the other fields as they are, that is:

   ```json
   {"game": "game", "tests": [], "web_tests": [],
    "pending": ["tests/title_test.gd", "tests/play_test.gd", "tests/slide_left_test.gd"]}
   ```

   A pending test checks one mechanic. When stage 4 builds it, the test moves to `"tests"` and its
   twin to `"web_tests"`, in the same change.
5. **Run the check** (below) and fix the tests until it passes. Each pending test must fail at a
   checkpoint: on a game with nothing built yet, or onboarding's hello world, at START or READY. A
   pending test that passes checks nothing; one that is REPLAN, or stops on a script error, is
   wrong itself.
6. **Show the tests** (the gate, below): a table with each mechanic, its test, its checkpoint and
   what the test does in one line, then ask: "Do these tests check your game the way you'd play
   it? Say what to change, or approve them." A change is their words: make it, run the check, and
   show the tests again.

## The check

`python3 .ludwright/tools/stages.py tests-first` reads design.md, ludwright.json and the tests,
then runs each pending test through the runner on the game as it is. It prints "Tests-first check
passed", then each pending test and the checkpoint it failed at, or one line per problem. It fails
when:

- design.md is missing or fails the brief check, or ludwright.json has no `"pending"` list
- a test has no `# Checks:` line, names a mechanic design.md doesn't have, or isn't named
  `<name>_test.gd`; or some mechanic has no test
- a file with a Checks line isn't in `"tests"` or `"pending"`, or a pending test checks more
  than one mechanic
- a plan lacks the checkpoint of a mechanic it checks, or goes on past the furthest one
- a test reads a `progress.` value that Published state doesn't list, or presses a control that
  Controls doesn't list; reads none of the values its mechanic's check names; or never presses a
  control its mechanic names
- a twin is missing, checks other mechanics, has another plan, or never holds its mechanic's
  control; a listed test's twin isn't in `"web_tests"`, or a pending test's twin is
- a pending test passes, is BLOCKED or REPLAN, stops on a script error of its own (which the
  runner alone would count as a failed checkpoint), or fails without failing a checkpoint

The pending tests run fast, at a fixed 60 frames a second but as fast as the machine goes, since
only where they fail matters. Their logs go to `results/logs/pending/`, and nothing to
`results/results.jsonl`. A game repo's CI runs this check with the brief's, `stages.py ci`, on
every push once ludwright.json has a `"pending"` list, and from stage 3 on inside the walking
skeleton check, so a test that stopped failing for the right reason can't be merged. In Ludwright's
own repo, the command is `python3 tools/stages.py tests-first <the game repo's folder>`.

## The gate

The person approves that the tests match the design: stage 2's human check. In a game repo this
is a step like any other, run by the conductor (`.ludwright/.agents/skills/conductor/SKILL.md`):
its branch, the pull request, green CI and the handover card, which lists each mechanic with its
test and what that test does. Their merge is the approval. From then on the tests change only
here: a later stage that finds a test wrong says so and stops, and never edits it to pass.

## Credit

Nothing here is copied from elsewhere. The state the tests read and the four checkpoints are
DeviLudo's ideas (SPEC.md, "Borrowed from DeviLudo and Claude Code Game Studios"), written for
Ludwright in `contract/`; DeviLudo's code is under the Elastic License 2.0, so none of it is used.
