extends SceneTree

# CPU skinning of the actual boot mesh's lower vertices in Godot bone space.
const Hiker = preload("res://hiker_visual.gd")
const DT := 1.0 / 60.0
var failures := 0
var samples := 0
var max_penetration := 0.0
var max_contact_gap := 0.0
var current_lane := 0
var gaps := [[], [], []]
var vertices := {"L": [], "R": []}
var excluded_body := RID()
var step_samples := 0
var worst_contact := {}
var stance_tracks := {}
var stance_drift: Array[float] = []

func _initialize() -> void:
	call_deferred("run_tests")

func prepare(hiker: Node3D) -> void:
	var boots := hiker.find_child("Hiker_Boots", true, false) as MeshInstance3D
	if boots == null or boots.skin == null:
		failures += 1
		return
	var sk := boots.get_node(boots.skeleton) as Skeleton3D
	var arrays := boots.mesh.surface_get_arrays(0)
	var positions: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var bones: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
	var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
	for i in range(positions.size()):
		var p := positions[i]
		if p.y > 0.025:
			continue
		var influences: Array = []
		var rest := Vector3.ZERO
		for k in range(4):
			var weight := weights[i * 4 + k]
			if weight <= 0.0:
				continue
			var bind := bones[i * 4 + k]
			var bone := sk.find_bone(boots.skin.get_bind_name(bind))
			if bone < 0:
				failures += 1
				continue
			var local: Vector3 = boots.skin.get_bind_pose(bind) * p
			influences.append({"bone": bone, "point": local, "weight": weight})
			rest += (sk.get_bone_global_rest(bone) * local) * weight
		if rest.distance_to(p) > 0.0001:
			failures += 1
		vertices["L" if p.x > 0.0 else "R"].append(influences)
	if vertices.L.size() < 5 or vertices.R.size() < 5:
		failures += 1

func measure(hiker: Node3D, world: Node3D) -> void:
	var sk: Skeleton3D = hiker.feet.get_skeleton()
	var space := world.get_world_3d().direct_space_state
	for side in ["L", "R"]:
		var strike := 0.96875 if side == "L" else 0.46875
		var off := 0.625 if side == "L" else 0.15625
		var elapsed := fposmod(hiker.gait_phase - strike, 1.0)
		if elapsed < 0.10 or elapsed > fposmod(off - strike, 1.0) - 0.12:
			continue
		var closest := INF
		var centroid := Vector3.ZERO
		var vertex_count := 0
		var closest_on_step := false
		for influences in vertices[side]:
			var p := Vector3.ZERO
			for influence in influences:
				p += (sk.get_bone_global_pose(influence.bone) * (influence.point as Vector3)) * float(influence.weight)
			p = sk.to_global(p)
			centroid += p
			vertex_count += 1
			var query := PhysicsRayQueryParameters3D.create(p + Vector3.UP * 0.5, p + Vector3.DOWN * 0.7)
			if excluded_body.is_valid():
				query.exclude = [excluded_body]
			var hit := space.intersect_ray(query)
			if hit.is_empty():
				failures += 1
				continue
			var clearance := p.y - (hit.position as Vector3).y
			if -clearance > max_penetration:
				max_penetration = -clearance
				worst_contact = {"position": p, "side": side, "phase": hiker.gait_phase,
					"segment": current_lane, "step": hit.collider.has_meta("trail_step"),
					"variant": hit.collider.get_meta("trail_step_variant", "terrain")}
			if clearance < closest:
				closest = clearance
				closest_on_step = hit.collider.has_meta("trail_step")
		if vertex_count > 0:
			centroid /= float(vertex_count)
			var horizontal := Vector2(centroid.x, centroid.z)
			var frame := Engine.get_physics_frames()
			var track: Dictionary = stance_tracks.get(side, {})
			if track.is_empty() or elapsed <= float(track.get("elapsed", 1.0)) or frame - int(track.get("frame", 0)) > 2:
				track = {"anchor": horizontal}
			stance_drift.append(horizontal.distance_to(track.anchor))
			track.elapsed = elapsed
			track.frame = frame
			stance_tracks[side] = track
		if closest < INF:
			if closest_on_step:
				step_samples += 1
			max_contact_gap = maxf(max_contact_gap, closest)
			gaps[current_lane].append(maxf(closest, 0.0))
			samples += 1

func report_drift(locked: bool) -> void:
	stance_drift.sort()
	if stance_drift.is_empty():
		failures += 1
		return
	if locked and stance_drift[-1] > 0.12:
		failures += 1
	print("Stance centroid drift: lock=", locked,
		" p95=", snappedf(stance_drift[int(ceil(stance_drift.size() * 0.95)) - 1], 0.001),
		" max=", snappedf(stance_drift[-1], 0.001), " m")

func add_box(world: Node3D, center: Vector3, size: Vector3, angle: float = 0.0) -> void:
	var body := StaticBody3D.new()
	body.position = center
	body.rotation.x = angle
	var shape := BoxShape3D.new()
	shape.size = size
	var col := CollisionShape3D.new()
	col.shape = shape
	body.add_child(col)
	world.add_child(body)

func run_tests() -> void:
	var prepared := false
	for lane in range(3):
		current_lane = lane
		var world := Node3D.new()
		root.add_child(world)
		var x := float(lane) * 10.0
		var angle := 0.15 if lane == 1 else 0.0
		add_box(world, Vector3(x, -0.5, 0), Vector3(6, 1, 12), angle)
		if lane == 2:
			add_box(world, Vector3(x, 0.075, -1), Vector3(3, 0.15, 1.5))
		var hiker = Hiker.new()
		hiker.position = Vector3(x, 0, 1.5)
		world.add_child(hiker)
		hiker.feet.stance_lock_enabled = not OS.get_cmdline_user_args().has("--no-lock")
		stance_tracks.clear()
		if not prepared:
			prepare(hiker)
			prepared = true
		var walking := {"active": false}
		hiker.feet.modification_processed.connect(func():
			if walking.active:
				measure(hiker, world)
		)
		for i in range(12):
			await physics_frame
		walking.active = true
		for i in range(180):
			var z := 1.5 - float(i) * 0.8 * DT
			var hit := world.get_world_3d().direct_space_state.intersect_ray(
				PhysicsRayQueryParameters3D.create(Vector3(x, 3, z), Vector3(x, -3, z))
			)
			if hit.is_empty():
				failures += 1
				continue
			hiker.global_position = Vector3(x, (hit.position as Vector3).y, z)
			hiker.set_motion(Vector3(0, 0, -0.8), 0.8, DT, angle, 8.0)
			await physics_frame
		world.queue_free()
		await physics_frame
	print("Skinned sole samples=", samples, " max penetration=", snappedf(max_penetration, 0.001), " m max contact gap=", snappedf(max_contact_gap, 0.001), " m")
	for lane in range(3):
		var values: Array = gaps[lane]
		values.sort()
		if values.is_empty():
			failures += 1
			continue
		print("Surface ", ["level", "ramp", "step"][lane], " samples=", values.size(),
			" gap p95=", snappedf(float(values[int(ceil(values.size() * 0.95)) - 1]), 0.001),
			" m max=", snappedf(float(values[-1]), 0.001), " m")
	report_drift(not OS.get_cmdline_user_args().has("--no-lock"))
	if samples < 300 or (not OS.get_cmdline_user_args().has("--no-lock") and (max_penetration > 0.02 or max_contact_gap > 0.25)):
		failures += 1
	print("Skinned sole test failures: ", failures)
	quit(1 if failures else 0)
