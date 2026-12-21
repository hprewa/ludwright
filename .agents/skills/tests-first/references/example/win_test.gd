extends "cat.gd"
# Checks: Catching 20 fish wins
# The cat chases every fish until the bucket is full; then the game says it's won, and ends.
# The runner gives a test a minute, so the whole game has 3000 frames (50 seconds) to be won.


func plan() -> void:
	checkpoint("START", valid_state, 60)
	checkpoint("READY", func(): return state.session_active and state.input_enabled, 300)
	checkpoint("COMPLETION", won, 3000)


func won() -> bool:
	move_cat_to(state.progress.fish_x)
	return state.progress.caught == state.progress.to_win and state.screen == "won" and not state.session_active
