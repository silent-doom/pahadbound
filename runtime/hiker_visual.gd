extends Node3D

const Model = preload("res://characters/hiker_character.glb")
const TerrainFeet = preload("res://foot_terrain_modifier.gd")
const CYCLE_SECONDS := 1.3333
var model: Node3D
var animation: AnimationPlayer
var tree: AnimationTree
var heading := 0.0
var grade_blend := 0.0
var walk_blend := 0.0
var load_blend := 0.0
var gait_phase := 0.0
var feet: TerrainFeet
var excluded_body := RID()

func _ready() -> void:
	model = Model.instantiate() as Node3D
	add_child(model)
	model.rotation.y = PI
	var skeletons := model.find_children("*", "Skeleton3D", true, false)
	if not skeletons.is_empty():
		var skeleton := skeletons[0] as Skeleton3D
		skeleton.modifier_callback_mode_process = Skeleton3D.MODIFIER_CALLBACK_MODE_PROCESS_PHYSICS
		feet = TerrainFeet.new()
		feet.excluded_body = excluded_body
		skeleton.add_child(feet)
	var players := model.find_children("*", "AnimationPlayer", true, false)
	if players.is_empty():
		push_warning("Hiker asset has no AnimationPlayer")
		return
	animation = players[0] as AnimationPlayer
	for clip in ["Idle", "Walk", "Walk_Uphill", "Walk_Downhill", "Walk_Loaded"]:
		if not animation.has_animation(clip):
			push_warning("Missing hiker animation: " + clip)
			return
		animation.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
	var walk := AnimationNodeBlendSpace1D.new()
	walk.min_space = -0.2
	walk.max_space = 0.2
	walk.sync = true
	for entry in [["Walk_Downhill", -0.2], ["Walk", 0.0], ["Walk_Uphill", 0.2]]:
		var clip := AnimationNodeAnimation.new()
		clip.animation = entry[0]
		if Engine.get_version_info().minor >= 8:
			walk.call("add_blend_point", clip, entry[1], -1, entry[0])
		else:
			walk.call("add_blend_point", clip, entry[1])
	var loaded := AnimationNodeAnimation.new()
	loaded.animation = "Walk_Loaded"
	var load_mix := AnimationNodeBlend2.new()
	load_mix.sync = true
	var idle := AnimationNodeAnimation.new()
	idle.animation = "Idle"
	var blend := AnimationNodeBlend2.new()
	blend.sync = true
	var graph := AnimationNodeBlendTree.new()
	graph.add_node("Walk", walk)
	graph.add_node("Loaded", loaded)
	graph.add_node("LoadMix", load_mix)
	graph.add_node("Pace", AnimationNodeTimeScale.new())
	graph.add_node("Idle", idle)
	graph.add_node("Mix", blend)
	graph.connect_node("LoadMix", 0, "Walk")
	graph.connect_node("LoadMix", 1, "Loaded")
	graph.connect_node("Pace", 0, "LoadMix")
	graph.connect_node("Mix", 0, "Idle")
	graph.connect_node("Mix", 1, "Pace")
	graph.connect_node("output", 0, "Mix")
	tree = AnimationTree.new()
	add_child(tree)
	tree.anim_player = tree.get_path_to(animation)
	tree.root_node = tree.get_path_to(animation.get_node(animation.root_node))
	tree.tree_root = graph
	tree.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_PHYSICS
	tree.active = true
	set_motion(Vector3.ZERO, 0.0, 0.0, 0.0, 0.0)

func set_motion(velocity: Vector3, speed: float, dt: float, grade: float, load_kg: float) -> void:
	if velocity.length_squared() > 0.0025:
		var target := atan2(-velocity.x, -velocity.z)
		heading = lerp_angle(heading, target, 1.0 - exp(-10.0 * dt))
		rotation.y = heading
	if tree == null:
		return
	var smoothing := 1.0 - exp(-5.0 * dt)
	grade_blend = lerpf(grade_blend, clampf(grade, -0.2, 0.2), smoothing)
	walk_blend = move_toward(walk_blend, 1.0 if speed > 0.1 else 0.0, dt * 5.0)
	# The loaded clip is level-ground only. Fade its contribution on steeper grades.
	var target_load := clampf(load_kg / 13.5, 0.0, 1.0) * (1.0 - absf(grade_blend) / 0.2)
	load_blend = lerpf(load_blend, target_load, smoothing)
	var effective_grade := clampf(grade_blend / maxf(1.0 - load_blend, 0.001), -0.2, 0.2)
	var nominal := lerpf(0.9764, 0.733 if effective_grade < 0.0 else 0.8021, absf(effective_grade) / 0.2)
	nominal = lerpf(nominal, 0.8867, load_blend)
	var pace := clampf(speed / nominal, 0.25, 2.0) if speed > 0.1 else 1.0
	tree.set("parameters/Walk/blend_position", effective_grade)
	tree.set("parameters/LoadMix/blend_amount", load_blend)
	tree.set("parameters/Pace/scale", pace)
	tree.set("parameters/Mix/blend_amount", walk_blend)
	gait_phase = fposmod(gait_phase + dt * pace / CYCLE_SECONDS, 1.0)
	if feet != null:
		feet.walking = walk_blend > 0.5
		feet.phase = gait_phase

func exclude_body(rid: RID) -> void:
	excluded_body = rid
	if feet != null:
		feet.excluded_body = rid
