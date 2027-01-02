extends Node3D

const Shrub = preload("res://terrain/triund_shrub.glb")
const Rhododendron = preload("res://terrain/triund_shrub_v2.glb")
var rhodo_count := 0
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
	place_rhododendron(points, occupied, space)
	set_physics_process(false)

func distance_to_trail(p: Vector2, points: Array) -> float:
	var nearest := INF
	for i in range(points.size() - 1):
		var a := Vector2(points[i][0], points[i][1])
		var b := Vector2(points[i + 1][0], points[i + 1][1])
		var closest := Geometry2D.get_closest_point_to_segment(p, a, b)
		nearest = minf(nearest, p.distance_to(closest))
	return nearest

func place_rhododendron(points: Array, occupied: Array[Vector3], space: PhysicsDirectSpaceState3D) -> void:
	var source := Rhododendron.instantiate()
	var meshes: Array[Mesh] = []
	for node in source.find_children("*", "MeshInstance3D", true, false):
		var item := node as MeshInstance3D
		if str(item.name).begins_with("Triund_Rhodo_Understory") and item.mesh != null:
			meshes.append(item.mesh)
	source.free()
	if meshes.is_empty():
		push_warning("Rhododendron export contains no variants")
		return
	var groups: Array[Array] = []
	for _mesh in meshes:
		groups.append([])
	var rng := RandomNumberGenerator.new()
	rng.seed = 76193
	var primary := 0
	var transition := 0
	var rhodo_positions: Array[Vector3] = []
	for attempt in range(1600):
		if primary >= 45 and transition >= 5:
			break
		var index := rng.randi_range(0, points.size() - 2)
		var a := Vector2(points[index][0], points[index][1])
		var b := Vector2(points[index + 1][0], points[index + 1][1])
		var tangent := (b - a).normalized()
		var side := Vector2(-tangent.y, tangent.x)
		var p := a.lerp(b, rng.randf()) + side * rng.randf_range(1.8, 10.0) * (1.0 if rng.randf() > 0.5 else -1.0)
		if p.y > 28.0 or distance_to_trail(p, points) < 2.0:
			continue
		var is_transition := p.y >= 20.0
		if (is_transition and transition >= 5) or (not is_transition and primary >= 45):
			continue
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(p.x, 150, p.y), Vector3(p.x, -150, p.y)))
		if hit.is_empty() or not hit["collider"].has_meta("terrain_surface"):
			continue
		var normal: Vector3 = hit.normal
		var pos: Vector3 = hit.position
		if normal.y < 0.74 or normal.y > 0.95:
			continue
		var crowded := false
		for other in rhodo_positions:
			if pos.distance_to(other) < 2.2:
				crowded = true
				break
		if crowded:
			continue
		for other in occupied:
			if pos.distance_to(other) < 0.8:
				crowded = true
				break
		if crowded:
			continue
		rhodo_positions.append(pos)
		# Partial slope alignment keeps stems mostly upright.
		var up := Vector3.UP.lerp(normal, 0.30).normalized()
		var basis := Basis(Quaternion(Vector3.UP, up)).rotated(up, rng.randf_range(0.0, TAU))
		basis = basis.scaled_local(Vector3.ONE * rng.randf_range(0.85, 1.1))
		var variant := meshes.size() - 1 if is_transition else rng.randi_range(0, meshes.size() - 1)
		groups[variant].append(Transform3D(basis, pos - Vector3.UP * 0.04))
		if is_transition:
			transition += 1
		else:
			primary += 1
	rhodo_count = rhodo_positions.size()
	placed += rhodo_count
	for i in range(meshes.size()):
		var multi := MultiMesh.new()
		multi.transform_format = MultiMesh.TRANSFORM_3D
		multi.mesh = meshes[i]
		multi.instance_count = groups[i].size()
		for j in range(groups[i].size()):
			multi.set_instance_transform(j, groups[i][j])
		var instance := MultiMeshInstance3D.new()
		instance.multimesh = multi
		add_child(instance)
