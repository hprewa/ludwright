extends SceneTree
# Base for hidden tests. It starts the project's main scene, reads only the state
# file the game publishes (contract/CONTRACT.md), presses real keys, and walks
# through checkpoints in order. A test extends this and defines plan().
#
# Output, read by the runner:
#   CHECKPOINT <NAME> frame=<n>                    a checkpoint was reached
#   CHECKPOINT_FAILED <NAME> <reason> state=<json> the test stops, exit 1
#   RESULT checkpoints=<n>                         all reached, exit 0
#   VERDICT REPLAN <reason>                        the test itself is wrong, exit 1

const REQUIRED := {
	"contract": TYPE_FLOAT, "frame": TYPE_FLOAT, "screen": TYPE_STRING,
	"session_active": TYPE_BOOL, "input_enabled": TYPE_BOOL,
	"progress": TYPE_DICTIONARY, "controls": TYPE_DICTIONARY,
}
const NAMES := ["START", "READY", "PROGRESS", "COMPLETION"]
const INPUT_EFFECT_FRAMES := 30  # a key press must change a published value within this, unless the test says longer

var state := {}  # the last state read from the file
var frame := 0

var _path := ""
var _steps := []
var _step := 0
var _step_started := 0
var _input_check := {}  # pending: {control, before, frame, within}
var _done := false


# A test overrides this; with no checkpoints the verdict is REPLAN.
func plan() -> void:
	pass


# Adds a checkpoint. `reached` is checked every frame against `state`; it must
# be true within `max_frames` of the previous checkpoint. `on_start` runs once
# when this checkpoint becomes the current one (for example, to press a key).
func checkpoint(name: String, reached: Callable, max_frames: int, on_start := Callable()) -> void:
	_steps.append({"name": name, "reached": reached, "max": max_frames, "on_start": on_start})


# The contract's own check: every required field is there with the right type.
func valid_state() -> bool:
	for key in REQUIRED:
		if not state.has(key) or typeof(state[key]) != REQUIRED[key]:
			return false
	return true


# Presses and holds the first key the game publishes for this control, as a real
# key event. Some published value must change within `within` frames: INPUT_EFFECT_FRAMES,
# or longer for a control the player holds before it acts, as the brief says.
func press(control: String, within := INPUT_EFFECT_FRAMES) -> void:
	_send_key(control, true)
	_input_check = {"control": control, "before": _values(), "frame": frame, "within": within}


# Lets go of a control pressed with press(), as a real key event.
func release(control: String) -> void:
	_send_key(control, false)


func _initialize():
	_path = OS.get_environment("WRIGHT_STATE")
	if _path == "":
		_path = "user://wright_state.json"
	if FileAccess.file_exists(_path):
		DirAccess.remove_absolute(ProjectSettings.globalize_path(_path))  # a stale file is not this run's state
	plan()
	var wrong := _plan_problem()
	if wrong != "":
		print("VERDICT REPLAN %s" % wrong)
		_finish(1)
		return
	var main_scene: String = ProjectSettings.get_setting("application/run/main_scene", "")
	if main_scene == "" or not ResourceLoader.exists(main_scene):
		_fail("the game has no main scene (%s)" % main_scene)
		return
	root.add_child(load(main_scene).instantiate())
	_start_step()


func _physics_process(_delta):
	if _done:
		return false
	frame += 1
	_read_state()
	if not _input_check.is_empty():
		if _values() != _input_check.before:
			_input_check = {}
		elif frame - _input_check.frame > _input_check.within:
			_fail("pressing %s changed no published value within %d frames" % [_input_check.control, _input_check.within])
			return false
	var step: Dictionary = _steps[_step]
	if not state.is_empty() and step.reached.call():
		print("CHECKPOINT %s frame=%d" % [step.name, frame])
		_step += 1
		if _step == _steps.size():
			print("RESULT checkpoints=%d" % _steps.size())
			_finish(0)
			return false
		_start_step()
	elif frame - _step_started > step.max:
		_fail("not reached within %d frames" % step.max)
	return false


# A plan uses only the contract's names, starts with START and keeps their order; PROGRESS
# may repeat. A hidden test plays on to COMPLETION; a game's own test of one mechanic stops
# at that mechanic's checkpoint.
func _plan_problem() -> String:
	if _steps.is_empty():
		return "plan() adds no checkpoints"
	var furthest := 0
	for step in _steps:
		if step.name not in NAMES:
			return "unknown checkpoint %s (use %s)" % [step.name, ", ".join(NAMES)]
		if NAMES.find(step.name) < furthest:
			return "%s comes after %s: a plan keeps the order %s" % [step.name, NAMES[furthest], ", ".join(NAMES)]
		furthest = NAMES.find(step.name)
	if _steps[0].name != "START":
		return "the plan must start with START"
	return ""


func _start_step() -> void:
	_step_started = frame
	var on_start: Callable = _steps[_step].on_start
	if on_start.is_valid():
		on_start.call()


func _read_state() -> void:
	if not FileAccess.file_exists(_path):
		return
	var parsed = JSON.parse_string(FileAccess.get_file_as_string(_path))
	if parsed is Dictionary:
		state = parsed


# Everything the game publishes except the frame counter.
func _values() -> Dictionary:
	var v := state.duplicate(true)
	v.erase("frame")
	return v


func _send_key(control: String, pressed: bool) -> void:
	var keys: Array = state.get("controls", {}).get(control, [])
	if keys.is_empty():
		_fail("the game publishes no key for control %s" % control)
		return
	var ev := InputEventKey.new()
	ev.physical_keycode = OS.find_keycode_from_string(keys[0])
	ev.keycode = ev.physical_keycode
	ev.pressed = pressed
	Input.parse_input_event(ev)


func _fail(reason: String) -> void:
	if _done:
		return
	print("CHECKPOINT_FAILED %s %s state=%s" % [_steps[_step].name, reason, JSON.stringify(state)])
	_finish(1)


func _finish(code: int) -> void:
	_done = true
	quit(code)
