extends "res://tests/sole_contact_test.gd"

# Reuse the CPU skinning measurement on the real course and controller.
func _initialize() -> void:
	call_deferred("run_live")

func run_live() -> void:
	var course = load("res://course.tscn").instantiate()
	root.add_child(course)
	for i in range(90):
		await physics_frame
	prepare(course.hiker)
	course.hiker.feet.stance_lock_enabled = not OS.get_cmdline_user_args().has("--no-lock")
	course.hiker.feet.sole_guard_enabled = not OS.get_cmdline_user_args().has("--no-sole-guard")
	excluded_body = course.player.get_rid()
	var active := {"walking": false}
	course.hiker.feet.modification_processed.connect(func():
		if active.walking and course.hiker.walk_blend > 0.8:
			measure(course.hiker, course)
	)
	var points: Array = JSON.parse_string(FileAccess.get_file_as_string("res://terrain/trail_points.json"))
	var space: PhysicsDirectSpaceState3D = course.get_world_3d().direct_space_state
	var guard_events := 0
	for lane in range(3):
		current_lane = lane
		stance_tracks.clear()
		course.hiker.feet.guard_activations = 0
		course.hiker.feet.max_guard_change = 0.0
		course.hiker.feet.max_guard_rise = 0.0
		course.hiker.feet.max_guard_fall = 0.0
		course.hiker.feet.max_guard_foot_lift = 0.0
		course.hiker.feet.max_guard_foot_event = {}
		var index := [0, 90, 135][lane] as int
		var point := Vector3(points[index][0], 0, points[index][1])
		var query := PhysicsRayQueryParameters3D.create(point + Vector3.UP * 150, point + Vector3.DOWN * 150)
		query.exclude = [excluded_body]
		var hit := space.intersect_ray(query)
		if hit.is_empty():
			failures += 1
			continue
		course.player.global_position = hit.position + Vector3.UP * 0.04
		course.player.velocity = Vector3.ZERO
		course.horizontal_velocity = Vector3.ZERO
		course.step_presentation.reset()
		if course.player.has_meta("trail_step_hold"):
			course.player.remove_meta("trail_step_hold")
		for i in range(20):
			await physics_frame
		var event := InputEventKey.new()
		event.keycode = KEY_W
		event.physical_keycode = KEY_W
		event.pressed = true
		Input.parse_input_event(event)
		var waypoint := index + 1
		active.walking = true
		for i in range(600):
			var pos: Vector3 = course.player.global_position
			pos.y = 0
			while waypoint < points.size() - 1 and pos.distance_to(Vector3(points[waypoint][0], 0, points[waypoint][1])) < 1.2:
				waypoint += 1
			var direction := (Vector3(points[waypoint][0], 0, points[waypoint][1]) - pos).normalized()
			course.camera_yaw = atan2(-direction.x, -direction.z)
			await physics_frame
		active.walking = false
		event.pressed = false
		Input.parse_input_event(event)
		guard_events += int(course.hiker.feet.guard_activations)
		if course.hiker.feet.max_guard_foot_lift > 0.085:
			failures += 1
		if course.hiker.feet.max_guard_fall > 0.035:
			failures += 1
		print("Live segment ", index, " waypoint=", waypoint,
			" guard_activations=", course.hiker.feet.guard_activations,
			" max_guard_change_m=", snappedf(course.hiker.feet.max_guard_change, 0.001),
			" rise_m=", snappedf(course.hiker.feet.max_guard_rise, 0.001),
			" fall_m=", snappedf(course.hiker.feet.max_guard_fall, 0.001),
			" foot_lift_m=", snappedf(course.hiker.feet.max_guard_foot_lift, 0.001))
	print("Live skinned contact samples=", samples, " step_samples=", step_samples,
		" max_penetration=", snappedf(max_penetration, 0.001), " max_gap=", snappedf(max_contact_gap, 0.001))
	for lane in range(3):
		var values: Array = gaps[lane]
		values.sort()
		if values.is_empty():
			failures += 1
			continue
		print("Live segment ", lane, " samples=", values.size(), " gap_p95=",
			snappedf(float(values[int(ceil(values.size() * 0.95)) - 1]), 0.001))
	if samples < 100 or step_samples == 0:
		failures += 1
	report_drift(course.hiker.feet.stance_lock_enabled)
	print("Worst penetration sample: ", worst_contact)
	if course.hiker.feet.sole_guard_enabled and guard_events == 0:
		failures += 1
	if course.hiker.feet.stance_lock_enabled and course.hiker.feet.sole_guard_enabled and (max_penetration > 0.05 or max_contact_gap > 0.15):
		failures += 1
	print("Live contact test failures: ", failures)
	quit(1 if failures else 0)
