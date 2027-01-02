extends SceneTree

const StepClimb = preload("res://step_climb.gd")

func _initialize() -> void:
	call_deferred("run_test")

func box(parent: Node3D, position: Vector3, size: Vector3, step: bool) -> void:
	var body := StaticBody3D.new()
	body.position = position
	if step:
		body.set_meta("trail_step", true)
	var collision := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = size
	collision.shape = shape
	body.add_child(collision)
	parent.add_child(body)

func run_test() -> void:
	var world := Node3D.new()
	root.add_child(world)
	box(world, Vector3(0, -0.5, 0), Vector3(10, 1, 10), false)
	box(world, Vector3(1, 0.1, -2), Vector3(0.5, 0.2, 2), true)
	box(world, Vector3(1, 0.2, 2), Vector3(0.5, 0.4, 2), true)
	var player := make_player(world, -2.0)
	var blocked := make_player(world, 2.0)
	var step_lifts := 0
	for i in range(100):
		await physics_frame
		for body in [player, blocked]:
			body.velocity = Vector3(1, -0.5, 0)
			var rise := StepClimb.try_step(body, Vector3(1.0 / 60.0, 0, 0))
			if body == player and rise > 0.02:
				step_lifts += 1
			body.move_and_slide()
			StepClimb.settle_step(body, 1.0 / 60.0)
	var passed: bool = player.position.x > 1.6 and blocked.position.x < 0.75 and step_lifts == 1
	print("Step climb passed: ", passed, " | low: ", player.position.x, " | tall: ", blocked.position.x, " | lifts: ", step_lifts)
	quit(0 if passed else 1)

func make_player(world: Node3D, lane: float) -> CharacterBody3D:
	var player := CharacterBody3D.new()
	player.floor_snap_length = 0.3
	var collider := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.23
	capsule.height = 1.75
	collider.shape = capsule
	collider.position.y = 0.875
	player.add_child(collider)
	world.add_child(player)
	player.position = Vector3(0, 0.05, lane)
	return player
