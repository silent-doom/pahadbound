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
	check(course.shrubs.rhodo_count >= 20 and course.shrubs.rhodo_count <= 50, "Rhododendron scatter should remain within its placement budget")
	var step_count := 0
	for child in course.steps.get_children():
		if child is StaticBody3D:
			step_count += 1
	check(step_count > 0, "Trail stones should have collision bodies")
	var prop_count := 0
	for child in course.props.get_children():
		if child is StaticBody3D:
			prop_count += 1
	check(prop_count > 0, "Trailside walls/cairn/signpost/log should have collision bodies")
	check(course.hiker.tree != null and course.hiker.tree.active, "Hiker animation tree should be active")
	check(course.hiker.pole_left != null and course.hiker.pole_right != null, "Hiker should have bilateral trekking poles attached")
	check(not course.hiker.pole_left.visible, "Trekking poles start stowed until toggled")

	# Verify pole & fatigue runtime behavior cleanly.
	course.set_physics_process(false)
	for i in range(90):
		course.hiker.set_motion(Vector3(0, 0, -0.8), 0.8, 1.0 / 60.0, 0.0, 8.0, 0.0, false)
		await physics_frame
	check(absf(course.hiker.load_blend - 8.0 / 13.5) < 0.01, "Level walking should reflect pack load")
	for i in range(90):
		course.hiker.set_motion(Vector3(0, 0, -0.8), 0.8, 1.0 / 60.0, 0.2, 8.0, 0.85, true)
		await physics_frame
	check(course.hiker.grade_blend > 0.19, "Uphill animation should follow grade")
	check(course.hiker.load_blend < 0.01, "Level loaded clip should fade on steep grades")
	check(course.hiker.fatigue_blend > 0.8, "High fatigue should activate fatigued posture")
	check(course.hiker.pole_blend > 0.9 and course.hiker.pole_left.visible and course.hiker.pole_right.visible, "Engaging poles should make both poles visible")

	# Confirm pole toggle raises slope footing angle limit once grounded poles are active.
	course.use_poles = true
	course.set_physics_process(true)
	for i in range(25):
		course.hiker.set_motion(Vector3.ZERO, 0.0, 1.0 / 60.0, 0.0, 8.0, 0.0, true)
		await physics_frame
	check(rad_to_deg(course.player.floor_max_angle) > 47.0, "Grounded poles should widen walkable slope limit")

	print("Course smoke test failures: ", failures, " | trunks: ", trunks, " | rhododendron: ", course.shrubs.rhodo_count, " | grass: ", grass_instances, " | trail stones: ", step_count, " | props: ", prop_count)
	quit(1 if failures else 0)
