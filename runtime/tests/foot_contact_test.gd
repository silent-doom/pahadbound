extends SceneTree

# Measures an ankle-based sole estimate, not the skinned mesh's exact vertices.
const Hiker = preload("res://hiker_visual.gd")
const SOLE_OFFSET := 0.0988
const DT := 1.0 / 60.0
var failures := 0
var samples := 0
var max_penetration := 0.0
var max_hover := 0.0
var max_stance_drift := 0.0
var anchors := {}
var active := {}

func _initialize() -> void:
	call_deferred("run_tests")

func add_box(parent: Node3D, center: Vector3, size: Vector3, angle: float = 0.0) -> void:
	var body := StaticBody3D.new()
	body.position = center
	body.rotation.x = angle
	var collider := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = size
	collider.shape = shape
	body.add_child(collider)
	parent.add_child(body)

func ground_at(world: Node3D, p: Vector3) -> Dictionary:
	var ray := PhysicsRayQueryParameters3D.create(p + Vector3.UP * 3.0, p + Vector3.DOWN * 3.0)
	return world.get_world_3d().direct_space_state.intersect_ray(ray)

func measure(hiker: Node3D, world: Node3D, walking: bool) -> void:
	var sk: Skeleton3D = hiker.feet.get_skeleton()
	if sk == null:
		return
	for side in ["L", "R"]:
		var strike := 0.96875 if side == "L" else 0.46875
		var toe_off := 0.625 if side == "L" else 0.15625
		var elapsed := fposmod(hiker.gait_phase - strike, 1.0)
		var stance_length := fposmod(toe_off - strike, 1.0)
		# The heel rises during push-off. Measure the flat middle of stance.
		var stance := not walking or (elapsed > 0.10 and elapsed < stance_length - 0.12)
		if not stance:
			active[side] = false
			continue
		var bone := sk.find_bone("DEF-foot." + side)
		if bone < 0:
			failures += 1
			continue
		var ankle := sk.to_global(sk.get_bone_global_pose(bone).origin)
		var hit := ground_at(world, ankle)
		if hit.is_empty():
			failures += 1
			continue
		var ground: Vector3 = hit.position
		var clearance := ankle.y - SOLE_OFFSET - ground.y
		max_penetration = maxf(max_penetration, -clearance)
		max_hover = maxf(max_hover, clearance)
		if not bool(active.get(side, false)):
			anchors[side] = Vector2(ankle.x, ankle.z)
		else:
			var anchor: Vector2 = anchors[side]
			max_stance_drift = maxf(max_stance_drift, anchor.distance_to(Vector2(ankle.x, ankle.z)))
		active[side] = true
		samples += 1

func run_tests() -> void:
	for lane in range(3):
		var world := Node3D.new()
		root.add_child(world)
		var x := float(lane) * 10.0
		var slope := 0.15 if lane == 1 else 0.0
		add_box(world, Vector3(x, -0.5, 0), Vector3(6, 1, 12), slope)
		if lane == 2:
			add_box(world, Vector3(x, 0.075, -1.0), Vector3(3, 0.15, 1.5))
		var hiker = Hiker.new()
		var initial := ground_at(world, Vector3(x, 0, 1.5))
		hiker.position = Vector3(x, (initial["position"] as Vector3).y, 1.5)
		world.add_child(hiker)
		hiker.feet.stance_lock_enabled = not OS.get_cmdline_user_args().has("--no-lock")
		active.clear()
		anchors.clear()
		var state := {"walking": false}
		hiker.feet.modification_processed.connect(func():
			if bool(state.walking):
				measure(hiker, world, true)
		)
		for i in range(12):
			await physics_frame
		state.walking = true
		for i in range(180):
			var z := 1.5 - float(i) * 0.8 * DT
			var hit := ground_at(world, Vector3(x, 0, z))
			if hit.is_empty():
				failures += 1
				continue
			var p: Vector3 = hit.position
			hiker.global_position = Vector3(x, p.y, z)
			hiker.set_motion(Vector3(0, 0, -0.8), 0.8, DT, slope, 8.0)
			await physics_frame
		world.queue_free()
		await physics_frame
	print("Foot contact samples=", samples, " max estimated penetration=", snappedf(max_penetration, 0.001), " m max hover=", snappedf(max_hover, 0.001), " m max stance drift=", snappedf(max_stance_drift, 0.001), " m")
	# Bounds catch broken IK and runaway drift. Drift is measured, not locked.
	var drift_limit := 0.65 if OS.get_cmdline_user_args().has("--no-lock") else 0.12
	if samples < 300 or max_penetration > 0.08 or max_hover > 0.32 or max_stance_drift > drift_limit:
		failures += 1
	print("Foot contact test failures: ", failures)
	quit(1 if failures else 0)
