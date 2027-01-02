extends SceneTree

# Offline feasibility check for detecting a raised tread before foot contact.
# Predictions use the last horizontal foot displacement and a two-tick horizon.
var previous := {}
var pending: Array[Dictionary] = []
var predictions := 0
var confirmed := 0
var expired := 0
var samples := 0
var active := false

func _initialize() -> void:
	call_deferred("run_test")

func ground_at(course: Node3D, p: Vector3) -> Dictionary:
	var query := PhysicsRayQueryParameters3D.create(p + Vector3.UP * 0.45, p + Vector3.DOWN * 0.65)
	query.exclude = [course.player.get_rid()]
	return course.get_world_3d().direct_space_state.intersect_ray(query)

func sample(course: Node3D) -> void:
	if not active or course.hiker.walk_blend < 0.8:
		previous.clear()
		return
	var sk: Skeleton3D = course.hiker.feet.get_skeleton()
	for side in ["L", "R"]:
		var bone := sk.find_bone("DEF-foot." + side)
		if bone < 0:
			continue
		var p := sk.to_global(sk.get_bone_global_pose(bone).origin)
		var ground := ground_at(course, p)
		if ground.is_empty():
			previous.erase(side)
			continue
		var step: bool = ground.collider.has_meta("trail_step")
		var height: float = ground.position.y
		for i in range(pending.size() - 1, -1, -1):
			var item := pending[i]
			if item.side != side:
				continue
			item.age = int(item.age) + 1
			if step and height > float(item.height) + 0.04:
				confirmed += 1
				pending.remove_at(i)
			elif int(item.age) >= 3:
				expired += 1
				pending.remove_at(i)
		if previous.has(side):
			var motion: Vector3 = p - (previous[side] as Vector3)
			motion.y = 0.0
			if not step and motion.length() > 0.005 and motion.length() < 0.15:
				var future := ground_at(course, p + (motion * 2.0).limit_length(0.20))
				if not future.is_empty() and future.collider.has_meta("trail_step") and float(future.position.y) > height + 0.04:
					predictions += 1
					pending.append({"side": side, "height": height, "age": 0})
			samples += 1
		previous[side] = p

func run_test() -> void:
	var course = load("res://course.tscn").instantiate()
	root.add_child(course)
	for i in range(90):
		await physics_frame
	var points: Array = JSON.parse_string(FileAccess.get_file_as_string("res://terrain/trail_points.json"))
	var start := 135
	var reverse := false
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--waypoint="):
			start = int(arg.trim_prefix("--waypoint="))
		elif arg == "--reverse":
			reverse = true
	if start < 1 or start >= points.size() - 1:
		push_error("Waypoint must be inside the route.")
		quit(1)
		return
	var p := Vector3(points[start][0], 0, points[start][1])
	var query := PhysicsRayQueryParameters3D.create(p + Vector3.UP * 150.0, p + Vector3.DOWN * 150.0)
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
	course.hiker.feet.modification_processed.connect(func(): sample(course))
	var press := InputEventKey.new()
	press.keycode = KEY_W
	press.physical_keycode = KEY_W
	press.pressed = true
	Input.parse_input_event(press)
	active = true
	var increment := -1 if reverse else 1
	var waypoint := start + increment
	for i in range(600):
		var pos: Vector3 = course.player.global_position
		pos.y = 0
		while waypoint > 0 and waypoint < points.size() - 1 and pos.distance_to(Vector3(points[waypoint][0], 0, points[waypoint][1])) < 1.2:
			waypoint += increment
		var target := Vector3(points[waypoint][0], 0, points[waypoint][1])
		if pos.distance_to(target) < 1.2 and (waypoint == 0 or waypoint == points.size() - 1):
			break
		var direction := (target - pos).normalized()
		course.camera_yaw = atan2(-direction.x, -direction.z)
		await physics_frame
	active = false
	var release := InputEventKey.new()
	release.keycode = KEY_W
	release.physical_keycode = KEY_W
	release.pressed = false
	Input.parse_input_event(release)
	print("Tread lookahead: start=", start, " reverse=", reverse, " samples=", samples, " predictions=", predictions, " confirmed=", confirmed,
		" expired=", expired, " unresolved=", pending.size())
	quit(0 if samples > 100 and (start != 135 or reverse or (predictions > 0 and confirmed > 0)) else 1)
