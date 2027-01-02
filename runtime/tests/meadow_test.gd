extends SceneTree

func _initialize() -> void:
	call_deferred("run_test")

func run_test() -> void:
	var course = load("res://course.tscn").instantiate()
	root.add_child(course)
	for i in range(90):
		await physics_frame
	var points: Array = JSON.parse_string(FileAccess.get_file_as_string("res://terrain/trail_points.json"))
	var count := 0
	var failures := 0
	for child in course.meadow.get_children():
		if child is MultiMeshInstance3D:
			count += child.multimesh.instance_count
	# The headless dummy renderer does not retain MultiMesh transforms.
	for pos: Vector3 in course.meadow.positions:
		var p := Vector2(pos.x, pos.z)
		var clearance := INF
		for j in range(points.size() - 1):
			var a := Vector2(points[j][0], points[j][1])
			var b := Vector2(points[j + 1][0], points[j + 1][1])
			clearance = minf(clearance, p.distance_to(Geometry2D.get_closest_point_to_segment(p, a, b)))
		if clearance < 1.89 or pos.z <= 15.0:
			failures += 1
	if count != 1100 or count != course.meadow.positions.size():
		failures += 1
	print("Meadow acceptance: mats=", count, " failures=", failures)
	quit(1 if failures else 0)
