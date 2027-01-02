extends SceneTree

# Capture distinct route viewpoints for visual review using graphical Godot.
# Pass -- --output=/private/tmp/pahadbound-route-review to choose a folder.
func _initialize() -> void:
	call_deferred("capture")

func capture() -> void:
	if DisplayServer.get_name() == "headless":
		push_error("Route review requires graphical Godot.")
		quit(1)
		return
	var folder := "user://route_review"
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--output="):
			folder = arg.trim_prefix("--output=")
	DirAccess.make_dir_recursive_absolute(folder)
	var course = load("res://course.tscn").instantiate()
	root.add_child(course)
	for i in range(90):
		await physics_frame
	course.set_physics_process(false)
	course.hud.visible = false
	var args := OS.get_cmdline_user_args()
	if args.has("--outcrop") or args.has("--step") or args.has("--wall") or args.has("--tree"):
		var review_steps := args.has("--step")
		var review_wall := args.has("--wall")
		var review_tree := args.has("--tree")
		var collection: Node3D = course.trees if review_tree else (course.props if review_wall else (course.steps if review_steps else course.outcrops))
		for body in collection.get_children():
			if not body is StaticBody3D:
				continue
			if review_wall and not str(body.get_meta("trail_prop", "")).contains("RetainingWall"):
				continue
			var focus: Vector3 = body.global_position + Vector3.UP * (5.0 if review_tree else (0.40 if review_wall else (0.10 if review_steps else 0.25)))
			var distance := 13.0 if review_tree else (2.8 if review_wall else (1.5 if review_steps else 2.3))
			course.camera.global_position = focus + body.global_basis.z * distance * (1.0 if review_wall else -1.0) + Vector3.UP * distance * (0.08 if review_tree else 0.5) + body.global_basis.x * distance * 0.25
			course.camera.look_at(focus)
			for frame in range(12):
				await RenderingServer.frame_post_draw
			var result := root.get_texture().get_image().save_png(folder.path_join("tree.png" if review_tree else ("wall.png" if review_wall else ("step.png" if review_steps else "outcrop.png"))))
			print("Surface review capture: ", result)
			quit(0 if result == OK else 1)
			return
		push_error("No surface available for review.")
		quit(1)
		return
	var points: Array = JSON.parse_string(FileAccess.get_file_as_string("res://terrain/trail_points.json"))
	var failures := 0
	for index in [0, 40, 90, 135, 170]:
		var p := Vector3(points[index][0], 0, points[index][1])
		var hit: Dictionary = course.get_world_3d().direct_space_state.intersect_ray(
			PhysicsRayQueryParameters3D.create(p + Vector3.UP * 150.0, p + Vector3.DOWN * 150.0)
		)
		if hit.is_empty():
			failures += 1
			continue
		p.y = (hit.position as Vector3).y + 0.03
		var next := Vector3(points[index + 1][0], 0, points[index + 1][1])
		var direction := (Vector3(next.x, 0, next.z) - Vector3(p.x, 0, p.z)).normalized()
		var yaw := atan2(-direction.x, -direction.z)
		course.player.global_position = p
		course.player.velocity = Vector3.ZERO
		course.horizontal_velocity = Vector3.ZERO
		course.hiker.position.y = 0.0
		course.hiker.set_motion(Vector3.ZERO, 0.0, 0.5, 0.0, 8.0)
		var focus := p + Vector3.UP
		var offset := Vector3(0, sin(0.38), cos(0.38)).rotated(Vector3.UP, yaw) * 5.5
		course.camera.global_position = focus + offset
		course.camera.look_at(focus)
		for frame in range(12):
			await RenderingServer.frame_post_draw
		var image := root.get_texture().get_image()
		if image.save_png(folder.path_join("waypoint_%03d.png" % index)) != OK:
			failures += 1
	print("Route review captures: ", folder, " failures=", failures)
	quit(1 if failures else 0)
