extends SceneTree

func _initialize() -> void:
	call_deferred("run_test")

func run_test() -> void:
	var course = load("res://course.tscn").instantiate()
	root.add_child(course)
	for i in range(90):
		await physics_frame
	var instances := 0
	var trunks := 0
	var failures := 0
	for child in course.trees.get_children():
		if child is MultiMeshInstance3D:
			instances += child.multimesh.instance_count
		elif child is StaticBody3D:
			trunks += 1
			var shape := child.get_child(0) as CollisionShape3D
			var cylinder := shape.shape as CylinderShape3D if shape else null
			if cylinder == null or not is_equal_approx(cylinder.radius, 0.27 * cylinder.height / 2.4):
				failures += 1
	if instances != 14 or trunks != instances:
		failures += 1
	print("Tree integration: instances=", instances, " trunks=", trunks, " failures=", failures)
	quit(1 if failures else 0)
