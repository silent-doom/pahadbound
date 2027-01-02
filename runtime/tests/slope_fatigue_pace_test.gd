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

func sample(course: Node3D, start: Vector3, yaw: float, fatigue: float) -> Dictionary:
	course.player.global_position = start
	course.player.velocity = Vector3.ZERO
	course.horizontal_velocity = Vector3.ZERO
	course.step_presentation.reset()
	course.camera_yaw = yaw
	for i in range(20):
		await physics_frame
	course.fatigue = fatigue
	key(true)
	var distance := 0.0
	var grade := 0.0
	var previous: Vector3 = course.player.global_position
	for i in range(90):
		await physics_frame
		var current: Vector3 = course.player.global_position
		if i >= 30:
			distance += Vector2(current.x - previous.x, current.z - previous.z).length()
			grade += float(course.last_grade)
		previous = current
	key(false)
	return {"speed": distance, "grade": grade / 60.0}

func run_test() -> void:
	var course = load("res://course.tscn").instantiate()
	root.add_child(course)
	for i in range(90):
		await physics_frame
	var points: Array = JSON.parse_string(FileAccess.get_file_as_string("res://terrain/trail_points.json"))
	var p := Vector3(points[90][0], 0, points[90][1])
	var next := Vector3(points[91][0], 0, points[91][1])
	var direction := (next - p).normalized()
	var yaw := atan2(-direction.x, -direction.z)
	var query := PhysicsRayQueryParameters3D.create(p + Vector3.UP * 150, p + Vector3.DOWN * 150)
	query.exclude = [course.player.get_rid()]
	var hit: Dictionary = course.get_world_3d().direct_space_state.intersect_ray(query)
	if hit.is_empty():
		push_error("No ground at slope sample")
		quit(1)
		return
	var start: Vector3 = hit.position + Vector3.UP * 0.04
	var failures := 0
	var grades: Array[float] = []
	for heading in [yaw, yaw + PI]:
		var fresh: Dictionary = await sample(course, start, heading, 0.0)
		var tired: Dictionary = await sample(course, start, heading, 1.0)
		grades.append(float(fresh.grade))
		var ratio: float = float(tired.speed) / maxf(float(fresh.speed), 0.0001)
		print("Slope pace: grade=", snappedf(float(fresh.grade), 0.001), " fresh_m=", snappedf(float(fresh.speed), 0.001),
			" tired_m=", snappedf(float(tired.speed), 0.001), " ratio=", snappedf(ratio, 0.001))
		if float(fresh.speed) < 0.3 or ratio < 0.65 or ratio > 0.92:
			failures += 1
	if grades.size() != 2 or grades[0] < 0.02 or grades[1] > -0.02:
		failures += 1
	quit(1 if failures else 0)
