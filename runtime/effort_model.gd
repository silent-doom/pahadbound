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
	return baseline * 0.80 * load_factor * lerpf(1.10, 0.85, clampf(fatigue, 0.0, 1.0))

# Biomechanical lower-limb unloading multiplier from bilateral trekking poles:
# 15% flat, 20% uphill (>= +15% grade), 25% downhill braking (<= -15% grade), scaled by physical ground contact.
func pole_fatigue_factor(grade: float, use_poles: bool, pole_support: float = 1.0) -> float:
	if native and native.has_method("pole_fatigue_factor"):
		return native.pole_fatigue_factor(grade, use_poles, pole_support)
	if not use_poles:
		return 1.0
	var full_factor := 0.85 - 0.05 * clampf(grade / 0.15, 0.0, 1.0) if grade >= 0.0 else 0.85 - 0.10 * clampf(-grade / 0.15, 0.0, 1.0)
	return lerpf(1.0, full_factor, clampf(pole_support, 0.0, 1.0))

func load_fatigue_multiplier(load_kg: float, body_kg: float = 75.0) -> float:
	var ratio := maxf(load_kg, 0.0) / maxf(body_kg, 1.0)
	return 1.0 + 1.8 * ratio + 2.2 * ratio * ratio

# Prototype fatigue index. Rates are tunable and have no medical meaning.
func next_fatigue(current: float, dt: float, moving: bool, grade: float, load_kg: float, body_kg: float = 75.0, use_poles: bool = false, pole_support: float = 1.0) -> float:
	if native:
		return native.next_fatigue(current, dt, moving, grade, load_kg, body_kg, use_poles, pole_support)
	var slope_mult := 1.0 + maxf(grade, 0.0) * 4.0 + maxf(-grade - 0.10, 0.0) * 2.0
	var rate := 0.0008 * slope_mult * load_fatigue_multiplier(load_kg, body_kg) * pole_fatigue_factor(grade, use_poles, pole_support)
	if not moving:
		rate = -0.002
	return clampf(current + rate * maxf(dt, 0.0), 0.0, 1.0)

# Discrete fatigue impulse when lifting body + pack onto a raised rock or log step.
func step_fatigue_pulse(rise_m: float, load_kg: float, body_kg: float = 75.0, use_poles: bool = false, pole_support: float = 1.0) -> float:
	if native and native.has_method("step_fatigue_pulse"):
		return native.step_fatigue_pulse(rise_m, load_kg, body_kg, use_poles, pole_support)
	if rise_m <= 0.0:
		return 0.0
	var pole_mult := (1.0 - 0.20 * clampf(pole_support, 0.0, 1.0)) if use_poles else 1.0
	return 0.0025 * (rise_m / 0.20) * load_fatigue_multiplier(load_kg, body_kg) * pole_mult
