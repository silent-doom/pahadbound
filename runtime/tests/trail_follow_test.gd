extends SceneTree

# Check that the centreline remains traversable around the first tight bend.
func _initialize() -> void:
	call_deferred("run_test")

func run_test() -> void:
	var course = load("res://course.tscn").instantiate()
	root.add_child(course)
	for i in range(90):
		await physics_frame
	var points: Array = JSON.parse_string(FileAccess.get_file_as_string("res://terrain/trail_points.json"))
	var waypoint := 1
	var event := InputEventKey.new()
	event.keycode = KEY_W
	event.physical_keycode = KEY_W
	event.pressed = true
	Input.parse_input_event(event)
	for i in range(1200):
		var pos: Vector3 = course.player.global_position
		pos.y = 0.0
		while waypoint < points.size() - 1:
			var next := Vector3(points[waypoint][0], 0, points[waypoint][1])
			if pos.distance_to(next) >= 1.2:
				break
			waypoint += 1
		var target := Vector3(points[waypoint][0], 0, points[waypoint][1])
		var direction := (target - pos).normalized()
		course.camera_yaw = atan2(-direction.x, -direction.z)
		await physics_frame
	event = InputEventKey.new()
	event.keycode = KEY_W
	event.physical_keycode = KEY_W
	event.pressed = false
	Input.parse_input_event(event)
	var passed: bool = waypoint >= 10 and course.distance > 10.0
	print("Trail follow passed: ", passed, " | waypoint=", waypoint, " distance=", snappedf(course.distance, 0.01))
	quit(0 if passed else 1)
