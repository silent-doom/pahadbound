extends SceneTree

var previous_y := {}
var previous_delta := {}
var max_delta := 0.0
var max_guard_delta := 0.0
var max_guard_event := {}
var max_guard_delta_change := 0.0
var max_delta_change := 0.0
var max_delta_change_event := {}
var samples := 0
var failures := 0
var active := false

func _initialize() -> void:
	call_deferred("run_test")

func sample_feet(course: Node3D) -> void:
	if not active or course.hiker.walk_blend < 0.8:
		previous_y.clear()
		previous_delta.clear()
		return
	var sk: Skeleton3D = course.hiker.feet.get_skeleton()
	for side in ["L", "R"]:
		var bone := sk.find_bone("DEF-foot." + side)
		if bone < 0:
			failures += 1
			continue
		var y := sk.to_global(sk.get_bone_global_pose(bone).origin).y
		if not is_finite(y):
			failures += 1
			continue
		if previous_y.has(side):
			var delta: float = y - float(previous_y[side])
			max_delta = maxf(max_delta, absf(delta))
			if previous_delta.has(side):
				var change := absf(delta - float(previous_delta[side]))
				if change > max_delta_change:
					max_delta_change = change
					max_delta_change_event = {"side": side, "phase": snappedf(course.hiker.gait_phase, 0.001),
						"delta_y_m": snappedf(delta, 0.001), "previous_delta_m": snappedf(float(previous_delta[side]), 0.001),
						"guard_m": snappedf(float(course.hiker.feet._previous_guard[side]), 0.001)}
			if float(course.hiker.feet._previous_guard[side]) > 0.002:
				if absf(delta) > max_guard_delta:
					max_guard_delta = absf(delta)
					max_guard_event = {"side": side, "phase": snappedf(course.hiker.gait_phase, 0.001),
						"delta_y_m": snappedf(delta, 0.001), "lift_m": snappedf(float(course.hiker.feet._previous_guard[side]), 0.001)}
				if previous_delta.has(side):
					max_guard_delta_change = maxf(max_guard_delta_change, absf(delta - float(previous_delta[side])))
			previous_delta[side] = delta
			samples += 1
		previous_y[side] = y

func run_test() -> void:
	var course = load("res://course.tscn").instantiate()
	root.add_child(course)
	for i in range(90):
		await physics_frame
	var points: Array = JSON.parse_string(FileAccess.get_file_as_string("res://terrain/trail_points.json"))
	var p := Vector3(points[135][0], 0, points[135][1])
	var query := PhysicsRayQueryParameters3D.create(p + Vector3.UP * 150, p + Vector3.DOWN * 150)
	query.exclude = [course.player.get_rid()]
	var hit: Dictionary = course.get_world_3d().direct_space_state.intersect_ray(query)
	if hit.is_empty():
		quit(1)
		return
	course.player.global_position = hit.position + Vector3.UP * 0.04
	course.player.velocity = Vector3.ZERO
	course.horizontal_velocity = Vector3.ZERO
	course.step_presentation.reset()
	for i in range(20):
		await physics_frame
	var guard_enabled := not OS.get_cmdline_user_args().has("--no-sole-guard")
	course.hiker.feet.sole_guard_enabled = guard_enabled
	if OS.get_cmdline_user_args().has("--no-lock"):
		course.hiker.feet.stance_lock_enabled = false
	if OS.get_cmdline_user_args().has("--no-foot-ik"):
		course.hiker.feet.enabled = false
		guard_enabled = false
	course.hiker.feet.modification_processed.connect(func(): sample_feet(course))
	var event := InputEventKey.new()
	event.keycode = KEY_W
	event.physical_keycode = KEY_W
	event.pressed = true
	Input.parse_input_event(event)
	active = true
	var waypoint := 136
	for i in range(600):
		var pos: Vector3 = course.player.global_position
		pos.y = 0
		while waypoint < points.size() - 1 and pos.distance_to(Vector3(points[waypoint][0], 0, points[waypoint][1])) < 1.2:
			waypoint += 1
		var direction := (Vector3(points[waypoint][0], 0, points[waypoint][1]) - pos).normalized()
		course.camera_yaw = atan2(-direction.x, -direction.z)
		await physics_frame
	active = false
	var release := InputEventKey.new()
	release.keycode = KEY_W
	release.physical_keycode = KEY_W
	release.pressed = false
	Input.parse_input_event(release)
	print("Foot continuity: samples=", samples, " max_delta_m=", snappedf(max_delta, 0.001),
		" guarded_delta_m=", snappedf(max_guard_delta, 0.001), " guard_event=", max_guard_event,
		" guarded_delta_change_m=", snappedf(max_guard_delta_change, 0.001),
		" max_delta_change_m=", snappedf(max_delta_change, 0.001), " event=", max_delta_change_event, " failures=", failures)
	quit(0 if failures == 0 and samples > 100 and max_delta < 0.22 and (not guard_enabled or (max_guard_delta > 0.0 and max_guard_delta < 0.12)) else 1)
