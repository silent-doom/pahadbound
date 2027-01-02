extends SceneTree

# Capture a contact sheet around the first live sole-guard activation.
# Run graphical Godot with -- --output=/private/tmp/stone_motion.png.
func _initialize() -> void:
	call_deferred("capture")

func capture() -> void:
	if DisplayServer.get_name() == "headless":
		push_error("This review needs graphical Godot.")
		quit(1)
		return
	var output := "user://stone_motion.png"
	var start_waypoint := 0
	var feet_closeup := false
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--output="):
			output = arg.trim_prefix("--output=")
		elif arg == "--feet":
			feet_closeup = true
		elif arg.begins_with("--start-waypoint="):
			start_waypoint = int(arg.trim_prefix("--start-waypoint="))
	var course = load("res://course.tscn").instantiate()
	root.add_child(course)
	for i in range(90):
		await physics_frame
	course.hud.visible = false
	var points: Array = JSON.parse_string(FileAccess.get_file_as_string("res://terrain/trail_points.json"))
	if start_waypoint < 0 or start_waypoint >= points.size() - 1:
		push_error("Start waypoint outside route.")
		quit(1)
		return
	if start_waypoint > 0:
		var p := Vector3(points[start_waypoint][0], 0, points[start_waypoint][1])
		var query := PhysicsRayQueryParameters3D.create(p + Vector3.UP * 150, p + Vector3.DOWN * 150)
		query.exclude = [course.player.get_rid()]
		var hit: Dictionary = course.get_world_3d().direct_space_state.intersect_ray(query)
		if hit.is_empty():
			push_error("No ground at start waypoint.")
			quit(1)
			return
		course.player.global_position = hit.position + Vector3.UP * 0.04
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
	var waypoint := start_waypoint + 1
	var sheet := Image.create(1280, 720, false, Image.FORMAT_RGB8)
	var started := false
	var count := 0
	for tick in range(1200):
		var pos: Vector3 = course.player.global_position
		pos.y = 0
		while waypoint < points.size() - 1 and pos.distance_to(Vector3(points[waypoint][0], 0, points[waypoint][1])) < 1.2:
			waypoint += 1
		var direction := (Vector3(points[waypoint][0], 0, points[waypoint][1]) - pos).normalized()
		course.camera_yaw = atan2(-direction.x, -direction.z)
		await physics_frame
		if course.hiker.feet.guard_activations > 0:
			started = true
		if started and tick % (2 if feet_closeup else 3) == 0:
			await process_frame
			var focus: Vector3 = course.player.global_position + Vector3.UP * (0.20 if feet_closeup else 0.65)
			course.camera.fov = 40.0 if feet_closeup else 75.0
			course.camera.global_position = focus + (Vector3(1.3, 0.6, 0.8) if feet_closeup else Vector3(2.0, 0.9, 1.2))
			course.camera.look_at(focus)
			await RenderingServer.frame_post_draw
			var frame := root.get_texture().get_image()
			frame.convert(Image.FORMAT_RGB8)
			frame.resize(320, 180, Image.INTERPOLATE_LANCZOS)
			sheet.blit_rect(frame, Rect2i(0, 0, 320, 180), Vector2i((count % 4) * 320, (count / 4) * 180))
			count += 1
			if count >= 16:
				break
	event.pressed = false
	Input.parse_input_event(event)
	if count < 16:
		push_error("No complete stone contact sequence found.")
		quit(1)
		return
	var result := sheet.save_png(output)
	print("Stone motion sheet: ", output, " start_waypoint=", start_waypoint, " frames=", count,
		" guard_change_m=", course.hiker.feet.max_guard_change)
	quit(0 if result == OK else 1)
