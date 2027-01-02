extends SceneTree

# Compare the collision hull's upper surface with the rendered stone triangles.
const Steps = preload("res://terrain/triund_trail_steps_v2.glb")

func _initialize() -> void:
	call_deferred("run_audit")

func run_audit() -> void:
	var course = load("res://course.tscn").instantiate()
	root.add_child(course)
	for i in range(90):
		await physics_frame
	var source := Steps.instantiate()
	var faces := {}
	for node in source.find_children("*", "MeshInstance3D", true, false):
		var mesh := node as MeshInstance3D
		if str(mesh.name).begins_with("Triund_Trail") and mesh.mesh != null:
			faces[str(mesh.name)] = mesh.mesh.get_faces()
	source.free()
	var total := 0
	var missing := 0
	var gaps: Array[float] = []
	var worst := {}
	var space: PhysicsDirectSpaceState3D = course.get_world_3d().direct_space_state
	for node in course.steps.get_children():
		if not node is StaticBody3D or not node.has_meta("trail_step_variant"):
			continue
		var body := node as StaticBody3D
		var triangles: PackedVector3Array = faces[body.get_meta("trail_step_variant")]
		var bounds := AABB(triangles[0], Vector3.ZERO)
		for vertex in triangles:
			bounds = bounds.expand(vertex)
		for x in range(9):
			for z in range(9):
				var local := Vector3(lerpf(bounds.position.x, bounds.end.x, (x + 0.5) / 9.0),
					bounds.end.y + 0.3, lerpf(bounds.position.z, bounds.end.z, (z + 0.5) / 9.0))
				var origin := body.to_global(local)
				var query := PhysicsRayQueryParameters3D.create(origin, origin + Vector3.DOWN * 1.5)
				query.exclude = [course.player.get_rid()]
				var hit := space.intersect_ray(query)
				if hit.is_empty() or hit.collider != body:
					continue
				total += 1
				var highest := -INF
				for t in range(0, triangles.size(), 3):
					var point = Geometry3D.ray_intersects_triangle(local, Vector3.DOWN,
						triangles[t], triangles[t + 1], triangles[t + 2])
					if point != null:
						highest = maxf(highest, (point as Vector3).y)
				if highest == -INF:
					missing += 1
					continue
				var gap: float = (hit.position as Vector3).y - body.to_global(Vector3(local.x, highest, local.z)).y
				gaps.append(gap)
				if worst.is_empty() or gap > float(worst.gap):
					worst = {"gap": gap, "variant": body.get_meta("trail_step_variant"), "position": hit.position}
	gaps.sort()
	if gaps.is_empty():
		push_error("No comparable stone samples")
		quit(1)
		return
	var p95 := gaps[int(ceil(gaps.size() * 0.95)) - 1]
	print("Step surface audit: samples=", total, " hull_only=", missing,
		" p95_gap=", snappedf(p95, 0.001), " worst=", worst)
	quit(1 if missing > 0 or p95 > 0.025 else 0)
