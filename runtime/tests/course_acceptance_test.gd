extends SceneTree

# Drive the real course through its keyboard input path at a fixed physics rate.
var failures := 0
var results := {}

func _initialize() -> void:
	call_deferred("run_tests")

func check(condition: bool, message: String) -> void:
	if not condition:
		failures += 1
		push_error(message)

func key(code: Key, pressed: bool) -> void:
	var event := InputEventKey.new()
	event.keycode = code
	event.physical_keycode = code
	event.pressed = pressed
	Input.parse_input_event(event)

func tap(code: Key) -> void:
	key(code, true)
	key(code, false)

func walk(course: Node3D, label: String, code: Key, frames: int) -> void:
	var start: Vector3 = course.player.global_position
	var floor_frames := 0
	var grades := 0.0
	key(code, true)
	for i in range(frames):
		await physics_frame
		if course.player.is_on_floor():
			floor_frames += 1
		grades += float(course.last_grade)
		check(course.camera.global_position.is_finite(), label + " camera must remain finite")
		check(course.fatigue >= 0.0 and course.fatigue <= 1.0, label + " fatigue must remain bounded")
	key(code, false)
	var displacement: float = Vector2(course.player.global_position.x - start.x, course.player.global_position.z - start.z).length()
	results[label] = {"distance_m": snappedf(displacement, 0.01), "floor_fraction": snappedf(float(floor_frames) / frames, 0.01), "mean_grade": snappedf(grades / frames, 0.001)}
	check(displacement > (0.10 if label.begins_with("cross") else 0.5), label + " should move")
	check(float(floor_frames) / frames > 0.60, label + " should remain grounded most of the time")

func run_tests() -> void:
	var course = load("res://course.tscn").instantiate()
	root.add_child(course)
	for i in range(90):
		await physics_frame
	course.fatigue = 0.45
	tap(KEY_3)
	tap(KEY_P)
	await physics_frame
	check(is_equal_approx(course.load_kg, 16.0), "Heavy load input should apply")
	check(course.use_poles, "Pole input should engage")
	await walk(course, "forward", KEY_W, 180)
	await walk(course, "reverse", KEY_S, 180)
	await walk(course, "cross_right", KEY_D, 120)
	await walk(course, "cross_left", KEY_A, 120)
	check(float(results.forward.mean_grade) > 0.0 and float(results.reverse.mean_grade) < 0.0, "Forward and reverse should exercise uphill and downhill")
	check(float(results.cross_right.mean_grade) > 0.0 and float(results.cross_left.mean_grade) < 0.0, "Lateral inputs should exercise opposing cross grades")
	var before_rest: float = course.fatigue
	check(before_rest > 0.45, "Walking should accumulate fatigue")
	for i in range(180):
		await physics_frame
	check(course.fatigue < before_rest, "Rest should recover fatigue")
	tap(KEY_P)
	await physics_frame
	check(not course.use_poles, "Pole input should disengage")
	results["fatigue"] = {"after_walk": snappedf(before_rest, 0.001), "after_rest": snappedf(course.fatigue, 0.001)}
	print("Course acceptance results: ", JSON.stringify(results), " | failures: ", failures)
	quit(1 if failures else 0)
