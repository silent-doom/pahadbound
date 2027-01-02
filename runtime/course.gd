extends Node3D

const CameraCollision = preload("res://camera_collision.gd")
const Effort = preload("res://effort_model.gd")
const Backdrop = preload("res://terrain/triund_dhauladhar_backdrop_v4.glb")
const Visual = preload("res://terrain/triund_ridge_terrain.glb")
const Collision = preload("res://terrain/triund_ridge_collision.glb")
const HikerVisual = preload("res://hiker_visual.gd")
const ShrubScatter = preload("res://shrub_scatter.gd")
const GrassScatter = preload("res://grass_scatter.gd")
const TrailSteps = preload("res://trail_steps.gd")
const TrailProps = preload("res://trail_props.gd")
const StepPresentation = preload("res://step_presentation.gd")
const StepClimb = preload("res://step_climb.gd")
const TreeScatter = preload("res://tree_scatter.gd")
const RockScatter = preload("res://rock_scatter.gd")
const TerrainDetail = preload("res://terrain_detail.gdshader")

var effort := Effort.new()
var step_presentation := StepPresentation.new()
var player: CharacterBody3D
var camera: Camera3D
var hud: Label
var credits: Label
var fatigue := 0.0
var load_kg := 8.0
var use_poles := false
var slipping := false
var last_step_rise := 0.0
var horizontal_velocity := Vector3.ZERO
var elapsed := 0.0
var distance := 0.0
var ascent := 0.0
var descent := 0.0
var last_grade := 0.0
var trail_guide: Node3D
var hiker: HikerVisual
var camera_yaw := 0.0
var camera_pitch := 0.38
var camera_distance := 5.5
var camera_clear_distance := 5.5
var detail_mesh: MeshInstance3D
var detail_material: ShaderMaterial
var original_material: Material
var shrubs: Node3D
var grass: Node3D
var meadow: Node3D
var rocks: Node3D
var outcrops: Node3D
var trees: Node3D
var steps: Node3D
var props: Node3D

func _ready() -> void:
	var backdrop := Backdrop.instantiate()
	add_child(backdrop)
	var baked_rock_material := make_baked_rock_material()
	var visual := Visual.instantiate()
	add_child(visual)
	for node in visual.find_children("*", "Node3D", true, false):
		var spatial := node as Node3D
		if str(spatial.name).begins_with("Triund_Terrain") and spatial is MeshInstance3D:
			setup_terrain_detail(spatial as MeshInstance3D)
		elif str(spatial.name).begins_with("Triund_Rock_") and spatial is MeshInstance3D:
			(spatial as MeshInstance3D).material_override = baked_rock_material
		if str(spatial.name).begins_with("ScaleRef_Hiker"):
			spatial.visible = false
		elif str(spatial.name).begins_with("Triund_Trail_Centerline"):
			trail_guide = spatial
			spatial.visible = false

	# Build static collision from the collision export, preserving node transforms.
	var source := Collision.instantiate()
	add_child(source)
	for node in source.find_children("*", "MeshInstance3D", true, false):
		var mesh_node := node as MeshInstance3D
		if mesh_node.mesh == null:
			continue
		var shape := mesh_node.mesh.create_trimesh_shape()
		if shape == null:
			continue
		var body := StaticBody3D.new()
		if str(mesh_node.name).begins_with("Triund_Terrain"):
			body.set_meta("terrain_surface", true)
		add_child(body)
		body.global_transform = mesh_node.global_transform
		var collider := CollisionShape3D.new()
		collider.shape = shape
		body.add_child(collider)
	remove_child(source)
	source.queue_free()
	shrubs = ShrubScatter.new()
	add_child(shrubs)
	grass = GrassScatter.new()
	add_child(grass)
	meadow = preload("res://meadow_scatter.gd").new()
	add_child(meadow)
	rocks = RockScatter.new()
	add_child(rocks)
	outcrops = preload("res://outcrop_scatter.gd").new()
	add_child(outcrops)
	trees = TreeScatter.new()
	add_child(trees)
	steps = TrailSteps.new()
	add_child(steps)
	props = TrailProps.new()
	add_child(props)

	player = CharacterBody3D.new()
	player.floor_snap_length = 0.3
	player.floor_max_angle = deg_to_rad(43.0)
	add_child(player)
	player.position = Vector3(0, 2, 0)
	var capsule_shape := CapsuleShape3D.new()
	capsule_shape.height = 1.75
	capsule_shape.radius = 0.23
	var player_collider := CollisionShape3D.new()
	player_collider.shape = capsule_shape
	player_collider.position.y = 0.875
	player.add_child(player_collider)
	hiker = HikerVisual.new()
	hiker.exclude_body(player.get_rid())
	player.add_child(hiker)

	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-55, -35, 0)
	sun.shadow_enabled = true
	add_child(sun)
	var sky := WorldEnvironment.new()
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color(0.57, 0.72, 0.88)
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color(0.75, 0.82, 0.92)
	environment.ambient_light_energy = 0.65
	sky.environment = environment
	add_child(sky)
	camera = Camera3D.new()
	camera.far = 45000.0
	camera.near = 0.2
	add_child(camera)
	var ui := CanvasLayer.new()
	add_child(ui)
	hud = Label.new()
	hud.position = Vector2(16, 16)
	hud.add_theme_constant_override("outline_size", 4)
	ui.add_child(hud)
	credits = Label.new()
	credits.position = Vector2(16, 150)
	credits.add_theme_constant_override("outline_size", 4)
	credits.text = "Triund slate detail adapted from Kiran Jonnalagadda, 2013\nhttps://commons.wikimedia.org/wiki/File:Triund_trek_route_(8680894554).jpg\nCC BY-SA 2.0 https://creativecommons.org/licenses/by-sa/2.0/\nCropped, filtered and mirrored. Press C to close."
	credits.visible = false
	ui.add_child(credits)

# The original terrain export includes separate, untextured boulders.
# World-space projection keeps the slate grain at a consistent metre scale.
func make_baked_rock_material() -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_texture = preload("res://terrain/triund_slate_rocks_v2_triund_boulder_slate_v2_albedo.png")
	material.normal_enabled = true
	material.normal_texture = preload("res://terrain/triund_slate_rocks_v2_triund_boulder_slate_v2_normal.png")
	material.normal_scale = 0.7
	material.roughness_texture = preload("res://terrain/triund_slate_rocks_v2_triund_boulder_slate_v2_roughness.png")
	material.roughness = 1.0
	material.uv1_triplanar = true
	material.uv1_world_triplanar = true
	material.uv1_scale = Vector3.ONE / 0.72
	return material

func setup_terrain_detail(mesh_node: MeshInstance3D) -> void:
	if mesh_node.mesh == null or mesh_node.mesh.get_surface_count() == 0:
		return
	var material := mesh_node.get_active_material(0) as StandardMaterial3D
	if material == null or material.albedo_texture == null:
		return
	detail_mesh = mesh_node
	original_material = mesh_node.material_override
	detail_material = ShaderMaterial.new()
	detail_material.shader = TerrainDetail
	detail_material.set_shader_parameter("base_color", material.albedo_texture)
	detail_material.set_shader_parameter("trail_distance", preload("res://terrain/trail_distance.png"))
	detail_material.set_shader_parameter("slate_photo_detail", preload("res://terrain/surfaces/triund_slate_photo_detail.png"))
	for surface in ["soil", "turf", "slate"]:
		for channel in ["albedo", "normal", "roughness"]:
			var parameter: String = surface + ("_color" if channel == "albedo" else "_" + channel)
			var texture_surface: String = {"turf": "turf_v3", "soil": "soil_v2"}.get(surface, surface)
			var texture: Texture2D = load("res://terrain/surfaces/%s_%s.png" % [texture_surface, channel])
			detail_material.set_shader_parameter(parameter, texture)
	mesh_node.material_override = detail_material

func _physics_process(dt: float) -> void:
	var direction := Vector3(
		float(Input.is_physical_key_pressed(KEY_D)) - float(Input.is_physical_key_pressed(KEY_A)),
		0.0,
		float(Input.is_physical_key_pressed(KEY_S)) - float(Input.is_physical_key_pressed(KEY_W))
	).normalized()
	direction = direction.rotated(Vector3.UP, camera_yaw)
	last_grade = 0.0
	slipping = false
	var floor_normal := Vector3.UP
	if player.is_on_floor():
		floor_normal = player.get_floor_normal()
		if direction.length_squared() > 0:
			last_grade = -floor_normal.dot(direction) / maxf(floor_normal.y, 0.001)

	# Only grant slope traction, braking, and climb support proportional to grounded pole contact.
	var active_support := hiker.get_pole_support() if use_poles else 0.0
	var pole_thrust := hiker.get_pole_thrust() if use_poles else 0.0
	player.floor_max_angle = deg_to_rad(lerpf(43.0, 48.0, active_support))
	var body_kg := 75.0
	var mass_ratio := (body_kg + maxf(load_kg, 0.0)) / body_kg
	var accel_rate := 3.2 / mass_ratio
	if active_support > 0.05 and (direction.length_squared() == 0.0 or last_grade < -0.05):
		accel_rate *= 1.0 + 0.40 * active_support

	var target_speed := effort.speed(last_grade, load_kg, body_kg, fatigue)
	if last_grade > 0.05 and pole_thrust > 0.05:
		target_speed += 0.08 * minf(pole_thrust, 1.0) * active_support
	var target_vel := direction * target_speed

	# Steep loose-slope footing slip (> 26 deg), worsened by heavy pack and cut up to 55% when poles are planted.
	if player.is_on_floor() and floor_normal.y < cos(deg_to_rad(26.0)):
		var slope_angle := acos(clampf(floor_normal.y, 0.0, 1.0))
		var excess := clampf((slope_angle - deg_to_rad(26.0)) / deg_to_rad(18.0), 0.0, 1.0)
		var downhill := Vector3(floor_normal.x, 0.0, floor_normal.z).normalized()
		var pole_grip := lerpf(1.0, 0.45, active_support)
		var slip_speed := 0.85 * excess * (1.0 + 0.5 * (load_kg / body_kg)) * pole_grip
		target_vel += downhill * slip_speed
		slipping = slip_speed > 0.08

	# Keep the requested horizontal velocity across collision projection.
	# The solver may zero its velocity at a floor seam for one frame.
	horizontal_velocity = horizontal_velocity.move_toward(target_vel, accel_rate * dt)
	var horizontal := horizontal_velocity
	player.velocity.x = horizontal.x
	player.velocity.z = horizontal.z
	if player.is_on_floor():
		# Follow the current floor tangent so slow uphill motion is not
		# dominated by a downward velocity at a triangle seam.
		player.velocity.y = -floor_normal.dot(horizontal) / maxf(floor_normal.y, 0.001) - 0.02
	else:
		player.velocity.y -= 9.81 * dt
	var before := player.global_position
	var step_rise := StepClimb.try_step(player, horizontal * dt)
	last_step_rise = step_rise
	player.move_and_slide()
	StepClimb.settle_step(player, dt)
	var delta_pos := player.global_position - before
	var horizontal_distance := Vector2(delta_pos.x, delta_pos.z).length()
	var actual_velocity := Vector3(delta_pos.x, 0, delta_pos.z) / maxf(dt, 0.000001)
	fatigue = effort.next_fatigue(fatigue, dt, direction.length_squared() > 0.0 and horizontal_distance > 0.0001, last_grade, load_kg, body_kg, use_poles, active_support)
	if step_rise > 0.02:
		fatigue = clampf(fatigue + effort.step_fatigue_pulse(step_rise, load_kg, body_kg, use_poles, active_support), 0.0, 1.0)
	var visual_offset := step_presentation.advance(dt, step_rise, delta_pos.y)
	hiker.position.y = visual_offset
	hiker.set_motion(actual_velocity, actual_velocity.length(), dt, last_grade, load_kg, fatigue, use_poles)
	distance += horizontal_distance
	ascent += maxf(delta_pos.y, 0.0)
	descent += maxf(-delta_pos.y, 0.0)
	elapsed += dt

	var focus := player.global_position + Vector3.UP * (1.0 + visual_offset)
	var offset := Vector3(0, sin(camera_pitch), cos(camera_pitch)) * camera_distance
	offset = offset.rotated(Vector3.UP, camera_yaw)
	var desired := focus + offset
	var safe := CameraCollision.resolve(get_world_3d().direct_space_state, focus, desired, player.get_rid())
	camera_clear_distance = CameraCollision.advance_distance(camera_clear_distance, safe.distance_to(focus), dt)
	var camera_direction := (desired - focus).normalized()
	desired = focus + camera_direction * camera_clear_distance
	camera.global_position = desired
	if desired.distance_squared_to(focus) > 0.000001:
		camera.look_at(focus)

	var pole_label := "OFF"
	if use_poles:
		var plant_l := "L*" if hiker.is_pole_planted("L") else "L-"
		var plant_r := "R*" if hiker.is_pole_planted("R") else "R-"
		var relief := (1.0 - effort.pole_fatigue_factor(last_grade, true, active_support)) * 100.0
		pole_label = "ON [%s %s | -%.0f%% effort]" % [plant_l, plant_r, relief]
	var slip_label := "   [SLIP]" if slipping else ""
	hud.text = "Triund | WASD move | RMB orbit | Wheel zoom | P poles | R reset | C credits\n1 / 2 / 3 load | G guide | T detail | V shrubs | B grass | N rocks | J trees | K steps | L landmarks\nDistance %.1f m   Time %.0f s   Load %.0f kg   Poles %s%s\nUp %.1f m   Down %.1f m   Fatigue %.0f%%   Grade %.1f%%" % [distance, elapsed, load_kg, pole_label, slip_label, ascent, descent, fatigue * 100, last_grade * 100]

func _input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT):
		camera_yaw -= event.relative.x * 0.005
		camera_pitch = clampf(camera_pitch + event.relative.y * 0.005, 0.10, 1.15)
	if event is InputEventMouseButton and event.pressed:
		if event.button_index == MOUSE_BUTTON_WHEEL_UP:
			camera_distance = maxf(2.0, camera_distance - 0.5)
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			camera_distance = minf(10.0, camera_distance + 0.5)
	if event is InputEventKey and event.pressed and not event.echo:
		match event.physical_keycode:
			KEY_1: load_kg = 0
			KEY_2: load_kg = 8
			KEY_3: load_kg = 16
			KEY_C:
				if is_instance_valid(credits):
					credits.visible = not credits.visible
			KEY_P: use_poles = not use_poles
			KEY_G:
				if is_instance_valid(trail_guide):
					trail_guide.visible = not trail_guide.visible
			KEY_T:
				if is_instance_valid(detail_mesh):
					detail_mesh.material_override = original_material if detail_mesh.material_override == detail_material else detail_material
			KEY_V:
				if is_instance_valid(shrubs):
					shrubs.visible = not shrubs.visible
			KEY_B:
				if is_instance_valid(grass):
					grass.visible = not grass.visible
					if is_instance_valid(meadow):
						meadow.visible = grass.visible
			KEY_N:
				if is_instance_valid(rocks):
					rocks.visible = not rocks.visible
					if is_instance_valid(outcrops):
						outcrops.visible = rocks.visible
						for body in outcrops.get_children():
							if body is StaticBody3D:
								body.collision_layer = 1 if rocks.visible else 0
					for child in rocks.get_children():
						if child is StaticBody3D:
							child.collision_layer = 1 if rocks.visible else 0
			KEY_J:
				if is_instance_valid(trees):
					trees.visible = not trees.visible
					for child in trees.get_children():
						if child is StaticBody3D:
							child.collision_layer = 1 if trees.visible else 0
			KEY_K:
				if is_instance_valid(steps):
					steps.visible = not steps.visible
					for child in steps.get_children():
						if child is StaticBody3D:
							child.collision_layer = 1 if steps.visible else 0
			KEY_L:
				if is_instance_valid(props):
					props.visible = not props.visible
					for child in props.get_children():
						if child is StaticBody3D:
							child.collision_layer = 1 if props.visible else 0
			KEY_R:
				if is_instance_valid(player):
					player.position = Vector3(0, 2, 0)
					if player.has_meta(StepClimb.HOLD_KEY):
						player.remove_meta(StepClimb.HOLD_KEY)
					player.velocity = Vector3.ZERO
					horizontal_velocity = Vector3.ZERO
					distance = 0.0
					ascent = 0.0
					descent = 0.0
					elapsed = 0.0
					fatigue = 0.0
					step_presentation.reset()
					hiker.reset_motion()
					hiker.position.y = 0.0
					camera_yaw = 0.0
					camera_clear_distance = camera_distance
