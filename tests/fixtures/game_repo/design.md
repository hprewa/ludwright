# Design: Box to the goal

The fixture game's brief, in the shape stage 1 writes (`.agents/skills/brief/`). Ludwright's CI
runs the brief check on it through the game workflow, as it would on any game's.

## In your words

"The smallest game that can be tested: hold one key to push a box to a goal."

## Pitch

Hold one button and watch a box slide home: the shortest game a test can play from start to win.

## Core loop

- The title shows for half a second, then play starts.
- Hold right, and the box slides right at 200 pixels a second.
- The box reaches the goal, 300 pixels away, and you win.

## First minute

The title shows, then a line says to hold the right arrow or touch the screen. The box moves while
you hold, and stops when you let go. In under two seconds of holding, it reaches the goal and the
screen says you win.

## Challenge

None: it is a test fixture, not a game to beat. *(guessed)*

## The world

- Camera: fixed: the whole track fits on the screen.

| Piece | In grey boxes | Where |
| --- | --- | --- |
| Floor | A grey strip the box slides along, 20 pixels high | Along the bottom, the whole width |
| Goal | A darker grey square the box stops at | 300 pixels to the right of where the box starts |

## Controls

| Action | Keyboard | Touch and mouse |
| --- | --- | --- |
| `move_right` | The right arrow, held | A finger or the left mouse button, held anywhere on the game |

## Win and lose

- Win: the box reaches the goal. The screen says "You win!" and the session ends.
- Lose: none.

## Published state

| Value | What it holds |
| --- | --- |
| `screen` | `"title"`, then `"play"`, then `"won"` |
| `progress.x` | How far the box has moved, in pixels: 0 at the start |
| `progress.goal_x` | How far the goal is, in pixels: 300 |

## Mechanics and their checks

| Mechanic | Check, in the published state | Checkpoint | Milestone |
| --- | --- | --- | --- |
| The game boots and shows its title | The state is valid, and `screen` is `"title"` | START | skeleton |
| The title gives way to play | `session_active` and `input_enabled` are true, and `progress.x` is 0 | READY | skeleton |
| Holding `move_right` moves the box | `progress.x` rises once it is held | PROGRESS | 1 |
| Reaching the goal wins | `screen` is `"won"`, `session_active` is false, and `progress.x` equals `progress.goal_x` | COMPLETION | 1 |

## Keep

- The box's speed, 200 pixels a second, and the goal's distance, 300 pixels: the fixture's tests
  count on them.

## Avoid

- none yet

## Out of scope

- Losing, levels, sound and art: the fixture only has to be playable by a test.
