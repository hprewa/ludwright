extends SceneTree
# A test whose check fails: it expects the player to move, but nothing moves it.
func _initialize():
	var x := 0.0
	print("RESULT moved=%s" % (x > 50))
	quit(0 if x > 50 else 1)
