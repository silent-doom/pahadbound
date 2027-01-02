extends SceneTree

func _initialize() -> void:
	call_deferred("run_test")

func key(code: Key, pressed: bool) -> void:
	var event := InputEventKey.new()
	event.keycode = code
	event.physical_keycode = code
	event.pressed = pressed
	Input.parse_input_event(event)

func run_test() -> void:
	var course = load("res://course.tscn").instantiate()
	root.add_child(course)
	for i in range(90):
		await physics_frame
	key(KEY_P, true)
	key(KEY_P, false)
	key(KEY_W, true)
	for i in range(180):
		await physics_frame
	key(KEY_W, false)
	# Seed contact state to verify that teleporting cannot retain world anchors.
	course.hiker.feet._stance_anchors["L"] = Vector2(100, 100)
	course.hiker.feet._previous_guard["L"] = 0.06
	course.hiker.pole_mod.get_state("L").was_stance = true
	key(KEY_R, true)
	key(KEY_R, false)
	Input.flush_buffered_events()
	var passed: bool = course.hiker.feet._stance_anchors.is_empty() \
		and float(course.hiker.feet._previous_guard.L) == 0.0 \
		and not course.hiker.pole_mod.get_state("L").was_stance \
		and course.fatigue == 0.0 and course.distance == 0.0
	for i in range(90):
		await physics_frame
	passed = passed and course.player.global_position.is_finite() and course.camera.global_position.is_finite()
	print("Reset contacts passed: ", passed)
	quit(0 if passed else 1)
