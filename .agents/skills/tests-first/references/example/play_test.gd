extends "../.ludwright/contract/wright_test.gd"
# Checks: Play starts
# The title gives way to play by itself, with nothing caught or missed yet.


func plan() -> void:
	checkpoint("START", valid_state, 60)
	checkpoint("READY", playing, 300)


func playing() -> bool:
	return state.screen == "play" and state.session_active and state.input_enabled \
		and state.progress.caught == 0 and state.progress.misses == 0
