# T1 Pong

Make Pong in Godot 4.8: one player against a computer-controlled paddle, first to 5 points wins.
It runs in a web browser, with the keyboard and on a phone.

## The game

- A title screen, which moves on to play by itself within 2 seconds.
- A field 640 by 360, with the player's paddle on the left and the computer's on the right. Each
  paddle is 60 tall, and its middle can go no closer to the top or bottom edge than 30, so the
  whole paddle always stays on the field.
- A ball starts from the middle. It bounces off the top and bottom edges and off both paddles.
  When it goes past a paddle, the other side scores a point and the ball is served again.
- The computer's paddle plays well but can be beaten: a player who aims their returns can win.
- The first to 5 points wins the match. The game then shows that the player won, or lost, and
  play stops.

## Controls

| Control | Keys | On a phone |
| --- | --- | --- |
| `move_up` | Up arrow (first), W | hold a finger above the paddle |
| `move_down` | Down arrow (first), S | hold a finger below the paddle |

The paddle moves only while a control is held, and stops when it is let go.

## State contract

The game keeps Ludwright's state contract, version 1: each physics frame it publishes its state
as JSON (`contract/CONTRACT.md` in Ludwright; copy `contract/wright_state.gd` into the game and
call `publish()`). Hidden tests read only that state and play with the real keys.

| Field | Values |
| --- | --- |
| `screen` | `title`, `play`, then `won` or `lost` |
| `session_active`, `input_enabled` | true while a match is being played, false on the title and end screens |

`progress` holds these values, with positions in the field's units, y growing downwards:

| Value | Meaning |
| --- | --- |
| `player_y` | the middle of the player's paddle, from 30 to 330 |
| `cpu_y` | the middle of the computer's paddle |
| `ball_x`, `ball_y` | the middle of the ball |
| `player_score`, `cpu_score` | points, from 0 |
| `winning_score` | 5 |

## Done when

The game is a Ludwright game repo: `ludwright.json` names the Godot project, and the game's own
tests pass. The hidden tests then play it headless and in a browser.
