extends SceneTree

# Graphical benchmark. Run with Godot without --headless.
const WARMUP_FRAMES := 90
const SAMPLE_SECONDS := 10.0
const ROUTE_SECONDS := 30.0
var frame_ms: Array[float] = []
var physics_ms: Array[float] = []

func _initialize() -> void:
	call_deferred("run_profile")

func key_forward(pressed: bool) -> void:
	var event := InputEventKey.new()
	event.keycode = KEY_W
	event.physical_keycode = KEY_W
	event.pressed = pressed
	Input.parse_input_event(event)

func percentile(values: Array[float], fraction: float) -> float:
	var sorted := values.duplicate()
	sorted.sort()
	return float(sorted[clampi(int(ceil(fraction * sorted.size())) - 1, 0, sorted.size() - 1)])

func stats(values: Array[float]) -> Dictionary:
	var total := 0.0
	for value in values:
		total += value
	return {
		"mean": snappedf(total / values.size(), 0.01),
		"p50": snappedf(percentile(values, 0.50), 0.01),
		"p95": snappedf(percentile(values, 0.95), 0.01),
		"p99": snappedf(percentile(values, 0.99), 0.01)
	}

func run_profile() -> void:
	OS.low_processor_usage_mode = false
	Engine.max_fps = 120
	create_timer(55.0).timeout.connect(func():
		push_error("Graphical benchmark timed out before collecting all frames.")
		quit(1)
	)
	if DisplayServer.get_name() == "headless":
		push_error("Traversal profiling requires graphical Godot.")
		quit(1)
		return
	var course = load("res://course.tscn").instantiate()
	root.add_child(course)
	print("Profile: course loaded")
	for i in range(WARMUP_FRAMES):
		await process_frame
	print("Profile: warmup complete")
	var args := OS.get_cmdline_user_args()
	var repeat_stones := args.has("--repeat-stones")
	var route_mode := args.has("--route") or repeat_stones
	var start_waypoint := 0
	var label := ""
	for arg in args:
		if arg.begins_with("--label="):
			label = arg.trim_prefix("--label=")
			if not label.is_valid_identifier():
				push_error("Profile label must be an identifier.")
				quit(1)
				return
		if arg.begins_with("--start-waypoint="):
			start_waypoint = int(arg.trim_prefix("--start-waypoint="))
			route_mode = true
	var points: Array = []
	if route_mode:
		var data = JSON.parse_string(FileAccess.get_file_as_string("res://terrain/trail_points.json"))
		for point in data:
			points.append(Vector3(float(point[0]), 0.0, float(point[1])))
	if start_waypoint < 0 or (route_mode and start_waypoint >= points.size() - 1):
		push_error("Start waypoint is outside the route.")
		quit(1)
		return
	if start_waypoint > 0 or repeat_stones:
		var p: Vector3 = points[start_waypoint]
		var query := PhysicsRayQueryParameters3D.create(p + Vector3.UP * 150.0, p + Vector3.DOWN * 150.0)
		query.exclude = [course.player.get_rid()]
		var hit: Dictionary = course.get_world_3d().direct_space_state.intersect_ray(query)
		if hit.is_empty():
			push_error("Start waypoint has no ground.")
			quit(1)
			return
		course.player.global_position = hit.position + Vector3.UP * 0.04
		course.player.velocity = Vector3.ZERO
		course.horizontal_velocity = Vector3.ZERO
		for i in range(30):
			await physics_frame
	course.hiker.feet.sole_guard_enabled = not args.has("--no-sole-guard")
	course.hiker.feet.guard_activations = 0
	course.hiker.feet.max_guard_change = 0.0
	course.hiker.feet.max_guard_rise = 0.0
	course.hiker.feet.max_guard_fall = 0.0
	course.hiker.feet.max_guard_rise_event = {}
	course.hiker.feet.max_guard_foot_lift = 0.0
	course.hiker.feet.max_guard_foot_event = {}
	var waypoint := start_waypoint + 1
	var repetitions := 0
	key_forward(true)
	var previous := Time.get_ticks_usec()
	var start_position: Vector3 = course.player.global_position
	var start_distance: float = course.distance
	var sample_start := Time.get_ticks_usec()
	var duration := ROUTE_SECONDS if route_mode else SAMPLE_SECONDS
	while float(Time.get_ticks_usec() - sample_start) < duration * 1000000.0:
		if route_mode and waypoint < points.size():
			var position: Vector3 = course.player.global_position
			position.y = 0.0
			while waypoint < points.size() - 1 and position.distance_to(points[waypoint]) < 1.2:
				waypoint += 1
			if repeat_stones and waypoint >= start_waypoint + 7:
				var p: Vector3 = points[start_waypoint]
				var query := PhysicsRayQueryParameters3D.create(p + Vector3.UP * 150.0, p + Vector3.DOWN * 150.0)
				query.exclude = [course.player.get_rid()]
				var hit: Dictionary = course.get_world_3d().direct_space_state.intersect_ray(query)
				if hit.is_empty():
					push_error("Repeated section has no ground.")
					quit(1)
					return
				course.player.global_position = hit.position + Vector3.UP * 0.04
				course.player.velocity = Vector3.ZERO
				course.horizontal_velocity = Vector3.ZERO
				course.step_presentation.reset()
				if course.player.has_meta("trail_step_hold"):
					course.player.remove_meta("trail_step_hold")
				waypoint = start_waypoint + 1
				position = p
				repetitions += 1
			var direction: Vector3 = (points[waypoint] - position).normalized()
			if direction.length_squared() > 0.0:
				course.camera_yaw = atan2(-direction.x, -direction.z)
		await process_frame
		var now := Time.get_ticks_usec()
		frame_ms.append(float(now - previous) / 1000.0)
		previous = now
		physics_ms.append(Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1000.0)
	key_forward(false)
	var report := {
		"hardware": OS.get_model_name(),
		"gpu": RenderingServer.get_video_adapter_name(),
		"renderer": RenderingServer.get_current_rendering_method(),
		"godot": Engine.get_version_info().string,
		"viewport": str(root.size),
		"vsync": DisplayServer.window_get_vsync_mode(),
		"frames": frame_ms.size(),
		"distance_m": snappedf(start_position.distance_to(course.player.global_position), 0.01),
		"route_distance_m": snappedf(course.distance - start_distance, 0.01),
		"route_mode": route_mode,
		"start_waypoint": start_waypoint,
		"repeat_stones": repeat_stones,
		"repetitions": repetitions,
		"sole_guard_enabled": course.hiker.feet.sole_guard_enabled,
		"guard_activations": course.hiker.feet.guard_activations,
		"max_guard_change_m": snappedf(course.hiker.feet.max_guard_change, 0.001),
		"max_guard_rise_m": snappedf(course.hiker.feet.max_guard_rise, 0.001),
		"max_guard_fall_m": snappedf(course.hiker.feet.max_guard_fall, 0.001),
		"max_guard_rise_event": course.hiker.feet.max_guard_rise_event,
		"max_guard_foot_lift_m": snappedf(course.hiker.feet.max_guard_foot_lift, 0.001),
		"max_guard_foot_event": course.hiker.feet.max_guard_foot_event,
		"waypoint": waypoint if route_mode else 0,
		"frame_interval_ms": stats(frame_ms),
		"physics_monitor_ms": stats(physics_ms),
		"notes": "Process-frame interval includes rendering, synchronization and scheduling. Physics monitor is Godot's reported last physics process time, sampled per process frame."
	}
	var report_name := "traversal_route_profile.json" if route_mode else "traversal_profile.json"
	if start_waypoint > 0:
		report_name = "traversal_waypoint_%03d_profile.json" % start_waypoint
	if not label.is_empty():
		report_name = "traversal_%s_profile.json" % label
	var path := ProjectSettings.globalize_path("res://").path_join("../research").path_join(report_name).simplify_path()
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file == null:
		push_error("Could not write profile.")
		quit(1)
		return
	file.store_string(JSON.stringify(report, "  ") + "\n")
	file.close()
	print(JSON.stringify(report))
	quit()
