extends SkeletonModifier3D

# Two bone correction in skeleton space. The authored animation remains the base pose.
var excluded_body := RID()
var phase := 0.0
var walking := false
var enabled := true
var stance_lock_enabled := true
# World-space ankle anchors for the middle of each stance.
var _stance_anchors := {}

func _process_modification_with_delta(_delta: float) -> void:
	if not enabled:
		return
	var sk := get_skeleton()
	if sk == null or not sk.is_inside_tree():
		return
	var legs := [
		sample_leg(sk, "L", 0.96875, 0.625),
		sample_leg(sk, "R", 0.46875, 0.15625)
	]
	# Lower the pelvis when a planted foot would otherwise exceed leg reach.
	var drop := 0.0
	var up := (sk.global_basis.inverse() * Vector3.UP).normalized()
	for leg in legs:
		if leg.is_empty():
			continue
		var hip: Vector3 = sk.get_bone_global_pose(leg.thigh).origin
		var knee: Vector3 = sk.get_bone_global_pose(leg.shin).origin
		var ankle: Vector3 = sk.get_bone_global_pose(leg.foot).origin
		var length := hip.distance_to(knee) + knee.distance_to(ankle) - 0.002
		var offset: Vector3 = leg.target - hip
		var vertical := offset.dot(up)
		var horizontal := offset - up * vertical
		if vertical < 0.0:
			var max_vertical := sqrt(maxf(length * length - horizontal.length_squared(), 0.0))
			drop = maxf(drop, -vertical - max_vertical)
	drop = clampf(drop, 0.0, 0.18)
	var hips := sk.find_bone("DEF-hips")
	if hips >= 0 and drop > 0.0:
		var parent := sk.get_bone_parent(hips)
		var parent_basis := Basis.IDENTITY
		if parent >= 0:
			parent_basis = sk.get_bone_global_pose(parent).basis.orthonormalized()
		sk.set_bone_pose_position(hips, sk.get_bone_pose_position(hips) - parent_basis.inverse() * up * drop)
	for leg in legs:
		if not leg.is_empty():
			solve_leg(sk, leg)

func sample_leg(sk: Skeleton3D, side: String, strike: float, toe_off: float) -> Dictionary:
	var thigh := sk.find_bone("DEF-thigh." + side)
	var shin := sk.find_bone("DEF-shin." + side)
	var foot := sk.find_bone("DEF-foot." + side)
	if thigh < 0 or shin < 0 or foot < 0:
		return {}
	var foot_pose := sk.get_bone_global_pose(foot)
	var ankle_world := sk.to_global(foot_pose.origin)
	if walking and stance_lock_enabled:
		var elapsed := fposmod(phase - strike, 1.0)
		var stance_length := fposmod(toe_off - strike, 1.0)
		if elapsed < stance_length:
			if not _stance_anchors.has(side):
				_stance_anchors[side] = Vector2(ankle_world.x, ankle_world.z)
			var anchor: Vector2 = _stance_anchors[side]
			var shift := anchor - Vector2(ankle_world.x, ankle_world.z)
			var weight := smoothstep(0.0, 0.08, elapsed) * (1.0 - smoothstep(stance_length - 0.10, stance_length, elapsed))
			shift = shift.limit_length(0.22) * weight
			ankle_world += Vector3(shift.x, 0.0, shift.y)
		else:
			_stance_anchors.erase(side)
	else:
		_stance_anchors.erase(side)
	var query := PhysicsRayQueryParameters3D.create(ankle_world + Vector3.UP * 0.45, ankle_world - Vector3.UP * 0.8)
	if excluded_body.is_valid():
		query.exclude = [excluded_body]
	var hit := sk.get_world_3d().direct_space_state.intersect_ray(query)
	if hit.is_empty():
		return {}
	var ground: Vector3 = hit["position"]
	var normal: Vector3 = hit["normal"]
	if normal.y < 0.55:
		return {}
	# Blend contact over the authored stance interval, including the cycle wrap.
	var stance := 1.0
	if walking:
		var elapsed_phase := fposmod(phase - strike, 1.0)
		var stance_length := fposmod(toe_off - strike, 1.0)
		if elapsed_phase > 0.94:
			stance = smoothstep(0.94, 1.0, elapsed_phase)
		elif elapsed_phase <= stance_length:
			stance = 1.0
		else:
			stance = 1.0 - smoothstep(stance_length, stance_length + 0.08, elapsed_phase)
	var root_y := get_parent_character_y()
	var correction := clampf((ground.y - root_y) * stance, -0.22, 0.22)
	# Bring the sole closer to the surface during flat mid-stance. Fade at
	# heel strike and toe-off so the authored roll remains visible.
	if walking:
		var elapsed := fposmod(phase - strike, 1.0)
		var duration := fposmod(toe_off - strike, 1.0)
		var midstance := smoothstep(0.10, 0.18, elapsed) * (1.0 - smoothstep(duration - 0.20, duration - 0.12, elapsed))
		var sole_correction := clampf(ground.y + 0.099 - ankle_world.y, -0.12, 0.12)
		correction = lerpf(correction, sole_correction, midstance * 0.20)
	# Prevent the ankle falling through the surface even during swing.
	correction = maxf(correction, minf(ground.y + 0.099 - ankle_world.y, 0.22))
	# Check the toe separately on rising ground and during push off.
	var toe := sk.find_bone("DEF-toe." + side)
	if toe >= 0:
		var toe_world := sk.to_global(sk.get_bone_global_pose(toe).origin)
		var toe_ray := PhysicsRayQueryParameters3D.create(toe_world + Vector3.UP * 0.4, toe_world - Vector3.UP * 0.5)
		if excluded_body.is_valid():
			toe_ray.exclude = [excluded_body]
		var toe_hit := sk.get_world_3d().direct_space_state.intersect_ray(toe_ray)
		if not toe_hit.is_empty():
			var toe_ground: Vector3 = toe_hit["position"]
			var toe_lift := toe_ground.y + 0.015 - toe_world.y
			if toe_lift > 0.0:
				correction = maxf(correction, minf(toe_lift, 0.22))
	var target := sk.to_local(ankle_world + Vector3.UP * correction)
	return {"thigh": thigh, "shin": shin, "foot": foot, "target": target, "normal": normal, "stance": stance}

func solve_leg(sk: Skeleton3D, leg: Dictionary) -> void:
	var thigh: int = leg.thigh
	var shin: int = leg.shin
	var foot: int = leg.foot
	var target: Vector3 = leg.target
	var normal: Vector3 = leg.normal
	var stance: float = leg.stance
	var hip := sk.get_bone_global_pose(thigh).origin
	var knee := sk.get_bone_global_pose(shin).origin
	var ankle := sk.get_bone_global_pose(foot).origin
	var upper := hip.distance_to(knee)
	var lower := knee.distance_to(ankle)
	var axis := target - hip
	if upper < 0.001 or lower < 0.001 or axis.length() < 0.001:
		return
	var reach := clampf(axis.length(), absf(upper - lower) + 0.001, upper + lower - 0.001)
	axis = axis.normalized()
	var bend := (knee - hip) - axis * (knee - hip).dot(axis)
	if bend.length_squared() < 0.000001:
		return
	bend = bend.normalized()
	var along := (upper * upper - lower * lower + reach * reach) / (2.0 * reach)
	var knee_target := hip + axis * along + bend * sqrt(maxf(upper * upper - along * along, 0.0))
	rotate_bone_toward(sk, thigh, knee - hip, knee_target - hip)
	knee = sk.get_bone_global_pose(shin).origin
	ankle = sk.get_bone_global_pose(foot).origin
	rotate_bone_toward(sk, shin, ankle - knee, target - knee)
	# Tilt the foot toward the surface, retaining its animated heel and toe motion.
	var local_normal := (sk.global_basis.inverse() * normal).normalized()
	var tilt := Quaternion(Vector3.UP, local_normal)
	rotate_bone_basis(sk, foot, Basis(Quaternion.IDENTITY.slerp(tilt, stance)))

func get_parent_character_y() -> float:
	var node: Node = self
	while node != null:
		if node is CharacterBody3D:
			return (node as CharacterBody3D).global_position.y
		node = node.get_parent()
	return global_position.y

func rotate_bone_toward(sk: Skeleton3D, bone: int, from: Vector3, to: Vector3) -> void:
	if from.length_squared() < 0.000001 or to.length_squared() < 0.000001:
		return
	rotate_bone_basis(sk, bone, Basis(Quaternion(from.normalized(), to.normalized())))

func rotate_bone_basis(sk: Skeleton3D, bone: int, delta_basis: Basis) -> void:
	var global_pose := sk.get_bone_global_pose(bone)
	var parent := sk.get_bone_parent(bone)
	var parent_basis := Basis.IDENTITY
	if parent >= 0:
		parent_basis = sk.get_bone_global_pose(parent).basis.orthonormalized()
	var local_basis := parent_basis.inverse() * delta_basis * global_pose.basis.orthonormalized()
	sk.set_bone_pose_rotation(bone, local_basis.orthonormalized().get_rotation_quaternion())
