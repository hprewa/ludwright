extends "../.ludwright/contract/wright_test.gd"
# Checks: The game boots and shows its title
# Before anything else, the game starts and says it's on its title.


func plan() -> void:
	checkpoint("START", func(): return valid_state() and state.screen == "title", 60)
