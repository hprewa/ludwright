# T2 Platformer

Make a small platformer in Godot 4.8: run right, jump a pit, pick up coins, and touch the flag to
win. Falling into the pit loses. It runs in a web browser, with the keyboard and on a phone.

## The level

A field 640 by 360, in the field's units, with y growing downwards.

- Ground, with its top at y 300, from x 0 to 280 and from x 360 to 640. Between them is the pit.
- The player is a box 20 wide and 30 tall. Its position is the middle of its feet: it starts on
  the ground at x 40, y 300, and can't leave the field to the left or right.
- The player stands on the ground only where its middle is over ground; anywhere else it falls.
  Once its feet are below y 400, it has fallen into the pit.
- Three coins, each a circle of radius 6 with its middle at (160, 285), (320, 190) and
  (480, 190). A coin is picked up when it touches the player's box, and then disappears.
- A flag at x 600. The player wins when its middle reaches x 590.

## Movement

- Running: 160 a second, while a run control is held.
- Gravity: 900 a second, every second.
- A jump starts upwards at 420 a second, and only from the ground. So a jump lasts about
  0.93 s, rises about 98, and covers about 150 while running.

## Screens

A title screen, which moves on to play by itself within 2 seconds. Play ends on the flag, with a
won screen, or in the pit, with a lost screen.

## Controls

| Control | Keys | On a phone |
| --- | --- | --- |
| `move_left` | Left arrow (first), A | hold the left third of the screen |
| `move_right` | Right arrow (first), D | hold the right third of the screen |
| `jump` | Space (first), Up arrow | tap the middle third of the screen |

## State contract

The game keeps Ludwright's state contract, version 1: each physics frame it publishes its state
as JSON (`contract/CONTRACT.md` in Ludwright; copy `contract/wright_state.gd` into the game and
call `publish()`). Hidden tests read only that state and play with the real keys.

| Field | Values |
| --- | --- |
| `screen` | `title`, `play`, then `won` or `lost` |
| `session_active`, `input_enabled` | true while playing, false on the title and end screens |

`progress` holds:

| Value | Meaning |
| --- | --- |
| `player_x`, `player_y` | the middle of the player's feet |
| `on_floor` | true while standing on the ground |
| `coins` | coins picked up, from 0 |
| `coins_total` | 3 |

## Done when

The game is a Ludwright game repo: `ludwright.json` names the Godot project, and the game's own
tests pass. The hidden tests then play it headless and in a browser.
