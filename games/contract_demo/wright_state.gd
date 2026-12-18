extends Node
# Publishes the game's state for tests, as JSON (contract/CONTRACT.md).
# The game calls publish() once per physics frame with its own values; this
# adds the contract version, the physics frame and the controls.

const CONTRACT := 1

var path := ""


func _ready():
	path = OS.get_environment("WRIGHT_STATE")
	if path == "":
		path = "user://wright_state.json"


func publish(values: Dictionary) -> void:
	var s := {"contract": CONTRACT, "frame": Engine.get_physics_frames(), "controls": controls()}
	s.merge(values, true)
	var f := FileAccess.open(path, FileAccess.WRITE)
	if f == null:
		push_error("wright_state: cannot write %s" % path)
		return
	f.store_string(JSON.stringify(s))


# Each input action the game defines, with the names of its keys.
func controls() -> Dictionary:
	var out := {}
	for action in InputMap.get_actions():
		if String(action).begins_with("ui_"):
			continue
		var keys := []
		for e in InputMap.action_get_events(action):
			if e is InputEventKey:
				var code: int = e.physical_keycode if e.physical_keycode != 0 else e.keycode
				keys.append(OS.get_keycode_string(code))
		out[String(action)] = keys
	return out
