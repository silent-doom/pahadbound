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
		# Orbit downhill-front (-X) so the camera overlooks the hiker & poles against the mountainside.
		course.camera_yaw = -2.15
		course.camera_pitch = 0.28
		course.camera_distance = 3.2
		for i in range(10):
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
