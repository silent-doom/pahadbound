extends Node3D

const Outcrops = preload("res://terrain/triund_slate_outcrops_v3.glb")

var placed := 0

func _physics_process(_dt: float) -> void:
	set_physics_process(false)
	var source := Outcrops.instantiate()
	var meshes: Array[Mesh] = []
	for node in source.find_children("*", "MeshInstance3D", true, false):
		var item := node as MeshInstance3D
		if str(item.name).begins_with("Triund_Outcrop_") and item.mesh != null:
			meshes.append(item.mesh)
	source.free()
	if meshes.size() != 3:
		push_warning("Expected three slate outcrop variants")
		return
	var groups: Array[Array] = [[], [], []]
	var points: Array = JSON.parse_string(FileAccess.get_file_as_string("res://terrain/trail_points.json"))
	var rng := RandomNumberGenerator.new()
	rng.seed = 42317
	var occupied: Array[Vector3] = []
	var space := get_world_3d().direct_space_state
	for attempt in range(1200):
		if placed >= 30:
			break
		var index := rng.randi_range(0, points.size() - 2)
		var a := Vector2(points[index][0], points[index][1])
		var b := Vector2(points[index + 1][0], points[index + 1][1])
		var tangent := (b - a).normalized()
		var p := a.lerp(b, rng.randf()) + Vector2(-tangent.y, tangent.x) * rng.randf_range(1.7, 12.0) * (-1.0 if rng.randf() < 0.5 else 1.0)
		var clearance := INF
		for i in range(points.size() - 1):
			var start := Vector2(points[i][0], points[i][1])
			var end := Vector2(points[i + 1][0], points[i + 1][1])
			clearance = minf(clearance, p.distance_to(Geometry2D.get_closest_point_to_segment(p, start, end)))
		if clearance < 1.75:
			continue
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(p.x, 150, p.y), Vector3(p.x, -150, p.y)))
		if hit.is_empty() or not hit.collider.has_meta("terrain_surface"):
			continue
		var normal: Vector3 = hit.normal
		var pos: Vector3 = hit.position
		if normal.y < 0.54 or normal.y > 0.88:
			continue
		var crowded := false
		for other in occupied:
			if pos.distance_to(other) < 3.2:
				crowded = true
				break
		if crowded:
			continue
		occupied.append(pos)
		var variant := rng.randi_range(0, 2)
		# Local +Z is the buried back of the outcrop, directed uphill.
		var uphill := (Vector3.UP - normal * normal.y).normalized()
		var right := normal.cross(uphill).normalized()
		var basis := Basis(right, normal, uphill).rotated(normal, rng.randf_range(-0.35, 0.35))
		var scale := rng.randf_range(0.85, 1.12)
		groups[variant].append(Transform3D(basis.scaled_local(Vector3.ONE * scale), pos - normal * 0.10))
		placed += 1
	for i in range(meshes.size()):
		var multi := MultiMesh.new()
		multi.transform_format = MultiMesh.TRANSFORM_3D
		multi.mesh = meshes[i]
		multi.instance_count = groups[i].size()
		var base_shape := meshes[i].create_convex_shape()
		for j in range(groups[i].size()):
			var transform: Transform3D = groups[i][j]
			multi.set_instance_transform(j, transform)
			if base_shape == null:
				continue
			var shape := base_shape.duplicate() as ConvexPolygonShape3D
			var vertices := shape.points
			for k in range(vertices.size()):
				vertices[k] *= transform.basis.get_scale().x
			shape.points = vertices
			var body := StaticBody3D.new()
			body.transform = Transform3D(transform.basis.orthonormalized(), transform.origin)
			var collision := CollisionShape3D.new()
			collision.shape = shape
			body.add_child(collision)
			add_child(body)
		var instance := MultiMeshInstance3D.new()
		instance.multimesh = multi
		add_child(instance)
