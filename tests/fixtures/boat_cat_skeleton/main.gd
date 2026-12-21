extends Node2D
# Boat Cat's walking skeleton, the walking-skeleton skill's example (stage 3), made from the brief
# skill's example design.md: the title, then play, with the cat on its boat, one input sliding it
# left, and every value of the brief published. The fish, the right arrow, and winning and losing
# come in stage 4, one pending test at a time.

const TITLE_FRAMES := 90  # a second and a half of title, then play starts by itself
const SPEED := 480.0  # how fast the cat slides, in pixels a second
const LEFT_END := 40.0  # the boat's ends, as the brief says
const RIGHT_END := 600.0
const TO_WIN := 20

var frames := 0
var screen := "title"
var cat_x := 320.0
var fish_x := 320.0  # where the next fish will land: there are no fish yet, so the middle
var caught := 0
var misses := 0

@onready var state = $WrightState


func _physics_process(delta):
	frames += 1
	if screen == "title" and frames >= TITLE_FRAMES:
		screen = "play"
	if screen == "play" and holding_left():
		cat_x = clampf(cat_x - SPEED * delta, LEFT_END, RIGHT_END)
	$Cat.position.x = cat_x - $Cat.size.x / 2
	$Label.text = "Boat Cat" if screen == "title" else "Bucket %d of %d, splashes %d of 3" % [caught, TO_WIN, misses]
	state.publish({
		"screen": screen,
		"session_active": screen == "play",
		"input_enabled": screen == "play",
		"progress": {"cat_x": snappedf(cat_x, 0.1), "fish_x": fish_x, "caught": caught, "to_win": TO_WIN,
			"misses": misses},
	})


# The left arrow, or a finger or the mouse held on the left half of the game.
func holding_left() -> bool:
	if Input.is_action_pressed("move_left"):
		return true
	return Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) and get_viewport().get_mouse_position().x < 320.0
