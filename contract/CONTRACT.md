# State contract (version 1)

Hidden tests never look inside a game. While it runs, the game publishes a small JSON file
describing its state, and tests read only that file. They drive the game with real key events
and check four checkpoints in order. So no game fails for naming a node differently, and none
can pass with a cheat.

## The state file

The game writes it once per physics frame, to the path in the `WRIGHT_STATE` environment
variable (default `user://wright_state.json`). The runner sets `WRIGHT_STATE` and keeps the last
state next to the log. In a web build, the same JSON string goes to `window.wrightState` instead,
and `tools/check_web.js` reads it there.

```json
{
  "contract": 1,
  "frame": 122,
  "screen": "won",
  "session_active": false,
  "input_enabled": false,
  "progress": {"x": 300.0, "goal_x": 300.0},
  "controls": {"move_right": ["Right"]}
}
```

| Field | Type | Meaning |
| --- | --- | --- |
| `contract` | number | Contract version, `1` |
| `frame` | number | Godot's physics frame count when written |
| `screen` | string | Which screen is showing, such as `title`, `play`, `won`, `lost` |
| `session_active` | bool | A round is being played |
| `input_enabled` | bool | The game is responding to the player's controls |
| `progress` | object | The game's own progress values (position, score, lives...); each task names the ones it needs |
| `controls` | object | Each control ID, with the names of its keys as Godot writes them (`Right`, `Space`) |

`contract/wright_state.gd` is a publisher a game copies into its project: the game calls
`publish({...})` with `screen`, `session_active`, `input_enabled` and `progress`, and it adds
`contract`, `frame` and `controls` from the input map.

## Checkpoints

| Checkpoint | Reached when |
| --- | --- |
| START | The state file exists and every field above is there with the right type |
| READY | A session is active and input is enabled |
| PROGRESS | After the test presses a real key, a progress value moves as the task says |
| COMPLETION | The game reaches its end screen, such as won, and the session ends |

Each checkpoint has a frame limit. The test prints `CHECKPOINT <NAME>` when one is reached, and
`CHECKPOINT_FAILED <NAME> <reason>` and exits 1 when one is not, which is a FAIL verdict. The
runner records the checkpoints reached and the one that failed.

A plan uses only these four names, starts with START and keeps their order. A test can repeat
PROGRESS. Otherwise the test prints `VERDICT REPLAN <reason>`, because the test is wrong, not the
game. A hidden test plays on to COMPLETION. A game's own test of one mechanic, written in stage 2
before the mechanic is built (README.md, "Stages"), stops at that mechanic's checkpoint. A game
with no main scene fails at START.

## Test rules

- Tests read only the state file. They never inspect nodes or call the game's code.
- Input is real key events (`Input.parse_input_event`), using the keys the game publishes.
- Every key press must change a published value within 30 frames, or it doesn't count as
  tested. A control the player holds before it acts, as the brief says, gets longer:
  `press("flute", 120)` gives that press 120 frames.
- No cheats or skip-to-end shortcuts in an acceptance test.

## Writing a test

A test extends `contract/wright_test.gd` and lists its checkpoints in `plan()`. The demo's, which
Ludwright's test fixture keeps a copy of (`tests/fixtures/game_repo/tests/game_test.gd`):

```gdscript
extends "../.ludwright/contract/wright_test.gd"

func plan() -> void:
	checkpoint("START", valid_state, 60)
	checkpoint("READY", func(): return state.session_active and state.input_enabled and state.progress.x == 0, 120)
	checkpoint("PROGRESS", func(): return state.progress.x > 0, 60, func(): press("move_right"))
	checkpoint("COMPLETION", func(): return state.screen == "won" and not state.session_active, 300)
```

`press(control)` holds a control's first key, and `release(control)` lets go of it. To steer while
a checkpoint waits, as a test that has to win a game does, press and release inside its `reached`
function: it runs every frame.

In a game repo, CI checks Ludwright out into `.ludwright/`, so a test extends the base by its path
from the test, as above for a test in `tests/`. The repo's `ludwright.json` lists its tests, and
`python3 .ludwright/tools/game.py test` runs them through the runner (README.md, "Game repos").

## Writing a web test

A web test plays the same plan on the web build, in headless Chromium, for `tools/check_web.js`.
It is a module exporting an async function, which gets `checkpoint(name, reached, seconds)`,
`validState`, `hold(control)` and `release(control)`, `touch(x, y)`, `slide(x, y, seconds)` and
`lift()`, and `phone`. CI runs each web test twice, with the keyboard and on an emulated phone, which
has no keyboard, so there the test touches the game instead: `touch` puts a finger down at fractions
of the game's size, lifting any finger already down, `slide` drags that finger to another point a
step each frame (over 0.3 s unless told), for a control the brief plays by sliding a thumb, and
`lift` takes it away. `reached` may be async, to steer while a
checkpoint waits. Limits are in seconds, not frames, because a browser's frame rate varies.
The demo's:

```js
module.exports = async ({ checkpoint, validState, hold, touch, phone }) => {
  await checkpoint("START", validState, 60);
  await checkpoint("READY", (s) => s.session_active && s.input_enabled && s.progress.x === 0, 10);
  if (phone) await touch(0.5, 0.5); // the demo moves while a finger is held on it
  else await hold("move_right");
  await checkpoint("PROGRESS", (s) => s.progress.x > 0, 5);
  await checkpoint("COMPLETION", (s) => s.screen === "won" && !s.session_active, 15);
};
```

The same plan rules hold: a missed checkpoint exits 1, and a wrong plan prints
`VERDICT REPLAN <reason>` and exits 3. Run it on a served build:
`node .ludwright/tools/check_web.js <url> tests/game_web.js [screenshot.png] [--phone]` (needs Playwright).
