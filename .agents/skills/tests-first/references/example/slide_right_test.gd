extends "../.ludwright/contract/wright_test.gd"
# Checks: Holding `move_right` slides the cat right
# Holding the key, the cat moves right of where it was, then stops at the boat's end, 600.

var start_x := 0.0  # where the cat was when the key went down
var last_x := -1.0
var still := 0  # frames the cat has stayed where it is


func plan() -> void:
	checkpoint("START", valid_state, 60)
	checkpoint("READY", func(): return state.session_active and state.input_enabled, 300)
	checkpoint("PROGRESS", func(): return state.progress.cat_x > start_x, 60, hold_key)
	checkpoint("PROGRESS", func(): return stopped() and state.progress.cat_x == 600, 600)


func hold_key() -> void:
	start_x = state.progress.cat_x
	press("move_right")


# True once the cat has stayed where it is for 10 frames.
func stopped() -> bool:
	still = still + 1 if state.progress.cat_x == last_x else 0
	last_x = state.progress.cat_x
	return still >= 10
