extends "../../contract/wright_test.gd"
# Planted test bug: the plan goes back, from PROGRESS to READY.


func plan() -> void:
	checkpoint("START", valid_state, 60)
	checkpoint("PROGRESS", func(): return true, 60)
	checkpoint("READY", func(): return true, 60)
