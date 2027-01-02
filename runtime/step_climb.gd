extends RefCounted

const MAX_STEP := 0.26
const HOLD_KEY := "trail_step_hold"
const HOLD_SECONDS := 0.55

# Only lift against tagged trail stones/logs, returning vertical lift in metres.
static func try_step(body: CharacterBody3D, motion: Vector3) -> float:
	if body.has_meta(HOLD_KEY):
		var hold: Dictionary = body.get_meta(HOLD_KEY)
		if motion.length_squared() > 0.000001 and motion.dot(hold.direction) <= 0.0:
			body.remove_meta(HOLD_KEY)
		return 0.0
	if not body.is_on_floor() or motion.length_squared() < 0.000001:
		return 0.0
	var obstacle := KinematicCollision3D.new()
	if not body.test_move(body.global_transform, motion, obstacle):
		return 0.0
	var collider := obstacle.get_collider()
	if collider == null or not collider.has_meta("trail_step"):
		return 0.0
	var raised := body.global_transform.translated(Vector3.UP * MAX_STEP)
	# Probe past the capsule's leading edge so the landing lies on the tread.
	var probe := motion + motion.normalized() * 0.30
	if body.test_move(raised, probe):
		return 0.0
	# Sample the tread itself. A capsule cast can hit the rounded edge and
	# report a different apparent rise on successive frames.
	var tread_point := raised.origin + probe
	var ray := PhysicsRayQueryParameters3D.create(
		tread_point + Vector3.UP * 0.04,
		tread_point + Vector3.DOWN * (MAX_STEP + 0.04)
	)
	ray.exclude = [body.get_rid()]
	var landing := body.get_world_3d().direct_space_state.intersect_ray(ray)
	if landing.is_empty():
		return 0.0
	# The forward probe can overshoot a narrow stone. Sample just inside the
	# actual contact face as well, using its top when it is a walkable tread.
	var support_offset := probe
	var contact := obstacle.get_position()
	var inward := Vector3(-obstacle.get_normal().x, 0.0, -obstacle.get_normal().z).normalized()
	if inward.length_squared() > 0.0:
		var contact_xz := contact + inward * 0.035
		var contact_base := Vector3(contact_xz.x, body.global_position.y, contact_xz.z)
		var contact_ray := PhysicsRayQueryParameters3D.create(
			contact_base + Vector3.UP * (MAX_STEP + 0.04),
			contact_base + Vector3.DOWN * 0.04
		)
		contact_ray.exclude = [body.get_rid()]
		var top := body.get_world_3d().direct_space_state.intersect_ray(contact_ray)
		if not top.is_empty() and top["collider"] == collider and (top["normal"] as Vector3).y >= cos(body.floor_max_angle):
			if (top["position"] as Vector3).y > (landing["position"] as Vector3).y:
				landing = top
				support_offset = contact_base - body.global_position
	var normal: Vector3 = landing["normal"]
	if normal.y < cos(body.floor_max_angle):
		return 0.0
	var landing_pos: Vector3 = landing["position"]
	var rise := landing_pos.y - body.global_position.y
	if rise > 0.01 and rise <= MAX_STEP:
		body.global_position.y += rise + 0.002
		body.set_meta(HOLD_KEY, {
			"height": body.global_position.y,
			"direction": motion.normalized(),
			"support_offset": support_offset,
			"remaining": HOLD_SECONDS
		})
		return rise
	return 0.0

# The capsule can still straddle the front edge after lifting. Keep its base
# at tread height until the centre reaches the tread, avoiding repeated lifts.
static func settle_step(body: CharacterBody3D, dt: float) -> void:
	if not body.has_meta(HOLD_KEY):
		return
	var hold: Dictionary = body.get_meta(HOLD_KEY)
	hold.remaining = float(hold.remaining) - maxf(dt, 0.0)
	var target_y: float = hold.height
	var center := body.global_position
	var support: Vector3 = center + (hold.support_offset as Vector3)
	var query := PhysicsRayQueryParameters3D.create(
		support + Vector3.UP * 0.06,
		support + Vector3.DOWN * (MAX_STEP + 0.06)
	)
	query.exclude = [body.get_rid()]
	var space := body.get_world_3d().direct_space_state
	var ahead := space.intersect_ray(query)
	if ahead.is_empty() or absf((ahead["position"] as Vector3).y + 0.002 - target_y) > 0.025 or float(hold.remaining) <= 0.0:
		body.remove_meta(HOLD_KEY)
		return
	if center.y < target_y:
		body.global_position.y = target_y
		body.velocity.y = 0.0
	var center_query := PhysicsRayQueryParameters3D.create(
		body.global_position + Vector3.UP * 0.06,
		body.global_position + Vector3.DOWN * 0.04
	)
	center_query.exclude = [body.get_rid()]
	var under := space.intersect_ray(center_query)
	if not under.is_empty() and absf((under["position"] as Vector3).y + 0.002 - target_y) < 0.025:
		body.remove_meta(HOLD_KEY)
	else:
		body.set_meta(HOLD_KEY, hold)
