extends SceneTree

const Presentation = preload("res://step_presentation.gd")

func _initialize() -> void:
	var smooth := Presentation.new()
	var failures := 0
	var rise := 0.20
	var offset: float = smooth.advance(1.0 / 60.0, rise, rise + 0.002)
	if absf(rise + 0.002 + offset) > 0.0001:
		failures += 1
	for i in range(60):
		smooth.advance(1.0 / 60.0, 0.0, 0.0)
	if absf(smooth.offset) > 0.001:
		failures += 1
	smooth.reset()
	# The collision solver can undo part of a requested step lift.
	offset = smooth.advance(1.0 / 60.0, 0.08, 0.01)
	if absf(offset + 0.01) > 0.0001:
		failures += 1
	smooth.reset()
	offset = smooth.advance(1.0 / 60.0, 0.0, -0.18)
	if absf(offset - 0.18) > 0.0001:
		failures += 1
	smooth.reset()
	var a := Presentation.new()
	var b := Presentation.new()
	a.advance(0.0, 0.2, 0.2)
	b.advance(0.0, 0.2, 0.2)
	for i in range(30):
		a.advance(1.0 / 60.0, 0.0, 0.0)
	for i in range(15):
		b.advance(1.0 / 30.0, 0.0, 0.0)
	if absf(a.offset - b.offset) > 0.0001:
		failures += 1
	print("Step presentation test failures: ", failures)
	quit(1 if failures else 0)
