extends SceneTree
# Simulates holding the right arrow via the input system, checks the player reads it.
var frames := 0
var x := 0.0
func _initialize():
	var ev := InputEventKey.new(); ev.physical_keycode = KEY_RIGHT
	InputMap.add_action("move_right"); InputMap.action_add_event("move_right", ev)
func _physics_process(delta):
	frames += 1
	if frames == 5:
		var press := InputEventKey.new(); press.physical_keycode = KEY_RIGHT; press.pressed = true
		Input.parse_input_event(press)
	if Input.is_action_pressed("move_right"):
		x += 100 * delta
	if frames == 65:
		print("RESULT pressed_seen=%s x=%.1f" % [x > 0, x])
		quit(0 if x > 50 else 1)
	return false
