extends SceneTree

var failures := 0

func _initialize() -> void:
	call_deferred("run_test")

func tap(code: Key) -> void:
	for pressed in [true, false]:
		var event := InputEventKey.new()
		event.keycode = code
		event.physical_keycode = code
		event.pressed = pressed
		Input.parse_input_event(event)
	Input.flush_buffered_events()

func check(condition: bool, message: String) -> void:
	if not condition:
		failures += 1
		push_error(message)

func run_test() -> void:
	var course = load("res://course.tscn").instantiate()
	root.add_child(course)
	for i in range(90):
		await physics_frame
	var groups := [
		[KEY_V, ["shrubs"]], [KEY_B, ["grass", "meadow"]],
		[KEY_N, ["rocks", "outcrops"]], [KEY_J, ["trees"]],
		[KEY_K, ["steps"]], [KEY_L, ["props"]]
	]
	for group in groups:
		var initial := {}
		for name in group[1]:
			var node: Node3D = course.get(name)
			check(is_instance_valid(node), str(name) + " exists")
			if is_instance_valid(node):
				initial[name] = node.visible
		tap(group[0])
		for name in initial:
			var node: Node3D = course.get(name)
			check(node.visible != initial[name], str(name) + " toggles")
			for child in node.get_children():
				if child is StaticBody3D:
					check(child.collision_layer == (1 if node.visible else 0), str(name) + " collision follows visibility")
		tap(group[0])
		for name in initial:
			var node: Node3D = course.get(name)
			check(node.visible == initial[name], str(name) + " restores")
			for child in node.get_children():
				if child is StaticBody3D:
					check(child.collision_layer == (1 if node.visible else 0), str(name) + " collision restores")
	print("Visibility controls failures: ", failures)
	quit(1 if failures else 0)
