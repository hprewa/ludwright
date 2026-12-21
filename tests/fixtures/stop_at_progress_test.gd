extends "../../contract/wright_test.gd"
# A plan may stop before COMPLETION, as a game's own test of one mechanic does. This one
# holds move_right until the box moves, lets go with release(), and stops once the box has
# stayed put short of the goal for 10 frames.

var last := [-1.0, 0]  # the box's last x, and the frames it has stayed there


func plan() -> void:
	checkpoint("START", valid_state, 60)
	checkpoint("READY", func(): return state.session_active and state.progress.x == 0, 120)
	checkpoint("PROGRESS", func(): return state.progress.x > 0, 60, func(): press("move_right"))
	checkpoint("PROGRESS", func(): return stays_put() and state.progress.x < state.progress.goal_x, 60,
		func(): release("move_right"))


func stays_put() -> bool:
	if state.progress.x == last[0]:
		last[1] += 1
	else:
		last[0] = state.progress.x
		last[1] = 0
	return last[1] >= 10
