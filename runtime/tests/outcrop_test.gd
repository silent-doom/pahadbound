extends SceneTree

func _initialize() -> void:
	call_deferred("run_test")

func run_test() -> void:
	var course = load("res://course.tscn").instantiate()
	root.add_child(course)
	for i in range(90):
		await physics_frame
	var failures := 0
	var points: Array = JSON.parse_string(FileAccess.get_file_as_string("res://terrain/trail_points.json"))
	var count := 0
	for child in course.outcrops.get_children():
		if not child is StaticBody3D:
			continue
		count += 1
		var pos: Vector3 = child.global_position
		var p := Vector2(pos.x, pos.z)
		var clearance := INF
		for i in range(points.size() - 1):
			var a := Vector2(points[i][0], points[i][1])
			var b := Vector2(points[i + 1][0], points[i + 1][1])
			clearance = minf(clearance, p.distance_to(Geometry2D.get_closest_point_to_segment(p, a, b)))
		if clearance < 1.74 or child.get_child_count() == 0:
			failures += 1
	if count != 30 or course.outcrops.placed != count:
		failures += 1
	print("Outcrop acceptance: bodies=", count, " failures=", failures)
	quit(1 if failures else 0)
