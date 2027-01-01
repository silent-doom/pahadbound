#!/usr/bin/env python3
"""Build the 1.75 m trekking character with modest backpack, save .blend, export GLB, and render previews.

Source rig & locomotion: Quaternius Universal Animation Library (CC0 1.0),
stored at assets/characters/source/AnimationLibrary_Godot_Standard.gltf.

Run from repo root:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python assets/characters/build_hiker_character.py
"""

import argparse
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

CHAR_DIR = Path("/Users/faizanchoudhary/Documents/the_trekking_game/assets/characters")
SRC_GLTF = CHAR_DIR / "source" / "AnimationLibrary_Godot_Standard.gltf"
SRC_MH_OBJ = CHAR_DIR / "source" / "mpfb2_base_hm08.obj"
SRC_MH_EYES = CHAR_DIR / "source" / "mh_eyes_lowpoly.obj"
BLEND_OUT = CHAR_DIR / "hiker_character.blend"
GLB_OUT = CHAR_DIR / "hiker_character.glb"
MANIFEST_OUT = CHAR_DIR / "hiker_character.manifest.json"
PREVIEW_ANGLES_OUT = CHAR_DIR / "hiker_preview_angles.png"
PREVIEW_WALK_OUT = CHAR_DIR / "hiker_walk_cycle_strip.png"

TARGET_HEIGHT_M = 1.75
KEEP_ACTIONS = ("Idle_Loop", "Walk_Loop", "A_TPose")


def get_output_paths(variant: str) -> dict:
    suffix = "" if variant == "v1" else f"_{variant}"
    return {
        "blend": CHAR_DIR / f"hiker_character{suffix}.blend",
        "glb": CHAR_DIR / f"hiker_character{suffix}.glb",
        "manifest": CHAR_DIR / f"hiker_character{suffix}.manifest.json",
        "preview_angles": CHAR_DIR / f"hiker_preview_angles{suffix}.png",
        "preview_walk": CHAR_DIR / f"hiker_walk_cycle_strip{suffix}.png",
        "review_views": CHAR_DIR / f"hiker_review_views{suffix}.png",
    }


def clear_scene() -> None:
    scene = bpy.context.scene
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(scene.collection.children):
        scene.collection.children.unlink(col)
    for col in list(bpy.data.collections):
        if col.users == 0:
            bpy.data.collections.remove(col)
    for block_coll in (
        bpy.data.meshes,
        bpy.data.armatures,
        bpy.data.materials,
        bpy.data.actions,
        bpy.data.lights,
        bpy.data.cameras,
        bpy.data.worlds,
    ):
        for block in list(block_coll):
            if block.users == 0:
                block_coll.remove(block)


def find_bsdf(mat):
    return next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def scale_action_locations(action, factor: float) -> None:
    """Scale bone location F-curves uniformly so baked animations match scaled rest bones."""
    if hasattr(action, "layers") and len(action.layers) > 0:
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        if fc.data_path.endswith(".location"):
                            for kp in fc.keyframe_points:
                                kp.co.y *= factor
                                kp.handle_left.y *= factor
                                kp.handle_right.y *= factor
    elif hasattr(action, "fcurves"):
        for fc in action.fcurves:
            if fc.data_path.endswith(".location"):
                for kp in fc.keyframe_points:
                    kp.co.y *= factor
                    kp.handle_left.y *= factor
                    kp.handle_right.y *= factor


def make_material(name: str, base_color: tuple, roughness: float = 0.85):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = find_bsdf(mat)
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.25
    return mat


def add_rounded_box(bm, center: Vector, size: Vector, tilt_x_rad: float = 0.0, mat_index: int = 0) -> None:
    """Create a slightly tapered/beveled pack section in an isolated bmesh and append to bm."""
    part = bmesh.new()
    bmesh.ops.create_cube(part, size=1.0)
    bmesh.ops.bevel(part, geom=list(part.edges), offset=0.14, segments=2, affect="EDGES")
    rot = Matrix.Rotation(tilt_x_rad, 4, "X")
    for v in part.verts:
        p = v.co.copy()
        taper = 0.92 if p.z > 0.1 else 1.02
        p.x *= size.x * taper
        p.y *= size.y
        p.z *= size.z
        v.co = (rot @ p) + center
    for f in part.faces:
        f.material_index = mat_index
        f.smooth = True
    tmp_mesh = bpy.data.meshes.new("_tmp_pack_part")
    part.to_mesh(tmp_mesh)
    part.free()
    bm.from_mesh(tmp_mesh)
    bpy.data.meshes.remove(tmp_mesh)


def add_strap_ribbon(bm, points: list, width: float, thickness: float, mat_index: int = 1) -> None:
    """Build a solid curved strap along 3D centerline points."""
    rings = []
    n = len(points)
    for i, p in enumerate(points):
        p_prev = points[max(0, i - 1)]
        p_next = points[min(n - 1, i + 1)]
        tangent = (p_next - p_prev).normalized()
        # Approximate outward normal using horizontal/radial direction from torso center
        outward = Vector((p.x * 0.6, p.y, (p.z - 1.25) * 0.4))
        if outward.length < 1e-4:
            outward = Vector((0.0, 1.0, 0.0))
        outward.normalize()
        side = tangent.cross(outward)
        if side.length < 1e-4:
            side = Vector((1.0, 0.0, 0.0))
        side.normalize()
        normal = side.cross(tangent).normalized()

        hw = width * 0.5
        ht = thickness * 0.5
        c0 = p - side * hw - normal * ht
        c1 = p + side * hw - normal * ht
        c2 = p + side * hw + normal * ht
        c3 = p - side * hw + normal * ht
        rings.append([bm.verts.new(c0), bm.verts.new(c1), bm.verts.new(c2), bm.verts.new(c3)])

    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(4):
            kn = (k + 1) % 4
            f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
            f.material_index = mat_index
            f.smooth = True
    # End caps
    for cap in (rings[0][::-1], rings[-1]):
        f = bm.faces.new(cap)
        f.material_index = mat_index


def add_tapered_prism(bm, center: Vector, top_size: Vector, bot_size: Vector, height: float, tilt_x_rad: float = 0.0, mat_index: int = 0) -> None:
    """Create a beveled tapered pack shell or pocket with rounded corners."""
    part = bmesh.new()
    bmesh.ops.create_cube(part, size=1.0)
    bmesh.ops.bevel(part, geom=list(part.edges), offset=0.16, segments=2, affect="EDGES")
    rot = Matrix.Rotation(tilt_x_rad, 4, "X")
    for v in part.verts:
        p = v.co.copy()
        t = max(0.0, min(1.0, p.z + 0.5))
        sx = bot_size.x * (1.0 - t) + top_size.x * t
        sy = bot_size.y * (1.0 - t) + top_size.y * t
        p.x *= sx
        p.y *= sy
        p.z *= height
        v.co = (rot @ p) + center
    for f in part.faces:
        f.material_index = mat_index
        f.smooth = True
    tmp_mesh = bpy.data.meshes.new("_tmp_prism_part")
    part.to_mesh(tmp_mesh)
    part.free()
    bm.from_mesh(tmp_mesh)
    bpy.data.meshes.remove(tmp_mesh)


def create_modest_backpack(rig_obj, scale_factor: float, variant: str = "v1"):
    """Create a ~28 L trekking daypack sized to the 1.75 m character and skinned to spine bones."""
    mat_pack = make_material("Mat_Backpack_Fabric", (0.14, 0.19, 0.13), roughness=0.86)
    mat_trim = make_material("Mat_Backpack_Straps", (0.045, 0.048, 0.052), roughness=0.78)
    mat_bottle = make_material("Mat_Backpack_Bottle", (0.16, 0.24, 0.30), roughness=0.38)

    bm = bmesh.new()
    s = scale_factor

    if variant == "v5":
        # v5: ergonomic ~28L alpine rucksack flush against jacket spine & iliac crest
        # Contoured spine-hugging main body (curved rear/front taper, Z=0.96..1.38)
        pack_rings = [
            (Vector((0.0, 0.205, 0.960)), 0.122, 0.068, "XY", 0),
            (Vector((0.0, 0.224, 1.050)), 0.134, 0.084, "XY", 0),
            (Vector((0.0, 0.232, 1.180)), 0.132, 0.086, "XY", 0),
            (Vector((0.0, 0.228, 1.300)), 0.125, 0.082, "XY", 0),
            (Vector((0.0, 0.214, 1.375)), 0.115, 0.072, "XY", 0),
        ]
        add_tube_rings(bm, pack_rings, n_seg=16, cap_start=True, cap_end=True)

        # Padded breathable lumbar & shoulder-blade backplate hugging the jacket
        add_rounded_box(
            bm,
            center=Vector((0.0, 0.146, 1.165)),
            size=Vector((0.205, 0.032, 0.365)),
            tilt_x_rad=math.radians(-2.0),
            mat_index=1,
        )
        # Angled overhanging top brain lid with front-back slope
        add_tapered_prism(
            bm,
            center=Vector((0.0, 0.220, 1.402)),
            top_size=Vector((0.228, 0.138, 1.0)),
            bot_size=Vector((0.244, 0.162, 1.0)),
            height=0.074,
            tilt_x_rad=math.radians(8.0),
            mat_index=0,
        )
        # Twin lid compression straps descending over front face
        for sign in (-1.0, 1.0):
            lid_strap = [
                Vector((sign * 0.062, 0.222, 1.438)),
                Vector((sign * 0.062, 0.298, 1.418)),
                Vector((sign * 0.062, 0.312, 1.352)),
                Vector((sign * 0.062, 0.316, 1.275)),
            ]
            add_strap_ribbon(bm, lid_strap, width=0.018, thickness=0.008, mat_index=1)

        # Sculpted front stretch stash pocket
        add_tapered_prism(
            bm,
            center=Vector((0.0, 0.308, 1.140)),
            top_size=Vector((0.182, 0.036, 1.0)),
            bot_size=Vector((0.168, 0.028, 1.0)),
            height=0.225,
            tilt_x_rad=math.radians(-2.0),
            mat_index=1,
        )
        # Contoured side stretch pockets + water bottle tucked into right-side pocket (+X left / -X right)
        for sign in (-1.0, 1.0):
            add_tapered_prism(
                bm,
                center=Vector((sign * 0.138, 0.225, 1.085)),
                top_size=Vector((0.032, 0.092, 1.0)),
                bot_size=Vector((0.026, 0.078, 1.0)),
                height=0.145,
                tilt_x_rad=math.radians(-2.0),
                mat_index=1,
            )
        # Water bottle silhouette nestled into right side pocket (-X)
        bottle_rings = [
            (Vector((-0.148, 0.226, 1.120)), 0.032, 0.032, "XY", 2),
            (Vector((-0.148, 0.226, 1.225)), 0.032, 0.032, "XY", 2),
            (Vector((-0.148, 0.226, 1.242)), 0.021, 0.021, "XY", 1),
            (Vector((-0.148, 0.226, 1.262)), 0.021, 0.021, "XY", 1),
        ]
        add_tube_rings(bm, bottle_rings, n_seg=12, cap_start=True, cap_end=True)

        # Contoured shoulder harness hugging jacket trapezius & chest seamlessly (zero gap)
        for sign in (-1.0, 1.0):
            strap_pts = [
                Vector((sign * 0.072, 0.148, 1.372)),
                Vector((sign * 0.088, 0.118, 1.428)),
                Vector((sign * 0.098, 0.020, 1.448)),
                Vector((sign * 0.100, -0.082, 1.402)),
                Vector((sign * 0.098, -0.137, 1.320)),
                Vector((sign * 0.102, -0.135, 1.230)),
                Vector((sign * 0.134, -0.088, 1.135)),
                Vector((sign * 0.156, 0.015, 1.045)),
                Vector((sign * 0.142, 0.108, 0.992)),
                Vector((sign * 0.118, 0.156, 0.974)),
            ]
            add_strap_ribbon(bm, strap_pts, width=0.044, thickness=0.012, mat_index=1)

            # 45-deg load-lifter strap from top of shoulder strap back to upper pack frame
            lifter_pts = [
                Vector((sign * 0.095, 0.055, 1.438)),
                Vector((sign * 0.086, 0.125, 1.425)),
                Vector((sign * 0.076, 0.185, 1.405)),
            ]
            add_strap_ribbon(bm, lifter_pts, width=0.016, thickness=0.007, mat_index=1)

        # Mid-chest sternum strap + center quick-release buckle block
        sternum_pts = [
            Vector((-0.100, -0.137, 1.275)),
            Vector((-0.050, -0.143, 1.275)),
            Vector((0.0, -0.145, 1.275)),
            Vector((0.050, -0.143, 1.275)),
            Vector((0.100, -0.137, 1.275)),
        ]
        add_strap_ribbon(bm, sternum_pts, width=0.018, thickness=0.008, mat_index=1)
        add_rounded_box(bm, center=Vector((0.0, -0.148, 1.275)), size=Vector((0.026, 0.012, 0.024)), mat_index=1)

        # Padded iliac hip belt (Z = 0.945 m) wrapping flush around hip bones + front buckle
        belt_back_left = [
            Vector((-0.120, 0.130, 0.960)),
            Vector((-0.164, 0.065, 0.952)),
            Vector((-0.164, -0.020, 0.946)),
            Vector((-0.128, -0.092, 0.942)),
        ]
        belt_back_right = [
            Vector((0.120, 0.130, 0.960)),
            Vector((0.164, 0.065, 0.952)),
            Vector((0.164, -0.020, 0.946)),
            Vector((0.128, -0.092, 0.942)),
        ]
        add_strap_ribbon(bm, belt_back_left, width=0.058, thickness=0.015, mat_index=1)
        add_strap_ribbon(bm, belt_back_right, width=0.058, thickness=0.015, mat_index=1)
        belt_front_web = [
            Vector((-0.128, -0.092, 0.942)),
            Vector((-0.065, -0.116, 0.940)),
            Vector((0.0, -0.121, 0.940)),
            Vector((0.065, -0.116, 0.940)),
            Vector((0.128, -0.092, 0.942)),
        ]
        add_strap_ribbon(bm, belt_front_web, width=0.032, thickness=0.012, mat_index=1)
        add_rounded_box(bm, center=Vector((0.0, -0.125, 0.940)), size=Vector((0.044, 0.016, 0.040)), mat_index=1)

    elif variant in ("v2", "v3", "v4"):
        # v2/v3/v4: closer lumbar/scapula hug, cleared chest straps; v3/v4 add +1.5cm jacket thickness offset
        j_off = 0.015 if variant in ("v3", "v4") else 0.0
        add_rounded_box(
            bm,
            center=Vector((0.0, (0.188 + j_off) * s, 1.195 * s)),
            size=Vector((0.255 * s, 0.145 * s, 0.39 * s)),
            tilt_x_rad=math.radians(-3.0),
            mat_index=0,
        )
        add_rounded_box(
            bm,
            center=Vector((0.0, (0.195 + j_off) * s, 1.402 * s)),
            size=Vector((0.245 * s, 0.155 * s, 0.080 * s)),
            tilt_x_rad=math.radians(-2.0),
            mat_index=0,
        )
        add_rounded_box(
            bm,
            center=Vector((0.0, (0.258 + j_off) * s, 1.150 * s)),
            size=Vector((0.185 * s, 0.050 * s, 0.215 * s)),
            tilt_x_rad=math.radians(-3.0),
            mat_index=1,
        )
        for sign in (-1.0, 1.0):
            add_rounded_box(
                bm,
                center=Vector((sign * 0.132 * s, (0.192 + j_off) * s, 1.105 * s)),
                size=Vector((0.036 * s, 0.085 * s, 0.150 * s)),
                tilt_x_rad=math.radians(-3.0),
                mat_index=1,
            )

        # Shoulder straps: cleared over chest & jacket without floating gap
        for sign in (-1.0, 1.0):
            strap_pts = [
                Vector((sign * 0.068 * s, (0.138 + j_off) * s, 1.380 * s)),
                Vector((sign * 0.088 * s, (0.112 + j_off * 0.8) * s, (1.438 + j_off * 1.1) * s)),
                Vector((sign * 0.105 * s, 0.030 * s, (1.466 + j_off * 1.3) * s)),
                Vector((sign * 0.108 * s, (-0.075 - j_off * 1.0) * s, (1.432 + j_off * 1.2) * s)),
                Vector((sign * 0.104 * s, (-0.146 - j_off * 0.65) * s, 1.345 * s)),
                Vector((sign * 0.106 * s, (-0.144 - j_off * 0.65) * s, 1.255 * s)),
                Vector((sign * (0.122 + j_off * 0.7) * s, (-0.095 - j_off * 0.5) * s, 1.165 * s)),
                Vector((sign * (0.130 + j_off * 0.8) * s, 0.010 * s, 1.085 * s)),
                Vector((sign * (0.124 + j_off * 0.7) * s, (0.105 + j_off * 0.7) * s, 1.045 * s)),
                Vector((sign * 0.115 * s, (0.148 + j_off) * s, 1.028 * s)),
            ]
            add_strap_ribbon(bm, strap_pts, width=0.040 * s, thickness=0.012 * s, mat_index=1)

        sternum_pts = [
            Vector((-0.104 * s, (-0.146 - j_off * 0.65) * s, 1.285 * s)),
            Vector((-0.052 * s, (-0.155 - j_off * 0.65) * s, 1.285 * s)),
            Vector((0.0, (-0.158 - j_off * 0.65) * s, 1.285 * s)),
            Vector((0.052 * s, (-0.155 - j_off * 0.65) * s, 1.285 * s)),
            Vector((0.104 * s, (-0.146 - j_off * 0.65) * s, 1.285 * s)),
        ]
        add_strap_ribbon(bm, sternum_pts, width=0.020 * s, thickness=0.009 * s, mat_index=1)

        belt_pts = [
            Vector((-0.115 * s, (0.135 + j_off) * s, 1.012 * s)),
            Vector(((-0.138 - j_off * 0.9) * s, 0.045 * s, 1.008 * s)),
            Vector(((-0.132 - j_off * 0.8) * s, (-0.068 - j_off * 0.8) * s, 1.004 * s)),
            Vector((-0.068 * s, (-0.118 - j_off * 1.0) * s, 1.000 * s)),
            Vector((0.0, (-0.124 - j_off * 1.0) * s, 1.000 * s)),
            Vector((0.068 * s, (-0.118 - j_off * 1.0) * s, 1.000 * s)),
            Vector(((0.132 + j_off * 0.8) * s, (-0.068 - j_off * 0.8) * s, 1.004 * s)),
            Vector(((0.138 + j_off * 0.9) * s, 0.045 * s, 1.008 * s)),
            Vector((0.115 * s, (0.135 + j_off) * s, 1.012 * s)),
        ]
        add_strap_ribbon(bm, belt_pts, width=0.038 * s, thickness=0.012 * s, mat_index=1)
    else:
        # v1 baseline geometry
        add_rounded_box(
            bm,
            center=Vector((0.0, 0.215 * s, 1.195 * s)),
            size=Vector((0.265 * s, 0.145 * s, 0.39 * s)),
            tilt_x_rad=math.radians(-6.0),
            mat_index=0,
        )
        add_rounded_box(
            bm,
            center=Vector((0.0, 0.222 * s, 1.405 * s)),
            size=Vector((0.255 * s, 0.160 * s, 0.085 * s)),
            tilt_x_rad=math.radians(-4.0),
            mat_index=0,
        )
        add_rounded_box(
            bm,
            center=Vector((0.0, 0.295 * s, 1.145 * s)),
            size=Vector((0.205 * s, 0.045 * s, 0.23 * s)),
            tilt_x_rad=math.radians(-6.0),
            mat_index=1,
        )
        for sign in (-1.0, 1.0):
            add_rounded_box(
                bm,
                center=Vector((sign * 0.140 * s, 0.220 * s, 1.100 * s)),
                size=Vector((0.038 * s, 0.090 * s, 0.155 * s)),
                tilt_x_rad=math.radians(-6.0),
                mat_index=1,
            )

        for sign in (-1.0, 1.0):
            strap_pts = [
                Vector((sign * 0.068 * s, 0.155 * s, 1.380 * s)),
                Vector((sign * 0.088 * s, 0.125 * s, 1.430 * s)),
                Vector((sign * 0.105 * s, 0.035 * s, 1.452 * s)),
                Vector((sign * 0.110 * s, -0.072 * s, 1.410 * s)),
                Vector((sign * 0.106 * s, -0.125 * s, 1.315 * s)),
                Vector((sign * 0.114 * s, -0.115 * s, 1.205 * s)),
                Vector((sign * 0.130 * s, -0.040 * s, 1.115 * s)),
                Vector((sign * 0.132 * s, 0.062 * s, 1.065 * s)),
                Vector((sign * 0.120 * s, 0.152 * s, 1.035 * s)),
            ]
            add_strap_ribbon(bm, strap_pts, width=0.038 * s, thickness=0.012 * s, mat_index=1)

        sternum_pts = [
            Vector((-0.104 * s, -0.128 * s, 1.295 * s)),
            Vector((-0.052 * s, -0.136 * s, 1.295 * s)),
            Vector((0.0, -0.139 * s, 1.295 * s)),
            Vector((0.052 * s, -0.136 * s, 1.295 * s)),
            Vector((0.104 * s, -0.128 * s, 1.295 * s)),
        ]
        add_strap_ribbon(bm, sternum_pts, width=0.020 * s, thickness=0.009 * s, mat_index=1)

        belt_pts = [
            Vector((-0.122 * s, 0.148 * s, 1.010 * s)),
            Vector((-0.145 * s, 0.050 * s, 1.005 * s)),
            Vector((-0.138 * s, -0.065 * s, 1.000 * s)),
            Vector((-0.070 * s, -0.112 * s, 0.996 * s)),
            Vector((0.0, -0.118 * s, 0.996 * s)),
            Vector((0.070 * s, -0.112 * s, 0.996 * s)),
            Vector((0.138 * s, -0.065 * s, 1.000 * s)),
            Vector((0.145 * s, 0.050 * s, 1.005 * s)),
            Vector((0.122 * s, 0.148 * s, 1.010 * s)),
        ]
        add_strap_ribbon(bm, belt_pts, width=0.040 * s, thickness=0.012 * s, mat_index=1)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("Hiker_Backpack_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    pack_obj = bpy.data.objects.new("Hiker_Backpack", mesh)
    bpy.context.scene.collection.objects.link(pack_obj)
    pack_obj.data.materials.append(mat_pack)
    pack_obj.data.materials.append(mat_trim)
    if variant == "v5":
        pack_obj.data.materials.append(mat_bottle)

    # Parent to Rig and skin smoothly to spine bones
    pack_obj.parent = rig_obj
    mod = pack_obj.modifiers.new(name="Armature", type="ARMATURE")
    mod.object = rig_obj
    mod.use_vertex_groups = True

    vg1 = pack_obj.vertex_groups.new(name="DEF-spine.001")
    vg2 = pack_obj.vertex_groups.new(name="DEF-spine.002")
    vg3 = pack_obj.vertex_groups.new(name="DEF-spine.003")

    z_low = 1.06 * s
    z_mid = 1.21 * s
    z_high = 1.35 * s
    for v in pack_obj.data.vertices:
        z = v.co.z
        if z <= z_low:
            w1, w2, w3 = 0.75, 0.25, 0.0
        elif z < z_mid:
            t = (z - z_low) / (z_mid - z_low)
            w1, w2, w3 = 0.75 * (1.0 - t), 0.25 + 0.60 * t, 0.15 * t
        elif z < z_high:
            t = (z - z_mid) / (z_high - z_mid)
            w1, w2, w3 = 0.0, 0.85 * (1.0 - t) + 0.15, 0.15 + 0.70 * t
        else:
            w1, w2, w3 = 0.0, 0.10, 0.90
        total = w1 + w2 + w3
        if w1 > 0:
            vg1.add([v.index], w1 / total, "REPLACE")
        if w2 > 0:
            vg2.add([v.index], w2 / total, "REPLACE")
        if w3 > 0:
            vg3.add([v.index], w3 / total, "REPLACE")

    return pack_obj


def add_tube_rings(bm, rings_spec: list, n_seg: int = 16, mat_fn=None, cap_start: bool = False, cap_end: bool = False) -> list:
    """Create a smooth bridged elliptical tube from (center_vec, rx, ry_or_rz, axis_mode) rings."""
    rings = []
    created_verts = []
    for center, ra, rb, plane, mat_idx in rings_spec:
        ring = []
        for k in range(n_seg):
            ang = 2.0 * math.pi * k / n_seg
            ca, sa = math.cos(ang), math.sin(ang)
            if plane == "XY":
                pt = center + Vector((ra * ca, rb * sa, 0.0))
            else:
                pt = center + Vector((0.0, ra * ca, rb * sa))
            v = bm.verts.new(pt)
            ring.append(v)
            created_verts.append(v)
        rings.append((ring, mat_idx))

    for i in range(len(rings) - 1):
        r0, m0 = rings[i]
        r1, m1 = rings[i + 1]
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
            f.smooth = True
            f.material_index = mat_fn(f.calc_center_median(), m0, m1) if mat_fn else m0

    if cap_start:
        f = bm.faces.new(rings[0][0][::-1])
        f.smooth = True
        f.material_index = rings[0][1]
    if cap_end:
        f = bm.faces.new(rings[-1][0])
        f.smooth = True
        f.material_index = rings[-1][1]
    return created_verts


def assign_smooth_weights_from_rig(obj, rig_obj, bone_rules_fn) -> None:
    """Assign normalized vertex-group weights from rest-pose coordinates using bone_rules_fn(co) -> dict."""
    vgs = {}
    for v in obj.data.vertices:
        wdict = bone_rules_fn(v.co)
        tot = sum(max(0.0, w) for w in wdict.values())
        if tot <= 1e-6:
            continue
        for bname, w in wdict.items():
            if w <= 1e-6:
                continue
            if bname not in vgs:
                vgs[bname] = obj.vertex_groups.new(name=bname)
            vgs[bname].add([v.index], w / tot, "REPLACE")


def create_trekking_outfit(rig_obj, mannequin_obj, keep_head: bool = True, variant: str = "v4") -> list:
    """Create continuous fitted hiking jacket, trousers, and boots with muted materials."""
    if "M_Main" in bpy.data.materials:
        bsdf = find_bsdf(bpy.data.materials["M_Main"])
        bsdf.inputs["Base Color"].default_value = (0.36, 0.27, 0.21, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.78
    if "M_Joints" in bpy.data.materials:
        bsdf = find_bsdf(bpy.data.materials["M_Joints"])
        bsdf.inputs["Base Color"].default_value = (0.22, 0.17, 0.14, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.80

    # Keep only hands (and mannequin head/neck in v3; in v4 head/neck comes from MakeHuman hm08)
    idx_to_name = {vg.index: vg.name for vg in mannequin_obj.vertex_groups}
    bm_m = bmesh.new()
    bm_m.from_mesh(mannequin_obj.data)
    bm_m.verts.ensure_lookup_table()
    verts_to_del = []
    for v in bm_m.verts:
        groups = mannequin_obj.data.vertices[v.index].groups
        dom = max(groups, key=lambda g: g.weight) if groups else None
        bname = idx_to_name[dom.group] if dom else ""
        is_exposed = (
            (keep_head and bname == "DEF-head")
            or (keep_head and bname == "DEF-neck" and v.co.z >= 1.482 and v.co.y <= 0.042)
            or bname.startswith("DEF-hand.")
            or bname.startswith("DEF-f_")
            or bname.startswith("DEF-thumb.")
            or (bname.startswith("DEF-forearm.") and abs(v.co.x) >= 0.675)
        )
        if not is_exposed:
            verts_to_del.append(v)
    if verts_to_del:
        bmesh.ops.delete(bm_m, geom=verts_to_del, context="VERTS")
    bm_m.to_mesh(mannequin_obj.data)
    bm_m.free()

    mat_jacket = make_material("Mat_Hiker_Jacket", (0.12, 0.19, 0.23), roughness=0.84)
    mat_jacket_trim = make_material("Mat_Hiker_Jacket_Trim", (0.055, 0.075, 0.088), roughness=0.80)
    mat_trousers = make_material("Mat_Hiker_Trousers", (0.14, 0.13, 0.11), roughness=0.88)
    mat_trousers_reinforce = make_material("Mat_Hiker_Trousers_Reinforce", (0.075, 0.072, 0.068), roughness=0.90)
    mat_boot_upper = make_material("Mat_Boot_Upper", (0.11, 0.075, 0.05), roughness=0.78)
    mat_boot_sole = make_material("Mat_Boot_Sole", (0.032, 0.032, 0.035), roughness=0.92)

    def make_skinned_obj(name: str, bm, mats: list, weights_fn):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"{name}_Mesh")
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        for m in mats:
            obj.data.materials.append(m)
        obj.parent = rig_obj
        mod = obj.modifiers.new(name="Armature", type="ARMATURE")
        mod.object = rig_obj
        mod.use_vertex_groups = True
        assign_smooth_weights_from_rig(obj, rig_obj, weights_fn)
        return obj

    # 1. Hiker_Jacket (continuous torso + stand collar + two full sleeves)
    bm_j = bmesh.new()
    if variant == "v5":
        # v5: tapered raglan trapezius-shoulder silhouette + storm hem, front zip & packed hood collar
        torso_rings = [
            (Vector((0.0, 0.006, 0.875)), 0.168, 0.120, "XY", 1),  # hem cinch trim
            (Vector((0.0, 0.006, 0.905)), 0.166, 0.120, "XY", 0),
            (Vector((0.0, 0.006, 0.950)), 0.158, 0.118, "XY", 0),
            (Vector((0.0, -0.006, 1.035)), 0.144, 0.115, "XY", 0),
            (Vector((0.0, -0.008, 1.135)), 0.148, 0.122, "XY", 0),
            (Vector((0.0, 0.004, 1.245)), 0.172, 0.138, "XY", 0),
            (Vector((0.0, 0.012, 1.345)), 0.178, 0.138, "XY", 0),
            (Vector((0.0, 0.016, 1.408)), 0.156, 0.114, "XY", 0),  # natural shoulder taper
            (Vector((0.0, 0.014, 1.445)), 0.112, 0.096, "XY", 1),  # packed storm hood collar base
            (Vector((0.0, 0.004, 1.498)), 0.082, 0.086, "XY", 1),
        ]
        add_tube_rings(bm_j, torso_rings, n_seg=24, cap_start=True, cap_end=True)

        # Packed rear storm-hood roll at base of neck (keeps clear of Hiker_Head)
        add_tapered_prism(
            bm_j,
            center=Vector((0.0, 0.072, 1.466)),
            top_size=Vector((0.145, 0.048, 1.0)),
            bot_size=Vector((0.165, 0.056, 1.0)),
            height=0.052,
            tilt_x_rad=math.radians(-18.0),
            mat_index=1,
        )
        # Front full-zip storm flap placket following chest profile flush into collar
        zip_pts = [
            Vector((0.0, -0.114, 0.885)),
            Vector((0.0, -0.113, 0.960)),
            Vector((0.0, -0.111, 1.045)),
            Vector((0.0, -0.116, 1.145)),
            Vector((0.0, -0.132, 1.250)),
            Vector((0.0, -0.124, 1.345)),
            Vector((0.0, -0.100, 1.410)),
            Vector((0.0, -0.084, 1.455)),
            Vector((0.0, -0.080, 1.492)),
        ]
        add_strap_ribbon(bm_j, zip_pts, width=0.022, thickness=0.010, mat_index=1)
        add_rounded_box(
            bm_j,
            center=Vector((0.072, -0.132, 1.265)),
            size=Vector((0.062, 0.016, 0.092)),
            tilt_x_rad=math.radians(8.0),
            mat_index=1,
        )

        # Smooth raglan sleeve attachment (recessed root inside chest, zero jutting shoulder shelf)
        for sign in (-1.0, 1.0):
            sleeve_rings = [
                (Vector((sign * 0.118, 0.022, 1.345)), 0.066, 0.066, "YZ", 0),
                (Vector((sign * 0.195, 0.042, 1.352)), 0.068, 0.066, "YZ", 0),
                (Vector((sign * 0.285, 0.064, 1.362)), 0.062, 0.062, "YZ", 0),
                (Vector((sign * 0.390, 0.070, 1.368)), 0.056, 0.056, "YZ", 0),
                (Vector((sign * 0.495, 0.066, 1.370)), 0.053, 0.054, "YZ", 0),
                (Vector((sign * 0.595, 0.062, 1.368)), 0.050, 0.052, "YZ", 0),
                (Vector((sign * 0.672, 0.058, 1.368)), 0.046, 0.046, "YZ", 1),
                (Vector((sign * 0.700, 0.056, 1.368)), 0.043, 0.043, "YZ", 1),
            ]
            add_tube_rings(bm_j, sleeve_rings, n_seg=18, cap_start=True, cap_end=True)
    else:
        torso_rings = [
            (Vector((0.0, 0.008, 0.875)), 0.172, 0.122, "XY", 0),
            (Vector((0.0, 0.006, 0.940)), 0.160, 0.120, "XY", 0),
            (Vector((0.0, -0.008, 1.030)), 0.144, 0.116, "XY", 0),
            (Vector((0.0, -0.012, 1.130)), 0.146, 0.120, "XY", 0),
            (Vector((0.0, 0.004, 1.240)), 0.174, 0.138, "XY", 0),
            (Vector((0.0, 0.014, 1.335)), 0.186, 0.144, "XY", 0),
            (Vector((0.0, 0.022, 1.410)), 0.176, 0.122, "XY", 0),
            (Vector((0.0, 0.010, 1.458)), 0.108, 0.106, "XY", 1),
            (Vector((0.0, 0.002, 1.502)), 0.084, 0.092, "XY", 1),
        ]
        add_tube_rings(bm_j, torso_rings, n_seg=20, cap_start=True, cap_end=True)

        for sign in (-1.0, 1.0):
            sleeve_rings = [
                (Vector((sign * 0.145, 0.028, 1.380)), 0.080, 0.082, "YZ", 0),
                (Vector((sign * 0.225, 0.054, 1.384)), 0.074, 0.072, "YZ", 0),
                (Vector((sign * 0.340, 0.074, 1.372)), 0.064, 0.064, "YZ", 0),
                (Vector((sign * 0.445, 0.068, 1.374)), 0.056, 0.058, "YZ", 0),
                (Vector((sign * 0.560, 0.064, 1.370)), 0.055, 0.056, "YZ", 0),
                (Vector((sign * 0.665, 0.058, 1.368)), 0.048, 0.048, "YZ", 1),
                (Vector((sign * 0.695, 0.056, 1.368)), 0.044, 0.044, "YZ", 1),
            ]
            add_tube_rings(bm_j, sleeve_rings, n_seg=16, cap_start=True, cap_end=True)

    def jacket_weights(co: Vector) -> dict:
        ax = abs(co.x)
        side = "L" if co.x >= 0.0 else "R"
        if ax > 0.175 and co.z > 1.24:
            if ax < 0.25:
                t = (ax - 0.175) / 0.075
                return {f"DEF-shoulder.{side}": 0.65 * (1.0 - t) + 0.15, f"DEF-upper_arm.{side}": 0.35 + 0.50 * t, "DEF-spine.003": 0.20 * (1.0 - t)}
            if ax < 0.41:
                return {f"DEF-upper_arm.{side}": 1.0}
            if ax < 0.48:
                t = (ax - 0.41) / 0.07
                return {f"DEF-upper_arm.{side}": 1.0 - t, f"DEF-forearm.{side}": t}
            return {f"DEF-forearm.{side}": 1.0}
        z = co.z
        if z < 0.98:
            t = max(0.0, min(1.0, (z - 0.875) / 0.105))
            return {"DEF-hips": 1.0 - t, "DEF-spine.001": t}
        if z < 1.13:
            t = (z - 0.98) / 0.15
            return {"DEF-spine.001": 1.0 - t, "DEF-spine.002": t}
        if z < 1.29:
            t = (z - 1.13) / 0.16
            return {"DEF-spine.002": 1.0 - t, "DEF-spine.003": t}
        if z < 1.44:
            return {"DEF-spine.003": 1.0}
        t = min(1.0, (z - 1.44) / 0.065)
        return {"DEF-spine.003": 1.0 - 0.65 * t, "DEF-neck": 0.65 * t}

    jacket = make_skinned_obj("Hiker_Jacket", bm_j, [mat_jacket, mat_jacket_trim], jacket_weights)

    # 2. Hiker_Trousers (continuous pelvis + left & right legs down over boot collars)
    bm_p = bmesh.new()
    if variant == "v5":
        pelvis_rings = [
            (Vector((0.0, 0.002, 0.785)), 0.150, 0.098, "XY", 0),
            (Vector((0.0, 0.002, 0.855)), 0.164, 0.112, "XY", 0),
            (Vector((0.0, 0.006, 0.945)), 0.156, 0.112, "XY", 0),
        ]
        add_tube_rings(bm_p, pelvis_rings, n_seg=22, cap_start=True, cap_end=True)

        # Articulated knee patches (index 1), lower inner-ankle scuff guards (index 1), thigh pocket
        for sign in (-1.0, 1.0):
            leg_rings = [
                (Vector((sign * 0.085, 0.000, 0.875)), 0.086, 0.092, "XY", 0),
                (Vector((sign * 0.092, -0.005, 0.750)), 0.082, 0.086, "XY", 0),
                (Vector((sign * 0.090, -0.007, 0.625)), 0.072, 0.076, "XY", 0),
                (Vector((sign * 0.089, -0.006, 0.560)), 0.068, 0.074, "XY", 1),  # reinforced knee panel
                (Vector((sign * 0.088, -0.002, 0.505)), 0.066, 0.073, "XY", 1),
                (Vector((sign * 0.088, 0.014, 0.455)), 0.065, 0.072, "XY", 0),
                (Vector((sign * 0.088, 0.032, 0.365)), 0.064, 0.070, "XY", 0),
                (Vector((sign * 0.086, 0.030, 0.245)), 0.056, 0.060, "XY", 1),  # inner ankle scuff cuff
                (Vector((sign * 0.086, 0.025, 0.150)), 0.055, 0.058, "XY", 1),
            ]
            # Keep only front half of knee ring darkened, full lower ankle cuff darkened
            add_tube_rings(
                bm_p,
                leg_rings,
                n_seg=18,
                mat_fn=lambda c, m0, m1: 1 if ((m0 == 1 and m1 == 1 and c.z < 0.26) or (m0 == 1 and m1 == 1 and c.y < 0.0)) else 0,
                cap_start=True,
                cap_end=True,
            )

        # Subtle thigh map pocket on left thigh (-X)
        add_rounded_box(
            bm_p,
            center=Vector((-0.172, -0.006, 0.720)),
            size=Vector((0.016, 0.084, 0.112)),
            tilt_x_rad=math.radians(4.0),
            mat_index=1,
        )
        trouser_mats = [mat_trousers, mat_trousers_reinforce]
    else:
        pelvis_rings = [
            (Vector((0.0, 0.002, 0.775)), 0.145, 0.095, "XY", 0),
            (Vector((0.0, 0.002, 0.855)), 0.166, 0.112, "XY", 0),
            (Vector((0.0, 0.006, 0.945)), 0.158, 0.114, "XY", 0),
        ]
        add_tube_rings(bm_p, pelvis_rings, n_seg=20, cap_start=True, cap_end=True)

        for sign in (-1.0, 1.0):
            leg_rings = [
                (Vector((sign * 0.085, 0.000, 0.875)), 0.086, 0.095, "XY", 0),
                (Vector((sign * 0.092, -0.006, 0.750)), 0.084, 0.088, "XY", 0),
                (Vector((sign * 0.090, -0.008, 0.610)), 0.072, 0.078, "XY", 0),
                (Vector((sign * 0.089, -0.005, 0.545)), 0.068, 0.074, "XY", 0),
                (Vector((sign * 0.088, -0.002, 0.505)), 0.065, 0.072, "XY", 0),
                (Vector((sign * 0.088, 0.014, 0.460)), 0.065, 0.072, "XY", 0),
                (Vector((sign * 0.088, 0.032, 0.375)), 0.065, 0.072, "XY", 0),
                (Vector((sign * 0.086, 0.030, 0.250)), 0.056, 0.060, "XY", 0),
                (Vector((sign * 0.086, 0.024, 0.145)), 0.054, 0.056, "XY", 0),
            ]
            add_tube_rings(bm_p, leg_rings, n_seg=16, cap_start=True, cap_end=True)
        trouser_mats = [mat_trousers]

    def trouser_weights(co: Vector) -> dict:
        side = "L" if co.x >= 0.0 else "R"
        z = co.z
        if z >= 0.88:
            return {"DEF-hips": 1.0}
        if z >= 0.79:
            t = (0.88 - z) / 0.09
            if abs(co.x) < 0.035:
                return {"DEF-hips": 1.0 - 0.3 * t, f"DEF-thigh.{side}": 0.3 * t}
            return {"DEF-hips": 1.0 - t, f"DEF-thigh.{side}": t}
        if z >= 0.54:
            return {f"DEF-thigh.{side}": 1.0}
        if z >= 0.46:
            t = (0.54 - z) / 0.08
            return {f"DEF-thigh.{side}": 1.0 - t, f"DEF-shin.{side}": t}
        return {f"DEF-shin.{side}": 1.0}

    trousers = make_skinned_obj("Hiker_Trousers", bm_p, trouser_mats, trouser_weights)

    # 3. Hiker_Boots (L & R ankle-high boots + lug sole at Z_min = 0.0004 m)
    bm_b = bmesh.new()
    for sign in (-1.0, 1.0):
        cx = sign * 0.085
        shaft_rings = [
            (Vector((cx, 0.026, 0.085)), 0.048, 0.056, "XY", 0),
            (Vector((cx, 0.026, 0.130)), 0.046, 0.052, "XY", 0),
            (Vector((cx, 0.025, 0.175)), 0.045, 0.050, "XY", 1 if variant == "v5" else 0),
        ]
        add_tube_rings(
            bm_b,
            shaft_rings,
            n_seg=14,
            mat_fn=(lambda c, m0, m1: 1 if (variant == "v5" and (c.z > 0.142 or c.y < -0.015)) else 0),
            cap_start=True,
            cap_end=True,
        )

        y_stations = [
            (0.082, 0.044, 0.0004, 0.082),
            (0.032, 0.048, 0.0004, 0.100),
            (-0.035, 0.047, 0.0004, 0.080),
            (-0.105, 0.050, 0.0004, 0.056),
            (-0.155, 0.045, 0.0004, 0.045),
            (-0.184, 0.030, 0.0030, 0.032),
        ]
        foot_rings = []
        for y_pos, half_w, z_bot, z_top in y_stations:
            mid_z = 0.5 * (z_bot + z_top)
            hz = 0.5 * (z_top - z_bot)
            ring = []
            for k in range(12):
                ang = 2.0 * math.pi * k / 12.0
                px = cx + half_w * math.cos(ang)
                sz = math.sin(ang)
                if sz < 0.0:
                    pz = z_bot + 0.008 * (1.0 + sz)
                else:
                    pz = mid_z + hz * (0.2 + 0.8 * sz)
                ring.append(bm_b.verts.new((px, y_pos, pz)))
            foot_rings.append(ring)

        def boot_mat_idx(center_pt: Vector) -> int:
            if center_pt.z <= 0.022 if variant == "v5" else center_pt.z <= 0.016:
                return 1
            if variant == "v5" and (center_pt.y < -0.148 or center_pt.y > 0.062) and center_pt.z < 0.044:
                return 1  # protective rubber toe cap & heel counter
            return 0

        for i in range(len(foot_rings) - 1):
            r0, r1 = foot_rings[i], foot_rings[i + 1]
            for k in range(12):
                kn = (k + 1) % 12
                f = bm_b.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
                f.smooth = True
                f.material_index = boot_mat_idx(f.calc_center_median())
        for cap in (foot_rings[0][::-1], foot_rings[-1]):
            f = bm_b.faces.new(cap)
            f.smooth = True
            f.material_index = boot_mat_idx(f.calc_center_median())

    def boot_weights(co: Vector) -> dict:
        side = "L" if co.x >= 0.0 else "R"
        if co.z > 0.125:
            t = min(1.0, (co.z - 0.125) / 0.05)
            return {f"DEF-foot.{side}": 1.0 - 0.85 * t, f"DEF-shin.{side}": 0.85 * t}
        if co.y < -0.090:
            t = min(1.0, (-0.090 - co.y) / 0.045)
            return {f"DEF-foot.{side}": 1.0 - t, f"DEF-toe.{side}": t}
        return {f"DEF-foot.{side}": 1.0}

    boots = make_skinned_obj("Hiker_Boots", bm_b, [mat_boot_upper, mat_boot_sole], boot_weights)

    return [jacket, trousers, boots]


def parse_obj_mesh_group(path: Path, group_name: str = None):
    """Parse vertices and faces (optionally filtered to a single OBJ group) from a Wavefront OBJ."""
    verts = []
    faces = []
    cur_g = "default"
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if line.startswith("v "):
                p = line.split()
                verts.append((float(p[1]), float(p[2]), float(p[3])))
            elif line.startswith("g "):
                cur_g = line[2:].strip()
            elif line.startswith("f "):
                if group_name is None or cur_g == group_name:
                    faces.append([int(tok.split("/")[0]) - 1 for tok in line.split()[1:]])
    return verts, faces


def create_makehuman_head_and_hair(rig_obj, variant: str = "v4") -> list:
    """Attach MakeHuman hm08 CC0 head + low-poly eyes + fitted short hair onto DEF-neck/DEF-head."""
    s_mh = 0.105
    y_crown_mh = 8.4913
    z_neck_mh = 0.6450
    z_crown_bl = 1.7460
    y_neck_bl = -0.0050

    def mh_to_bl(pt: tuple) -> Vector:
        xm, ym, zm = pt
        # MakeHuman +X right/left, +Y up, +Z forward -> Blender +X left, -Y forward, +Z up
        return Vector((-xm * s_mh, -(zm - z_neck_mh) * s_mh + y_neck_bl, z_crown_bl - (y_crown_mh - ym) * s_mh))

    mat_skin = make_material("Mat_Hiker_Skin", (0.42, 0.29, 0.22), roughness=0.70)
    mat_lips = make_material("Mat_Hiker_Lips", (0.34, 0.19, 0.16), roughness=0.65)
    mat_hair = make_material("Mat_Hiker_Hair", (0.042, 0.030, 0.022), roughness=0.86)
    mat_sclera = make_material("Mat_Eye_Sclera", (0.72, 0.70, 0.68), roughness=0.22)
    mat_iris = make_material("Mat_Eye_Iris", (0.055, 0.038, 0.025), roughness=0.16)

    # 1. Hiker_Head from hm08 g body (v5 cuts slightly higher y_mh >= 5.98 so trap flare stays inside collar)
    y_mh_cut = 5.98 if variant == "v5" else 5.65
    raw_v, raw_f = parse_obj_mesh_group(SRC_MH_OBJ, "body")
    keep_v = {i for f in raw_f for i in f if raw_v[i][1] >= y_mh_cut}
    bm_h = bmesh.new()
    vmap = {}
    for i in sorted(keep_v):
        vmap[i] = bm_h.verts.new(mh_to_bl(raw_v[i]))
    for f in raw_f:
        if all(i in keep_v for i in f):
            nf = bm_h.faces.new([vmap[i] for i in f])
            nf.smooth = True
            c = nf.calc_center_median()
            # Subtle lip tint on mouth vertices (Y_bl front around chin-to-nose, Z ~ 1.56..1.585)
            nf.material_index = 1 if (c.y < -0.088 and abs(c.x) < 0.028 and 1.555 <= c.z <= 1.580) else 0

    bmesh.ops.recalc_face_normals(bm_h, faces=bm_h.faces)
    head_mesh = bpy.data.meshes.new("Hiker_Head_Mesh")
    bm_h.to_mesh(head_mesh)
    bm_h.free()

    head_obj = bpy.data.objects.new("Hiker_Head", head_mesh)
    bpy.context.scene.collection.objects.link(head_obj)
    head_obj.data.materials.append(mat_skin)
    head_obj.data.materials.append(mat_lips)
    head_obj.parent = rig_obj
    mod_h = head_obj.modifiers.new(name="Armature", type="ARMATURE")
    mod_h.object = rig_obj
    mod_h.use_vertex_groups = True

    def head_weights(co: Vector) -> dict:
        if co.z <= 1.485:
            return {"DEF-neck": 1.0}
        if co.z >= 1.550:
            return {"DEF-head": 1.0}
        t = (co.z - 1.485) / 0.065
        return {"DEF-neck": 1.0 - t, "DEF-head": t}

    assign_smooth_weights_from_rig(head_obj, rig_obj, head_weights)

    # 2. Hiker_Hair derived from hm08 scalp faces (above brow, around ears, down to nape)
    def is_scalp_mh(pt: tuple) -> bool:
        xm, ym, zm = pt
        # Front hairline above brows/temples, tapering lower behind ears to nape
        if zm >= 0.45:
            thresh_y = 7.62 + 0.14 * max(0.0, 0.55 - abs(xm))
        else:
            # Sideburns/temples -> behind ears -> nape
            t_back = max(0.0, min(1.0, (0.45 - zm) / 0.75))
            thresh_y = 7.62 - 0.85 * t_back
        # Exclude ear shells (|xm| > 0.78 and ym < 7.65)
        if abs(xm) > 0.76 and ym < 7.65:
            return False
        return ym >= thresh_y

    scalp_v = {i for f in raw_f for i in f if is_scalp_mh(raw_v[i])}
    bm_hair = bmesh.new()
    hmap = {}
    for i in sorted(scalp_v):
        hmap[i] = bm_hair.verts.new(mh_to_bl(raw_v[i]))
    for f in raw_f:
        if all(i in scalp_v for i in f):
            nf = bm_hair.faces.new([hmap[i] for i in f])
            nf.smooth = True

    bmesh.ops.recalc_face_normals(bm_hair, faces=bm_hair.faces)
    bm_hair.normal_update()
    # Guarantee outward direction away from head center (0, -0.02, 1.64)
    head_center = Vector((0.0, -0.02, 1.64))
    boundary_verts = {v for v in bm_hair.verts if v.is_boundary}
    near_boundary = set(boundary_verts)
    for v in boundary_verts:
        for e in v.link_edges:
            near_boundary.add(e.other_vert(v))

    for v in bm_hair.verts:
        out_dir = v.normal.copy()
        if out_dir.dot(v.co - head_center) < 0.0:
            out_dir = -out_dir
        if v in boundary_verts:
            off = 0.0015
        elif v in near_boundary:
            off = 0.0085
        else:
            wave = 0.0025 * math.sin(v.co.x * 55.0 + v.co.y * 42.0)
            off = 0.0145 + wave
        v.co += out_dir * off

    bmesh.ops.recalc_face_normals(bm_hair, faces=bm_hair.faces)
    # Add subtle left & right eyebrow arches directly into hair mesh
    for sign in (-1.0, 1.0):
        brow_pts = [
            Vector((sign * 0.016, -0.093, 1.653)),
            Vector((sign * 0.030, -0.092, 1.657)),
            Vector((sign * 0.044, -0.085, 1.653)),
        ]
        add_strap_ribbon(bm_hair, brow_pts, width=0.006, thickness=0.003, mat_index=0)
    bmesh.ops.recalc_face_normals(bm_hair, faces=bm_hair.faces)
    hair_mesh = bpy.data.meshes.new("Hiker_Hair_Mesh")
    bm_hair.to_mesh(hair_mesh)
    bm_hair.free()

    hair_obj = bpy.data.objects.new("Hiker_Hair", hair_mesh)
    bpy.context.scene.collection.objects.link(hair_obj)
    hair_obj.data.materials.append(mat_hair)
    hair_obj.parent = rig_obj
    mod_hr = hair_obj.modifiers.new(name="Armature", type="ARMATURE")
    mod_hr.object = rig_obj
    mod_hr.use_vertex_groups = True
    assign_smooth_weights_from_rig(hair_obj, rig_obj, lambda _co: {"DEF-head": 1.0})

    # 3. Hiker_Eyes from mh_eyes_lowpoly.obj (96 verts, CC0)
    eye_v, eye_f = parse_obj_mesh_group(SRC_MH_EYES, None)
    bm_e = bmesh.new()
    ev_objs = [bm_e.verts.new(mh_to_bl(p)) for p in eye_v]
    for f in eye_f:
        nf = bm_e.faces.new([ev_objs[i] for i in f])
        nf.smooth = True
        # Iris faces are the front-facing (most -Y_bl / +Z_mh) center of each eyeball
        c_mh_z = sum(eye_v[i][2] for i in f) / len(f)
        nf.material_index = 1 if c_mh_z > 1.355 else 0
    bmesh.ops.recalc_face_normals(bm_e, faces=bm_e.faces)
    eye_mesh = bpy.data.meshes.new("Hiker_Eyes_Mesh")
    bm_e.to_mesh(eye_mesh)
    bm_e.free()

    eye_obj = bpy.data.objects.new("Hiker_Eyes", eye_mesh)
    bpy.context.scene.collection.objects.link(eye_obj)
    eye_obj.data.materials.append(mat_sclera)
    eye_obj.data.materials.append(mat_iris)
    eye_obj.parent = rig_obj
    mod_e = eye_obj.modifiers.new(name="Armature", type="ARMATURE")
    mod_e.object = rig_obj
    mod_e.use_vertex_groups = True
    assign_smooth_weights_from_rig(eye_obj, rig_obj, lambda _co: {"DEF-head": 1.0})

    return [head_obj, hair_obj, eye_obj]


def measure_walk_cycle(rig_obj, mesh_objs: list) -> dict:
    scene = bpy.context.scene
    act_walk = bpy.data.actions["Walk_Loop"]
    act_tpose = bpy.data.actions["A_TPose"]

    # Measure A_TPose rest height across body + outfit meshes
    rig_obj.animation_data.action = act_tpose
    scene.frame_set(0)
    deps = bpy.context.evaluated_depsgraph_get()
    zs_t = []
    for mo in mesh_objs:
        me_t = mo.evaluated_get(deps).data
        zs_t.extend(v.co.z for v in me_t.vertices)

    # Measure Walk_Loop height, foot excursion, and root motion
    rig_obj.animation_data.action = act_walk
    f_start = int(round(act_walk.frame_range[0]))
    f_end = int(round(act_walk.frame_range[1]))
    foot_l_y, foot_r_y = [], []
    foot_l_z, foot_r_z = [], []
    root_positions = []
    min_mesh_z = 999.0
    max_mesh_z = -999.0

    for f in range(f_start, f_end + 1):
        scene.frame_set(f)
        deps = bpy.context.evaluated_depsgraph_get()
        for mo in mesh_objs:
            me_w = mo.evaluated_get(deps).data
            vzs = [v.co.z for v in me_w.vertices]
            if vzs:
                min_mesh_z = min(min_mesh_z, min(vzs))
                max_mesh_z = max(max_mesh_z, max(vzs))

        root_positions.append([round(c, 5) for c in (rig_obj.matrix_world @ rig_obj.pose.bones["root"].head)])
        fl = rig_obj.matrix_world @ rig_obj.pose.bones["DEF-foot.L"].head
        fr = rig_obj.matrix_world @ rig_obj.pose.bones["DEF-foot.R"].head
        foot_l_y.append(fl.y)
        foot_r_y.append(fr.y)
        foot_l_z.append(fl.z)
        foot_r_z.append(fr.z)

    # Full stride = 2 * step sweep (left stance sweep + right stance sweep)
    step_l = max(foot_l_y) - min(foot_l_y)
    step_r = max(foot_r_y) - min(foot_r_y)
    nominal_stride = step_l + step_r
    duration_s = (f_end - f_start) / float(scene.render.fps)
    nominal_speed = nominal_stride / duration_s

    return {
        "tpose_z_min_m": round(min(zs_t), 4),
        "tpose_z_max_m": round(max(zs_t), 4),
        "tpose_height_m": round(max(zs_t) - min(zs_t), 4),
        "walk_z_min_m": round(min_mesh_z, 4),
        "walk_z_max_m": round(max_mesh_z, 4),
        "walk_frame_start": f_start,
        "walk_frame_end": f_end,
        "fps": scene.render.fps,
        "walk_cycle_duration_s": round(duration_s, 4),
        "left_step_sweep_m": round(step_l, 4),
        "right_step_sweep_m": round(step_r, 4),
        "nominal_stride_length_m": round(nominal_stride, 4),
        "nominal_walk_speed_mps": round(nominal_speed, 4),
        "in_place_root": len({tuple(p) for p in root_positions}) == 1,
    }


def render_previews(rig_obj, paths: dict) -> None:
    scene = bpy.context.scene
    valid_engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    for candidate in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        if candidate in valid_engines:
            scene.render.engine = candidate
            break
    scene.render.image_settings.file_format = "PNG"

    temp_objs = []
    bpy.ops.mesh.primitive_plane_add(size=8.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.name = "_TempFloor"
    floor.data.materials.append(make_material("_Mat_TempFloor", (0.30, 0.29, 0.27), roughness=0.92))
    temp_objs.append(floor)

    world = bpy.data.worlds.new("_TempWorld")
    scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.60, 0.68, 0.78, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    sun_data = bpy.data.lights.new("_TempSun", type="SUN")
    sun_data.energy = 2.8
    sun = bpy.data.objects.new("_TempSun", sun_data)
    scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(42), math.radians(20), math.radians(-35))
    temp_objs.append(sun)

    fill_data = bpy.data.lights.new("_TempFill", type="SUN")
    fill_data.energy = 1.1
    fill = bpy.data.objects.new("_TempFill", fill_data)
    scene.collection.objects.link(fill)
    fill.rotation_euler = (math.radians(55), math.radians(-20), math.radians(145))
    temp_objs.append(fill)

    cam_data = bpy.data.cameras.new("_TempCam")
    cam_data.lens = 50.0
    cam = bpy.data.objects.new("_TempCam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    temp_objs.append(cam)

    def aim(loc: tuple, target: tuple):
        cam.location = loc
        cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    import numpy as np

    # 1. Rear-3/4 preview (Idle_Loop frame 0)
    rig_obj.animation_data.action = bpy.data.actions["Idle_Loop"]
    scene.frame_set(0)
    scene.render.resolution_x = 960
    scene.render.resolution_y = 960
    aim((1.85, 2.05, 1.25), (0.0, 0.05, 0.90))
    scene.render.filepath = str(paths["preview_angles"])
    bpy.ops.render.render(write_still=True)

    # 2. Walking-height Front / Side / Rear 3-panel review strip
    w_rev, h_rev = 512, 720
    scene.render.resolution_x = w_rev
    scene.render.resolution_y = h_rev
    rev_tiles = []
    for name, loc in (("front", (0.0, -2.65, 1.05)), ("side", (2.65, 0.0, 1.05)), ("rear", (0.0, 2.65, 1.05))):
        aim(loc, (0.0, 0.0, 0.90))
        tp = CHAR_DIR / f"_tmp_rev_{name}.png"
        scene.render.filepath = str(tp)
        bpy.ops.render.render(write_still=True)
        rev_tiles.append(tp)

    rev_arr = np.zeros((h_rev, w_rev * 3, 4), dtype=np.float32)
    for idx, tp in enumerate(rev_tiles):
        im = bpy.data.images.load(str(tp))
        arr = np.array(im.pixels[:], dtype=np.float32).reshape(h_rev, w_rev, 4)
        rev_arr[:, idx * w_rev : (idx + 1) * w_rev, :] = arr
        bpy.data.images.remove(im)
        tp.unlink(missing_ok=True)
    rev_img = bpy.data.images.new("_TempRevStrip", width=w_rev * 3, height=h_rev, alpha=False)
    rev_img.pixels.foreach_set(rev_arr.ravel())
    rev_img.filepath_raw = str(paths["review_views"])
    rev_img.file_format = "PNG"
    rev_img.save()
    bpy.data.images.remove(rev_img)

    # 3. 4-frame side-3/4 strip of Walk_Loop (frames 0, 8, 16, 24)
    rig_obj.animation_data.action = bpy.data.actions["Walk_Loop"]
    w_tile, h_tile = 480, 640
    scene.render.resolution_x = w_tile
    scene.render.resolution_y = h_tile
    aim((2.55, -0.75, 1.05), (0.0, 0.0, 0.88))
    tile_paths = []
    for f in (0, 8, 16, 24):
        scene.frame_set(f)
        tp = CHAR_DIR / f"_tmp_walk_{f}.png"
        scene.render.filepath = str(tp)
        bpy.ops.render.render(write_still=True)
        tile_paths.append(tp)

    strip_arr = np.zeros((h_tile, w_tile * 4, 4), dtype=np.float32)
    for idx, tp in enumerate(tile_paths):
        im = bpy.data.images.load(str(tp))
        arr = np.array(im.pixels[:], dtype=np.float32).reshape(h_tile, w_tile, 4)
        strip_arr[:, idx * w_tile : (idx + 1) * w_tile, :] = arr
        bpy.data.images.remove(im)
        tp.unlink(missing_ok=True)

    strip_img = bpy.data.images.new("_TempStrip", width=w_tile * 4, height=h_tile, alpha=False)
    strip_img.pixels.foreach_set(strip_arr.ravel())
    strip_img.filepath_raw = str(paths["preview_walk"])
    strip_img.file_format = "PNG"
    strip_img.save()
    bpy.data.images.remove(strip_img)

    for o in temp_objs:
        bpy.data.objects.remove(o, do_unlink=True)
    scene.world = None
    bpy.data.worlds.remove(world)


def main() -> None:
    import sys
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--variant", choices=("v1", "v2", "v3", "v4", "v5"), default="v1")
    args = parser.parse_args(argv)
    paths = get_output_paths(args.variant)

    clear_scene()
    bpy.ops.import_scene.gltf(filepath=str(SRC_GLTF))

    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.render.fps = 24
    scene.render.fps_base = 1.0

    if "Icosphere" in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects["Icosphere"], do_unlink=True)
    for act in list(bpy.data.actions):
        if act.name not in KEEP_ACTIONS:
            bpy.data.actions.remove(act)

    rig = bpy.data.objects["Rig"]
    mannequin = bpy.data.objects["Mannequin"]

    rig.animation_data.action = bpy.data.actions["A_TPose"]
    scene.frame_set(0)
    deps = bpy.context.evaluated_depsgraph_get()
    me_orig = mannequin.evaluated_get(deps).data
    zs_orig = [v.co.z for v in me_orig.vertices]
    orig_height = max(zs_orig) - min(zs_orig)
    scale_factor = TARGET_HEIGHT_M / orig_height

    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    mannequin.select_set(True)
    bpy.context.view_layer.objects.active = rig
    rig.scale = (scale_factor, scale_factor, scale_factor)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    for act_name in KEEP_ACTIONS:
        scale_action_locations(bpy.data.actions[act_name], scale_factor)

    if args.variant in ("v3", "v4", "v5"):
        rig.animation_data.action = bpy.data.actions["A_TPose"]
        scene.frame_set(0)
        outfit_objs = create_trekking_outfit(rig, mannequin, keep_head=(args.variant == "v3"), variant=args.variant)
        if args.variant in ("v4", "v5"):
            outfit_objs.extend(create_makehuman_head_and_hair(rig, variant=args.variant))
    else:
        if "M_Main" in bpy.data.materials:
            bsdf = find_bsdf(bpy.data.materials["M_Main"])
            bsdf.inputs["Base Color"].default_value = (0.28, 0.29, 0.27, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.82
        if "M_Joints" in bpy.data.materials:
            bsdf = find_bsdf(bpy.data.materials["M_Joints"])
            bsdf.inputs["Base Color"].default_value = (0.10, 0.11, 0.11, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.78
        outfit_objs = []

    backpack = create_modest_backpack(rig, scale_factor, variant=args.variant)

    metrics = measure_walk_cycle(rig, [mannequin, *outfit_objs])
    print(f"Character metrics ({args.variant}):", json.dumps(metrics))

    render_previews(rig, paths)

    rig.animation_data.action = bpy.data.actions["Idle_Loop"]
    scene.frame_set(0)
    scene.frame_start = 0
    scene.frame_end = 60

    bpy.ops.wm.save_as_mainfile(filepath=str(paths["blend"]))

    bpy.ops.object.select_all(action="DESELECT")
    export_objs = [rig, mannequin, backpack, *outfit_objs]
    for obj in export_objs:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.export_scene.gltf(
        filepath=str(paths["glb"]),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=False,
        export_animations=True,
        export_animation_mode="ACTIONS",
        export_nla_strips=False,
    )

    manifest = {
        "asset_name": f"Triund Trekker Character ({args.variant}, 1.75 m + Modest Backpack)",
        "version": args.variant,
        "units": "metres",
        "source_rig_and_animations": {
            "name": "Quaternius Universal Animation Library (Godot Standard export)",
            "source_mirror": "https://github.com/J-Ponzo/gltf-universal-animation-library",
            "upstream": "https://quaternius.itch.io/universal-animation-library",
            "license": "CC0 1.0 Universal (Public Domain)",
            "attribution_required": False,
            "local_source_files": [
                "assets/characters/source/AnimationLibrary_Godot_Standard.gltf",
                "assets/characters/source/AnimationLibrary_Godot_Standard.bin",
                "assets/characters/source/LICENSE_CC0.txt",
            ],
        },
        "backpack_attachment": {
            "object_name": "Hiker_Backpack",
            "license": "Project-original procedural mesh",
            "skinned_bones": ["DEF-spine.001", "DEF-spine.002", "DEF-spine.003"],
        },
        "outfit_attachments": [
            {"object_name": o.name, "license": "CC0 1.0 / MakeHuman hm08" if o.name in ("Hiker_Head", "Hiker_Eyes") else "Project-original mesh"}
            for o in outfit_objs
        ],
        "source_head_and_eyes": (
            {
                "name": "MakeHuman / MPFB2 Base Mesh (hm08) & Low-Poly Eyes",
                "source": "https://github.com/makehumancommunity/mpfb2",
                "license": "CC0 1.0 Universal (Public Domain)",
                "attribution_required": False,
                "local_source_files": [
                    "assets/characters/source/mpfb2_base_hm08.obj",
                    "assets/characters/source/mh_eyes_lowpoly.obj",
                    "assets/characters/source/LICENSE_ASSETS_MPFB2_CC0.md",
                ],
            }
            if args.variant in ("v4", "v5")
            else None
        ),
        "dimensions_and_orientation": {
            "scale_factor_applied_from_source": round(scale_factor, 6),
            "target_height_m": TARGET_HEIGHT_M,
            "measured_tpose_height_m": metrics["tpose_height_m"],
            "blender_forward_axis": "-Y",
            "blender_up_axis": "+Z",
            "gltf_forward_axis": "+Z",
            "gltf_up_axis": "+Y",
            "godot_runtime_note": "Player movement forward is -Z in runtime/course.gd; rotate character root 180 deg around Y under CharacterBody3D so the +Z-facing glTF model faces -Z travel direction.",
        },
        "skeleton": {
            "armature_name": "Rig",
            "bone_count": len(rig.data.bones),
            "bone_names": [b.name for b in rig.data.bones],
        },
        "animations": {
            "fps": metrics["fps"],
            "root_motion": False,
            "in_place": metrics["in_place_root"],
            "clips": {
                "Idle_Loop": {
                    "frames": [0, 60],
                    "duration_s": 2.5,
                    "looping": True,
                },
                "Walk_Loop": {
                    "frames": [metrics["walk_frame_start"], metrics["walk_frame_end"]],
                    "duration_s": metrics["walk_cycle_duration_s"],
                    "looping": True,
                    "nominal_stride_length_m": metrics["nominal_stride_length_m"],
                    "nominal_walk_speed_mps": metrics["nominal_walk_speed_mps"],
                    "left_step_sweep_m": metrics["left_step_sweep_m"],
                    "right_step_sweep_m": metrics["right_step_sweep_m"],
                },
                "A_TPose": {
                    "frames": [0, 4],
                    "duration_s": round(4 / metrics["fps"], 4),
                    "looping": False,
                },
            },
        },
        "files": {
            "blender_source": str(paths["blend"].relative_to(CHAR_DIR.parent.parent)),
            "glb_export": str(paths["glb"].relative_to(CHAR_DIR.parent.parent)),
            "preview_angles": str(paths["preview_angles"].relative_to(CHAR_DIR.parent.parent)),
            "preview_walk_strip": str(paths["preview_walk"].relative_to(CHAR_DIR.parent.parent)),
            "review_views": str(paths["review_views"].relative_to(CHAR_DIR.parent.parent)),
        },
    }
    with open(paths["manifest"], "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    print(f"Saved {paths['blend'].name}, {paths['glb'].name} ({paths['glb'].stat().st_size // 1024} KB), and {paths['manifest'].name}")


if __name__ == "__main__":
    main()
