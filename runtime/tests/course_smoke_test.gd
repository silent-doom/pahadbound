extends SceneTree

var failures := 0

func check(condition: bool, description: String) -> void:
	if not condition:
		failures += 1
		push_error(description)

func _initialize() -> void:
	call_deferred("run_checks")

func run_checks() -> void:
	var course = load("res://course.tscn").instantiate()
	root.add_child(course)
	for i in range(90):
		await physics_frame
	check(course.player.is_on_floor(), "Player should settle onto the trail")
	check(course.camera.current, "Course camera should be active")
	var trunks := 0
	for child in course.trees.get_children():
		if child is StaticBody3D:
			trunks += 1
	check(trunks > 0 and trunks <= 14, "Tree placement should stay within its cap")
	var grass_instances := 0
	for child in course.grass.get_children():
		if child is MultiMeshInstance3D and child.multimesh != null:
			grass_instances += child.multimesh.instance_count
	check(grass_instances > 0, "Grass scatter should place instances")
	var step_count := 0
	for child in course.steps.get_children():
		if child is StaticBody3D:
			step_count += 1
	check(step_count > 0, "Trail stones should have collision bodies")
	check(course.hiker.tree != null and course.hiker.tree.active, "Hiker animation tree should be active")
	# Prevent the course from overwriting the synthetic motion inputs below.
	course.set_physics_process(false)
	for i in range(90):
		course.hiker.set_motion(Vector3(0, 0, -0.8), 0.8, 1.0 / 60.0, 0.0, 8.0)
		await physics_frame
	check(absf(course.hiker.load_blend - 8.0 / 13.5) < 0.01, "Level walking should reflect pack load")
	for i in range(90):
		course.hiker.set_motion(Vector3(0, 0, -0.8), 0.8, 1.0 / 60.0, 0.2, 8.0)
		await physics_frame
	check(course.hiker.grade_blend > 0.19, "Uphill animation should follow grade")
	check(course.hiker.load_blend < 0.01, "Level loaded clip should fade on steep grades")
	print("Course smoke test failures: ", failures, " | trunks: ", trunks, " | grass: ", grass_instances, " | trail stones: ", step_count)
	quit(1 if failures else 0)
