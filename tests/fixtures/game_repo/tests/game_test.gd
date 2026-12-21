extends "../.ludwright/contract/wright_test.gd"
# Hidden test for the fixture game: boot, get ready, move with the real key, win.
# Checks: The game boots and shows its title
# Checks: The title gives way to play
# Checks: Holding `move_right` moves the box
# Checks: Reaching the goal wins


func plan() -> void:
	checkpoint("START", valid_state, 60)
	# Nothing has moved before the key is pressed, so progress can only come from the key.
	checkpoint("READY", func(): return state.session_active and state.input_enabled and state.progress.x == 0, 120)
	checkpoint("PROGRESS", func(): return state.progress.x > 0, 60, func(): press("move_right"))
	checkpoint("COMPLETION", func(): return state.screen == "won" and not state.session_active, 300)
