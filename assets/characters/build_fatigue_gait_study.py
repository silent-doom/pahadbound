"""Generate fatigued walking and tired recovery idle animations on hiker v5.

Loads assets/characters/hiker_character_v5_loaded_gait.blend (fallback v5.blend)
preserving Idle_Loop, Walk_Loop, Walk_Uphill_Loop, Walk_Downhill_Loop,
Walk_Loaded_Loop, and A_TPose, and adds:
- Walk_Fatigued_Loop (32 frames @ 24 fps, phase-locked to Walk_Loop)
- Idle_Fatigued_Loop (60 frames @ 24 fps, rhythmic post-effort breathing slump)

Run cleanly with:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python assets/characters/build_fatigue_gait_study.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict, List, Tuple

import bpy
from mathutils import Quaternion, Vector
import numpy as np


CHAR_DIR = Path("/Users/faizanchoudhary/Documents/the_trekking_game/assets/characters")
BLEND_LOADED = CHAR_DIR / "hiker_character_v5_loaded_gait.blend"
BLEND_V5 = CHAR_DIR / "hiker_character_v5.blend"
BLEND_OUT = CHAR_DIR / "hiker_character_v5_fatigued_gait.blend"
GLB_OUT = CHAR_DIR / "hiker_character_v5_fatigued_gait.glb"
MANIFEST_OUT = CHAR_DIR / "hiker_character_v5_fatigued_gait.manifest.json"
PREVIEW_OUT = CHAR_DIR / "hiker_fatigue_gait_comparison.png"

FPS = 24


def rot_x(deg: float) -> Quaternion:
    return Quaternion(Vector((1.0, 0.0, 0.0)), math.radians(deg))


def rot_z(deg: float) -> Quaternion:
    return Quaternion(Vector((0.0, 0.0, 1.0)), math.radians(deg))


def shortest_slerp(q: Quaternion, scale: float) -> Quaternion:
    qn = q.normalized()
    if qn.w < 0.0:
        qn = -qn
    return Quaternion((1.0, 0.0, 0.0, 0.0)).slerp(qn, scale)


def iter_action_fcurves(action) -> List:
    curves = []
    if hasattr(action, "layers") and len(action.layers) > 0:
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    curves.extend(bag.fcurves)
    elif hasattr(action, "fcurves"):
        curves.extend(action.fcurves)
    return curves


def extract_pose_frames(action, frame_end: int) -> Dict[int, Dict[str, Tuple[Vector, Quaternion]]]:
    rig = bpy.data.objects["Rig"]
    scene = bpy.context.scene
    rig.animation_data.action = action
    frames = {}
    for f in range(0, frame_end + 1):
        scene.frame_set(f)
        frames[f] = {
            pb.name: (pb.location.copy(), pb.rotation_quaternion.copy())
            for pb in rig.pose.bones
        }
    return frames


def apply_fatigued_walk_biomechanics(
    phase: float,
    frame_data: Dict[str, Tuple[Vector, Quaternion]],
    mean_arm_rot: Dict[str, Quaternion],
) -> None:
    """Apply restrained trekking fatigue kinematics over Walk_Loop."""
    load_l = max(0.0, math.cos(phase - 0.35))
    load_r = max(0.0, -math.cos(phase - 0.35))
    swing_r = max(0.0, math.sin(phase))
    swing_l = max(0.0, -math.sin(phase))
    double_supp = abs(math.cos(phase))

    # 1. Tired forward trunk slump + heavier double-support COM bob (compensated for knee bend so soles keep ground level)
    hip_loc, hip_rot = frame_data["DEF-hips"]
    hip_loc.y += 0.012 - 0.004 * double_supp
    hip_loc.z += 0.010
    hip_scaled = shortest_slerp(hip_rot, 0.72)
    frame_data["DEF-hips"] = (hip_loc, hip_scaled @ rot_x(2.2))

    for bn, deg in (("DEF-spine.001", 2.2), ("DEF-spine.002", 2.0), ("DEF-spine.003", 1.6)):
        l, r = frame_data[bn]
        r_damped = shortest_slerp(r, 0.70)
        frame_data[bn] = (l, r_damped @ rot_x(deg))

    # Mild downward-gaze head compensation
    for bn, deg in (("DEF-neck", -2.0), ("DEF-head", -1.4)):
        l, r = frame_data[bn]
        frame_data[bn] = (l, r @ rot_x(deg))

    # 2. Shorter stride (-18%), softer knee cushion (+5.5 deg), lower swing lift
    for side, sw, ld in (("L", swing_l, load_l), ("R", swing_r, load_r)):
        tl, tr = frame_data[f"DEF-thigh.{side}"]
        sl, sr = frame_data[f"DEF-shin.{side}"]
        fl, fr = frame_data[f"DEF-foot.{side}"]

        tr_scaled = shortest_slerp(tr, 0.80)
        frame_data[f"DEF-thigh.{side}"] = (tl, tr_scaled @ rot_x(-3.5 - 2.0 * ld))
        frame_data[f"DEF-shin.{side}"] = (sl, sr @ rot_x(4.5 + 4.5 * ld + 1.5 * sw))
        frame_data[f"DEF-foot.{side}"] = (fl, fr @ rot_x(-1.8 - 2.2 * ld))

    # 3. Shoulder droop & reduced arm swing around clip mean hang pose (0.58x cyclic swing)
    for side, sign in (("L", 1.0), ("R", -1.0)):
        shl, shr = frame_data[f"DEF-shoulder.{side}"]
        frame_data[f"DEF-shoulder.{side}"] = (shl, shr @ rot_z(-1.8 * sign))
        ul, ur = frame_data[f"DEF-upper_arm.{side}"]
        qm = mean_arm_rot[f"DEF-upper_arm.{side}"]
        if qm.dot(ur) < 0.0:
            ur = -ur
        ur_damped = qm.slerp(ur, 0.58)
        frame_data[f"DEF-upper_arm.{side}"] = (ul, ur_damped @ rot_z(2.5 * sign))
        fal, far = frame_data[f"DEF-forearm.{side}"]
        frame_data[f"DEF-forearm.{side}"] = (fal, far @ rot_x(-3.0))


def apply_fatigued_idle_biomechanics(
    breath_phase: float,
    frame_data: Dict[str, Tuple[Vector, Quaternion]],
) -> None:
    """Apply tired rest-pause posture + 2 breaths per 2.5 s clip over Idle_Loop."""
    inhale = 0.5 - 0.5 * math.cos(breath_phase)  # 0 -> 1 -> 0 smooth respiratory cycle

    hip_loc, hip_rot = frame_data["DEF-hips"]
    # Keep pelvis height matched to Idle_Loop so soles remain planted flush at Z=0
    frame_data["DEF-hips"] = (hip_loc, hip_rot @ rot_x(1.6))

    # Mild forward slump modulated by subtle chest expansion on inhale
    frame_data["DEF-spine.001"] = (frame_data["DEF-spine.001"][0], frame_data["DEF-spine.001"][1] @ rot_x(2.0 - 0.4 * inhale))
    frame_data["DEF-spine.002"] = (frame_data["DEF-spine.002"][0], frame_data["DEF-spine.002"][1] @ rot_x(2.2 - 1.2 * inhale))
    frame_data["DEF-spine.003"] = (frame_data["DEF-spine.003"][0], frame_data["DEF-spine.003"][1] @ rot_x(1.8 - 1.4 * inhale))

    frame_data["DEF-neck"] = (frame_data["DEF-neck"][0], frame_data["DEF-neck"][1] @ rot_x(-2.4 + 0.8 * inhale))
    frame_data["DEF-head"] = (frame_data["DEF-head"][0], frame_data["DEF-head"][1] @ rot_x(-1.8 + 0.5 * inhale))

    for side, sign in (("L", 1.0), ("R", -1.0)):
        shl, shr = frame_data[f"DEF-shoulder.{side}"]
        frame_data[f"DEF-shoulder.{side}"] = (shl, shr @ rot_z((-2.2 + 1.6 * inhale) * sign))
        ul, ur = frame_data[f"DEF-upper_arm.{side}"]
        frame_data[f"DEF-upper_arm.{side}"] = (ul, ur @ rot_z(2.2 * sign) @ rot_x(1.5))


def build_action_from_frames(
    name: str,
    base_frames: Dict[int, Dict[str, Tuple[Vector, Quaternion]]],
    frame_end: int,
    modifier_fn,
    cycles_per_clip: int,
) -> bpy.types.Action:
    rig = bpy.data.objects["Rig"]
    scene = bpy.context.scene
    if name in bpy.data.actions:
        bpy.data.actions.remove(bpy.data.actions[name])

    act = bpy.data.actions.new(name=name)
    rig.animation_data.action = act
    anim_bones = [pb.name for pb in rig.pose.bones if pb.name in base_frames[0]]

    for f in range(0, frame_end + 1):
        scene.frame_set(f)
        phase = 2.0 * math.pi * cycles_per_clip * (f % frame_end) / frame_end
        frame_data = {bn: (loc.copy(), rot.copy()) for bn, (loc, rot) in base_frames[f].items()}
        modifier_fn(phase, frame_data)
        for bn in anim_bones:
            pb = rig.pose.bones[bn]
            pb.location, pb.rotation_quaternion = frame_data[bn]
            pb.keyframe_insert(data_path="location", frame=f)
            pb.keyframe_insert(data_path="rotation_quaternion", frame=f)

    for fc in iter_action_fcurves(act):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    return act


def measure_clip_metrics(rig_obj, mesh_objs: List, action, frame_end: int) -> Dict[str, object]:
    scene = bpy.context.scene
    rig_obj.animation_data.action = action
    deps = bpy.context.evaluated_depsgraph_get()

    min_zs, hip_zs, trunk_pitches, arm_swings = [], [], [], []
    l_ys, r_ys = [], []

    for f in range(0, frame_end + 1):
        scene.frame_set(f)
        deps.update()
        z_bot = min((o.matrix_world @ v.co).z for o in mesh_objs for v in o.evaluated_get(deps).data.vertices)
        min_zs.append(z_bot)

        hip_pos = rig_obj.matrix_world @ rig_obj.pose.bones["DEF-hips"].head
        sp3_tail = rig_obj.matrix_world @ rig_obj.pose.bones["DEF-spine.003"].tail
        tv = sp3_tail - hip_pos
        trunk_pitches.append(math.degrees(math.atan2(-tv.y, tv.z)))

        fl = rig_obj.matrix_world @ rig_obj.pose.bones["DEF-foot.L"].head
        fr = rig_obj.matrix_world @ rig_obj.pose.bones["DEF-foot.R"].head
        hl = rig_obj.matrix_world @ rig_obj.pose.bones["DEF-hand.L"].head
        hip_zs.append(hip_pos.z)
        l_ys.append(fl.y)
        r_ys.append(fr.y)
        arm_swings.append(hl.y)

    stride = (max(l_ys) - min(l_ys)) + (max(r_ys) - min(r_ys))
    return {
        "action_name": action.name,
        "frames": [0, frame_end],
        "duration_s": round(frame_end / FPS, 4),
        "mean_trunk_forward_pitch_deg": round(sum(trunk_pitches) / len(trunk_pitches), 2),
        "hip_height_range_m": [round(min(hip_zs), 3), round(max(hip_zs), 3)],
        "sole_min_z_range_m": [round(min(min_zs), 4), round(max(min_zs), 4)],
        "nominal_stride_length_m": round(stride, 4),
        "nominal_speed_mps": round(stride / (frame_end / FPS), 4),
        "left_hand_y_sweep_m": round(max(arm_swings) - min(arm_swings), 4),
    }


def render_comparison_strip(rig_obj) -> None:
    """Render 2 rows (Walk_Loop vs Walk_Fatigued_Loop) x 4 frames (0, 8, 16, 24)."""
    scene = bpy.context.scene
    valid_engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    for candidate in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        if candidate in valid_engines:
            scene.render.engine = candidate
            break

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

    clips = ("Walk_Loop", "Walk_Fatigued_Loop")
    frames = (0, 8, 16, 24)
    grid = np.zeros((h_tile * len(clips), w_tile * len(frames), 4), dtype=np.float32)

    for row_idx, clip_name in enumerate(clips):
        rig_obj.animation_data.action = bpy.data.actions[clip_name]
        buf_row = (len(clips) - 1) - row_idx
        for col_idx, f in enumerate(frames):
            scene.frame_set(f)
            tp = CHAR_DIR / f"_tmp_fat_{clip_name}_{f}.png"
            scene.render.filepath = str(tp)
            bpy.ops.render.render(write_still=True)
            im = bpy.data.images.load(str(tp))
            arr = np.array(im.pixels[:], dtype=np.float32).reshape(h_tile, w_tile, 4)
            grid[buf_row * h_tile : (buf_row + 1) * h_tile, col_idx * w_tile : (col_idx + 1) * w_tile, :] = arr
            bpy.data.images.remove(im)
            tp.unlink(missing_ok=True)

    out_img = bpy.data.images.new("_TmpFatigueGrid", width=w_tile * len(frames), height=h_tile * len(clips), alpha=False)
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
    src_blend = BLEND_LOADED if BLEND_LOADED.exists() else BLEND_V5
    bpy.ops.wm.open_mainfile(filepath=str(src_blend))
    scene = bpy.context.scene
    scene.render.fps = FPS
    scene.render.fps_base = 1.0

    rig = bpy.data.objects["Rig"]
    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH" and o.parent == rig and o.name != "Hiker_Backpack"]

    walk_frames = extract_pose_frames(bpy.data.actions["Walk_Loop"], 32)
    idle_frames = extract_pose_frames(bpy.data.actions["Idle_Loop"], 60)

    mean_arm_rot = {}
    for bn in ("DEF-upper_arm.L", "DEF-upper_arm.R"):
        q_acc = Vector((0.0, 0.0, 0.0, 0.0))
        q_ref = walk_frames[0][bn][1]
        for f in range(32):
            qf = walk_frames[f][bn][1]
            if qf.dot(q_ref) < 0.0:
                qf = -qf
            q_acc += Vector((qf.w, qf.x, qf.y, qf.z))
        mean_arm_rot[bn] = Quaternion(q_acc).normalized()

    fatigued_walk = build_action_from_frames(
        "Walk_Fatigued_Loop",
        walk_frames,
        32,
        lambda ph, fd: apply_fatigued_walk_biomechanics(ph, fd, mean_arm_rot),
        cycles_per_clip=1,
    )
    fatigued_idle = build_action_from_frames(
        "Idle_Fatigued_Loop", idle_frames, 60, apply_fatigued_idle_biomechanics, cycles_per_clip=2
    )
    fatigued_walk.use_fake_user = True
    fatigued_idle.use_fake_user = True

    for a in bpy.data.actions:
        a.use_fake_user = True
    all_clip_names = [a.name for a in bpy.data.actions]

    clip_metrics = {
        "Walk_Loop": measure_clip_metrics(rig, mesh_objs, bpy.data.actions["Walk_Loop"], 32),
        "Walk_Fatigued_Loop": measure_clip_metrics(rig, mesh_objs, fatigued_walk, 32),
        "Idle_Loop": measure_clip_metrics(rig, mesh_objs, bpy.data.actions["Idle_Loop"], 60),
        "Idle_Fatigued_Loop": measure_clip_metrics(rig, mesh_objs, fatigued_idle, 60),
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
        "asset_name": "Triund Hiker v5 - Fatigued Gait & Exhaustion Idle Study",
        "source_blend": str(src_blend.relative_to(CHAR_DIR.parent.parent)),
        "blender_source": str(BLEND_OUT.relative_to(CHAR_DIR.parent.parent)),
        "glb_export": str(GLB_OUT.relative_to(CHAR_DIR.parent.parent)),
        "preview_comparison": str(PREVIEW_OUT.relative_to(CHAR_DIR.parent.parent)),
        "fps": FPS,
        "exported_clips": sorted(all_clip_names),
        "new_clips": ["Walk_Fatigued_Loop", "Idle_Fatigued_Loop"],
        "measured_clip_metrics": clip_metrics,
    }
    MANIFEST_OUT.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
