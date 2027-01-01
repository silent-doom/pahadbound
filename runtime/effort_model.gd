extends RefCounted

var native: Object

func _init() -> void:
	if ClassDB.class_exists("TrekEffort"):
		native = ClassDB.instantiate("TrekEffort")

# Horizontal walking speed in metres per second.
func speed(grade: float, load_kg: float, body_kg: float, fatigue: float) -> float:
	if native:
		return native.speed(grade, load_kg, body_kg, fatigue)
	var baseline := 6.0 * exp(-3.5 * absf(grade + 0.05)) / 3.6
	var ratio := maxf(load_kg, 0.0) / maxf(body_kg, 1.0)
	var load_factor := 1.0 / (1.0 + 0.35 * ratio + 1.1 * ratio * ratio)
	return baseline * 0.80 * load_factor * lerpf(1.0, 0.65, clampf(fatigue, 0.0, 1.0))

# Prototype fatigue index. Rates are tunable and have no medical meaning.
func next_fatigue(current: float, dt: float, moving: bool, grade: float, load_kg: float, body_kg: float = 75.0) -> float:
	if native:
		return native.next_fatigue(current, dt, moving, grade, load_kg, body_kg)
	var ratio := maxf(load_kg, 0.0) / maxf(body_kg, 1.0)
	var rate := 0.0008 * (1.0 + maxf(grade, 0.0) * 4.0 + maxf(-grade - 0.10, 0.0) * 2.0) * (1.0 + 1.5 * ratio)
	if not moving:
		rate = -0.002
	return clampf(current + rate * maxf(dt, 0.0), 0.0, 1.0)
