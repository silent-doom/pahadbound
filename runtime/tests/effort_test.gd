extends SceneTree

func _initialize() -> void:
	var effort = load("res://effort_model.gd").new()
	var grades := [-0.2, 0.0, 0.2]
	var speeds := [0.672404136, 0.954186889, 0.473835186]
	var fatigue := [0.311136, 0.309280, 0.316704]
	var failures := 0
	for i in range(grades.size()):
		if absf(effort.speed(grades[i], 8, 75, 0.3) - speeds[i]) >= 0.00000001:
			failures += 1
		if absf(effort.next_fatigue(0.3, 10, true, grades[i], 8, 75) - fatigue[i]) >= 0.00000001:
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
