extends "../.ludwright/contract/wright_test.gd"
# The hello world's test, from Ludwright's onboarding (stage 0): the game boots and says hello. It
# waits a second, while the greeting fades in, so the clip CI records of it shows that.
# It checks no mechanic of a brief, so stage 2 takes it out, with its web twin, when it writes
# the tests of the game's own brief.


func plan() -> void:
	checkpoint("START", greeted, 120)


# The hello screen, a second in: its greeting has faded all the way in.
func greeted() -> bool:
	return valid_state() and state.screen == "hello" and state.frame >= 60
