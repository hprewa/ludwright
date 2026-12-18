extends SceneTree
# Builds a tiny level in code, runs 120 physics frames, checks the player landed and can move.
var player: CharacterBody2D
var frames := 0
func _initialize():
	var floor := StaticBody2D.new()
	var fs := CollisionShape2D.new(); var r := RectangleShape2D.new(); r.size = Vector2(1000, 20)
	fs.shape = r; floor.add_child(fs); floor.position = Vector2(0, 200)
	root.add_child(floor)
	player = CharacterBody2D.new()
	var ps := CollisionShape2D.new(); var c := RectangleShape2D.new(); c.size = Vector2(20, 20)
	ps.shape = c; player.add_child(ps); player.position = Vector2(0, 0)
	root.add_child(player)
func _physics_process(delta):
	frames += 1
	player.velocity.y += 980 * delta
	player.velocity.x = 100 if frames > 60 else 0
	player.move_and_slide()
	if frames == 120:
		var ok_land := player.is_on_floor()
		var ok_move := player.position.x > 50
		print("RESULT landed=%s moved=%s pos=%s" % [ok_land, ok_move, player.position])
		quit(0 if ok_land and ok_move else 1)
	return false
