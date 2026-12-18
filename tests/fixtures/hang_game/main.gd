extends Node2D
# Planted bug: an endless loop on start, so no frame ever finishes.
func _ready():
	while true:
		pass
