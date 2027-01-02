extends Node3D

const Steps = preload("res://terrain/triund_trail_steps_v2.glb")

func _physics_process(_dt: float) -> void:
	set_physics_process(false)
	var source := Steps.instantiate()
	var meshes: Dictionary = {}
	for node in source.find_children("*", "MeshInstance3D", true, false):
		var item := node as MeshInstance3D
		if str(item.name).begins_with("Triund_Trail"):
			meshes[str(item.name)] = item.mesh
	source.free()
	var names := ["Triund_TrailStep_Slab_01", "Triund_TrailStep_SteppedOutcrop_02",
		"Triund_TrailEdge_Curb_03", "Triund_TrailWash_Cobble_04"]
	for name in names:
		if not meshes.has(name):
			push_warning("Missing trail stone: " + name)
			return
	var points: Array = JSON.parse_string(FileAccess.get_file_as_string("res://terrain/trail_points.json"))
	var rng := RandomNumberGenerator.new()
	rng.seed = 29517
	var space := get_world_3d().direct_space_state
	var placements: Array[Array] = [[], [], [], []]
	var occupied: Array[Vector3] = []
	var last_step := -INF
	var last_curb := -INF
	var last_wash := -INF
	var distance := 0.0
	for i in range(1, points.size() - 1):
		var prev := Vector2(points[i - 1][0], points[i - 1][1])
		var p := Vector2(points[i][0], points[i][1])
		var next := Vector2(points[i + 1][0], points[i + 1][1])
		distance += p.distance_to(prev)
		var tangent := (next - prev).normalized()
		var side := Vector2(-tangent.y, tangent.x)
		var low := space.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(prev.x, 150, prev.y), Vector3(prev.x, -150, prev.y)))
		var high := space.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(next.x, 150, next.y), Vector3(next.x, -150, next.y)))
		if low.is_empty() or high.is_empty():
			continue
		var grade := absf((high.position.y - low.position.y) / maxf(next.distance_to(prev), 0.01))
		var center := space.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(p.x, 150, p.y), Vector3(p.x, -150, p.y)))
		if center.is_empty() or not center["collider"].has_meta("terrain_surface"):
			continue
		var variant := -1
		var lateral := 0.0
		if grade >= 0.10 and distance - last_step >= 4.5 and rng.randf() < 0.55:
			variant = 0 if rng.randf() < 0.7 else 1
			lateral = rng.randf_range(-0.25, 0.25)
		elif grade >= 0.07 and grade <= 0.18 and distance - last_wash >= 7.5 and rng.randf() < 0.2:
			variant = 3
		elif distance - last_curb >= 3.0 and rng.randf() < 0.25:
			var normal: Vector3 = center.normal
			var downhill_side := Vector2(normal.x, normal.z).dot(side)
			lateral = rng.randf_range(0.55, 0.95) * (1.0 if downhill_side >= 0 else -1.0)
			variant = 2
		if variant < 0:
			continue
		var q := p + side * lateral
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(q.x, 150, q.y), Vector3(q.x, -150, q.y)))
		if hit.is_empty() or not hit["collider"].has_meta("terrain_surface"):
			continue
		var pos: Vector3 = hit.position
		var crowded := false
		for other in occupied:
			if pos.distance_to(other) < 1.25:
				crowded = true
				break
		if crowded:
			continue
		occupied.append(pos)
		var axis := side if variant < 2 else tangent
		var yaw := atan2(-axis.y, axis.x) + rng.randf_range(-0.3, 0.3)
		if variant == 3:
			yaw += PI * 0.25
		var basis := Basis(Vector3.UP, yaw)
		placements[variant].append(Transform3D(basis, pos - Vector3.UP * 0.03))
		if variant < 2:
			last_step = distance
		elif variant == 2:
			last_curb = distance
		else:
			last_wash = distance
	for i in range(names.size()):
		var mesh: Mesh = meshes[names[i]]
		var multi := MultiMesh.new()
		multi.transform_format = MultiMesh.TRANSFORM_3D
		multi.mesh = mesh
		multi.instance_count = placements[i].size()
		var shapes := convex_parts(mesh)
		for j in range(placements[i].size()):
			var transform: Transform3D = placements[i][j]
			multi.set_instance_transform(j, transform)
			if not shapes.is_empty():
				var body := StaticBody3D.new()
				body.transform = transform
				body.set_meta("trail_step", true)
				body.set_meta("trail_step_variant", names[i])
				for shape in shapes:
					var collision := CollisionShape3D.new()
					collision.shape = shape
					body.add_child(collision)
				add_child(body)
		var instance := MultiMeshInstance3D.new()
		instance.multimesh = multi
		add_child(instance)

# Build one convex collider per connected stone. A single hull bridges the
# gaps in wash cobbles and creates invisible footholds between them.
func convex_parts(mesh: Mesh) -> Array[Shape3D]:
	var faces := mesh.get_faces()
	var adjacent := {}
	for i in range(0, faces.size(), 3):
		for j in range(3):
			var key := Vector3i((faces[i + j] * 100000.0).round())
			if not adjacent.has(key):
				adjacent[key] = []
			adjacent[key].append(i)
	var visited := {}
	var shapes: Array[Shape3D] = []
	for i in range(0, faces.size(), 3):
		if visited.has(i):
			continue
		var pending := [i]
		var points := {}
		while not pending.is_empty():
			var face: int = pending.pop_back()
			if visited.has(face):
				continue
			visited[face] = true
			for j in range(3):
				var vertex := faces[face + j]
				var key := Vector3i((vertex * 100000.0).round())
				points[key] = vertex
				for neighbor in adjacent[key]:
					if not visited.has(neighbor):
						pending.append(neighbor)
		if points.size() >= 4:
			var shape := ConvexPolygonShape3D.new()
			shape.points = PackedVector3Array(points.values())
			shapes.append(shape)
	return shapes
