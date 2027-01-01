extends Node3D

const Shrub = preload("res://terrain/triund_shrub.glb")
var placed := 0
var initialized := false

func _physics_process(_dt: float) -> void:
	if initialized:
		return
	initialized = true
	var source := Shrub.instantiate()
	var meshes: Array[Mesh] = []
	for node in source.find_children("*", "MeshInstance3D", true, false):
		var item := node as MeshInstance3D
		if str(item.name).begins_with("Triund_Shrub") and item.mesh != null:
			meshes.append(item.mesh)
	source.free()
	if meshes.is_empty():
		push_warning("Shrub export contains no variation meshes")
		return
	var groups: Array[Array] = []
	for _mesh in meshes:
		groups.append([])
	var rng := RandomNumberGenerator.new()
	rng.seed = 48173
	# JSON is read as a file so the same data can be regenerated with the terrain.
	var points: Array = JSON.parse_string(FileAccess.get_file_as_string("res://terrain/trail_points.json"))
	var occupied: Array[Vector3] = []
	var space := get_world_3d().direct_space_state
	for attempt in range(420):
		var index := rng.randi_range(0, points.size() - 2)
		var a := Vector2(points[index][0], points[index][1])
		var b := Vector2(points[index + 1][0], points[index + 1][1])
		var tangent := (b - a).normalized()
		var side := Vector2(-tangent.y, tangent.x)
		var offset := rng.randf_range(2.5, 18.0) * (1.0 if rng.randf() > 0.5 else -1.0)
		var p := a.lerp(b, rng.randf()) + side * offset
		if distance_to_trail(p, points) < 1.8:
			continue
		var ray := PhysicsRayQueryParameters3D.create(Vector3(p.x, 150, p.y), Vector3(p.x, -150, p.y))
		var hit := space.intersect_ray(ray)
		if hit.is_empty() or not hit["collider"].has_meta("terrain_surface"):
			continue
		var normal: Vector3 = hit["normal"]
		var pos: Vector3 = hit["position"]
		if normal.y < 0.72:
			continue
		var crowded := false
		for other in occupied:
			if pos.distance_to(other) < 1.3:
				crowded = true
				break
		if crowded:
			continue
		occupied.append(pos)
		var lean := Basis(Quaternion(Vector3.UP, normal))
		var basis := lean.rotated(normal, rng.randf_range(0.0, TAU)).scaled_local(Vector3.ONE * rng.randf_range(0.8, 1.25))
		groups[rng.randi_range(0, meshes.size() - 1)].append(Transform3D(basis, pos - normal * 0.02))
		placed += 1
	for i in range(meshes.size()):
		var multimesh := MultiMesh.new()
		multimesh.transform_format = MultiMesh.TRANSFORM_3D
		multimesh.mesh = meshes[i]
		multimesh.instance_count = groups[i].size()
		for j in range(groups[i].size()):
			multimesh.set_instance_transform(j, groups[i][j])
		var instance := MultiMeshInstance3D.new()
		instance.multimesh = multimesh
		add_child(instance)
	set_physics_process(false)

func distance_to_trail(p: Vector2, points: Array) -> float:
	var nearest := INF
	for i in range(points.size() - 1):
		var a := Vector2(points[i][0], points[i][1])
		var b := Vector2(points[i + 1][0], points[i + 1][1])
		var closest := Geometry2D.get_closest_point_to_segment(p, a, b)
		nearest = minf(nearest, p.distance_to(closest))
	return nearest
