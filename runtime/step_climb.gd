extends RefCounted

const MAX_STEP := 0.26

# Only lift against tagged trail stones/logs, returning vertical lift in metres.
static func try_step(body: CharacterBody3D, motion: Vector3) -> float:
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
	var landing := KinematicCollision3D.new()
	if not body.test_move(raised.translated(probe), Vector3.DOWN * (MAX_STEP + 0.04), landing):
		return 0.0
	if landing.get_normal().y < cos(body.floor_max_angle):
		return 0.0
	var rise := MAX_STEP + landing.get_travel().y
	if rise > 0.0 and rise <= MAX_STEP:
		body.global_position.y += rise + 0.002
		return rise
	return 0.0
