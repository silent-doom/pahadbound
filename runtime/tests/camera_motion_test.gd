extends SceneTree

const Collision = preload("res://camera_collision.gd")

func _initialize() -> void:
	call_deferred("run_test")

func run_test() -> void:
	var course = load("res://course.tscn").instantiate()
	root.add_child(course)
	for i in range(90):
		await physics_frame
	var points: Array = JSON.parse_string(FileAccess.get_file_as_string("res://terrain/trail_points.json"))
	var max_increase := 0.0
	var max_decrease := 0.0
	var blocked_frames := 0
	var violations := 0
	var space: PhysicsDirectSpaceState3D = course.get_world_3d().direct_space_state
	for index in [0, 40, 90, 135, 170]:
		var p := Vector3(points[index][0], 0, points[index][1])
		var query := PhysicsRayQueryParameters3D.create(p + Vector3.UP * 150, p + Vector3.DOWN * 150)
		query.exclude = [course.player.get_rid()]
		var hit := space.intersect_ray(query)
		if hit.is_empty():
			violations += 1
			continue
		course.player.global_position = hit.position + Vector3.UP * 0.04
		course.player.velocity = Vector3.ZERO
		course.horizontal_velocity = Vector3.ZERO
		course.step_presentation.reset()
		for i in range(20):
			await physics_frame
		var previous := 0.0
		for i in range(361):
			course.camera_yaw = float(i) * TAU / 360.0
			await physics_frame
			var focus: Vector3 = course.player.global_position + Vector3.UP * (1.0 + course.hiker.position.y)
			var offset := Vector3(0, sin(course.camera_pitch), cos(course.camera_pitch)) * float(course.camera_distance)
			var desired := focus + offset.rotated(Vector3.UP, course.camera_yaw)
			var safe := Collision.resolve(space, focus, desired, course.player.get_rid()).distance_to(focus)
			var distance: float = course.camera.global_position.distance_to(focus)
			if distance > safe + 0.005:
				violations += 1
			if safe < course.camera_distance - 0.05:
				blocked_frames += 1
			if i > 0:
				max_increase = maxf(max_increase, distance - previous)
				max_decrease = maxf(max_decrease, previous - distance)
			previous = distance
	# Traverse the actual first bend using the normal input and steering path.
	var start := Vector3(points[0][0], 0, points[0][1])
	var ground_query := PhysicsRayQueryParameters3D.create(start + Vector3.UP * 150, start + Vector3.DOWN * 150)
	ground_query.exclude = [course.player.get_rid()]
	var ground := space.intersect_ray(ground_query)
	if ground.is_empty():
		violations += 1
	else:
		course.player.global_position = ground.position + Vector3.UP * 0.04
		course.player.velocity = Vector3.ZERO
		course.horizontal_velocity = Vector3.ZERO
		course.step_presentation.reset()
		for i in range(20):
			await physics_frame
		var event := InputEventKey.new()
		event.keycode = KEY_W
		event.physical_keycode = KEY_W
		event.pressed = true
		Input.parse_input_event(event)
		var waypoint := 1
		for i in range(1800):
			var pos: Vector3 = course.player.global_position
			pos.y = 0
			while waypoint < points.size() - 1 and pos.distance_to(Vector3(points[waypoint][0], 0, points[waypoint][1])) < 1.2:
				waypoint += 1
			var direction := (Vector3(points[waypoint][0], 0, points[waypoint][1]) - pos).normalized()
			course.camera_yaw = atan2(-direction.x, -direction.z)
			await physics_frame
			var focus: Vector3 = course.player.global_position + Vector3.UP * (1.0 + course.hiker.position.y)
			var offset := Vector3(0, sin(course.camera_pitch), cos(course.camera_pitch)) * float(course.camera_distance)
			var safe := Collision.resolve(space, focus, focus + offset.rotated(Vector3.UP, course.camera_yaw), course.player.get_rid()).distance_to(focus)
			if course.camera.global_position.distance_to(focus) > safe + 0.01:
				violations += 1
		event.pressed = false
		Input.parse_input_event(event)
		if waypoint < 10:
			violations += 1
	print("Camera orbit: blocked_frames=", blocked_frames, " max_radial_increase=", max_increase,
		" max_radial_decrease=", max_decrease, " clearance_violations=", violations)
	quit(1 if violations or max_increase > Collision.RETURN_SPEED / 60.0 + 0.002 else 0)
