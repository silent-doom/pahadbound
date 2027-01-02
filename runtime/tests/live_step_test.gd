extends SceneTree

func _initialize() -> void:
	call_deferred("run_test")

func forward(pressed: bool) -> void:
	var event := InputEventKey.new()
	event.keycode = KEY_W
	event.physical_keycode = KEY_W
	event.pressed = pressed
	Input.parse_input_event(event)

func run_test() -> void:
	var course = load("res://course.tscn").instantiate()
	root.add_child(course)
	for i in range(90):
		await physics_frame
	var points: Array = JSON.parse_string(FileAccess.get_file_as_string("res://terrain/trail_points.json"))
	var candidates: Array[Vector3] = []
	for child in course.steps.get_children():
		if not child is StaticBody3D or not child.has_meta("trail_step"):
			continue
		var pos: Vector3 = child.global_position
		var p := Vector2(pos.x, pos.z)
		var nearest := INF
		for i in range(points.size() - 1):
			var a := Vector2(points[i][0], points[i][1])
			var b := Vector2(points[i + 1][0], points[i + 1][1])
			nearest = minf(nearest, p.distance_to(Geometry2D.get_closest_point_to_segment(p, a, b)))
		if nearest < 0.35:
			candidates.append(pos)
	var lifts := 0
	var uphill_lifts := 0
	var downhill_lifts := 0
	var max_lift := 0.0
	var max_visible_jump_on_lift := 0.0
	var max_camera_jump_on_lift := 0.0
	var step_exits := 0
	var max_visible_jump_at_exit := 0.0
	var descents := 0
	var max_visible_jump_on_descent := 0.0
	var max_camera_jump_on_descent := 0.0
	var max_camera_jump_at_exit := 0.0
	var trials := 0
	var space: PhysicsDirectSpaceState3D = course.get_world_3d().direct_space_state
	for pos in candidates:
		var tangent := Vector3.FORWARD
		var nearest := INF
		var flat_pos := Vector2(pos.x, pos.z)
		for i in range(points.size() - 1):
			var a := Vector2(points[i][0], points[i][1])
			var b := Vector2(points[i + 1][0], points[i + 1][1])
			var dist := flat_pos.distance_to(Geometry2D.get_closest_point_to_segment(flat_pos, a, b))
			if dist < nearest:
				nearest = dist
				var segment := (b - a).normalized()
				tangent = Vector3(segment.x, 0, segment.y)
		for sign_value in [-1.0, 1.0]:
			var direction: Vector3 = tangent * float(sign_value)
			var start := pos - direction * 1.35
			var query := PhysicsRayQueryParameters3D.create(start + Vector3.UP * 150, start + Vector3.DOWN * 150)
			query.exclude = [course.player.get_rid()]
			var hit := space.intersect_ray(query)
			if hit.is_empty() or not hit.collider.has_meta("terrain_surface"):
				continue
			course.player.global_position = hit.position + Vector3.UP * 0.04
			course.player.velocity = Vector3.ZERO
			course.horizontal_velocity = Vector3.ZERO
			course.step_presentation.reset()
			if course.player.has_meta("trail_step_hold"):
				course.player.remove_meta("trail_step_hold")
			course.camera_yaw = atan2(-direction.x, -direction.z)
			for i in range(20):
				await physics_frame
			var previous_visible: float = course.player.global_position.y + course.hiker.position.y
			var previous_camera: float = course.camera.global_position.y
			var previous_body: float = course.player.global_position.y
			var was_on_step := false
			forward(true)
			for i in range(180):
				await physics_frame
				var visible_y: float = course.player.global_position.y + course.hiker.position.y
				var camera_y: float = course.camera.global_position.y
				if course.last_step_rise > 0.02:
					lifts += 1
					if course.last_grade > 0.01:
						uphill_lifts += 1
					elif course.last_grade < -0.01:
						downhill_lifts += 1
					max_lift = maxf(max_lift, course.last_step_rise)
					max_visible_jump_on_lift = maxf(max_visible_jump_on_lift, absf(visible_y - previous_visible))
					max_camera_jump_on_lift = maxf(max_camera_jump_on_lift, absf(camera_y - previous_camera))
				var foot: Vector3 = course.player.global_position
				var ground_query := PhysicsRayQueryParameters3D.create(foot + Vector3.UP * 0.04, foot + Vector3.DOWN * 0.18)
				ground_query.exclude = [course.player.get_rid()]
				var ground := space.intersect_ray(ground_query)
				var on_step: bool = not ground.is_empty() and ground.collider.has_meta("trail_step")
				if was_on_step and not on_step:
					step_exits += 1
					max_visible_jump_at_exit = maxf(max_visible_jump_at_exit, absf(visible_y - previous_visible))
					max_camera_jump_at_exit = maxf(max_camera_jump_at_exit, absf(camera_y - previous_camera))
				was_on_step = on_step
				var body_y: float = course.player.global_position.y
				if body_y - previous_body < -0.06:
					descents += 1
					max_visible_jump_on_descent = maxf(max_visible_jump_on_descent, absf(visible_y - previous_visible))
					max_camera_jump_on_descent = maxf(max_camera_jump_on_descent, absf(camera_y - previous_camera))
				previous_body = body_y
				previous_visible = visible_y
				previous_camera = camera_y
			forward(false)
			trials += 1
		if trials >= 60:
			break
	print("Live steps: trials=", trials, " lifts=", lifts, " uphill_lifts=", uphill_lifts, " downhill_lifts=", downhill_lifts, " max_lift=", max_lift,
		" visible_jump_on_lift=", max_visible_jump_on_lift, " camera_jump_on_lift=", max_camera_jump_on_lift,
		" step_exits=", step_exits, " visible_jump_at_exit=", max_visible_jump_at_exit,
		" descent_events=", descents, " visible_jump_on_descent=", max_visible_jump_on_descent,
		" camera_jump_at_exit=", max_camera_jump_at_exit, " camera_jump_on_descent=", max_camera_jump_on_descent)
	quit(0 if uphill_lifts > 0 and downhill_lifts > 0 and step_exits > 0 and max_lift <= 0.26 and max_visible_jump_on_lift < 0.04 and max_visible_jump_at_exit < 0.04 \
		and max_camera_jump_on_lift < 0.04 and max_camera_jump_at_exit < 0.04 else 1)
