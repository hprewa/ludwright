# Design: <the game's working title>

<!--
The game's one-page brief, written in stage 1 (the brief skill). Every later stage reads it: the
tests are written from its checks, the skeleton publishes its state, the mechanics are built in
its order, and every change request is checked against its Keep, Avoid and Out of scope lines.
Keep it to about a screen, plus its tables.

These notes are HTML comments: the brief check ignores them, so delete them or leave them. It
fails until every section is filled: python3 .ludwright/tools/stages.py brief
End any line the person didn't say with *(guessed)*.
-->

## In your words

<!-- The person's idea word for word, in quotes, then each answer after its question's number and
a short name, such as: 3. Losing: three misses and it's over. Never rewritten or summed up: every
later change is checked against it. -->

## Pitch

<!-- The game in one sentence: what you do, and why it's fun. -->

## Core loop

<!-- What the player does again and again, in 2 to 4 bullets: what they do, what it changes, what
they get, how it ends and starts again. -->

## First minute

<!-- What the player sees and does in the first 60 seconds, step by step, taught by doing, ending
on the first moment the fun pays off. A short paragraph. -->

## Challenge

<!-- When the first real trouble comes, what it is, what a loss costs, and what gets harder later.
Never trivially easy, and never a wall in the first minute. A short paragraph. -->

## The world

<!-- The space the player moves in, in grey boxes: plain shapes, no art yet, because a mechanic only
means something in a space (a jump needs ground, a dodge needs something to dodge). A "- Camera:"
line says how the view follows the player: "fixed" when everything fits on the screen, or what it
follows and how far ahead it looks. Then one row per piece: what it is in grey boxes, its shape and
size, and where it is. The walking skeleton builds these first; the art replaces them in stage 5.
For example:

- Camera: follows the player sideways, keeping them a third of the way in from the left.

| Floor | A grey strip, 40 pixels high | Along the bottom, 3000 pixels long |
-->

- Camera:

| Piece | In grey boxes | Where |
| --- | --- | --- |

## Controls

<!-- One row per control. Its ID is the Godot input action the game reads, in backticks: tests
press it. Every control needs a key, and a touch or mouse way to play, as the game plays on phones
too. For example:

| `move_left` | The left arrow, held | A finger held on the left half of the game |
-->

| Action | Keyboard | Touch and mouse |
| --- | --- | --- |

## Win and lose

<!-- Two lines:
- Win: how a game is won, and what the screen says.
- Lose: how it is lost, or "none." -->

## Published state

<!-- The values the game publishes for its tests (Ludwright's state contract): a `screen` row with
every screen it shows, then a `progress.` row for everything a test must see change, with its unit
and where it starts. Tests read only these, never the game's insides. For example:

| `screen` | `"title"`, then `"play"`, then `"won"` or `"lost"` |
| `progress.lives` | Lives left: 3 at the start |
-->

| Value | What it holds |
| --- | --- |

## Mechanics and their checks

<!-- One row per mechanic, in the order a game reaches them, which is also the order they are
built: START (the game boots and shows its first screen), READY (play begins), one PROGRESS row per
mechanic, the core fun first, then COMPLETION rows for winning and for losing. The last cell is the
row's milestone: "skeleton" for START and READY, which the walking skeleton builds, then 1, 2, 3:
a milestone is a few mechanics that make something new to play, built on one branch and played
by the person once, at its gate. Two to four mechanics a milestone; winning and losing come in the
last. Each check says what
a test sees in the published state, with the values in backticks. Each control is named in some
row, so some test presses it. About 7 PROGRESS rows at most: more, and it isn't a first version.
For example:

| The game boots and shows its title | The state is valid, and `screen` is `"title"` | START | skeleton |
-->

| Mechanic | Check, in the published state | Checkpoint | Milestone |
| --- | --- | --- | --- |

## Keep

<!-- What the person loves and wants kept, in their words, with any values it pins ("the jump
height, 96 pixels"). Empty until they have played it, unless their words already pin a value. -->

## Avoid

<!-- What they don't want: every "no ..." in their words, and anything they turned down. Every
guess respects it. -->

## Out of scope

<!-- What this version won't do, so it stays small: always at least one line. Online and
multiplayer play always go here: Ludwright makes single-player games. -->
