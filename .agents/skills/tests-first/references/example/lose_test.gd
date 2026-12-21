extends "cat.gd"
# Checks: Missing 3 fish loses
# The cat keeps away from every fish until the third splash; then the game says it's lost, and ends.


func plan() -> void:
	checkpoint("START", valid_state, 60)
	checkpoint("READY", func(): return state.session_active and state.input_enabled, 300)
	checkpoint("COMPLETION", lost, 1800)


func lost() -> bool:
	move_cat_to(600.0 if state.progress.fish_x < 320 else 40.0)
	return state.progress.misses == 3 and state.screen == "lost" and not state.session_active
