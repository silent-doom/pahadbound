extends SceneTree

# Compare the rendered terrain mesh with the walkable terrain collision export.
# Other props are excluded so this measures terrain alignment only.
func _initialize() -> void:
	call_deferred("run_test")

func run_test() -> void:
	var course = load("res://course.tscn").instantiate()
	root.add_child(course)
	for i in range(90):
		await physics_frame
	var meshes: Array = course.find_children("Triund_Terrain", "MeshInstance3D", true, false)
	if meshes.size() != 1:
		push_error("Expected one visual terrain mesh, got %d" % meshes.size())
		quit(1)
		return
	var mesh := meshes[0] as MeshInstance3D
	var visual_body := StaticBody3D.new()
	visual_body.collision_layer = 2
	visual_body.collision_mask = 0
	var shape := CollisionShape3D.new()
	shape.shape = mesh.mesh.create_trimesh_shape()
	visual_body.add_child(shape)
	root.add_child(visual_body)
	visual_body.global_transform = mesh.global_transform
	for i in range(3):
		await physics_frame
	var points: Array = JSON.parse_string(FileAccess.get_file_as_string("res://terrain/trail_points.json"))
	var space: PhysicsDirectSpaceState3D = course.get_world_3d().direct_space_state
	var samples := 0
	var failures := 0
	var max_error := 0.0
	var sum_error := 0.0
	for index in range(0, points.size() - 1, 3):
		var p := Vector3(points[index][0], 0, points[index][1])
		var next := Vector3(points[index + 1][0], 0, points[index + 1][1])
		var tangent := (next - p).normalized()
		var side := Vector3(-tangent.z, 0, tangent.x)
		for offset in [-0.8, 0.0, 0.8]:
			var at := p + side * float(offset)
			var query := PhysicsRayQueryParameters3D.create(at + Vector3.UP * 150, at + Vector3.DOWN * 150, 2)
			var visual := space.intersect_ray(query)
			query.collision_mask = 1
			var excluded: Array[RID] = [course.player.get_rid()]
			var ground: Dictionary = {}
			for attempt in range(24):
				query.exclude = excluded
				ground = space.intersect_ray(query)
				if ground.is_empty() or ground.collider.has_meta("terrain_surface"):
					break
				excluded.append(ground.rid)
			if visual.is_empty() or ground.is_empty() or not ground.collider.has_meta("terrain_surface"):
				failures += 1
				continue
			var error := absf(float(visual.position.y) - float(ground.position.y))
			max_error = maxf(max_error, error)
			sum_error += error
			samples += 1
			if error > 0.02:
				failures += 1
	print("Terrain alignment: samples=", samples, " mean_m=", snappedf(sum_error / maxf(samples, 1), 0.001),
		" max_m=", snappedf(max_error, 0.001), " failures=", failures)
	quit(1 if failures else 0)
