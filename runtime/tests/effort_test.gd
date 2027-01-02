extends SceneTree

func _initialize() -> void:
	var effort = load("res://effort_model.gd").new()
	var grades := [-0.2, 0.0, 0.2]
	var speeds := [0.7700717759, 1.0927838673, 0.5426604085]
	var fatigue_no_poles := [0.3116834987, 0.3097362489, 0.3175252480]
	var fatigue_with_poles := [0.3087626240, 0.3082758116, 0.3140201984]
	var failures := 0
	var fresh: float = effort.speed(0.0, 8.0, 75.0, 0.0)
	var tired: float = effort.speed(0.0, 8.0, 75.0, 1.0)
	if not (tired < fresh and tired / fresh > 0.75 and tired / fresh < 0.80):
		failures += 1
	for grade in [-0.3, 0.0, 0.3]:
		for load in [0.0, 8.0, 16.0]:
			var fresh_speed: float = effort.speed(grade, load, 75.0, 0.0)
			var previous := fresh_speed
			for tick in range(1, 11):
				var pace: float = effort.speed(grade, load, 75.0, tick / 10.0)
				if pace >= previous or pace < fresh_speed * 0.75:
					failures += 1
				previous = pace
	for i in range(grades.size()):
		if absf(effort.speed(grades[i], 8, 75, 0.3) - speeds[i]) >= 0.00000001:
			failures += 1
		if absf(effort.next_fatigue(0.3, 10, true, grades[i], 8, 75, false) - fatigue_no_poles[i]) >= 0.00000001:
			failures += 1
		if absf(effort.next_fatigue(0.3, 10, true, grades[i], 8, 75, true) - fatigue_with_poles[i]) >= 0.00000001:
			failures += 1
	var f0: float = effort.next_fatigue(0.0, 60.0, true, 0.15, 0.0, 75.0, false)
	var f8: float = effort.next_fatigue(0.0, 60.0, true, 0.15, 8.0, 75.0, false)
	var f16: float = effort.next_fatigue(0.0, 60.0, true, 0.15, 16.0, 75.0, false)
	if not (f8 > f0 and f16 > f8 and (f16 - f8) > (f8 - f0)):
		failures += 1
	if absf(effort.pole_fatigue_factor(0.0, true) - 0.85) >= 0.00000001:
		failures += 1
	if absf(effort.pole_fatigue_factor(0.2, true) - 0.80) >= 0.00000001:
		failures += 1
	if absf(effort.pole_fatigue_factor(-0.2, true) - 0.75) >= 0.00000001:
		failures += 1
	if absf(effort.pole_fatigue_factor(0.2, true, 0.0) - 1.0) >= 0.00000001:
		failures += 1
	if absf(effort.pole_fatigue_factor(0.2, true, 0.5) - 0.90) >= 0.00000001:
		failures += 1
	if effort.step_fatigue_pulse(0.2, 16.0, 75.0, false) <= effort.step_fatigue_pulse(0.2, 8.0, 75.0, false):
		failures += 1
	if absf(effort.step_fatigue_pulse(0.2, 8.0, 75.0, true) - 0.80 * effort.step_fatigue_pulse(0.2, 8.0, 75.0, false)) >= 0.00000001:
		failures += 1
	if absf(effort.next_fatigue(0.3, -10, true, 0, 8) - 0.3) >= 0.00000001:
		failures += 1
	if effort.next_fatigue(0, 10, false, 0, 8) != 0:
		failures += 1
	if effort.next_fatigue(0.99, 100, true, 0.2, 16) != 1:
		failures += 1
	if effort.next_fatigue(0, 10, true, 0, 8, 60) <= effort.next_fatigue(0, 10, true, 0, 8, 90):
		failures += 1
	print("Effort test failures: ", failures)
	quit(1 if failures else 0)
