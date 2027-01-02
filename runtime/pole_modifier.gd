extends SkeletonModifier3D

# World-space raycast pole plant + stance lock + 2-bone arm IK solver for bilateral trekking poles.
const MIN_GRIP_LENGTH := 0.91
const MAX_GRIP_LENGTH := 1.26
const DEFAULT_GRIP_LENGTH := 1.10
const LENGTH_CHANGE_RATE := 0.18

const STANCE_FRAC := 0.54
const STRIKE_PHASE := {"L": 0.45, "R": 0.95}
const PROBE_UP := 1.35
const PROBE_DOWN := 1.45

var hiker_node: Node3D
var excluded_body := RID()
var pole_blend := 0.0
var grade := 0.0
var phase := 0.0
var walking := false
var pole_left: Node3D
var pole_right: Node3D

# Live physics telemetry read back by course.gd
var planted_left := false
var planted_right := false
var pole_support := 0.0
var pole_thrust := 0.0

var _states := {
	"L": {"was_stance": false, "planted_pos": Vector3.ZERO, "planted_normal": Vector3.UP, "has_ground": false, "tip_world": Vector3.ZERO, "grip_world": Vector3.ZERO, "length": DEFAULT_GRIP_LENGTH},
	"R": {"was_stance": false, "planted_pos": Vector3.ZERO, "planted_normal": Vector3.UP, "has_ground": false, "tip_world": Vector3.ZERO, "grip_world": Vector3.ZERO, "length": DEFAULT_GRIP_LENGTH},
}

func reset_contacts() -> void:
	for side in ["L", "R"]:
		_states[side] = {"was_stance": false, "planted_pos": Vector3.ZERO, "planted_normal": Vector3.UP,
			"has_ground": false, "tip_world": Vector3.ZERO, "grip_world": Vector3.ZERO, "length": DEFAULT_GRIP_LENGTH}
	planted_left = false
	planted_right = false
	pole_support = 0.0
	pole_thrust = 0.0

func get_state(side: String) -> Dictionary:
	return _states.get(side, {})

func _process_modification_with_delta(delta: float) -> void:
	var sk := get_skeleton()
	if sk == null or not sk.is_inside_tree() or hiker_node == null:
		return

	var show_poles := pole_blend > 0.05
	if is_instance_valid(pole_left):
		pole_left.visible = show_poles
	if is_instance_valid(pole_right):
		pole_right.visible = show_poles
	if pole_blend <= 0.01:
		planted_left = false
		planted_right = false
		pole_support = 0.0
		pole_thrust = 0.0
		_states["L"].was_stance = false
		_states["R"].was_stance = false
		return

	var space := sk.get_world_3d().direct_space_state
	var forward_w := (-hiker_node.global_basis.z).normalized()
	var right_w := (hiker_node.global_basis.x).normalized()
	var up_w := Vector3.UP
	var torso_pos := hiker_node.global_position
	var thrust_accum := 0.0
	var ground_hits := 0

	for entry in [
		["L", -1.0, pole_left],
		["R", 1.0, pole_right],
	]:
		var side: String = entry[0]
		var side_sign: float = entry[1]
		var pole_node: Node3D = entry[2]
		var state: Dictionary = _states[side]

		var upper_idx := sk.find_bone("DEF-upper_arm." + side)
		var fore_idx := sk.find_bone("DEF-forearm." + side)
		var hand_idx := sk.find_bone("DEF-hand." + side)
		if upper_idx < 0 or fore_idx < 0 or hand_idx < 0:
			continue

		var shoulder_w := sk.to_global(sk.get_bone_global_pose(upper_idx).origin)
		# Keep length fixed during a walking stance so the planted tip cannot slide.
		var desired_length := clampf(DEFAULT_GRIP_LENGTH - clampf(grade * 0.4, -0.08, 0.08), MIN_GRIP_LENGTH, MAX_GRIP_LENGTH)
		if not walking or not bool(state.was_stance):
			state.length = move_toward(float(state.length), desired_length, LENGTH_CHANGE_RATE * maxf(delta, 0.0))
		var pole_length: float = state.length
		var tip_target := Vector3.ZERO
		var planted := false

		if walking:
			var strike: float = STRIKE_PHASE[side]
			var u := fposmod(phase - strike, 1.0)
			var in_stance := u <= STANCE_FRAC
			if in_stance:
				var was_stance: bool = state.was_stance
				if not was_stance:
					var probe_xz := torso_pos + forward_w * 0.32 + right_w * (side_sign * 0.28)
					var hit := raycast_ground(space, probe_xz)
					if not hit.is_empty():
						var hit_norm: Vector3 = hit["normal"]
						var hit_pos: Vector3 = hit["position"]
						if hit_norm.y >= 0.48 and hit_pos.distance_to(shoulder_w) <= 1.65:
							state.planted_pos = hit_pos
							state.planted_normal = hit_norm
							state.has_ground = true
						else:
							state.has_ground = false
					else:
						state.has_ground = false
				elif bool(state.has_ground):
					var p_pos: Vector3 = state.planted_pos
					if p_pos.distance_to(shoulder_w) > 1.68:
						state.has_ground = false
				if bool(state.has_ground):
					planted = true
					tip_target = state.planted_pos
				else:
					tip_target = shoulder_w + forward_w * 0.22 + right_w * (side_sign * 0.14) - up_w * 1.24
			else:
				state.has_ground = false
				var swing_t := clampf((u - STANCE_FRAC) / (1.0 - STANCE_FRAC), 0.0, 1.0)
				var fwd_reach := lerpf(-0.24, 0.32, swing_t * swing_t * (3.0 - 2.0 * swing_t))
				var probe_xz := torso_pos + forward_w * fwd_reach + right_w * (side_sign * 0.28)
				var arc_lift := sin(swing_t * PI) * 0.11
				var hit := raycast_ground(space, probe_xz)
				if not hit.is_empty():
					var hit_pos: Vector3 = hit["position"]
					tip_target = hit_pos + up_w * arc_lift
				else:
					tip_target = shoulder_w + forward_w * fwd_reach + right_w * (side_sign * 0.14) - up_w * (1.22 - arc_lift)
			state.was_stance = in_stance
		else:
			state.was_stance = false
			var probe_xz := torso_pos + forward_w * 0.30 + right_w * (side_sign * 0.28)
			var hit := raycast_ground(space, probe_xz)
			if not hit.is_empty():
				var hit_norm: Vector3 = hit["normal"]
				var hit_pos: Vector3 = hit["position"]
				if hit_norm.y >= 0.48 and hit_pos.distance_to(shoulder_w) <= 1.62:
					state.planted_pos = hit_pos
					state.planted_normal = hit_norm
					state.has_ground = true
					planted = true
					tip_target = hit_pos
				else:
					state.has_ground = false
					tip_target = shoulder_w + forward_w * 0.24 + right_w * (side_sign * 0.14) - up_w * 1.24
			else:
				state.has_ground = false
				tip_target = shoulder_w + forward_w * 0.24 + right_w * (side_sign * 0.14) - up_w * 1.24

		# Compute ergonomic hand grip point on the selected pole arc within natural arm reach.
		var upper_origin := sk.get_bone_global_pose(upper_idx).origin
		var fore_origin := sk.get_bone_global_pose(fore_idx).origin
		var hand_origin := sk.get_bone_global_pose(hand_idx).origin
		var l1 := upper_origin.distance_to(fore_origin)
		var l2 := fore_origin.distance_to(hand_origin)
		var max_reach := maxf(l1 + l2 - 0.015, 0.25)

		var anchor_aim := shoulder_w + forward_w * (0.18 + clampf(-grade, -0.25, 0.25) * 0.25) + right_w * (side_sign * 0.05)
		var pole_up := (anchor_aim - tip_target).normalized()
		var ideal_grip_w := tip_target + pole_up * pole_length
		var arm_vec := ideal_grip_w - shoulder_w
		var arm_dist := arm_vec.length()
		var grip_w := ideal_grip_w
		if arm_dist > max_reach:
			grip_w = shoulder_w + arm_vec.normalized() * max_reach
			if planted and grip_w.distance_to(tip_target) > pole_length + 0.05:
				# Dropoff exceeds pole + arm reach; pole cannot remain sky-planted.
				planted = false
				state.has_ground = false
				tip_target = grip_w - pole_up * pole_length
		elif arm_dist < 0.18:
			grip_w = shoulder_w + (arm_vec.normalized() if arm_dist > 0.001 else forward_w) * 0.18

		var grip_sk := sk.to_local(grip_w)
		var blended_sk := hand_origin.lerp(grip_sk, pole_blend)
		var elbow_hint_w := (-forward_w * 0.85 - up_w * 0.45 + right_w * (side_sign * 0.35)).normalized()
		var elbow_hint_sk := (sk.global_basis.inverse() * elbow_hint_w).normalized()
		solve_arm_ik(sk, upper_idx, fore_idx, hand_idx, blended_sk, elbow_hint_sk)

		var actual_hand_w := sk.to_global(sk.get_bone_global_pose(hand_idx).origin)
		var shaft_up := (actual_hand_w - tip_target).normalized()
		var shaft_grip_w := (tip_target + shaft_up * pole_length) if (planted and pole_blend > 0.90) else actual_hand_w
		var final_tip_w := shaft_grip_w - shaft_up * pole_length

		state.grip_world = shaft_grip_w
		state.tip_world = final_tip_w
		if planted:
			ground_hits += 1
			var push_horiz := Vector3(actual_hand_w.x - final_tip_w.x, 0.0, actual_hand_w.z - final_tip_w.z)
			thrust_accum += clampf(push_horiz.dot(forward_w) * 2.2, -1.0, 1.0)

		if is_instance_valid(pole_node):
			var x_axis := shaft_up.cross(forward_w)
			if x_axis.length_squared() < 0.001:
				x_axis = right_w
			else:
				x_axis = x_axis.normalized()
			var z_axis := x_axis.cross(shaft_up).normalized()
			pole_node.global_transform = Transform3D(Basis(x_axis, shaft_up, z_axis).orthonormalized(), shaft_grip_w)
			var mid := pole_node.find_child("Pole_Mid_Section", true, false) as Node3D
			var lower := pole_node.find_child("Pole_Lower_Tip", true, false) as Node3D
			if mid != null and lower != null:
				# Share extension equally within both segment travel limits.
				var extension := pole_length - 0.58
				var mid_ext := clampf(maxf(extension * 0.5, extension - 0.32), 0.0, 0.36)
				var lower_ext := clampf(extension - mid_ext, 0.0, 0.32)
				mid.position.y = -mid_ext
				lower.position.y = -lower_ext

	planted_left = _states["L"].has_ground and pole_blend > 0.5
	planted_right = _states["R"].has_ground and pole_blend > 0.5
	var target_support := (1.0 if ground_hits >= 1 else 0.0) if walking else (0.5 * float(ground_hits))
	if delta > 0.0:
		pole_support = move_toward(pole_support, target_support, delta * 10.0)
	else:
		pole_support = target_support
	pole_thrust = thrust_accum * pole_blend

func raycast_ground(space: PhysicsDirectSpaceState3D, xz_world: Vector3) -> Dictionary:
	var ray := PhysicsRayQueryParameters3D.create(
		xz_world + Vector3.UP * PROBE_UP,
		xz_world - Vector3.UP * PROBE_DOWN
	)
	if excluded_body.is_valid():
		ray.exclude = [excluded_body]
	return space.intersect_ray(ray)

func solve_arm_ik(sk: Skeleton3D, upper_idx: int, fore_idx: int, hand_idx: int, target: Vector3, elbow_hint: Vector3) -> void:
	var shoulder := sk.get_bone_global_pose(upper_idx).origin
	var elbow := sk.get_bone_global_pose(fore_idx).origin
	var wrist := sk.get_bone_global_pose(hand_idx).origin
	var l1 := shoulder.distance_to(elbow)
	var l2 := elbow.distance_to(wrist)
	var axis := target - shoulder
	if l1 < 0.001 or l2 < 0.001 or axis.length() < 0.001:
		return
	var reach := clampf(axis.length(), absf(l1 - l2) + 0.002, l1 + l2 - 0.002)
	axis = axis.normalized()
	var bend := elbow_hint - axis * elbow_hint.dot(axis)
	if bend.length_squared() < 0.0001:
		bend = Vector3.BACK - axis * Vector3.BACK.dot(axis)
	if bend.length_squared() < 0.0001:
		return
	bend = bend.normalized()
	var along := (l1 * l1 - l2 * l2 + reach * reach) / (2.0 * reach)
	var elbow_target := shoulder + axis * along + bend * sqrt(maxf(l1 * l1 - along * along, 0.0))
	rotate_bone_toward(sk, upper_idx, elbow - shoulder, elbow_target - shoulder)
	elbow = sk.get_bone_global_pose(fore_idx).origin
	wrist = sk.get_bone_global_pose(hand_idx).origin
	rotate_bone_toward(sk, fore_idx, wrist - elbow, target - elbow)

func rotate_bone_toward(sk: Skeleton3D, bone: int, from: Vector3, to: Vector3) -> void:
	if from.length_squared() < 0.000001 or to.length_squared() < 0.000001:
		return
	var delta_basis := Basis(Quaternion(from.normalized(), to.normalized()))
	var global_pose := sk.get_bone_global_pose(bone)
	var parent := sk.get_bone_parent(bone)
	var parent_basis := Basis.IDENTITY
	if parent >= 0:
		parent_basis = sk.get_bone_global_pose(parent).basis.orthonormalized()
	var local_basis := parent_basis.inverse() * delta_basis * global_pose.basis.orthonormalized()
	sk.set_bone_pose_rotation(bone, local_basis.orthonormalized().get_rotation_quaternion())
