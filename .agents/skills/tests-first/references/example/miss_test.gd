extends "cat.gd"
# Checks: A fish that lands away from the cat is missed
# The cat waits at the end of the boat away from where the next fish will land, until one is
# missed with none caught.

var before := {}  # the counts when this try began


func plan() -> void:
	checkpoint("START", valid_state, 60)
	checkpoint("READY", func(): return state.session_active and state.input_enabled, 300)
	checkpoint("PROGRESS", missing, 1200)


func missing() -> bool:
	if before.is_empty() or state.progress.caught != before.caught:
		before = state.progress.duplicate()  # a fish landed on the cat on its way: try the next
	move_cat_to(600.0 if state.progress.fish_x < 320 else 40.0)
	return state.progress.misses == before.misses + 1 and state.progress.caught == before.caught
