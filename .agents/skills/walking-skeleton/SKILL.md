---
name: walking-skeleton
description: "Stage 3 of making a game with Ludwright: from design.md and its approved tests, build the game's first code, the Godot project, its main scene, the world in grey boxes with its camera, the player, one input and the published state, until it boots clean, passes the tests of its START and READY mechanics, and its other tests still fail. Use once the tests are approved, or when someone asks to start a game's code."
license: MIT
---

# Stage 3: Walking skeleton

The third stage of every game (SPEC.md, "The process, end to end"): the thinnest version of the
game that works from end to end. It starts, shows its first screen, starts play, puts the player on
screen and moves it with one control, and publishes the state the tests read. Every mechanic stage
4 builds hangs on it, so it comes first and stays small: shapes for art, and nothing the START and
READY rows of the brief don't ask for, besides the one control.

In a game repo, Ludwright sits in `.ludwright/` at the commit the game pins, so this skill's files
are under `.ludwright/.agents/skills/walking-skeleton/`.

**This stage's module.** This skill is the walking-skeleton slot's default module (SPEC.md, "Plug and play").
In a game repo, run `python3 .ludwright/tools/modules.py which walking-skeleton` first: when it names another
file, the game's ludwright.json chose another module for this slot, so follow that file instead
of this one.

**Failure fingerprints.** This stage's check (`stages.py walking-skeleton`) and `game.py test` record each
problem they find as an anonymous failure fingerprint: a row of codes from fixed lists, with
nothing about the game or the person (README.md, "What Ludwright collects"). They send what waits
as they end, while the game's "share fingerprints" choice is on, and say so in one line; every
network call that sends them is in `tools/fingerprints.py`. There is nothing to run for it. If the
person says "turn off sharing", run `python3 .ludwright/tools/fingerprints.py off` and commit
ludwright.json.

## Reads and writes

- Reads: `design.md`, above all its Controls, Published state and the START and READY rows of
  Mechanics and their checks; the approved tests in `tests/`, above all those rows' tests, to see
  what they look for; `ludwright.json`, for the game's folder and the `"pending"` list; the state
  contract, `.ludwright/contract/CONTRACT.md`, and its publisher, `.ludwright/contract/wright_state.gd`;
  and the example: Boat Cat's skeleton, `.ludwright/tests/fixtures/boat_cat_skeleton/`, made from
  the brief skill's example, which passes this stage's check with the tests-first skill's example
  tests (it is a test fixture, as every Godot project in Ludwright's own repo is).
- Writes: the Godot project in the game's folder (`"game"` in ludwright.json): `project.godot`,
  the main scene and its script, and a copy of `wright_state.gd`; and ludwright.json's lists, as
  tests start to pass. Never the tests, and never `design.md`: a test that looks wrong goes back to
  stage 2, and a brief that can't be built goes back to stage 1, each approved again.

## Explain as you go

The person may be a teenager making a first game. Unless `ludwright.json` has
`"guidance": "brief"`, or they ask for short answers:

- Before building, say in two or three sentences what a walking skeleton is and why it comes
  first: the smallest game that runs from start to play, like the frame of a house before its
  walls; every mechanic after it is one more piece on that frame.
- Explain the published state once: the few values the game writes every frame, such as which
  screen it's on and where the player is, so a test can see the game without looking inside it.
- When the check runs, say what a clean boot is: the game's first 2 seconds, alone, with no error
  and no warning from Godot. A warning now is a bug later, and the bench measures the same.
- When you show it, say which tests pass now and which still fail, and why that's right: their
  mechanics come in stage 4, one at a time.

Use plain words, and give any game-making word a one-line meaning the first time.

## Steps

1. **Start from the approved tests.** `python3 .ludwright/tools/stages.py tests-first` must pass,
   with every test pending. If it doesn't, stop: stage 2 comes first.
2. **Read what the skeleton must do.** The START and READY rows and their tests say what the first
   screen is and when play starts. Published state lists every value to publish, most with a
   starting value. Controls lists the controls: the skeleton wires one, the one that moves the
   player (the first such row, if there are several).
3. **The Godot project** (Godot 4.8), in the game's folder: edit the `project.godot` that is there,
   and keep its export preset, `export_presets.cfg`, which the dev builds need. In a game repo
   onboarding made, that folder holds its hello world: keep its `project.godot`, its export preset
   and its copy of `wright_state.gd`, and replace its scene, `main.tscn` and `main.gd`, with the
   skeleton's own.
   - The game's name, and `run/main_scene` set to the main scene.
   - A window size that the brief's numbers fit (Boat Cat's boat runs from 40 to 600 pixels, so
     640 by 360), with stretch mode `canvas_items` and aspect `keep`, so it fits any screen.
   - The Compatibility renderer, which the web build needs.
   - In the input map, the one control, by its ID from Controls, with its key.
4. **The main scene**: a root node with its script, the player as a plain shape (a `ColorRect`;
   art comes in stage 5), the words of the first screen, and a node with the publisher: copy
   `.ludwright/contract/wright_state.gd` into the game unchanged.
5. **The world, in grey boxes**, from design.md's "The world": every piece in its table, as a
   plain shape at its size and place (a `ColorRect`, or a `StaticBody2D` with a collision shape
   where the player stands on it or bumps into it), so the first control moves the player through
   a real space: ground under their feet, the edges they stop at. Pieces that belong to a
   mechanic still to come (a hazard, something to catch) are placed but do nothing yet. Then the
   camera, as its "- Camera:" line says: none for "fixed", or a `Camera2D` that follows the player
   the way it describes. Sizes come from the table: what the player sees is what the game uses
   when things touch.
6. **The published state**, every physics frame, through the publisher's `publish()`: `screen`,
   `session_active`, `input_enabled`, and `progress` with every value Published state lists, from
   the first frame, each with its starting value. A value whose mechanic isn't built yet stays at
   a fixed value in its range (Boat Cat has no fish yet, so `progress.fish_x` stays in the middle):
   the tests read every value, and one that's missing makes them stop on an error, not fail.
7. **The player and the one control.** Play starts the way the READY row says. The control moves
   the player the way design.md says, by its key and by its touch or mouse way from Controls, since
   a phone has no keys and the web tests touch the game there. Only that control: the others come
   with their mechanics in stage 4.
8. **Run the check** (below) until it passes, and `python3 .ludwright/tools/game.py test`, which
   runs every test in `"tests"`. As a test of a START or READY mechanic passes, move it from
   `"pending"` to `"tests"`, and its twin to `"web_tests"`. Any other pending test the skeleton
   passes moves the same way: often the one control's own test, as in Boat Cat, where sliding left
   is that control's whole mechanic. Anything more is more than a skeleton's share: say so when you
   show it. The tests still pending must fail at a checkpoint.
9. **Show it** (the gate, below): what to try, the world's pieces to look at, and what doesn't
   work yet. The card marks each piece of the world "not assessed" until the person has seen it.

## The check

`python3 .ludwright/tools/stages.py walking-skeleton` reads design.md, ludwright.json and the tests,
boots the game alone for its first 2 seconds, then runs the tests of the START and READY mechanics
and the other pending tests. It prints "Walking skeleton check passed", then the tests that pass
and each pending test with the checkpoint it fails at, or one line per problem. It fails when:

- a rule of the tests-first check is broken: the tests are still checked as stage 2 left them
- `project.godot` names no main scene, or one that isn't there
- the game's first 2 seconds print an error or a warning; its log is
  `results/logs/skeleton/boot.log`
- the state it has published by then lacks a `progress.` value Published state lists, or has none
  of the controls Controls lists with a key
- a test of a START or READY mechanic fails, or still waits in `"pending"`
- another pending test passes, is BLOCKED or REPLAN, stops on a script error of its own, or fails
  without failing a checkpoint

The pending tests run fast, at a fixed 60 frames a second but as fast as the machine goes, since
only where they fail matters; the skeleton's tests run in real time, as CI and the bench run tests.
Logs go to `results/logs/skeleton/` and `results/logs/pending/`, and nothing to
`results/results.jsonl`. From the skeleton on, once a test of a START or READY mechanic is in
`"tests"`, a game repo's CI (`stages.py ci`) runs stage 4's check, the feature loop check, which
holds this one and adds three rules a skeleton keeps too: every test in `"tests"` passes, no run
prints an error or a warning, and a branch that changes the game leaves the tests as main has
them. In Ludwright's own repo, the command is
`python3 tools/stages.py walking-skeleton <the game repo's folder>`.

## The gate

The person plays it for 30 seconds: stage 3's human check. In a game repo this is a step like any
other, run by the conductor (`.ludwright/.agents/skills/conductor/SKILL.md`): its branch, the pull
request, green CI with the dev build, and the handover card, which links the dev build and says
what to try and what isn't there yet ("It starts on its title, play begins, and the left arrow
slides the cat; there are no fish yet"). Ask: "Play it for 30 seconds: does it start, and does the
control move the player the way you pictured? Say what's off, or approve it." Their merge is the
approval. With nobody to ask, as in a bench run, the card says "Not yet played by a person".

## Credit

Written for Ludwright; nothing here is copied. The smallest version that works end to end comes
first by SPEC.md's rule 3, "Walking skeleton first". Unlike Claude Code Game Studios' prototype
skill (at abc0de7), whose engine prototypes are thrown away, the skeleton is the game's first code,
and stage 4 grows it.
