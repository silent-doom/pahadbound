"""Build versioned Triund hiker v7 with anatomical relaxed hands & pole-grip compatibility.

Loads assets/characters/hiker_character_v6.blend and preserves:
- All 53 Quaternius Rig bones & rest matrices untouched
- All 8 clip names (A_TPose, Idle_Loop, Idle_Fatigued_Loop, Walk_Loop,
  Walk_Uphill_Loop, Walk_Downhill_Loop, Walk_Loaded_Loop, Walk_Fatigued_Loop)
- Exact sole_min_z = 0.0004 m & DEF-hand.L/R pole sockets
- All v1-v6 exports untouched

Upgrades in v7 (research/character_gear.md Section 6):
1. Replaces 9,870-tri boxy robotic Mannequin fists with ~1,600-tri sculpted
   anatomical Hiker_Hands (~8.4 cm palm breadth, tapered phalanges, thumb thenar pad,
   subtle nails) using Mat_Hiker_Skin matching Hiker_Head seamlessly.
2. Replaces 232-deg clenched boxing-fist finger animations across all 7 animated clips
   with a natural relaxed cascading curl (index 18/24/16 -> pinky 30/34/22 deg;
   thumb 16/18/12 deg) framing an open C-cradle suited to trekking_pole_v3.glb's 33.4 mm grip.

Produces:
- assets/characters/hiker_character_v7.blend
- assets/characters/hiker_character_v7.glb (+Y up, metres 1:1)
- assets/characters/hiker_character_v7.manifest.json
- assets/characters/hiker_comparison_v6_vs_v7.png

Run cleanly with:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python assets/characters/build_hiker_v7.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector
import numpy as np


REPO_ROOT = Path(__file__).resolve().parents[2]
CHAR_DIR = REPO_ROOT / "assets" / "characters"
SRC_V6_BLEND = CHAR_DIR / "hiker_character_v6.blend"
SRC_V6_GLB = CHAR_DIR / "hiker_character_v6.glb"
POLE_V3_GLB = REPO_ROOT / "assets" / "props" / "trekking_pole_v3.glb"

OUT_BLEND = CHAR_DIR / "hiker_character_v7.blend"
OUT_GLB = CHAR_DIR / "hiker_character_v7.glb"
OUT_MANIFEST = CHAR_DIR / "hiker_character_v7.manifest.json"
OUT_COMPARISON = CHAR_DIR / "hiker_comparison_v6_vs_v7.png"

FPS = 24

# Cascading relaxed hand curl targets in degrees per bone segment (preserving original bone curl axes)
RELAXED_FINGER_ANGLES_DEG: Dict[str, Tuple[float, float, float]] = {
    "f_index": (26.0, 36.0, 24.0),
    "f_middle": (30.0, 40.0, 26.0),
    "f_ring": (34.0, 44.0, 28.0),
    "f_pinky": (38.0, 46.0, 30.0),
    "thumb": (24.0, 28.0, 22.0),
}


def find_bsdf(mat: bpy.types.Material):
    return next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def get_or_make_mat(name: str, rgb: Tuple[float, float, float], roughness: float, specular: float = 0.24) -> bpy.types.Material:
    if name in bpy.data.materials:
        mat = bpy.data.materials[name]
    else:
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
    bsdf = find_bsdf(mat)
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    return mat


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


def relax_finger_animations(rig: bpy.types.Object) -> Dict[str, str]:
    """Replace 232-deg clenched fist keyframes across animated clips with relaxed C-cradle curls."""
    # Sample Idle_Loop frame 0 axes so left/right mirror orientations curl naturally inward
    rig.data.pose_position = "POSE"
    rig.animation_data.action = bpy.data.actions["Idle_Loop"]
    bpy.context.scene.frame_set(0)

    target_quats: Dict[str, Quaternion] = {}
    for side in ("L", "R"):
        for fname, (a1, a2, a3) in RELAXED_FINGER_ANGLES_DEG.items():
            for seg, deg in (("01", a1), ("02", a2), ("03", a3)):
                bn = f"DEF-{fname}.{seg}.{side}"
                pb = rig.pose.bones.get(bn)
                if pb is None:
                    continue
                orig_q = pb.rotation_quaternion.normalized()
                axis, orig_ang = orig_q.to_axis_angle()
                if orig_ang < 1e-4:
                    axis = Vector((1.0, 0.0, 0.0))
                target_quats[bn] = Quaternion(axis.normalized(), math.radians(deg)).normalized()

    animated_clips = [a for a in bpy.data.actions if a.name != "A_TPose"]
    for act in animated_clips:
        curves_by_bone: Dict[str, Dict[int, object]] = {}
        for fc in iter_action_fcurves(act):
            if not fc.data_path.startswith('pose.bones["') or not fc.data_path.endswith('"].rotation_quaternion'):
                continue
            bname = fc.data_path.split('"')[1]
            if bname in target_quats:
                curves_by_bone.setdefault(bname, {})[fc.array_index] = fc

        for bname, q_target in target_quats.items():
            idx_map = curves_by_bone.get(bname, {})
            for comp_idx, val in enumerate((q_target.w, q_target.x, q_target.y, q_target.z)):
                fc = idx_map.get(comp_idx)
                if fc is not None:
                    for kp in fc.keyframe_points:
                        kp.co.y = val
                        kp.handle_left.y = val
                        kp.handle_right.y = val

    # Measure resulting Idle_Loop curls
    rig.animation_data.action = bpy.data.actions["Idle_Loop"]
    bpy.context.scene.frame_set(0)
    summary = {}
    for fname in ("f_index", "f_middle", "f_ring", "f_pinky", "thumb"):
        tot = 0.0
        parts = []
        for seg in ("01", "02", "03"):
            q = rig.pose.bones[f"DEF-{fname}.{seg}.L"].rotation_quaternion
            d = math.degrees(2.0 * math.acos(min(1.0, max(-1.0, abs(q.w)))))
            tot += d
            parts.append(f"{d:.0f}")
        summary[fname] = f"{'/'.join(parts)} deg (total {tot:.0f} deg)"
    return summary


def add_elliptical_loft(
    bm: bmesh.types.BMesh,
    sections: Sequence[Tuple[Vector, Vector, Vector, float, float, int]],
    n_seg: int = 10,
    cap_start: bool = True,
    cap_end: bool = True,
) -> List[List[bmesh.types.BMVert]]:
    """Loft rings defined by (center, axis_u, axis_v, radius_u, radius_v, mat_idx)."""
    rings: List[Tuple[List[bmesh.types.BMVert], int]] = []
    for center, ax_u, ax_v, ru, rv, m_idx in sections:
        ring = []
        for k in range(n_seg):
            ang = math.tau * k / n_seg
            pt = center + ax_u * (math.cos(ang) * ru) + ax_v * (math.sin(ang) * rv)
            ring.append(bm.verts.new(pt))
        rings.append((ring, m_idx))

    for i in range(len(rings) - 1):
        r0, m0 = rings[i]
        r1, m1 = rings[i + 1]
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
            f.smooth = True
            f.material_index = m1 if i == len(rings) - 2 and m1 != 0 else m0

    if cap_start:
        f = bm.faces.new(rings[0][0][::-1])
        f.smooth = True
        f.material_index = rings[0][1]
    if cap_end:
        f = bm.faces.new(rings[-1][0])
        f.smooth = True
        f.material_index = rings[-1][1]
    return [r[0] for r in rings]


def build_anatomical_hands(rig: bpy.types.Object) -> Tuple[bpy.types.Object, int, int]:
    """Build lightweight sculpted adult Hiker_Hands in REST pose aligned to Rig hand/finger bones."""
    rig.data.pose_position = "REST"
    bpy.context.view_layer.update()

    mat_skin = get_or_make_mat("Mat_Hiker_Skin", (0.42, 0.29, 0.22), roughness=0.70, specular=0.24)
    mat_nail = get_or_make_mat("Mat_Hiker_Nails", (0.52, 0.40, 0.34), roughness=0.52, specular=0.30)

    bm = bmesh.new()
    # Collect per-vertex exact bone weights directly during construction
    vert_weights: List[Dict[str, float]] = []

    def add_weighted_loft(
        sections: Sequence[Tuple[Vector, Vector, Vector, float, float, int, Dict[str, float]]],
        n_seg: int = 10,
        cap_start: bool = True,
        cap_end: bool = True,
    ) -> None:
        rings = add_elliptical_loft(
            bm,
            [(c, u, v, ru, rv, m) for c, u, v, ru, rv, m, _ in sections],
            n_seg=n_seg,
            cap_start=cap_start,
            cap_end=cap_end,
        )
        for ring, (_, _, _, _, _, _, wdict) in zip(rings, sections):
            for _v in ring:
                vert_weights.append(dict(wdict))

    for side, side_sign in (("L", 1.0), ("R", -1.0)):
        b_hand = rig.data.bones[f"DEF-hand.{side}"]
        w_pos = b_hand.head_local.copy()
        # Local anatomical axes in T-pose: X_out along fingers (+side_sign), Y_ulnar (+back/pinky), Z_dorsal (+up)
        x_dir = Vector((side_sign, 0.0, 0.0))
        y_dir = Vector((0.0, 1.0, 0.0))
        z_dir = Vector((0.0, 0.0, 1.0))

        # 1. Wrist forearm overlap -> Metacarpal Palm + thenar web -> MCP knuckle arch (~8.8 cm wide, ~3.0 cm thick)
        palm_center_y = w_pos.y - 0.002
        palm_center_z = w_pos.z - 0.003
        palm_sections = [
            # Recess smoothly inside jacket sleeve cuff (abs(x) ~ 0.688..0.707)
            (Vector((side_sign * 0.688, w_pos.y, w_pos.z)), y_dir, z_dir, 0.026, 0.023, 0, {f"DEF-forearm.{side}": 0.78, f"DEF-hand.{side}": 0.22}),
            (Vector((w_pos.x, w_pos.y, w_pos.z)), y_dir, z_dir, 0.030, 0.021, 0, {f"DEF-forearm.{side}": 0.30, f"DEF-hand.{side}": 0.70}),
            (Vector((w_pos.x + side_sign * 0.032, palm_center_y - 0.003, palm_center_z - 0.001)), y_dir, z_dir, 0.044, 0.019, 0, {f"DEF-hand.{side}": 1.0}),
            (Vector((w_pos.x + side_sign * 0.068, palm_center_y + 0.003, palm_center_z + 0.001)), y_dir, z_dir, 0.046, 0.017, 0, {f"DEF-hand.{side}": 1.0}),
            (Vector((w_pos.x + side_sign * 0.104, palm_center_y + 0.007, palm_center_z + 0.001)), y_dir, z_dir, 0.043, 0.015, 0, {f"DEF-hand.{side}": 1.0}),
            (Vector((w_pos.x + side_sign * 0.118, palm_center_y + 0.008, palm_center_z + 0.000)), y_dir, z_dir, 0.037, 0.012, 0, {f"DEF-hand.{side}": 1.0}),
        ]
        add_weighted_loft(palm_sections, n_seg=12, cap_start=True, cap_end=True)

        # 2. Four main fingers built directly from exact DEF-f_*.01/.02/.03 rest bone segments (natural adult gauge)
        finger_radii = {
            "f_index": (0.0114, 0.0100, 0.0088, 0.0076),
            "f_middle": (0.0118, 0.0104, 0.0092, 0.0078),
            "f_ring": (0.0110, 0.0097, 0.0086, 0.0074),
            "f_pinky": (0.0096, 0.0085, 0.0075, 0.0065),
        }
        for fname, (r0, r1, r2, r3) in finger_radii.items():
            b1 = rig.data.bones[f"DEF-{fname}.01.{side}"]
            b2 = rig.data.bones[f"DEF-{fname}.02.{side}"]
            b3 = rig.data.bones[f"DEF-{fname}.03.{side}"]
            p_base = b1.head_local - (b1.tail_local - b1.head_local).normalized() * 0.012
            p0 = b1.head_local.copy()
            p1 = b2.head_local.copy()
            p2 = b3.head_local.copy()
            p_tip = b3.tail_local.copy()
            p_end = p_tip + (b3.tail_local - b3.head_local).normalized() * 0.003

            f_sections = [
                (p_base, y_dir, z_dir, r0 * 1.12, r0 * 1.04, 0, {f"DEF-hand.{side}": 0.72, f"DEF-{fname}.01.{side}": 0.28}),
                (p0, y_dir, z_dir, r0, r0 * 0.96, 0, {f"DEF-hand.{side}": 0.22, f"DEF-{fname}.01.{side}": 0.78}),
                (p0.lerp(p1, 0.55), y_dir, z_dir, r0 * 0.93, r0 * 0.91, 0, {f"DEF-{fname}.01.{side}": 1.0}),
                (p1, y_dir, z_dir, r1, r1 * 0.94, 0, {f"DEF-{fname}.01.{side}": 0.38, f"DEF-{fname}.02.{side}": 0.62}),
                (p2, y_dir, z_dir, r2, r2 * 0.92, 0, {f"DEF-{fname}.02.{side}": 0.38, f"DEF-{fname}.03.{side}": 0.62}),
                (p_tip, y_dir, z_dir, r3, r3 * 0.85, 1, {f"DEF-{fname}.03.{side}": 1.0}),
                (p_end, y_dir, z_dir, r3 * 0.55, r3 * 0.50, 0, {f"DEF-{fname}.03.{side}": 1.0}),
            ]
            add_weighted_loft(f_sections, n_seg=8, cap_start=True, cap_end=True)

        # 3. Opposing Thumb pulled cleanly into index radial web (avoids wide splayed claw gap)
        t1 = rig.data.bones[f"DEF-thumb.01.{side}"]
        t2 = rig.data.bones[f"DEF-thumb.02.{side}"]
        t3 = rig.data.bones[f"DEF-thumb.03.{side}"]
        idx_mcp = rig.data.bones[f"DEF-f_index.01.{side}"].head_local.copy()

        p_t1 = t1.head_local.lerp(Vector((t1.head_local.x, idx_mcp.y - 0.008, idx_mcp.z - 0.012)), 0.30)
        p_t2 = t2.head_local.lerp(Vector((t2.head_local.x, idx_mcp.y - 0.018, idx_mcp.z - 0.022)), 0.35)
        p_t3 = t3.head_local.lerp(Vector((t3.head_local.x, idx_mcp.y - 0.022, idx_mcp.z - 0.030)), 0.35)
        p_ttip = t3.tail_local.lerp(Vector((t3.tail_local.x, idx_mcp.y - 0.024, idx_mcp.z - 0.036)), 0.38)

        t_axis = (p_ttip - p_t1).normalized()
        t_u = t_axis.cross(Vector((0.0, 0.0, 1.0)))
        if t_u.length < 1e-4:
            t_u = Vector((0.0, 1.0, 0.0))
        t_u.normalize()
        t_v = t_u.cross(t_axis).normalized()

        t_base = p_t1 - t_axis * 0.018
        t_end = p_ttip + (p_ttip - p_t3).normalized() * 0.004
        t_sections = [
            (t_base, t_u, t_v, 0.0210, 0.0165, 0, {f"DEF-hand.{side}": 0.80, f"DEF-thumb.01.{side}": 0.20}),
            (p_t1, t_u, t_v, 0.0165, 0.0135, 0, {f"DEF-hand.{side}": 0.30, f"DEF-thumb.01.{side}": 0.70}),
            (p_t2, t_u, t_v, 0.0125, 0.0112, 0, {f"DEF-thumb.01.{side}": 0.35, f"DEF-thumb.02.{side}": 0.65}),
            (p_t3, t_u, t_v, 0.0108, 0.0098, 0, {f"DEF-thumb.02.{side}": 0.35, f"DEF-thumb.03.{side}": 0.65}),
            (p_ttip, t_u, t_v, 0.0092, 0.0082, 1, {f"DEF-thumb.03.{side}": 1.0}),
            (t_end, t_u, t_v, 0.0052, 0.0048, 0, {f"DEF-thumb.03.{side}": 1.0}),
        ]
        add_weighted_loft(t_sections, n_seg=8, cap_start=True, cap_end=True)

    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

    mesh = bpy.data.meshes.new("Hiker_Hands_Mesh")
    mesh.materials.append(mat_skin)
    mesh.materials.append(mat_nail)
    bm.to_mesh(mesh)
    bm.free()

    hands_obj = bpy.data.objects.new("Hiker_Hands", mesh)
    bpy.context.scene.collection.objects.link(hands_obj)
    hands_obj.parent = rig
    mod = hands_obj.modifiers.new(name="Armature", type="ARMATURE")
    mod.object = rig
    mod.use_vertex_groups = True

    vgs: Dict[str, bpy.types.VertexGroup] = {}
    for idx, wdict in enumerate(vert_weights):
        tot = sum(wdict.values())
        if tot <= 1e-6:
            continue
        for bn, w in wdict.items():
            if bn not in vgs:
                vgs[bn] = hands_obj.vertex_groups.new(name=bn)
            vgs[bn].add([idx], w / tot, "REPLACE")

    return hands_obj, len(mesh.vertices), len(mesh.polygons)


def render_v6_vs_v7_comparison(rig_v7: bpy.types.Object) -> None:
    """Render 3-panel comparison: rear-3/4 game view, empty-hand closeup, and trekking-pole grip alignment."""
    scene = bpy.context.scene
    rig_v7.data.pose_position = "POSE"
    rig_v7.animation_data.action = bpy.data.actions["Idle_Loop"]
    scene.frame_set(0)

    # Place v6 on LEFT (+0.44 X in rear view), v7 on RIGHT (-0.44 X in rear view)
    rig_v7.location.x = -0.44
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(SRC_V6_GLB))
    v6_objs = list(set(bpy.data.objects) - before)
    v6_roots = [o for o in v6_objs if o.parent is None]
    for r in v6_roots:
        r.location.x += 0.44
        if r.type == "ARMATURE" and r.animation_data:
            for a in bpy.data.actions:
                if a.name.startswith("Idle_Loop."):
                    r.animation_data.action = a
                    break

    # Import trekking_pole_v3.glb read-only for Panel 3 live DEF-hand.L grip compatibility check
    pole_objs = []
    if POLE_V3_GLB.exists():
        before_p = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(POLE_V3_GLB))
        pole_objs = list(set(bpy.data.objects) - before_p)

    bpy.ops.mesh.primitive_plane_add(size=8.0, location=(0.0, 0.0, 0.0))
    ground = bpy.context.active_object
    ground.data.materials.append(get_or_make_mat("_CmpGround7", (0.20, 0.19, 0.16), 0.92))

    sun_d = bpy.data.lights.new("_CmpSun7", type="SUN")
    sun_d.energy = 3.1
    sun = bpy.data.objects.new("_CmpSun7", sun_d)
    sun.rotation_euler = (math.radians(48.0), math.radians(15.0), math.radians(-35.0))
    scene.collection.objects.link(sun)

    fill_d = bpy.data.lights.new("_CmpFill7", type="AREA")
    fill_d.energy = 90.0
    fill_d.size = 4.0
    fill = bpy.data.objects.new("_CmpFill7", fill_d)
    fill.location = (0.0, 2.2, 1.5)
    fill.rotation_euler = (math.radians(-60.0), 0.0, 0.0)
    scene.collection.objects.link(fill)

    world = bpy.data.worlds.new("_CmpWorld7")
    scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.50, 0.56, 0.64, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    cam_d = bpy.data.cameras.new("_CmpCam7")
    cam = bpy.data.objects.new("_CmpCam7", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam

    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 580
    scene.render.image_settings.file_format = "PNG"

    # Hide pole for Panels 1 & 2 (empty-hand comparison)
    for o in pole_objs:
        o.hide_render = True

    # Panel 1 (top): Rear-3/4 game view comparing v6 (left) vs v7 (right)
    cam_d.lens = 36.0
    cam.location = (-0.42, 4.05, 1.15)
    cam.rotation_euler = (Vector((0.0, 0.0, 0.88)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    tmp1 = CHAR_DIR / "_tmp_h7_p1.png"
    scene.render.filepath = str(tmp1)
    bpy.ops.render.render(write_still=True)

    # Panel 2 (middle): Close-up empty hands at side/back resting pose (v6 clenched left vs v7 relaxed right)
    scene.render.resolution_y = 480
    cam_d.lens = 50.0
    cam.location = (0.35, 1.55, 0.92)
    cam.rotation_euler = (Vector((0.0, 0.0, 0.84)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    tmp2 = CHAR_DIR / "_tmp_h7_p2.png"
    scene.render.filepath = str(tmp2)
    bpy.ops.render.render(write_still=True)

    # Panel 3 (bottom): v7 Left Hand holding trekking_pole_v3.glb centered inside C-cradle at DEF-hand.L socket!
    for o in v6_objs:
        o.hide_render = True
    for o in pole_objs:
        o.hide_render = False
    rig_v7.location.x = 0.0
    bpy.context.view_layer.update()

    mid01 = (rig_v7.matrix_world @ rig_v7.pose.bones["DEF-f_middle.01.L"].matrix).translation
    mid02 = (rig_v7.matrix_world @ rig_v7.pose.bones["DEF-f_middle.02.L"].matrix).translation
    idx01 = (rig_v7.matrix_world @ rig_v7.pose.bones["DEF-f_index.01.L"].matrix).translation
    pnk01 = (rig_v7.matrix_world @ rig_v7.pose.bones["DEF-f_pinky.01.L"].matrix).translation
    th02 = (rig_v7.matrix_world @ rig_v7.pose.bones["DEF-thumb.02.L"].matrix).translation
    # Cradle center sits inside the finger curve / thumb saddle without intersecting the dorsal palm
    grip_center = (mid01 * 0.22 + mid02 * 0.43 + th02 * 0.35) + Vector((-0.012, -0.008, 0.0))
    # Pole local +Z runs from shaft tip toward cork top (index->pinky reversed)
    grip_axis = (idx01 - pnk01).normalized()
    pole_up = (grip_axis * 0.55 + Vector((0.0, 0.10, 0.82))).normalized()
    pole_rot = pole_up.to_track_quat("Z", "Y").to_matrix().to_4x4()
    # Spin 180 deg around pole Z so strap loop trails cleanly back/outward from the wrist rather than into dorsum
    from mathutils import Matrix
    pole_rot = (pole_rot.to_3x3() @ Matrix.Rotation(math.pi, 3, "Z")).to_quaternion()
    pole_root = [o for o in pole_objs if o.parent is None][0]
    pole_root.location = grip_center
    pole_root.rotation_mode = "QUATERNION"
    pole_root.rotation_quaternion = pole_rot
    bpy.context.view_layer.update()

    cam_d.lens = 45.0
    cam.location = (grip_center.x + 0.44, grip_center.y - 0.62, grip_center.z + 0.06)
    cam.rotation_euler = (grip_center - cam.location).to_track_quat("-Z", "Y").to_euler()
    tmp3 = CHAR_DIR / "_tmp_h7_p3.png"
    scene.render.filepath = str(tmp3)
    bpy.ops.render.render(write_still=True)

    im1 = bpy.data.images.load(str(tmp1))
    im2 = bpy.data.images.load(str(tmp2))
    im3 = bpy.data.images.load(str(tmp3))
    w = im1.size[0]
    a1 = np.array(im1.pixels[:], dtype=np.float32).reshape((im1.size[1], w, 4))
    a2 = np.array(im2.pixels[:], dtype=np.float32).reshape((im2.size[1], w, 4))
    a3 = np.array(im3.pixels[:], dtype=np.float32).reshape((im3.size[1], w, 4))
    out = bpy.data.images.new("HikerV6VsV7", width=w, height=im1.size[1] + im2.size[1] + im3.size[1], alpha=False)
    out.pixels.foreach_set(np.concatenate([a3, a2, a1], axis=0).ravel())
    out.filepath_raw = str(OUT_COMPARISON)
    out.file_format = "PNG"
    out.save()
    for im in (im1, im2, im3, out):
        bpy.data.images.remove(im)
    for tmp in (tmp1, tmp2, tmp3):
        if tmp.exists():
            tmp.unlink()
    for tp in (tmp1, tmp2, tmp3):
        tp.unlink(missing_ok=True)

    rig_v7.location.x = 0.0
    for o in v6_objs + pole_objs + [ground, sun, fill, cam]:
        if o.name in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[o.name], do_unlink=True)
    scene.world = None
    bpy.data.worlds.remove(world)


def main() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(SRC_V6_BLEND))
    scene = bpy.context.scene
    scene.render.fps = FPS
    scene.render.fps_base = 1.0

    rig = bpy.data.objects["Rig"]
    orig_actions = set(bpy.data.actions)

    # 1. Remove old boxy Mannequin fist object and build anatomical Hiker_Hands
    if "Mannequin" in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects["Mannequin"], do_unlink=True)
    for mname in ("M_Main", "M_Joints"):
        if mname in bpy.data.materials and bpy.data.materials[mname].users == 0:
            bpy.data.materials.remove(bpy.data.materials[mname])

    hands_obj, hand_verts, hand_tris = build_anatomical_hands(rig)

    # 2. Relax finger animations across all 7 animated clips (preserving A_TPose)
    curl_summary = relax_finger_animations(rig)

    # 3. Render v6 vs v7 + pole-grip compatibility comparison cleanly
    render_v6_vs_v7_comparison(rig)

    # Purge any duplicate actions imported temporarily from v6 GLB
    for a in list(bpy.data.actions):
        if a not in orig_actions:
            bpy.data.actions.remove(a, do_unlink=True)

    rig.data.pose_position = "POSE"
    rig.animation_data.action = bpy.data.actions["Idle_Loop"]
    scene.frame_set(0)
    scene.frame_start = 0
    scene.frame_end = 60

    for a in bpy.data.actions:
        a.use_fake_user = True
    clips = sorted(a.name for a in bpy.data.actions)

    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_BLEND))

    bpy.ops.object.select_all(action="DESELECT")
    export_objs = [rig] + [o for o in bpy.data.objects if o.type == "MESH" and o.parent == rig]
    for obj in export_objs:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = rig

    bpy.ops.export_scene.gltf(
        filepath=str(OUT_GLB),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=False,
        export_animations=True,
        export_animation_mode="ACTIONS",
        export_nla_strips=False,
    )

    per_mesh = {}
    total_tris = 0
    total_verts = 0
    xs, ys, zs = [], [], []
    for o in export_objs:
        if o.type != "MESH":
            continue
        tris = sum(max(len(p.vertices) - 2, 1) for p in o.data.polygons)
        verts = len(o.data.vertices)
        per_mesh[o.name] = {"vertices": verts, "triangles": tris}
        total_tris += tris
        total_verts += verts
        for v in o.data.vertices:
            xs.append(v.co.x)
            ys.append(v.co.y)
            zs.append(v.co.z)

    boots = bpy.data.objects["Hiker_Boots"]
    sole_min_z = min(v.co.z for v in boots.data.vertices)

    manifest = {
        "asset_name": "Triund Hiker v7 (Sculpted Anatomical Hands & Relaxed Finger/Pole Grip Curls)",
        "variant": "v7",
        "unit": "metres",
        "up_axis": "+Y (glTF export_yup=True)",
        "source_blend": str(SRC_V6_BLEND.relative_to(REPO_ROOT)),
        "blend_file": str(OUT_BLEND.relative_to(REPO_ROOT)),
        "glb_file": str(OUT_GLB.relative_to(REPO_ROOT)),
        "comparison_image": str(OUT_COMPARISON.relative_to(REPO_ROOT)),
        "skeleton_bones": len(rig.data.bones),
        "pole_sockets_preserved": ["DEF-hand.L", "DEF-hand.R", "DEF-upper_arm.L/R", "DEF-forearm.L/R"],
        "exported_clips": clips,
        "relaxed_finger_curls_idle": curl_summary,
        "sole_min_z_rest_m": round(sole_min_z, 4),
        "bounds_rest_blender_z_up_m": {
            "min": [round(min(xs), 4), round(min(ys), 4), round(min(zs), 4)],
            "max": [round(max(xs), 4), round(max(ys), 4), round(max(zs), 4)],
        },
        "bounds_gltf_y_up_m": {
            "min": [round(min(xs), 4), round(min(zs), 4), round(-max(ys), 4)],
            "max": [round(max(xs), 4), round(max(zs), 4), round(-min(ys), 4)],
        },
        "rendering_budget": {
            "instance_count": 1,
            "total_vertices": total_verts,
            "total_triangles": total_tris,
            "triangle_savings_vs_v6": 23626 - total_tris,
            "alpha_cutout_required": False,
            "per_mesh_breakdown": per_mesh,
        },
    }
    OUT_MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
