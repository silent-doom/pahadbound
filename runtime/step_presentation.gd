extends RefCounted

# Collision moves immediately. Only the visible body and camera absorb the step.
const SETTLE_RATE := 12.0
const MAX_OFFSET := 0.30
var offset := 0.0

func advance(dt: float, rise: float, vertical_displacement: float) -> float:
	offset *= exp(-SETTLE_RATE * maxf(dt, 0.0))
	if rise > 0.0:
		# Sliding can undo some of the requested lift in the same tick.
		# Cancel the actual displacement to keep the visible body continuous.
		offset -= vertical_displacement
	elif vertical_displacement < -0.06:
		# A snapped descent off a tread can also be abrupt.
		offset -= vertical_displacement
	offset = clampf(offset, -MAX_OFFSET, MAX_OFFSET)
	return offset

func reset() -> void:
	offset = 0.0
