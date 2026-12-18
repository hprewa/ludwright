extends SceneTree
# Plays a game's res://main.gd for 120 physics frames; passes if the game is still running.
# The tree's own callback runs before the game's each frame, so the game has seen 119.
var game: Node
var frames := 0
func _initialize():
	game = load("res://main.gd").new()
	root.add_child(game)
func _physics_process(_delta):
	frames += 1
	if frames == 120:
		print("RESULT game_frames=%d" % game.frames)
		quit(0 if game.frames >= 119 else 1)
	return false
