extends Node3D

const Meadow = preload("res://terrain/triund_meadow_tufts_v2.glb")
const TARGET := 1100
var placed := 0
var positions: Array[Vector3] = []

func _physics_process(_dt: float) -> void:
	set_physics_process(false)
	var source := Meadow.instantiate()
	var meshes: Array[Mesh] = []
	for node in source.find_children("*", "MeshInstance3D", true, false):
		var item := node as MeshInstance3D
		if str(item.name).begins_with("Triund_Meadow_Mat_") and item.mesh != null:
			meshes.append(item.mesh)
	source.free()
	if meshes.size() != 3:
		push_warning("Expected three meadow mat variants")
		return
	var points: Array = JSON.parse_string(FileAccess.get_file_as_string("res://terrain/trail_points.json"))
	var rng := RandomNumberGenerator.new()
	rng.seed = 59681
	var space := get_world_3d().direct_space_state
	# Separate route sections so off-screen meadow mats can be culled.
	var groups: Dictionary = {}
	for attempt in range(12000):
		if placed >= TARGET:
			break
		var index := rng.randi_range(0, points.size() - 2)
		var a := Vector2(points[index][0], points[index][1])
		var b := Vector2(points[index + 1][0], points[index + 1][1])
		var tangent := (b - a).normalized()
		var p := a.lerp(b, rng.randf()) + Vector2(-tangent.y, tangent.x) * rng.randf_range(-28.0, 28.0)
		if p.y <= 15.0:
			continue
		var clearance := INF
		for i in range(points.size() - 1):
			var start := Vector2(points[i][0], points[i][1])
			var end := Vector2(points[i + 1][0], points[i + 1][1])
			clearance = minf(clearance, p.distance_to(Geometry2D.get_closest_point_to_segment(p, start, end)))
		# Include the mat's spread beyond the footbed.
		if clearance < 1.9:
			continue
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(p.x, 150, p.y), Vector3(p.x, -150, p.y)))
		if hit.is_empty() or not hit.collider.has_meta("terrain_surface"):
			continue
		var normal: Vector3 = hit.normal
		if normal.y < 0.76:
			continue
		var basis := Basis(Quaternion(Vector3.UP, normal)).rotated(normal, rng.randf_range(0.0, TAU))
		basis = basis.scaled_local(Vector3.ONE * rng.randf_range(0.85, 1.15))
		var variant := rng.randi_range(0, meshes.size() - 1)
		var key := Vector2i(index / 30, variant)
		if not groups.has(key):
			groups[key] = []
		var origin: Vector3 = (hit.position as Vector3) - normal * 0.015
		groups[key].append(Transform3D(basis, origin))
		positions.append(origin)
		placed += 1
	for key: Vector2i in groups:
		var transforms: Array = groups[key]
		var multi := MultiMesh.new()
		multi.transform_format = MultiMesh.TRANSFORM_3D
		multi.mesh = meshes[key.y]
		multi.instance_count = transforms.size()
		for i in range(transforms.size()):
			multi.set_instance_transform(i, transforms[i])
		var instance := MultiMeshInstance3D.new()
		instance.multimesh = multi
		add_child(instance)
