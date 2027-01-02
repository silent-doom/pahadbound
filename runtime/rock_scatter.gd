extends Node3D

const Rocks = preload("res://terrain/triund_slate_rocks_v2.glb")

func _physics_process(_dt: float) -> void:
	set_physics_process(false)
	var source := Rocks.instantiate()
	var meshes: Array[Mesh] = []
	var flat_index := -1
	for node in source.find_children("*", "MeshInstance3D", true, false):
		var item := node as MeshInstance3D
		if str(item.name).begins_with("Triund_Slate") and item.mesh != null:
			if str(item.name).begins_with("Triund_Slate_01"):
				flat_index = meshes.size()
			meshes.append(item.mesh)
	source.free()
	if meshes.is_empty():
		push_warning("Slate export contains no variation meshes")
		return
	var groups: Array[Array] = []
	for _mesh in meshes:
		groups.append([])
	var points: Array = JSON.parse_string(FileAccess.get_file_as_string("res://terrain/trail_points.json"))
	if points.size() < 2:
		return
	var rng := RandomNumberGenerator.new()
	rng.seed = 17023
	var space := get_world_3d().direct_space_state
	var occupied: Array[Vector3] = []
	for _attempt in range(280):
		var index := rng.randi_range(0, points.size() - 2)
		var a := Vector2(points[index][0], points[index][1])
		var b := Vector2(points[index + 1][0], points[index + 1][1])
		var tangent := (b - a).normalized()
		var p := a.lerp(b, rng.randf()) + Vector2(-tangent.y, tangent.x) * rng.randf_range(-20.0, 20.0)
		var nearest := INF
		for i in range(points.size() - 1):
			var start := Vector2(points[i][0], points[i][1])
			var end := Vector2(points[i + 1][0], points[i + 1][1])
			nearest = minf(nearest, p.distance_to(Geometry2D.get_closest_point_to_segment(p, start, end)))
		var trail_plate := nearest < 2.1
		if trail_plate and (nearest < 1.05 or flat_index < 0 or rng.randf() > 0.25):
			continue
		var ray := PhysicsRayQueryParameters3D.create(Vector3(p.x, 150, p.y), Vector3(p.x, -150, p.y))
		var hit := space.intersect_ray(ray)
		if hit.is_empty() or not hit["collider"].has_meta("terrain_surface"):
			continue
		var normal: Vector3 = hit["normal"]
		var pos: Vector3 = hit["position"]
		# Prefer exposed banks and leave near-vertical faces clear.
		if normal.y < 0.58 or (normal.y > 0.95 and rng.randf() < 0.7):
			continue
		var crowded := false
		for other in occupied:
			if pos.distance_to(other) < 1.25:
				crowded = true
				break
		if crowded:
			continue
		occupied.append(pos)
		var basis := Basis(Quaternion(Vector3.UP, normal))
		basis = basis.rotated(normal, 0.6 + rng.randf_range(-0.44, 0.44))
		basis = basis.scaled_local(Vector3.ONE * rng.randf_range(0.75, 1.2))
		var variant := flat_index if trail_plate else rng.randi_range(0, meshes.size() - 1)
		var embed := 0.09 if trail_plate else 0.035
		groups[variant].append(Transform3D(basis, pos - normal * embed))
	for i in range(meshes.size()):
		var multimesh := MultiMesh.new()
		multimesh.transform_format = MultiMesh.TRANSFORM_3D
		multimesh.mesh = meshes[i]
		multimesh.instance_count = groups[i].size()
		var shape := meshes[i].create_convex_shape()
		for j in range(groups[i].size()):
			var transform: Transform3D = groups[i][j]
			multimesh.set_instance_transform(j, transform)
			if shape != null:
				var body := StaticBody3D.new()
				var collision := CollisionShape3D.new()
				collision.shape = shape
				# Keep physics transforms unscaled and bake uniform scale into the shape.
				var scale := transform.basis.get_scale().x
				var scaled_shape := shape.duplicate() as ConvexPolygonShape3D
				var vertices := scaled_shape.points
				for k in range(vertices.size()):
					vertices[k] *= scale
				scaled_shape.points = vertices
				collision.shape = scaled_shape
				body.transform = Transform3D(transform.basis.orthonormalized(), transform.origin)
				body.add_child(collision)
				add_child(body)
		var instance := MultiMeshInstance3D.new()
		instance.multimesh = multimesh
		add_child(instance)
