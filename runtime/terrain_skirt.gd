extends RefCounted

# Extend the visual patch down into the distant terrain to close the rim gap.
static func add_to(mesh_node: MeshInstance3D, material: Material) -> void:
	if mesh_node.mesh == null:
		return
	var bounds := mesh_node.mesh.get_aabb()
	var edges: Array[Dictionary] = [{}, {}, {}, {}]
	for surface in range(mesh_node.mesh.get_surface_count()):
		var arrays := mesh_node.mesh.surface_get_arrays(surface)
		var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var uvs: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
		if uvs.size() != vertices.size():
			continue
		for i in range(vertices.size()):
			var p := vertices[i]
			var uv := uvs[i]
			if absf(p.z - bounds.position.z) < 0.02:
				edges[0][p.x] = [p, uv]
			if absf(p.x - bounds.end.x) < 0.02:
				edges[1][p.z] = [p, uv]
			if absf(p.z - bounds.end.z) < 0.02:
				edges[2][p.x] = [p, uv]
			if absf(p.x - bounds.position.x) < 0.02:
				edges[3][p.z] = [p, uv]
	var outward := [Vector3.FORWARD, Vector3.RIGHT, Vector3.BACK, Vector3.LEFT]
	var uv_outward := [Vector2(0, -1), Vector2(1, 0), Vector2(0, 1), Vector2(-1, 0)]
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var count := 0
	for edge_index in range(4):
		var edge: Dictionary = edges[edge_index]
		var keys := edge.keys()
		keys.sort()
		for i in range(keys.size() - 1):
			var a: Array = edge[keys[i]]
			var b: Array = edge[keys[i + 1]]
			var offset: Vector3 = outward[edge_index] * 8.0 + Vector3.DOWN * 24.0
			var uv_offset: Vector2 = uv_outward[edge_index] * 0.04
			var points: Array = [a[0], b[0], b[0] + offset, a[0], b[0] + offset, a[0] + offset]
			var coords: Array = [a[1], b[1], b[1] + uv_offset, a[1], b[1] + uv_offset, a[1] + uv_offset]
			for j in range(6):
				tool.set_normal(outward[edge_index])
				tool.set_uv(coords[j])
				tool.add_vertex(points[j])
			count += 1
	if count == 0:
		return
	tool.generate_tangents()
	var skirt := MeshInstance3D.new()
	skirt.mesh = tool.commit()
	skirt.material_override = material
	mesh_node.add_child(skirt)
