extends SceneTree

func _initialize() -> void:
	call_deferred("run_test")

# Compare world-space vertex sets for the separate embedded rock exports.
func vertices(mesh: MeshInstance3D) -> Dictionary:
	var result := {}
	for vertex in mesh.mesh.get_faces():
		var p: Vector3 = mesh.global_transform * vertex
		var key := Vector3i(roundi(p.x * 1000), roundi(p.y * 1000), roundi(p.z * 1000))
		result[key] = true
	return result

func run_test() -> void:
	var visual = load("res://terrain/triund_ridge_terrain.glb").instantiate()
	var collision = load("res://terrain/triund_ridge_collision.glb").instantiate()
	root.add_child(visual)
	root.add_child(collision)
	var meshes: Array = visual.find_children("Triund_Rock_*", "MeshInstance3D", true, false)
	var failures := 0
	for mesh in meshes:
		var match_node = collision.find_child(str(mesh.name), true, false)
		if not match_node is MeshInstance3D or match_node.mesh == null:
			failures += 1
			continue
		var a := vertices(mesh)
		var b := vertices(match_node)
		if a.size() != b.size():
			failures += 1
			continue
		for point in a:
			if not b.has(point):
				failures += 1
				break
	print("Baked rock geometry: meshes=", meshes.size(), " mismatches=", failures)
	quit(0 if meshes.size() > 0 and failures == 0 else 1)
