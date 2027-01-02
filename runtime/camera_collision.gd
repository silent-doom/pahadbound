extends RefCounted

# Sweep a small camera volume so the near plane clears rocks and terrain.
const CAMERA_RADIUS := 0.22
const CLEARANCE := 0.04

static func resolve(space: PhysicsDirectSpaceState3D, focus: Vector3, desired: Vector3, excluded: RID) -> Vector3:
	var motion := desired - focus
	if motion.length_squared() < 0.000001:
		return focus
	var sphere := SphereShape3D.new()
	sphere.radius = CAMERA_RADIUS
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = sphere
	query.transform = Transform3D(Basis.IDENTITY, focus)
	query.motion = motion
	query.margin = CLEARANCE
	if excluded.is_valid():
		query.exclude = [excluded]
	var fractions := space.cast_motion(query)
	if fractions.size() != 2:
		return focus
	return focus + motion * clampf(fractions[0], 0.0, 1.0)


# Return outward gradually after an obstruction clears. Inward motion stays
# bounded by the current sweep so the camera never moves through geometry.
const RETURN_SPEED := 4.0

static func advance_distance(previous: float, safe: float, dt: float) -> float:
	return minf(maxf(safe, 0.0), maxf(previous, 0.0) + RETURN_SPEED * maxf(dt, 0.0))
