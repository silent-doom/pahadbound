extends Node3D

const Trees = preload("res://terrain/triund_ridge_trees_v3.glb")

func _physics_process(_dt: float) -> void:
	set_physics_process(false)
	var source := Trees.instantiate()
	var meshes: Array[Mesh] = []
	for node in source.find_children("*", "MeshInstance3D", true, false):
		var item := node as MeshInstance3D
		if str(item.name).begins_with("Triund_Tree") and item.mesh != null:
			meshes.append(item.mesh)
	source.free()
	if meshes.is_empty():
		push_warning("Tree export contains no variation meshes")
		return
	var groups: Array[Array] = []
	for _mesh in meshes:
		groups.append([])
	var points: Array = JSON.parse_string(FileAccess.get_file_as_string("res://terrain/trail_points.json"))
	if points.size() < 2:
		return
	var rng := RandomNumberGenerator.new()
	rng.seed = 39127
	var space := get_world_3d().direct_space_state
	var occupied: Array[Vector3] = []
	for _attempt in range(500):
		if occupied.size() >= 14:
			break
		var index := rng.randi_range(0, points.size() - 2)
		var a := Vector2(points[index][0], points[index][1])
		var b := Vector2(points[index + 1][0], points[index + 1][1])
		var tangent := (b - a).normalized()
		var p := a.lerp(b, rng.randf()) + Vector2(-tangent.y, tangent.x) * rng.randf_range(7.0, 38.0) * (1.0 if rng.randf() > 0.5 else -1.0)
		var nearest := INF
		for i in range(points.size() - 1):
			var start := Vector2(points[i][0], points[i][1])
			var end := Vector2(points[i + 1][0], points[i + 1][1])
			nearest = minf(nearest, p.distance_to(Geometry2D.get_closest_point_to_segment(p, start, end)))
		if nearest < 5.5:
			continue
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(p.x, 150, p.y), Vector3(p.x, -150, p.y)))
		if hit.is_empty() or not hit["collider"].has_meta("terrain_surface"):
			continue
		var normal: Vector3 = hit["normal"]
		var pos: Vector3 = hit["position"]
		if normal.y < 0.72 or pos.y >= 22.0:
			continue
		var crowded := false
		for other in occupied:
			if pos.distance_to(other) < 9.0:
				crowded = true
				break
		if crowded:
			continue
		occupied.append(pos)
		# Trees grow upright even on a slope.
		var basis := Basis(Vector3.UP, rng.randf_range(0.0, TAU))
		basis = basis.rotated(Vector3.RIGHT, rng.randf_range(-0.08, 0.08))
		basis = basis.scaled_local(Vector3.ONE * rng.randf_range(0.85, 1.1))
		groups[rng.randi_range(0, meshes.size() - 1)].append(Transform3D(basis, pos - Vector3.UP * 0.15))
	for i in range(meshes.size()):
		var multimesh := MultiMesh.new()
		multimesh.transform_format = MultiMesh.TRANSFORM_3D
		multimesh.mesh = meshes[i]
		multimesh.instance_count = groups[i].size()
		for j in range(groups[i].size()):
			var transform: Transform3D = groups[i][j]
			multimesh.set_instance_transform(j, transform)
			var body := StaticBody3D.new()
			body.transform = Transform3D(transform.basis.orthonormalized(), transform.origin)
			var collider := CollisionShape3D.new()
			var trunk := CylinderShape3D.new()
			var scale := transform.basis.get_scale().x
			trunk.radius = 0.27 * scale
			trunk.height = 2.4 * scale
			collider.position.y = trunk.height * 0.5
			collider.shape = trunk
			body.add_child(collider)
			add_child(body)
		var instance := MultiMeshInstance3D.new()
		instance.multimesh = multimesh
		add_child(instance)
