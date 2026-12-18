extends "../../contract/wright_test.gd"
# Planted test bug: a checkpoint name the contract does not have.


func plan() -> void:
	checkpoint("START", valid_state, 60)
	checkpoint("FINISHED", func(): return true, 60)
