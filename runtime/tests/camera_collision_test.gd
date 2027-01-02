extends SceneTree

const CameraCollision = preload("res://camera_collision.gd")
var failures := 0

func check(condition: bool, message: String) -> void:
	if not condition:
		failures += 1
		push_error(message)

func _initialize() -> void:
	call_deferred("run_tests")

func run_tests() -> void:
	var world := Node3D.new()
	root.add_child(world)
	var wall := StaticBody3D.new()
	var shape_node := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(4, 4, 0.2)
	shape_node.shape = box
	wall.add_child(shape_node)
	wall.position = Vector3(0, 0, 2)
	world.add_child(wall)
	for i in range(3):
		await physics_frame
	var space := world.get_world_3d().direct_space_state
	var focus := Vector3.ZERO
	var desired := Vector3(0, 0, 4)
	var blocked := CameraCollision.resolve(space, focus, desired, RID())
	check(blocked.z > 1.4 and blocked.z < 1.68, "Camera volume should stop before wall")
	var free := CameraCollision.resolve(space, focus, Vector3(4, 0, 0), RID())
	check(free.distance_to(Vector3(4, 0, 0)) < 0.001, "Unobstructed camera should reach desired position")
	var excluded := CameraCollision.resolve(space, focus, desired, wall.get_rid())
	check(excluded.distance_to(desired) < 0.001, "Excluded body should not obstruct camera")
	check(CameraCollision.resolve(space, focus, focus, RID()) == focus, "Zero motion should remain stable")
	print("Camera collision test failures: ", failures)
	quit(1 if failures else 0)
