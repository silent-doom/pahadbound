extends SceneTree

var failures := 0

func _initialize() -> void:
	call_deferred("run_test")

func check(condition: bool, message: String) -> void:
	if not condition:
		failures += 1
		push_error(message)

func wheel(button: MouseButton) -> void:
	var event := InputEventMouseButton.new()
	event.button_index = button
	event.pressed = true
	Input.parse_input_event(event)
	Input.flush_buffered_events()

func key(code: Key, pressed: bool) -> void:
	var event := InputEventKey.new()
	event.keycode = code
	event.physical_keycode = code
	event.pressed = pressed
	Input.parse_input_event(event)
	Input.flush_buffered_events()

func run_test() -> void:
	var course = load("res://course.tscn").instantiate()
	root.add_child(course)
	for i in range(90):
		await physics_frame
	for i in range(30):
		wheel(MOUSE_BUTTON_WHEEL_UP)
	check(is_equal_approx(course.camera_distance, 2.0), "Zoom stops at near limit")
	for i in range(30):
		wheel(MOUSE_BUTTON_WHEEL_DOWN)
	check(is_equal_approx(course.camera_distance, 10.0), "Zoom stops at far limit")
	# Exercise the same input handler used for right-button mouse orbit.
	var button := InputEventMouseButton.new()
	button.button_index = MOUSE_BUTTON_RIGHT
	button.pressed = true
	Input.parse_input_event(button)
	Input.flush_buffered_events()
	var yaw: float = course.camera_yaw
	var motion := InputEventMouseMotion.new()
	motion.relative = Vector2(100, 1000)
	course._input(motion)
	check(absf(course.camera_yaw - (yaw - 0.5)) < 0.001, "Orbit updates yaw")
	check(is_equal_approx(course.camera_pitch, 1.15), "Pitch stays within limit")
	var release := InputEventMouseButton.new()
	release.button_index = MOUSE_BUTTON_RIGHT
	release.pressed = false
	Input.parse_input_event(release)
	Input.flush_buffered_events()
	# Camera-relative forward at a quarter turn should travel toward negative X.
	course.camera_yaw = PI / 2.0
	course.camera_distance = 5.5
	var start: Vector3 = course.player.global_position
	key(KEY_W, true)
	for i in range(60):
		await physics_frame
	key(KEY_W, false)
	var displacement: Vector3 = course.player.global_position - start
	check(displacement.x < -0.3, "Forward follows camera yaw")
	check(absf(displacement.z) < absf(displacement.x) * 0.5, "Forward stays near camera heading")
	print("Camera controls failures: ", failures, " displacement=", displacement)
	quit(1 if failures else 0)
