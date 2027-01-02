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
	var full := OS.get_cmdline_user_args().has("--full")
	var max_frames := 60000 if full else 1200
	var last_progress := 0.0
	var stalled_frames := 0
	var completed := false
	for i in range(max_frames):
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
		if full:
			if waypoint == points.size() - 1 and pos.distance_to(target) < 1.2:
				completed = true
				break
			if course.distance - last_progress > 0.1:
				last_progress = course.distance
				stalled_frames = 0
			else:
				stalled_frames += 1
			if stalled_frames > 300:
				print("Trail stalled at waypoint ", waypoint, " position=", course.player.global_position,
					" target=", target, " velocity=", course.player.velocity, " grade=", course.last_grade,
					" fatigue=", course.fatigue, " key_w=", Input.is_physical_key_pressed(KEY_W))
				for hit_index in range(course.player.get_slide_collision_count()):
					var hit: KinematicCollision3D = course.player.get_slide_collision(hit_index)
					print("  collider=", hit.get_collider().get_path(), " normal=", hit.get_normal())
				break
	event = InputEventKey.new()
	event.keycode = KEY_W
	event.physical_keycode = KEY_W
	event.pressed = false
	Input.parse_input_event(event)
	var passed: bool = completed if full else waypoint >= 10 and course.distance > 10.0
	print("Trail follow passed: ", passed, " | waypoint=", waypoint, " distance=", snappedf(course.distance, 0.01))
	quit(0 if passed else 1)
