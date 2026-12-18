extends Node2D
# A healthy game: counts frames and keeps running.
var frames := 0
func _physics_process(_delta):
	frames += 1
