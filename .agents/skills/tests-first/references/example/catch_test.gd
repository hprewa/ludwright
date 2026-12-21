extends "cat.gd"
# Checks: A fish that lands on the cat is caught
# The cat chases where the next fish will land, until one is caught with none missed.

var before := {}  # the counts when this try began


func plan() -> void:
	checkpoint("START", valid_state, 60)
	checkpoint("READY", func(): return state.session_active and state.input_enabled, 300)
	checkpoint("PROGRESS", catching, 1200)


func catching() -> bool:
	if before.is_empty() or state.progress.misses != before.misses:
		before = state.progress.duplicate()  # a fish fell before the cat got there: try the next
	move_cat_to(state.progress.fish_x)
	return state.progress.caught == before.caught + 1 and state.progress.misses == before.misses
