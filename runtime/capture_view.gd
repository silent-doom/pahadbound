extends SceneTree

# Run with the graphical Godot binary, without --headless.
func _initialize() -> void:
	call_deferred("capture")

func capture() -> void:
	var with_poles := OS.get_cmdline_user_args().has("--poles")
	var course = load("res://course.tscn").instantiate()
	root.add_child(course)
	if with_poles:
		course.use_poles = true
	for i in range(90):
		await physics_frame
	if with_poles:
		# Walk briefly so poles strike and plant alternatingly on the trail before framing side-front view.
		for i in range(36):
			var vel := Vector3(0.0, 0.0, -0.8)
			course.player.velocity = vel + Vector3(0.0, -0.5, 0.0)
			course.player.move_and_slide()
			course.hiker.set_motion(vel, 0.8, 1.0 / 60.0, 0.10, 8.0, 0.15, true)
			await physics_frame
		course.camera_yaw = -2.15
		course.camera_pitch = 0.24
		course.camera_distance = 3.0
		for i in range(5):
			await physics_frame
	course.set_physics_process(false)
	course.hud.visible = with_poles
	for i in range(12):
		await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	var folder := ProjectSettings.globalize_path("res://").path_join("../captures").simplify_path()
	DirAccess.make_dir_recursive_absolute(folder)
	var out_name := "poles_preview.png" if with_poles else "latest.png"
	var result := image.save_png(folder.path_join(out_name))
	print("Capture result: ", result, " -> ", out_name)
	quit(0 if result == OK else 1)
