extends Node3D

const Props = preload("res://terrain/triund_trail_props_v2.glb")

func _physics_process(_dt: float) -> void:
	set_physics_process(false)
	var source := Props.instantiate()
	var meshes := {}
	for node in source.find_children("*", "MeshInstance3D", true, false):
		var item := node as MeshInstance3D
		if item.mesh != null:
			meshes[str(item.name)] = item.mesh
	source.free()
	if meshes.is_empty():
		return
	var points: Array = JSON.parse_string(FileAccess.get_file_as_string("res://terrain/trail_points.json"))
	if points.size() < 16:
		return
	var space := get_world_3d().direct_space_state

	# Deterministic rare infrastructure & obstacle placements anchored to v3 trail points:
	# [index, lateral_m, mesh_prefix, yaw_offset, is_climbable, box_size]
	var specs := [
		[4, -0.82, "Triund_Prop_FallenLog_01", 0.25, true, Vector3(2.4, 0.22, 0.34), -0.09],
		[6, 1.35, "Triund_Prop_TrailSignpost_01", -0.35, false, Vector3(0.28, 1.65, 0.28), -0.03],
		[8, 2.10, "Triund_Prop_RetainingWall_Curved_02", PI * 0.5, false, Vector3(2.55, 0.72, 0.65), -0.06],
		[10, 1.55, "Triund_Prop_SlateCairn_01", 0.40, false, Vector3(0.65, 0.78, 0.65), -0.03],
		[12, 2.10, "Triund_Prop_RetainingWall_01", PI * 0.5, false, Vector3(2.40, 0.72, 0.58), -0.07],
	]
	for spec in specs:
		var idx: int = spec[0]
		if idx >= points.size() - 1:
			continue
		var mesh_prefix: String = spec[2]
		var target_mesh: Mesh = null
		for k in meshes.keys():
			if str(k).begins_with(mesh_prefix):
				target_mesh = meshes[k]
				break
		if target_mesh == null:
			continue
		var a := Vector2(points[idx][0], points[idx][1])
		var b := Vector2(points[idx + 1][0], points[idx + 1][1])
		var dir2 := (b - a).normalized()
		var left2 := Vector2(-dir2.y, dir2.x)
		var p := a + left2 * float(spec[1])
		if mesh_prefix.contains("RetainingWall"):
			# A bend can bring a neighbouring trail leg close to the offset.
			# Keep the complete wall footprint clear of every centreline segment.
			var found := false
			for offset in [2.1, -2.1, 3.0, -3.0, 4.0, -4.0, 5.0, -5.0]:
				var candidate := a + left2 * float(offset)
				var clear := true
				for along in [-1.3, 0.0, 1.3]:
					if trail_distance(candidate + dir2 * float(along), points) < 1.15:
						clear = false
						break
				if clear:
					p = candidate
					found = true
					break
			if not found:
				continue
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(p.x, 150, p.y), Vector3(p.x, -150, p.y)))
		if hit.is_empty() or not hit["collider"].has_meta("terrain_surface"):
			continue
		var pos: Vector3 = hit["position"]
		var yaw := atan2(-dir2.x, -dir2.y) + float(spec[3])
		var sink := float(spec[6])
		var xform := Transform3D(Basis(Vector3.UP, yaw), pos + Vector3.UP * sink)

		var mi := MeshInstance3D.new()
		mi.mesh = target_mesh
		mi.transform = xform
		add_child(mi)

		var body := StaticBody3D.new()
		body.set_meta("trail_prop", mesh_prefix)
		body.transform = xform
		if bool(spec[4]):
			body.set_meta("trail_step", true)
		var collider := CollisionShape3D.new()
		var shape := BoxShape3D.new()
		var box_sz: Vector3 = spec[5]
		shape.size = box_sz
		collider.shape = shape
		collider.position.y = box_sz.y * 0.5
		body.add_child(collider)
		add_child(body)

func trail_distance(point: Vector2, points: Array) -> float:
	var nearest := INF
	for i in range(points.size() - 1):
		var a := Vector2(points[i][0], points[i][1])
		var b := Vector2(points[i + 1][0], points[i + 1][1])
		nearest = minf(nearest, point.distance_to(Geometry2D.get_closest_point_to_segment(point, a, b)))
	return nearest
