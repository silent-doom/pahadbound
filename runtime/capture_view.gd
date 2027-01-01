extends SceneTree

# Run with the graphical Godot binary, without --headless.
func _initialize() -> void:
	call_deferred("capture")

func capture() -> void:
	var course = load("res://course.tscn").instantiate()
	root.add_child(course)
	for i in range(90):
		await physics_frame
	course.set_physics_process(false)
	course.hud.visible = false
	for i in range(12):
		await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	var folder := ProjectSettings.globalize_path("res://").path_join("../captures").simplify_path()
	DirAccess.make_dir_recursive_absolute(folder)
	var result := image.save_png(folder.path_join("latest.png"))
	print("Capture result: ", result, " at ", folder)
	quit(0 if result == OK else 1)
