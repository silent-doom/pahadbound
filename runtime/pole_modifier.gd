extends SkeletonModifier3D

# Adjusts upper-arm and forearm flexion for bilateral trekking pole grip and forward bracing.
var pole_blend := 0.0
var grade := 0.0
var phase := 0.0
var walking := false
var pole_left: Node3D
var pole_right: Node3D

func _process_modification_with_delta(_delta: float) -> void:
	var sk := get_skeleton()
	if sk == null or not sk.is_inside_tree():
		return
	var show_poles := pole_blend > 0.05
	if is_instance_valid(pole_left):
		pole_left.visible = show_poles
	if is_instance_valid(pole_right):
		pole_right.visible = show_poles
	if pole_blend <= 0.01:
		return

	# Subtle alternating reach when walking + slope-aware elbow angle.
	var swing_l := sin(phase * TAU) * 0.14 if walking else 0.0
	var swing_r := -swing_l
	var slope_brace := clampf(-grade, -0.25, 0.25) * 0.35

	for entry in [
		["L", swing_l],
		["R", swing_r],
	]:
		var side: String = entry[0]
		var reach: float = entry[1]
		var upper := sk.find_bone("DEF-upper_arm." + side)
		var fore := sk.find_bone("DEF-forearm." + side)
		if upper >= 0:
			var upper_rot := Quaternion(Vector3.RIGHT, (0.14 + slope_brace * 0.5 + reach) * pole_blend)
			sk.set_bone_pose_rotation(upper, (sk.get_bone_pose_rotation(upper) * upper_rot).normalized())
		if fore >= 0:
			# Bend forearm forward/up (~54 deg) so hand holds pole grip near waist height (~1.08 m).
			var fore_rot := Quaternion(Vector3.RIGHT, (-0.92 + slope_brace - reach * 0.6) * pole_blend)
			sk.set_bone_pose_rotation(fore, (sk.get_bone_pose_rotation(fore) * fore_rot).normalized())
