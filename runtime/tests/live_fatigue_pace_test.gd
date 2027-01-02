extends SceneTree

func _initialize() -> void:
	call_deferred("run_test")

func key(pressed: bool) -> void:
	var event := InputEventKey.new()
	event.keycode = KEY_W
	event.physical_keycode = KEY_W
	event.pressed = pressed
	Input.parse_input_event(event)
	Input.flush_buffered_events()

func sample(course: Node3D, start: Vector3, fatigue: float) -> float:
	course.player.global_position = start
	course.player.velocity = Vector3.ZERO
	course.horizontal_velocity = Vector3.ZERO
	course.step_presentation.reset()
	course.camera_yaw = 0.0
	for i in range(20):
		await physics_frame
	course.fatigue = fatigue
	key(true)
	var distance := 0.0
	var previous: Vector3 = course.player.global_position
	for i in range(90):
		await physics_frame
		var current: Vector3 = course.player.global_position
		if i >= 30:
			distance += Vector2(current.x - previous.x, current.z - previous.z).length()
		previous = current
	key(false)
	return distance

func run_test() -> void:
	var course = load("res://course.tscn").instantiate()
	root.add_child(course)
	for i in range(90):
		await physics_frame
	var start: Vector3 = course.player.global_position
	var fresh: float = await sample(course, start, 0.0)
	var tired: float = await sample(course, start, 1.0)
	var ratio := tired / maxf(fresh, 0.0001)
	print("Live pace: fresh=", snappedf(fresh, 0.001), " tired=", snappedf(tired, 0.001), " ratio=", snappedf(ratio, 0.001))
	quit(0 if fresh > 0.3 and ratio > 0.70 and ratio < 0.92 else 1)
