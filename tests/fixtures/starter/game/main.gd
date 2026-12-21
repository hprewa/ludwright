extends Node2D
# The hello world a game made with Ludwright starts from (its onboarding, stage 0): one screen
# that says hello, and the state its test reads (Ludwright's contract/CONTRACT.md). Onboarding's
# last step changes the greeting; the walking skeleton (stage 3) replaces this with the game.

const GREETING := "Hello, world!"

@onready var state = $WrightState


func _ready():
	$Greeting.text = GREETING


func _physics_process(_delta):
	state.publish({
		"screen": "hello",
		"session_active": false,
		"input_enabled": false,
		"progress": {},
	})
