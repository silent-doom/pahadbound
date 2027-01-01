extends Node3D

const Model = preload("res://characters/hiker_character.glb")
const NOMINAL_WALK_SPEED := 0.9764
const TerrainFeet = preload("res://foot_terrain_modifier.gd")
var model: Node3D
var animation: AnimationPlayer
var current_state := ""
var heading := 0.0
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
	animation.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_PHYSICS
	for clip in ["Idle", "Walk"]:
		if animation.has_animation(clip):
			animation.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
	set_motion(Vector3.ZERO, 0.0, 0.0)

func set_motion(velocity: Vector3, speed: float, dt: float) -> void:
	if velocity.length_squared() > 0.0025:
		var target := atan2(-velocity.x, -velocity.z)
		heading = lerp_angle(heading, target, 1.0 - exp(-10.0 * dt))
		rotation.y = heading
	if animation == null:
		return
	var state := "Walk" if speed > 0.10 else "Idle"
	if not animation.has_animation(state):
		return
	if state != current_state:
		animation.play(state, 0.20)
		current_state = state
	animation.speed_scale = clampf(speed / NOMINAL_WALK_SPEED, 0.25, 2.0) if state == "Walk" else 1.0
	if feet != null:
		feet.walking = state == "Walk"
		if state == "Walk":
			feet.phase = fposmod(animation.current_animation_position / maxf(animation.current_animation_length, 0.001), 1.0)

func exclude_body(rid: RID) -> void:
	excluded_body = rid
	if feet != null:
		feet.excluded_body = rid
