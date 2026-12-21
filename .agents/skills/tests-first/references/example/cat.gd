extends "../.ludwright/contract/wright_test.gd"
# What Boat Cat's tests that chase or dodge fish share: they extend this file, which extends the base.

var held := ""  # the control held down now, if any


# Holds the control that brings the cat to x, and lets go once it's there.
func move_cat_to(x: float) -> void:
	var want := ""
	if state.progress.cat_x < x - 10:
		want = "move_right"
	elif state.progress.cat_x > x + 10:
		want = "move_left"
	if want == held:
		return
	if held != "":
		release(held)
	if want != "":
		press(want)
	held = want
