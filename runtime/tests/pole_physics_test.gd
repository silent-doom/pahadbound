extends SceneTree

var failures := 0

func check(condition: bool, msg: String) -> void:
	if not condition:
		failures += 1
		push_error("FAIL: " + msg)

func _initialize() -> void:
	call_deferred("run_tests")

func run_tests() -> void:
	# 1. Ground contact & alternating world-locked stance on live Triund course.
	var course: Node3D = load("res://course.tscn").instantiate()
	root.add_child(course)
	course.use_poles = true
	for i in range(90):
		await physics_frame

	var space: PhysicsDirectSpaceState3D = course.get_world_3d().direct_space_state
	var pm: Node = course.hiker.pole_mod
	check(pm != null, "PoleModifier must exist on skeleton")
	check(pm.planted_left and pm.planted_right, "Both poles must plant cleanly on ground at idle")
	check(pm.pole_support > 0.95, "Idle dual ground plant must give full pole_support")

	for side in ["L", "R"]:
		var st: Dictionary = pm.get_state(side)
		var tip: Vector3 = st.tip_world
		var pole: Node3D = course.hiker.pole_left if side == "L" else course.hiker.pole_right
		var strap := pole.find_child("Pole_Strap_Loop", true, false) as Node3D
		var anchor := pole.find_child("Pole_Strap_Anchor", true, false) as Node3D
		check(strap != null and anchor != null, side + " grip strap and anchor must exist")
		if anchor != null:
			check(anchor.position.distance_to(Vector3(0, 0.064, -0.016)) < 0.001, side + " strap anchor must retain local coordinates")
		var marker := pole.find_child("Pole_Tip_Marker", true, false) as Node3D
		check(marker != null, side + " v2 tip marker must exist")
		if marker != null:
			check(marker.global_position.distance_to(tip) < 0.005, side + " exported tip must match physical tip")
		check(float(st.length) >= 0.91 and float(st.length) <= 1.26, side + " length must be within usable bounds")
		var hit := ray_down(space, tip, course.player.get_rid())
		check(not hit.is_empty(), side + " idle pole tip must be over ground")
		if not hit.is_empty():
			var hit_pos: Vector3 = hit["position"]
			var err := absf(tip.y - hit_pos.y)
			check(err <= 0.025, side + " idle pole tip must sit on ground (err=%.4f m)" % err)

	# Grade changes should telescope the asset while idle.
	var flat_length: float = pm.get_state("L").length
	for i in range(50):
		course.hiker.set_motion(Vector3.ZERO, 0.0, 1.0 / 60.0, 0.2, 0.0, 0.0, true)
		await physics_frame
	check(float(pm.get_state("L").length) < flat_length - 0.03, "Uphill pole should shorten")
	for i in range(75):
		course.hiker.set_motion(Vector3.ZERO, 0.0, 1.0 / 60.0, -0.2, 0.0, 0.0, true)
		await physics_frame
	check(float(pm.get_state("L").length) > flat_length + 0.03, "Downhill pole should lengthen")

	# 2. Walk uphill manually through course physics over a full gait cycle.
	course.set_physics_process(false)
	var min_support := 1.0
	var alternated := false
	var prev_planted_r := false
	var locked_r_pos := Vector3.ZERO
	var max_stance_drift := 0.0
	var max_tip_err := 0.0

	for step_i in range(90):
		var dt := 1.0 / 60.0
		var walk_dir := Vector3(0.0, 0.0, -1.0)
		course.player.velocity = walk_dir * 0.8 + Vector3(0.0, -0.5, 0.0)
		course.player.move_and_slide()
		course.hiker.set_motion(walk_dir * 0.8, 0.8, dt, 0.12, 8.0, 0.2, true)
		await physics_frame

		min_support = minf(min_support, float(pm.pole_support))
		if bool(pm.planted_left) != bool(pm.planted_right):
			alternated = true

		for side in ["L", "R"]:
			var st: Dictionary = pm.get_state(side)
			if bool(st.has_ground):
				var tip_w: Vector3 = st.tip_world
				var hit := ray_down(space, tip_w, course.player.get_rid())
				if not hit.is_empty():
					var hit_pos: Vector3 = hit["position"]
					max_tip_err = maxf(max_tip_err, absf(tip_w.y - hit_pos.y))

		if bool(pm.planted_right):
			var tip_r: Vector3 = pm.get_state("R").tip_world
			if not prev_planted_r:
				locked_r_pos = tip_r
			else:
				var drift := Vector2(tip_r.x - locked_r_pos.x, tip_r.z - locked_r_pos.z).length()
				max_stance_drift = maxf(max_stance_drift, drift)
		prev_planted_r = bool(pm.planted_right)

	check(alternated, "Walking with poles must alternate left/right pole plant")
	check(min_support >= 0.75, "Alternating pole walk should maintain ground support (min=%.2f)" % min_support)
	check(max_stance_drift <= 0.03, "Planted pole tip must lock to ground in world XZ during stance (drift=%.4f m)" % max_stance_drift)
	check(max_tip_err <= 0.025, "Planted pole tips must contact terrain during walk (err=%.4f m)" % max_tip_err)

	# 3. Verify no phantom support over an empty dropoff (narrow 0.5x0.5 pedestal).
	course.queue_free()
	await physics_frame
	var sky_world := Node3D.new()
	root.add_child(sky_world)
	var ped := StaticBody3D.new()
	var ped_col := CollisionShape3D.new()
	var ped_box := BoxShape3D.new()
	ped_box.size = Vector3(0.24, 0.2, 0.24)
	ped_col.shape = ped_box
	ped.add_child(ped_col)
	ped.position = Vector3(0, -0.1, 0)
	sky_world.add_child(ped)

	var hiker_scene = load("res://hiker_visual.gd").new()
	sky_world.add_child(hiker_scene)
	hiker_scene.position = Vector3.ZERO
	for i in range(15):
		hiker_scene.set_motion(Vector3.ZERO, 0.0, 1.0 / 60.0, 0.0, 0.0, 0.0, true)
		await physics_frame
	check(hiker_scene.get_pole_support() < 0.05, "Poles over empty dropoff must report zero ground support")

	print("Pole physics test failures: ", failures, " | max_tip_err=", snappedf(max_tip_err, 0.0001), " | max_stance_drift=", snappedf(max_stance_drift, 0.0001), " | alternated=", alternated)
	quit(1 if failures else 0)

func ray_down(space: PhysicsDirectSpaceState3D, p: Vector3, excl: RID) -> Dictionary:
	var q := PhysicsRayQueryParameters3D.create(p + Vector3.UP * 0.4, p - Vector3.UP * 0.4)
	q.exclude = [excl]
	return space.intersect_ray(q)
