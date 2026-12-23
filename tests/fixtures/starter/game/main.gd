extends Node2D
# The hello world a game made with Ludwright starts from (its onboarding, stage 0): one screen
# that says hello, and the state its test reads (Ludwright's contract/CONTRACT.md). The greeting
# fades in over a second, so the clip CI records of the test shows something move. Onboarding's
# last step changes the greeting; the walking skeleton (stage 3) replaces this with the game.

const GREETING := "Hello, world!"
const FADE_FRAMES := 60  # physics frames: one second

var shown := 0

@onready var state = $WrightState


func _ready():
	$Greeting.text = GREETING
	$Greeting.modulate.a = 0.0


func _physics_process(_delta):
	shown = mini(shown + 1, FADE_FRAMES)
	$Greeting.modulate.a = float(shown) / FADE_FRAMES
	state.publish({
		"screen": "hello",
		"session_active": false,
		"input_enabled": false,
		"progress": {},
	})
