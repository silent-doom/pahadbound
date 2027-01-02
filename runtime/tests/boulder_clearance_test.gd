extends SceneTree

const Collision = preload("res://camera_collision.gd")

func _initialize() -> void:
	call_deferred("run_test")

func run_test() -> void:
	var course = load("res://course.tscn").instantiate()
	root.add_child(course)
	for i in range(90):
		await physics_frame
	var baked_rocks := 0
	var material_failures := 0
	for node in course.find_children("Triund_Rock_*", "MeshInstance3D", true, false):
		baked_rocks += 1
		var material := (node as MeshInstance3D).material_override as StandardMaterial3D
		if material == null or material.albedo_texture == null or not material.uv1_world_triplanar:
			material_failures += 1
	var points: Array = JSON.parse_string(FileAccess.get_file_as_string("res://terrain/trail_points.json"))
	var space: PhysicsDirectSpaceState3D = course.get_world_3d().direct_space_state
	var start := Vector3(points[130][0], 0, points[130][1])
	var query := PhysicsRayQueryParameters3D.create(start + Vector3.UP * 150, start + Vector3.DOWN * 150)
	query.exclude = [course.player.get_rid()]
	var hit := space.intersect_ray(query)
	if hit.is_empty():
		push_error("No ground at route audit start")
		quit(1)
		return
	course.player.global_position = hit.position + Vector3.UP * 0.04
	course.player.velocity = Vector3.ZERO
	course.horizontal_velocity = Vector3.ZERO
	course.step_presentation.reset()
	var target_point := Vector3(points[135][0], 0, points[135][1])
	var nearest := INF
	var nearest_group := ""
	for group_name in ["rocks", "outcrops", "steps", "props"]:
		for body in course.get(group_name).get_children():
			if body is StaticBody3D:
				var pos: Vector3 = body.global_position
				pos.y = 0
				var d := pos.distance_to(target_point)
				if d < nearest:
					nearest = d
					nearest_group = group_name
	var event := InputEventKey.new()
	event.keycode = KEY_W
	event.physical_keycode = KEY_W
	event.pressed = true
	Input.parse_input_event(event)
	var waypoint := 131
	var violations := 0
	var completed := false
	for i in range(4800):
		var pos: Vector3 = course.player.global_position
		pos.y = 0
		while waypoint < 145 and pos.distance_to(Vector3(points[waypoint][0], 0, points[waypoint][1])) < 1.2:
			waypoint += 1
		var target := Vector3(points[waypoint][0], 0, points[waypoint][1])
		if waypoint == 145 and pos.distance_to(target) < 1.2:
			completed = true
			break
		var direction := (target - pos).normalized()
		course.camera_yaw = atan2(-direction.x, -direction.z)
		await physics_frame
		var focus: Vector3 = course.player.global_position + Vector3.UP * (1.0 + course.hiker.position.y)
		var offset := Vector3(0, sin(course.camera_pitch), cos(course.camera_pitch)) * float(course.camera_distance)
		var safe := Collision.resolve(space, focus, focus + offset.rotated(Vector3.UP, course.camera_yaw), course.player.get_rid())
		if not course.camera.global_position.is_finite() or course.camera.global_position.distance_to(focus) > safe.distance_to(focus) + 0.01:
			violations += 1
	var release := InputEventKey.new()
	release.keycode = KEY_W
	release.physical_keycode = KEY_W
	release.pressed = false
	Input.parse_input_event(release)
	print("Boulder clearance: completed=", completed, " waypoint=", waypoint, " nearest_group=", nearest_group,
		" nearest_origin_m=", snappedf(nearest, 0.01), " camera_violations=", violations,
		" baked_rocks=", baked_rocks, " material_failures=", material_failures)
	quit(0 if completed and violations == 0 and baked_rocks > 0 and material_failures == 0 else 1)
