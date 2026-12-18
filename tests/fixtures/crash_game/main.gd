extends Node2D
# Planted bug: the engine crashes on frame 30.
var frames := 0
func _physics_process(_delta):
	frames += 1
	if frames == 30:
		OS.crash("planted crash")
