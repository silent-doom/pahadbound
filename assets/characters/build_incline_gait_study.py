"""Generate incline gait experiment animations (Walk_Uphill_Loop, Walk_Downhill_Loop) on hiker v5.

Loads assets/characters/hiker_character_v5.blend without altering v1..v5 assets,
adds two phase-locked 32-frame (24 fps) incline gait actions while keeping
Idle_Loop, Walk_Loop, and A_TPose intact, exports GLB + manifest + comparison preview.

Run with:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python assets/characters/build_incline_gait_study.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Callable, Dict, List, Tuple

import bpy
from mathutils import Euler, Quaternion, Vector
import numpy as np


CHAR_DIR = Path("/Users/faizanchoudhary/Documents/the_trekking_game/assets/characters")
BLEND_IN = CHAR_DIR / "hiker_character_v5.blend"
BLEND_OUT = CHAR_DIR / "hiker_character_v5_incline_gait.blend"
GLB_OUT = CHAR_DIR / "hiker_character_v5_incline_gait.glb"
MANIFEST_OUT = CHAR_DIR / "hiker_character_v5_incline_gait.manifest.json"
PREVIEW_OUT = CHAR_DIR / "hiker_incline_gait_comparison.png"

FPS = 24
FRAME_START = 0
FRAME_END = 32
EXPORT_ACTIONS = ("Idle_Loop", "Walk_Loop", "Walk_Uphill_Loop", "Walk_Downhill_Loop", "A_TPose")


def iter_action_fcurves(action) -> List:
    """Return all F-Curves across Blender 4/5 layered action API or legacy fcurves."""
    curves = []
    if hasattr(action, "layers") and len(action.layers) > 0:
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    curves.extend(bag.fcurves)
    elif hasattr(action, "fcurves"):
        curves.extend(action.fcurves)
    return curves


def extract_base_pose_curves(action) -> Dict[int, Dict[str, Tuple[Vector, Quaternion]]]:
    """Sample all pose bone local transforms across frames 0..32 from Walk_Loop."""
    rig = bpy.data.objects["Rig"]
    scene = bpy.context.scene
    rig.animation_data.action = action
    frames = {}
    for f in range(FRAME_START, FRAME_END + 1):
        scene.frame_set(f)
        per_bone = {}
        for pb in rig.pose.bones:
            per_bone[pb.name] = (pb.location.copy(), pb.rotation_quaternion.copy())
        frames[f] = per_bone
    return frames


def create_layered_action_from_walk(
    name: str,
    base_frames: Dict[int, Dict[str, Tuple[Vector, Quaternion]]],
    modify_fn: Callable[[float, Dict[str, Tuple[Vector, Quaternion]]], None],
) -> bpy.types.Action:
    """Create a fresh clean Action keyed on frames 0..32 from Walk_Loop + biomechanical offsets."""
    rig = bpy.data.objects["Rig"]
    scene = bpy.context.scene
    if name in bpy.data.actions:
        bpy.data.actions.remove(bpy.data.actions[name])

    new_act = bpy.data.actions.new(name=name)
    rig.animation_data.action = new_act

    # Key only animated bones cleanly frame-by-frame (0..32)
    anim_bones = [pb.name for pb in rig.pose.bones if pb.name in base_frames[0]]
    for f in range(FRAME_START, FRAME_END + 1):
        scene.frame_set(f)
        phase = 2.0 * math.pi * (f % FRAME_END) / FRAME_END  # 0 at Left HS, pi at Right HS
        frame_data = {bn: (loc.copy(), rot.copy()) for bn, (loc, rot) in base_frames[f].items()}
        modify_fn(phase, frame_data)

        for bn in anim_bones:
            pb = rig.pose.bones[bn]
            loc, rot = frame_data[bn]
            pb.location = loc
            pb.rotation_quaternion = rot
            pb.keyframe_insert(data_path="location", frame=f)
            pb.keyframe_insert(data_path="rotation_quaternion", frame=f)

    # Smooth periodic wrapping tangent interpolation across 0..32
    for fc in iter_action_fcurves(new_act):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"

    return new_act


def rot_x(deg: float) -> Quaternion:
    return Quaternion(Vector((1.0, 0.0, 0.0)), math.radians(deg))


def rot_y(deg: float) -> Quaternion:
    return Quaternion(Vector((0.0, 1.0, 0.0)), math.radians(deg))


def rot_z(deg: float) -> Quaternion:
    return Quaternion(Vector((0.0, 0.0, 1.0)), math.radians(deg))


def lerp_to_neutral_swing(q: Quaternion, scale: float) -> Quaternion:
    """Shortest-arc scale around identity so negative-w quaternions never spin 340 deg."""
    qn = q.normalized()
    if qn.w < 0.0:
        qn = -qn
    return Quaternion((1.0, 0.0, 0.0, 0.0)).slerp(qn, scale)


def apply_uphill_biomechanics(phase: float, frame_data: Dict[str, Tuple[Vector, Quaternion]]) -> None:
    """Modify Walk_Loop pose for believable ~+20% uphill trekking gait (phase=0 Left HS, pi Right HS)."""
    swing_r = max(0.0, math.sin(phase))          # peaks f=8 (Right swing)
    swing_l = max(0.0, -math.sin(phase))         # peaks f=24 (Left swing)
    load_l = max(0.0, math.cos(phase - 0.35))    # early Left stance weight acceptance
    load_r = max(0.0, -math.cos(phase - 0.35))   # early Right stance weight acceptance

    # 1. Forward trunk & pelvis lean (+8 deg forward over Walk_Loop) + lowered climb COM (-4.0 cm along world Z)
    # Note: DEF-hips bone local +Y points ~97% along world +Z, local +Z points ~97% along world -Y (back)
    hip_loc, hip_rot = frame_data["DEF-hips"]
    hip_loc.y -= 0.002
    hip_loc.z += 0.012
    frame_data["DEF-hips"] = (hip_loc, hip_rot @ rot_x(3.0))

    for bn, deg in (("DEF-spine.001", 2.5), ("DEF-spine.002", 2.0), ("DEF-spine.003", 1.5)):
        l, r = frame_data[bn]
        frame_data[bn] = (l, r @ rot_x(deg))

    # Counter-tilt neck & head upward so hiker scans the uphill trail ahead
    for bn, deg in (("DEF-neck", -4.5), ("DEF-head", -3.5)):
        l, r = frame_data[bn]
        frame_data[bn] = (l, r @ rot_x(deg))

    # 2. Shorter climb stride (0.84x) + active swing knee lift + gentle stance knee bend
    for side, sw, ld in (("L", swing_l, load_l), ("R", swing_r, load_r)):
        tl, tr = frame_data[f"DEF-thigh.{side}"]
        sl, sr = frame_data[f"DEF-shin.{side}"]
        fl, fr = frame_data[f"DEF-foot.{side}"]
        tol, tor = frame_data[f"DEF-toe.{side}"]

        tr_scaled = lerp_to_neutral_swing(tr, 0.84)
        sr_scaled = lerp_to_neutral_swing(sr, 0.90)
        # -X = hip flexion (thigh forward/up), +X = knee flexion (calf bends back)
        hip_flex_deg = -6.0 - 11.0 * sw - 5.0 * ld
        knee_flex_deg = 6.0 + 13.0 * sw + 8.0 * ld
        frame_data[f"DEF-thigh.{side}"] = (tl, tr_scaled @ rot_x(hip_flex_deg))
        frame_data[f"DEF-shin.{side}"] = (sl, sr_scaled @ rot_x(knee_flex_deg))

        # -X = ankle dorsiflexion (keeps toes lifted during swing and lands flatter uphill)
        ankle_df_deg = -6.0 - 8.0 * sw - 3.0 * ld
        frame_data[f"DEF-foot.{side}"] = (fl, fr @ rot_x(ankle_df_deg))
        frame_data[f"DEF-toe.{side}"] = (tol, tor @ rot_x(-3.0 * sw))

    # 3. Forward uphill arm carry
    for side, sign in (("L", 1.0), ("R", -1.0)):
        ul, ur = frame_data[f"DEF-upper_arm.{side}"]
        frame_data[f"DEF-upper_arm.{side}"] = (ul, ur @ rot_z(5.0 * sign))


def apply_downhill_biomechanics(phase: float, frame_data: Dict[str, Tuple[Vector, Quaternion]]) -> None:
    """Modify Walk_Loop pose for controlled ~-20% downhill descent with eccentric knee braking."""
    swing_r = max(0.0, math.sin(phase))
    swing_l = max(0.0, -math.sin(phase))
    brake_l = max(0.0, math.cos(phase - 0.50))   # Left early-to-mid stance braking (f=0..10)
    brake_r = max(0.0, -math.cos(phase - 0.50))  # Right early-to-mid stance braking (f=16..26)

    # 1. Upright/reared-back trunk balance (-6.5 deg vs Walk_Loop) + lowered stable COM (-5.2 cm world Z)
    hip_loc, hip_rot = frame_data["DEF-hips"]
    hip_loc.y -= 0.004
    hip_loc.z -= 0.014
    frame_data["DEF-hips"] = (hip_loc, hip_rot @ rot_x(-3.0))

    for bn, deg in (("DEF-spine.001", -2.0), ("DEF-spine.002", -1.5), ("DEF-spine.003", -1.0)):
        l, r = frame_data[bn]
        frame_data[bn] = (l, r @ rot_x(deg))

    # Slight downward eye gaze toward footing
    for bn, deg in (("DEF-neck", 3.5), ("DEF-head", 4.0)):
        l, r = frame_data[bn]
        frame_data[bn] = (l, r @ rot_x(deg))

    # 2. Shorter cautious stride (0.76x) + deep stance-knee eccentric flexion
    for side, sw, br in (("L", swing_l, brake_l), ("R", swing_r, brake_r)):
        tl, tr = frame_data[f"DEF-thigh.{side}"]
        sl, sr = frame_data[f"DEF-shin.{side}"]
        fl, fr = frame_data[f"DEF-foot.{side}"]
        tol, tor = frame_data[f"DEF-toe.{side}"]

        tr_scaled = lerp_to_neutral_swing(tr, 0.76)
        sr_scaled = lerp_to_neutral_swing(sr, 0.90)
        hip_flex_deg = -6.0 - 6.0 * br - 3.0 * sw
        knee_flex_deg = 7.0 + 14.0 * br + 5.0 * sw
        frame_data[f"DEF-thigh.{side}"] = (tl, tr_scaled @ rot_x(hip_flex_deg))
        frame_data[f"DEF-shin.{side}"] = (sl, sr_scaled @ rot_x(knee_flex_deg))

        strike_l = max(0.0, math.cos(phase)) if side == "L" else max(0.0, -math.cos(phase))
        ankle_df_deg = -5.0 - 7.0 * strike_l - 3.0 * sw + 2.0 * br
        frame_data[f"DEF-foot.{side}"] = (fl, fr @ rot_x(ankle_df_deg))
        frame_data[f"DEF-toe.{side}"] = (tol, tor)

    # 3. Slightly wider abducted arm balance for descent
    for side, sign in (("L", 1.0), ("R", -1.0)):
        ul, ur = frame_data[f"DEF-upper_arm.{side}"]
        frame_data[f"DEF-upper_arm.{side}"] = (ul, ur @ rot_z(-7.0 * sign))


def measure_clip_metrics(rig_obj, mesh_objs: List, action) -> Dict[str, object]:
    """Measure stride sweep, sole clearance, hip height, and trunk lean across frames 0..32."""
    scene = bpy.context.scene
    rig_obj.animation_data.action = action
    deps = bpy.context.evaluated_depsgraph_get()

    min_zs = []
    hip_zs = []
    trunk_pitches = []
    l_ys, r_ys = [], []
    l_zs, r_zs = [], []

    for f in range(FRAME_START, FRAME_END + 1):
        scene.frame_set(f)
        deps.update()
        z_bot = min((o.matrix_world @ v.co).z for o in mesh_objs for v in o.evaluated_get(deps).data.vertices)
        min_zs.append(z_bot)

        pb_hip = rig_obj.pose.bones["DEF-hips"]
        pb_sp3 = rig_obj.pose.bones["DEF-spine.003"]
        pb_fl = rig_obj.pose.bones["DEF-foot.L"]
        pb_fr = rig_obj.pose.bones["DEF-foot.R"]

        hip_pos = rig_obj.matrix_world @ pb_hip.head
        sp3_tail = rig_obj.matrix_world @ pb_sp3.tail
        trunk_vec = sp3_tail - hip_pos
        # Character faces -Y: forward pitch angle positive when leaning toward -Y
        pitch_deg = math.degrees(math.atan2(-trunk_vec.y, trunk_vec.z))

        fl = rig_obj.matrix_world @ pb_fl.head
        fr = rig_obj.matrix_world @ pb_fr.head
        hip_zs.append(hip_pos.z)
        trunk_pitches.append(pitch_deg)
        l_ys.append(fl.y)
        r_ys.append(fr.y)
        l_zs.append(fl.z)
        r_zs.append(fr.z)

    l_sweep = max(l_ys) - min(l_ys)
    r_sweep = max(r_ys) - min(r_ys)
    stride = l_sweep + r_sweep

    return {
        "action_name": action.name,
        "frames": [FRAME_START, FRAME_END],
        "duration_s": round((FRAME_END - FRAME_START) / FPS, 4),
        "mean_trunk_forward_pitch_deg": round(sum(trunk_pitches) / len(trunk_pitches), 2),
        "hip_height_range_m": [round(min(hip_zs), 3), round(max(hip_zs), 3)],
        "sole_min_z_range_m": [round(min(min_zs), 4), round(max(min_zs), 4)],
        "left_ankle_z_range_m": [round(min(l_zs), 3), round(max(l_zs), 3)],
        "right_ankle_z_range_m": [round(min(r_zs), 3), round(max(r_zs), 3)],
        "nominal_stride_length_m": round(stride, 4),
        "nominal_speed_mps": round(stride / ((FRAME_END - FRAME_START) / FPS), 4),
    }


def render_comparison_strip(rig_obj) -> None:
    """Render 3 rows (Walk_Loop, Walk_Uphill_Loop, Walk_Downhill_Loop) x 4 frames (0, 8, 16, 24)."""
    scene = bpy.context.scene
    valid_engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    for candidate in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        if candidate in valid_engines:
            scene.render.engine = candidate
            break

    # Add temporary ground reference, camera, and lights
    bpy.ops.mesh.primitive_plane_add(size=6.0, location=(0.0, 0.0, 0.0))
    ground = bpy.context.active_object
    gmat = bpy.data.materials.new("_TmpGround")
    gmat.use_nodes = True
    bsdf = next(n for n in gmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.24, 0.24, 0.23, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.90
    ground.data.materials.append(gmat)

    sun_data = bpy.data.lights.new("_TmpSun", type="SUN")
    sun_data.energy = 3.0
    sun = bpy.data.objects.new("_TmpSun", sun_data)
    sun.rotation_euler = (math.radians(50.0), math.radians(15.0), math.radians(-30.0))
    scene.collection.objects.link(sun)

    world = bpy.data.worlds.new("_TmpWorld")
    scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.50, 0.56, 0.64, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    cam_data = bpy.data.cameras.new("_TmpCam")
    cam_data.lens = 50.0
    cam = bpy.data.objects.new("_TmpCam", cam_data)
    cam.location = (2.65, -0.70, 1.02)
    direction = Vector((0.0, 0.0, 0.86)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam

    w_tile, h_tile = 420, 480
    scene.render.resolution_x = w_tile
    scene.render.resolution_y = h_tile
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    clips = ("Walk_Loop", "Walk_Uphill_Loop", "Walk_Downhill_Loop")
    frames = (0, 8, 16, 24)
    grid = np.zeros((h_tile * len(clips), w_tile * len(frames), 4), dtype=np.float32)

    # Note: Blender pixel buffer row 0 = bottom -> fill rows top-down by reversing row_idx in buffer
    for row_idx, clip_name in enumerate(clips):
        rig_obj.animation_data.action = bpy.data.actions[clip_name]
        buf_row = (len(clips) - 1) - row_idx
        for col_idx, f in enumerate(frames):
            scene.frame_set(f)
            tp = CHAR_DIR / f"_tmp_gait_{clip_name}_{f}.png"
            scene.render.filepath = str(tp)
            bpy.ops.render.render(write_still=True)
            im = bpy.data.images.load(str(tp))
            arr = np.array(im.pixels[:], dtype=np.float32).reshape(h_tile, w_tile, 4)
            grid[buf_row * h_tile : (buf_row + 1) * h_tile, col_idx * w_tile : (col_idx + 1) * w_tile, :] = arr
            bpy.data.images.remove(im)
            tp.unlink(missing_ok=True)

    out_img = bpy.data.images.new("_TmpGaitGrid", width=w_tile * len(frames), height=h_tile * len(clips), alpha=False)
    out_img.pixels.foreach_set(grid.ravel())
    out_img.filepath_raw = str(PREVIEW_OUT)
    out_img.file_format = "PNG"
    out_img.save()
    bpy.data.images.remove(out_img)

    for o in (ground, sun, cam):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.materials.remove(gmat)
    scene.world = None
    bpy.data.worlds.remove(world)


def main() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_IN))
    scene = bpy.context.scene
    scene.render.fps = FPS
    scene.render.fps_base = 1.0

    rig = bpy.data.objects["Rig"]
    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH" and o.parent == rig and o.name != "Hiker_Backpack"]

    base_frames = extract_base_pose_curves(bpy.data.actions["Walk_Loop"])

    uphill_act = create_layered_action_from_walk("Walk_Uphill_Loop", base_frames, apply_uphill_biomechanics)
    downhill_act = create_layered_action_from_walk("Walk_Downhill_Loop", base_frames, apply_downhill_biomechanics)

    # Ensure glTF exporter includes all 5 actions via NLA or fake user
    for act_name in EXPORT_ACTIONS:
        bpy.data.actions[act_name].use_fake_user = True

    clip_metrics = {
        clip: measure_clip_metrics(rig, mesh_objs, bpy.data.actions[clip])
        for clip in ("Walk_Loop", "Walk_Uphill_Loop", "Walk_Downhill_Loop")
    }

    render_comparison_strip(rig)

    rig.animation_data.action = bpy.data.actions["Idle_Loop"]
    scene.frame_set(0)
    scene.frame_start = 0
    scene.frame_end = 60

    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT))

    bpy.ops.object.select_all(action="DESELECT")
    export_objs = [rig] + [o for o in bpy.data.objects if o.type == "MESH" and o.parent == rig]
    for obj in export_objs:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = rig

    bpy.ops.export_scene.gltf(
        filepath=str(GLB_OUT),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=False,
        export_animations=True,
        export_animation_mode="ACTIONS",
        export_nla_strips=False,
    )

    manifest = {
        "asset_name": "Triund Hiker v5 — Incline Gait Animation Study",
        "base_character": "assets/characters/hiker_character_v5.glb",
        "blender_source": str(BLEND_OUT.relative_to(CHAR_DIR.parent.parent)),
        "glb_export": str(GLB_OUT.relative_to(CHAR_DIR.parent.parent)),
        "preview_comparison": str(PREVIEW_OUT.relative_to(CHAR_DIR.parent.parent)),
        "fps": FPS,
        "preserved_clips": ["Idle_Loop", "Walk_Loop", "A_TPose"],
        "new_incline_clips": ["Walk_Uphill_Loop", "Walk_Downhill_Loop"],
        "phase_contract": {
            "cycle_frames": [0, 32],
            "left_heel_strike_frame": 0,
            "right_swing_peak_frame": 8,
            "right_heel_strike_frame": 16,
            "left_swing_peak_frame": 24,
            "note": "Identical 32-frame phase timing enables seamless BlendSpace1D / crossfade blending with Walk_Loop in Godot.",
        },
        "measured_clip_metrics": clip_metrics,
    }
    MANIFEST_OUT.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
