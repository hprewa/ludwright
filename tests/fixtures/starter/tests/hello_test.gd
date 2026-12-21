extends "../.ludwright/contract/wright_test.gd"
# The hello world's test, from Ludwright's onboarding (stage 0): the game boots and says hello.
# It checks no mechanic of a brief, so stage 2 takes it out, with its web twin, when it writes
# the tests of the game's own brief.


func plan() -> void:
	checkpoint("START", func(): return valid_state() and state.screen == "hello", 60)
