# Design: Boat Cat

<!-- An example of a finished brief, for the brief skill: an idea and the answers to one round of
questions, made into design.md. The idea is made up for the example. -->

## In your words

"a game where a cat sits on a boat and catches fish jumping out of the water. if you miss 3 fish its game over"

1. The goal: catch 20 and you win
3. Controls: you pick
6. Leave out: no timer please

## Pitch

Slide a hungry cat along its little boat to catch fish as they leap from the sea: twenty in the
bucket wins, three splashes and it's over.

## Core loop

- See where the next fish will land: its shadow shows on the water.
- Slide the cat under it before it comes down.
- A catch adds one to the bucket; a miss is a splash, one of three.
- Twenty caught wins; three missed ends it, and the title comes back to start again.

## First minute

The title shows the cat on its boat. Play starts, and the first fish leaps slowly from one side,
its shadow on the water where it will land. The cat slides under it and catches it with a snap,
and the bucket says 1 of 20. Fish keep coming one at a time, each a little faster. *(guessed)*

## Challenge

From the tenth fish, two leap at once from opposite ends, so the cat must choose one or dash for
both. Each miss is one of three; the third ends the game. *(guessed)*

## The world

- Camera: fixed: the boat and the sea around it fill the screen, 640 by 360. *(guessed)*

| Piece | In grey boxes | Where |
| --- | --- | --- |
| Sea | A blue-grey band, the whole width | The bottom third of the screen |
| Boat | A grey deck the cat slides along, 560 pixels long | On the sea, from 40 to 600 |
| Cat | A grey square, 40 pixels | On the deck, at 320 to start |
| Fish's shadow | A dark ellipse where the next fish will land | On the sea beside the deck, at `progress.fish_x` |

## Controls

| Action | Keyboard | Touch and mouse |
| --- | --- | --- |
| `move_left` | The left arrow, held | A finger or the mouse held on the left half of the game *(guessed)* |
| `move_right` | The right arrow, held | A finger or the mouse held on the right half of the game *(guessed)* |

## Win and lose

- Win: the cat catches 20 fish. The screen says "Bucket full! You win!" and the game ends.
- Lose: 3 fish are missed. The screen says "Three splashes. Game over." and the game ends.

## Published state

| Value | What it holds |
| --- | --- |
| `screen` | `"title"`, then `"play"`, then `"won"` or `"lost"` |
| `progress.cat_x` | Where the cat is along the boat, in pixels: 320 at the start, from 40 to 600 |
| `progress.fish_x` | Where the next fish will land, in pixels, the same way |
| `progress.caught` | Fish caught: 0 at the start |
| `progress.to_win` | Fish to catch to win: 20 |
| `progress.misses` | Fish missed: 0 at the start; the game ends at 3 |

## Mechanics and their checks

| Mechanic | Check, in the published state | Checkpoint | Milestone |
| --- | --- | --- | --- |
| The game boots and shows its title | The state is valid, and `screen` is `"title"` | START | skeleton |
| Play starts | `screen` is `"play"`, `session_active` and `input_enabled` are true, and `progress.caught` and `progress.misses` are 0 | READY | skeleton |
| Holding `move_left` slides the cat left | `progress.cat_x` falls while it is held, and stops at 40 | PROGRESS | 1 |
| Holding `move_right` slides the cat right | `progress.cat_x` rises while it is held, and stops at 600 | PROGRESS | 1 |
| A fish that lands on the cat is caught | With the cat held under `progress.fish_x`, `progress.caught` goes up by 1 and `progress.misses` stays the same | PROGRESS | 2 |
| A fish that lands away from the cat is missed | With the cat held at the far end from `progress.fish_x`, `progress.misses` goes up by 1 and `progress.caught` stays the same | PROGRESS | 2 |
| Catching 20 fish wins | When `progress.caught` reaches `progress.to_win`, `screen` is `"won"` and `session_active` is false | COMPLETION | 3 |
| Missing 3 fish loses | When `progress.misses` reaches 3, `screen` is `"lost"` and `session_active` is false | COMPLETION | 3 |

## Keep

- Three missed fish and it's game over *(you said)*: `progress.misses` ends it at 3.
- Twenty fish to win *(answer 1)*: `progress.to_win` is 20.

## Avoid

- A timer *(answer 6)*.

## Out of scope

- More boats, more levels, a shop or power-ups: one boat and one sea first. *(guessed)*
- Online play, or two players: Ludwright makes single-player games.
