"""Build versioned Triund hiker character v6 from v5_fatigued_gait.blend.

Preserves all 53 Quaternius bones, all 8 animations (A_TPose, Idle_Loop,
Idle_Fatigued_Loop, Walk_Loop, Walk_Uphill_Loop, Walk_Downhill_Loop,
Walk_Loaded_Loop, Walk_Fatigued_Loop), and all existing v1-v5 exports untouched.

Targeted v6 refinements (grounded in research/character_gear.md Section 5):
1. Replace jagged sawtooth occipital Hiker_Hair cap with smoothed nape-tapered hair.
2. Tighten Hiker_Jacket stand collar & raglan shoulders; calibrate muted alpine slate-blue shell.
3. Integrate 5 mm Vibram-benchmarked chevron lug outsole + heel brake + toe rocker
   (boot_sole_study_v1) directly into skinned Hiker_Boots preserving exact Z_min = 0.0004 m.
4. Tuck Hiker_Backpack iliac hip-belt flush onto waist (eliminating floating side horns)
   and refine rear pocket/cord silhouette.
5. Slightly slim bulky Mannequin fists (0.88x palm cross-section) preserving pole sockets.

Produces:
- assets/characters/hiker_character_v6.blend
- assets/characters/hiker_character_v6.glb (+Y up, metres 1:1, 53 bones, 8 clips)
- assets/characters/hiker_character_v6.manifest.json
- assets/characters/hiker_comparison_v5_vs_v6.png

Run cleanly with:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python assets/characters/build_hiker_v6.py
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
import numpy as np


REPO_ROOT = Path(__file__).resolve().parents[2]
CHAR_DIR = REPO_ROOT / "assets" / "characters"
sys.path.insert(0, str(CHAR_DIR))

from build_boot_sole_study import (
    ARCH_CARRIER_Z,
    CARRIER_Z,
    FOOT_CENTER_X,
    MIDSOLE_TOP_Z,
    SOLE_MIN_Z,
    add_box_lug,
    rocker_z_offset,
    sole_half_width,
)

SRC_V5_BLEND = CHAR_DIR / "hiker_character_v5_fatigued_gait.blend"
SRC_V5_GLB = CHAR_DIR / "hiker_character_v5_fatigued_gait.glb"
SRC_MH_OBJ = CHAR_DIR / "source" / "mpfb2_base_hm08.obj"
OUT_BLEND = CHAR_DIR / "hiker_character_v6.blend"
OUT_GLB = CHAR_DIR / "hiker_character_v6.glb"
OUT_MANIFEST = CHAR_DIR / "hiker_character_v6.manifest.json"
OUT_COMPARISON = CHAR_DIR / "hiker_comparison_v5_vs_v6.png"

FPS = 24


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


def add_tube_rings(bm, rings_spec: list, n_seg: int = 16, mat_fn=None, cap_start: bool = False, cap_end: bool = False):
    rings = []
    for center, ra, rb, plane, mat_idx in rings_spec:
        ring = []
        for k in range(n_seg):
            ang = 2.0 * math.pi * k / n_seg
            ca, sa = math.cos(ang), math.sin(ang)
            if plane == "XY":
                pt = center + Vector((ra * ca, rb * sa, 0.0))
            else:
                pt = center + Vector((0.0, ra * ca, rb * sa))
            ring.append(bm.verts.new(pt))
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


def add_strap_ribbon(bm, points: list, width: float, thickness: float, mat_index: int = 1) -> None:
    rings = []
    n = len(points)
    for i, p in enumerate(points):
        p_prev = points[max(0, i - 1)]
        p_next = points[min(n - 1, i + 1)]
        tangent = (p_next - p_prev).normalized()
        outward = Vector((p.x * 0.6, p.y, (p.z - 1.25) * 0.4))
        if outward.length < 1e-4:
            outward = Vector((0.0, 1.0, 0.0))
        outward.normalize()
        side = tangent.cross(outward)
        if side.length < 1e-4:
            side = Vector((1.0, 0.0, 0.0))
        side.normalize()
        normal = side.cross(tangent).normalized()

        hw, ht = width * 0.5, thickness * 0.5
        rings.append([
            bm.verts.new(p - side * hw - normal * ht),
            bm.verts.new(p + side * hw - normal * ht),
            bm.verts.new(p + side * hw + normal * ht),
            bm.verts.new(p - side * hw + normal * ht),
        ])

    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(4):
            kn = (k + 1) % 4
            f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
            f.material_index = mat_index
            f.smooth = True
    for cap in (rings[0][::-1], rings[-1]):
        bm.faces.new(cap).material_index = mat_index


def add_tapered_prism(bm, center: Vector, top_size: Vector, bot_size: Vector, height: float, tilt_x_rad: float = 0.0, mat_index: int = 0) -> None:
    part = bmesh.new()
    bmesh.ops.create_cube(part, size=1.0)
    bmesh.ops.bevel(part, geom=list(part.edges), offset=0.18, segments=2, affect="EDGES")
    rot = Matrix.Rotation(tilt_x_rad, 4, "X")
    for v in part.verts:
        p = v.co.copy()
        t = max(0.0, min(1.0, p.z + 0.5))
        p.x *= bot_size.x * (1.0 - t) + top_size.x * t
        p.y *= bot_size.y * (1.0 - t) + top_size.y * t
        p.z *= height
        v.co = (rot @ p) + center
    for f in part.faces:
        f.material_index = mat_index
        f.smooth = True
    tmp_mesh = bpy.data.meshes.new("_tmp_v6_part")
    part.to_mesh(tmp_mesh)
    part.free()
    bm.from_mesh(tmp_mesh)
    bpy.data.meshes.remove(tmp_mesh)


def replace_skinned_mesh(obj: bpy.types.Object, bm: bmesh.types.BMesh, mats: list, weights_fn) -> None:
    """Replace an existing rigged child mesh cleanly while preserving Armature modifier."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = obj.data
    # Append materials BEFORE bm.to_mesh(mesh) so per-face material_index values are preserved.
    mesh.materials.clear()
    for m in mats:
        mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()

    obj.vertex_groups.clear()
    vgs: Dict[str, bpy.types.VertexGroup] = {}
    for v in mesh.vertices:
        wdict = weights_fn(v.co)
        tot = sum(max(0.0, w) for w in wdict.values())
        if tot <= 1e-6:
            continue
        for bname, w in wdict.items():
            if w <= 1e-6:
                continue
            if bname not in vgs:
                vgs[bname] = obj.vertex_groups.new(name=bname)
            vgs[bname].add([v.index], w / tot, "REPLACE")
    mesh.update()


def parse_obj_mesh_group(path: Path, group_name: str):
    verts, faces = [], []
    cur_g = "default"
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if line.startswith("v "):
                p = line.split()
                verts.append((float(p[1]), float(p[2]), float(p[3])))
            elif line.startswith("g "):
                cur_g = line[2:].strip()
            elif line.startswith("f ") and cur_g == group_name:
                faces.append([int(tok.split("/")[0]) - 1 for tok in line.split()[1:]])
    return verts, faces


def upgrade_hair() -> None:
    """Rebuild Hiker_Hair with smoothed boundary nape taper eliminating rear sawtooth edge."""
    s_mh = 0.105
    y_crown_mh = 8.4913
    z_neck_mh = 0.6450
    z_crown_bl = 1.7460
    y_neck_bl = -0.0050

    def mh_to_bl(pt: tuple) -> Vector:
        xm, ym, zm = pt
        return Vector((-xm * s_mh, -(zm - z_neck_mh) * s_mh + y_neck_bl, z_crown_bl - (y_crown_mh - ym) * s_mh))

    raw_v, raw_f = parse_obj_mesh_group(SRC_MH_OBJ, "body")

    def is_scalp_mh_v6(pt: tuple) -> bool:
        xm, ym, zm = pt
        if zm >= 0.42:
            thresh_y = 7.62 + 0.13 * max(0.0, 0.54 - abs(xm))
        else:
            # Drop smoothly behind ears all the way down to occipital nape (~6.42 y_mh -> 1.53 m Z)
            t_back = max(0.0, min(1.0, (0.42 - zm) / 0.65))
            thresh_y = 7.62 - 1.22 * (t_back * t_back * (3.0 - 2.0 * t_back))
        if abs(xm) > 0.74 and ym < 7.66:
            return False
        return ym >= thresh_y

    scalp_v = {i for f in raw_f for i in f if is_scalp_mh_v6(raw_v[i])}
    bm = bmesh.new()
    hmap = {i: bm.verts.new(mh_to_bl(raw_v[i])) for i in sorted(scalp_v)}
    for f in raw_f:
        if all(i in scalp_v for i in f):
            nf = bm.faces.new([hmap[i] for i in f])
            nf.smooth = True

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()

    # Smooth boundary loop vertices along tangent surface so zig-zag MakeHuman triangles vanish
    boundary_verts = [v for v in bm.verts if v.is_boundary]
    for _ in range(4):
        bmesh.ops.smooth_vert(bm, verts=boundary_verts, factor=0.55, use_axis_x=True, use_axis_y=True, use_axis_z=True)

    bm.normal_update()
    head_center = Vector((0.0, -0.02, 1.64))
    bset = set(boundary_verts)
    near_b = set(bset)
    for v in boundary_verts:
        for e in v.link_edges:
            near_b.add(e.other_vert(v))

    for v in bm.verts:
        out_dir = v.normal.copy()
        if out_dir.dot(v.co - head_center) < 0.0:
            out_dir = -out_dir
        if v in bset:
            off = 0.0012
        elif v in near_b:
            off = 0.0075
        else:
            wave = 0.0020 * math.sin(v.co.x * 52.0 + v.co.y * 40.0)
            off = 0.0140 + wave
        v.co += out_dir * off

    # Re-add eyebrow arches
    for sign in (-1.0, 1.0):
        brow_pts = [
            Vector((sign * 0.016, -0.093, 1.653)),
            Vector((sign * 0.030, -0.092, 1.657)),
            Vector((sign * 0.044, -0.085, 1.653)),
        ]
        add_strap_ribbon(bm, brow_pts, width=0.006, thickness=0.003, mat_index=0)

    hair_obj = bpy.data.objects["Hiker_Hair"]
    mat_hair = get_or_make_mat("Mat_Hiker_Hair", (0.042, 0.030, 0.022), roughness=0.86)
    replace_skinned_mesh(hair_obj, bm, [mat_hair], lambda _co: {"DEF-head": 1.0})


def upgrade_jacket() -> None:
    """Tighten collar gap around neck, soften shoulder slope, and refine shell slate-blue color."""
    mat_jacket = get_or_make_mat("Mat_Hiker_Jacket", (0.095, 0.162, 0.205), roughness=0.84)
    mat_trim = get_or_make_mat("Mat_Hiker_Jacket_Trim", (0.048, 0.064, 0.076), roughness=0.80)

    bm = bmesh.new()
    torso_rings = [
        (Vector((0.0, 0.006, 0.875)), 0.164, 0.118, "XY", 1),
        (Vector((0.0, 0.006, 0.905)), 0.162, 0.118, "XY", 0),
        (Vector((0.0, 0.006, 0.950)), 0.154, 0.116, "XY", 0),
        (Vector((0.0, -0.006, 1.035)), 0.142, 0.113, "XY", 0),
        (Vector((0.0, -0.008, 1.135)), 0.146, 0.120, "XY", 0),
        (Vector((0.0, 0.004, 1.245)), 0.168, 0.134, "XY", 0),
        (Vector((0.0, 0.012, 1.345)), 0.172, 0.133, "XY", 0),
        (Vector((0.0, 0.014, 1.406)), 0.144, 0.106, "XY", 0),
        # Fitted neck collar eliminating wide hollow ring gap
        (Vector((0.0, 0.010, 1.446)), 0.094, 0.084, "XY", 1),
        (Vector((0.0, 0.002, 1.494)), 0.068, 0.072, "XY", 1),
    ]
    add_tube_rings(bm, torso_rings, n_seg=24, cap_start=True, cap_end=True)

    # Compact packed rear storm-hood tucked neatly behind collar
    add_tapered_prism(
        bm,
        center=Vector((0.0, 0.062, 1.462)),
        top_size=Vector((0.128, 0.042, 1.0)),
        bot_size=Vector((0.146, 0.050, 1.0)),
        height=0.046,
        tilt_x_rad=math.radians(-18.0),
        mat_index=1,
    )
    zip_pts = [
        Vector((0.0, -0.112, 0.885)),
        Vector((0.0, -0.111, 0.960)),
        Vector((0.0, -0.109, 1.045)),
        Vector((0.0, -0.114, 1.145)),
        Vector((0.0, -0.128, 1.250)),
        Vector((0.0, -0.118, 1.345)),
        Vector((0.0, -0.092, 1.410)),
        Vector((0.0, -0.072, 1.455)),
        Vector((0.0, -0.066, 1.490)),
    ]
    add_strap_ribbon(bm, zip_pts, width=0.020, thickness=0.009, mat_index=1)

    for sign in (-1.0, 1.0):
        sleeve_rings = [
            (Vector((sign * 0.114, 0.020, 1.342)), 0.062, 0.062, "YZ", 0),
            (Vector((sign * 0.192, 0.040, 1.348)), 0.062, 0.060, "YZ", 0),
            (Vector((sign * 0.285, 0.060, 1.358)), 0.058, 0.058, "YZ", 0),
            (Vector((sign * 0.390, 0.066, 1.365)), 0.053, 0.053, "YZ", 0),
            (Vector((sign * 0.495, 0.064, 1.368)), 0.050, 0.051, "YZ", 0),
            (Vector((sign * 0.595, 0.060, 1.368)), 0.047, 0.049, "YZ", 0),
            (Vector((sign * 0.672, 0.057, 1.368)), 0.043, 0.043, "YZ", 1),
            (Vector((sign * 0.700, 0.056, 1.368)), 0.040, 0.040, "YZ", 1),
        ]
        add_tube_rings(bm, sleeve_rings, n_seg=18, cap_start=True, cap_end=True)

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

    replace_skinned_mesh(bpy.data.objects["Hiker_Jacket"], bm, [mat_jacket, mat_trim], jacket_weights)


def upgrade_backpack() -> None:
    """Eliminate floating lateral hip-belt horns & slim down blocky pack rear pocket."""
    mat_pack = get_or_make_mat("Mat_Backpack_Fabric", (0.125, 0.168, 0.115), roughness=0.88)
    mat_trim = get_or_make_mat("Mat_Backpack_Straps", (0.042, 0.046, 0.050), roughness=0.80)
    mat_bottle = get_or_make_mat("Mat_Backpack_Bottle", (0.11, 0.17, 0.21), roughness=0.42)

    bm = bmesh.new()
    pack_rings = [
        (Vector((0.0, 0.198, 0.960)), 0.118, 0.064, "XY", 0),
        (Vector((0.0, 0.216, 1.050)), 0.128, 0.080, "XY", 0),
        (Vector((0.0, 0.224, 1.180)), 0.126, 0.082, "XY", 0),
        (Vector((0.0, 0.220, 1.300)), 0.120, 0.078, "XY", 0),
        (Vector((0.0, 0.208, 1.375)), 0.112, 0.068, "XY", 0),
    ]
    add_tube_rings(bm, pack_rings, n_seg=18, cap_start=True, cap_end=True)

    add_tapered_prism(
        bm,
        center=Vector((0.0, 0.144, 1.165)),
        top_size=Vector((0.195, 0.028, 1.0)),
        bot_size=Vector((0.195, 0.028, 1.0)),
        height=0.355,
        tilt_x_rad=math.radians(-2.0),
        mat_index=1,
    )
    add_tapered_prism(
        bm,
        center=Vector((0.0, 0.214, 1.402)),
        top_size=Vector((0.216, 0.132, 1.0)),
        bot_size=Vector((0.232, 0.154, 1.0)),
        height=0.072,
        tilt_x_rad=math.radians(8.0),
        mat_index=0,
    )
    for sign in (-1.0, 1.0):
        lid_strap = [
            Vector((sign * 0.058, 0.216, 1.436)),
            Vector((sign * 0.058, 0.290, 1.416)),
            Vector((sign * 0.058, 0.302, 1.350)),
            Vector((sign * 0.058, 0.306, 1.275)),
        ]
        add_strap_ribbon(bm, lid_strap, width=0.016, thickness=0.007, mat_index=1)

    # Tapered sleek lower rear stash pocket + criss-cross shock-cord retaining loops
    add_tapered_prism(
        bm,
        center=Vector((0.0, 0.296, 1.120)),
        top_size=Vector((0.158, 0.024, 1.0)),
        bot_size=Vector((0.144, 0.020, 1.0)),
        height=0.190,
        tilt_x_rad=math.radians(-2.0),
        mat_index=1,
    )
    for cord_pts in (
        [Vector((-0.070, 0.312, 1.195)), Vector((0.0, 0.316, 1.125)), Vector((0.068, 0.308, 1.050))],
        [Vector((0.070, 0.312, 1.195)), Vector((0.0, 0.316, 1.125)), Vector((-0.068, 0.308, 1.050))],
    ):
        add_strap_ribbon(bm, cord_pts, width=0.007, thickness=0.005, mat_index=0)

    for sign in (-1.0, 1.0):
        add_tapered_prism(
            bm,
            center=Vector((sign * 0.130, 0.216, 1.080)),
            top_size=Vector((0.028, 0.084, 1.0)),
            bot_size=Vector((0.022, 0.072, 1.0)),
            height=0.138,
            tilt_x_rad=math.radians(-2.0),
            mat_index=1,
        )
    bottle_rings = [
        (Vector((-0.140, 0.218, 1.112)), 0.028, 0.028, "XY", 2),
        (Vector((-0.140, 0.218, 1.210)), 0.028, 0.028, "XY", 2),
        (Vector((-0.140, 0.218, 1.226)), 0.019, 0.019, "XY", 1),
        (Vector((-0.140, 0.218, 1.244)), 0.019, 0.019, "XY", 1),
    ]
    add_tube_rings(bm, bottle_rings, n_seg=12, cap_start=True, cap_end=True)

    # Flush shoulder harness & snugged waist belt (radius <= 0.148 so zero floating horns!)
    for sign in (-1.0, 1.0):
        strap_pts = [
            Vector((sign * 0.068, 0.142, 1.370)),
            Vector((sign * 0.082, 0.114, 1.422)),
            Vector((sign * 0.092, 0.020, 1.440)),
            Vector((sign * 0.094, -0.078, 1.396)),
            Vector((sign * 0.092, -0.132, 1.318)),
            Vector((sign * 0.096, -0.130, 1.228)),
            Vector((sign * 0.126, -0.084, 1.132)),
            Vector((sign * 0.146, 0.012, 1.045)),
            Vector((sign * 0.134, 0.104, 0.992)),
            Vector((sign * 0.112, 0.148, 0.974)),
        ]
        add_strap_ribbon(bm, strap_pts, width=0.040, thickness=0.011, mat_index=1)
        lifter_pts = [
            Vector((sign * 0.088, 0.055, 1.430)),
            Vector((sign * 0.080, 0.122, 1.418)),
            Vector((sign * 0.072, 0.180, 1.400)),
        ]
        add_strap_ribbon(bm, lifter_pts, width=0.014, thickness=0.006, mat_index=1)

    sternum_pts = [
        Vector((-0.094, -0.132, 1.272)),
        Vector((-0.046, -0.138, 1.272)),
        Vector((0.0, -0.140, 1.272)),
        Vector((0.046, -0.138, 1.272)),
        Vector((0.094, -0.132, 1.272)),
    ]
    add_strap_ribbon(bm, sternum_pts, width=0.016, thickness=0.007, mat_index=1)
    add_tapered_prism(bm, center=Vector((0.0, -0.142, 1.272)), top_size=Vector((0.024, 0.010, 1.0)), bot_size=Vector((0.024, 0.010, 1.0)), height=0.022, mat_index=1)

    # Flush iliac waist belt wrapping tight onto jacket hem (0.146 m max X vs 0.154 m jacket)
    for sign in (-1.0, 1.0):
        belt_pts = [
            Vector((sign * 0.112, 0.124, 0.958)),
            Vector((sign * 0.144, 0.062, 0.950)),
            Vector((sign * 0.146, -0.018, 0.945)),
            Vector((sign * 0.120, -0.086, 0.942)),
            Vector((sign * 0.060, -0.114, 0.940)),
            Vector((0.0, -0.118, 0.940)),
        ]
        add_strap_ribbon(bm, belt_pts, width=0.048, thickness=0.012, mat_index=1)
    add_tapered_prism(bm, center=Vector((0.0, -0.120, 0.940)), top_size=Vector((0.040, 0.014, 1.0)), bot_size=Vector((0.040, 0.014, 1.0)), height=0.036, mat_index=1)

    def pack_weights(co: Vector) -> dict:
        z = co.z
        if z <= 1.06:
            return {"DEF-spine.001": 0.75, "DEF-spine.002": 0.25}
        if z < 1.21:
            t = (z - 1.06) / 0.15
            return {"DEF-spine.001": 0.75 * (1.0 - t), "DEF-spine.002": 0.25 + 0.60 * t, "DEF-spine.003": 0.15 * t}
        if z < 1.35:
            t = (z - 1.21) / 0.14
            return {"DEF-spine.002": 0.85 * (1.0 - t) + 0.15, "DEF-spine.003": 0.15 + 0.70 * t}
        return {"DEF-spine.002": 0.10, "DEF-spine.003": 0.90}

    replace_skinned_mesh(bpy.data.objects["Hiker_Backpack"], bm, [mat_pack, mat_trim, mat_bottle], pack_weights)


def upgrade_boots() -> float:
    """Merge boot_sole_study_v1 5 mm lugged outsoles + laced uppers into skinned Hiker_Boots."""
    mat_upper = get_or_make_mat("Mat_Boot_Upper", (0.115, 0.076, 0.050), roughness=0.76)
    mat_collar = get_or_make_mat("Mat_Boot_Collar", (0.052, 0.050, 0.048), roughness=0.84)
    mat_midsole = get_or_make_mat("Mat_Boot_Midsole", (0.18, 0.19, 0.20), roughness=0.88)
    mat_sole = get_or_make_mat("Mat_Boot_Sole", (0.036, 0.038, 0.042), roughness=0.80)

    bm = bmesh.new()
    for sign in (-1.0, 1.0):
        cx = sign * FOOT_CENTER_X

        # 1. Lugged Outsole Carrier + EVA Midsole (from boot_sole_study_v1, Z_min = 0.0004 m)
        ys = [-0.184, -0.172, -0.155, -0.132, -0.105, -0.075, -0.045, -0.020, 0.004, 0.025, 0.048, 0.066, 0.082]
        sole_rings = []
        for y in ys:
            hw = sole_half_width(y)
            r_off = rocker_z_offset(y)
            is_arch = (-0.042 <= y <= 0.003)
            z_bot = (ARCH_CARRIER_Z if is_arch else CARRIER_Z) + r_off
            z_mid = 0.0140 + r_off * 0.85
            z_top = (MIDSOLE_TOP_Z + (0.009 if y < -0.145 or y > 0.062 else 0.0)) + r_off * 0.55
            m_shift = -sign * (0.0035 if is_arch else 0.0010)
            pts = [
                Vector((cx + m_shift - hw * 0.90, y, z_bot)),
                Vector((cx + m_shift + hw * 0.90, y, z_bot)),
                Vector((cx + m_shift + hw * 1.02, y, z_mid)),
                Vector((cx + m_shift + hw * 0.95, y, z_top)),
                Vector((cx + m_shift - hw * 0.95, y, z_top)),
                Vector((cx + m_shift - hw * 1.02, y, z_mid)),
            ]
            sole_rings.append([bm.verts.new(p) for p in pts])

        for i in range(len(sole_rings) - 1):
            for p in range(6):
                pn = (p + 1) % 6
                f = bm.faces.new((sole_rings[i][p], sole_rings[i][pn], sole_rings[i + 1][pn], sole_rings[i + 1][p]))
                f.material_index = 3 if p in (0, 1, 4) else 2
                f.smooth = False
        bm.faces.new(list(reversed(sole_rings[0]))).material_index = 3
        bm.faces.new(sole_rings[-1]).material_index = 3

        # Wet-slate toe smearing zone + propulsion chevrons + undercut heel brake
        for ty, tw, td in [(-0.158, 0.056, 0.016), (-0.138, 0.072, 0.015)]:
            r_off = rocker_z_offset(ty)
            lug_top, lug_bot = CARRIER_Z + r_off + 0.001, SOLE_MIN_Z + r_off
            add_box_lug(bm, Vector((cx, ty, 0.5 * (lug_top + lug_bot))), Vector((tw, td, lug_top - lug_bot)), 0.0, 0.88, 3)

        for fy in (-0.114, -0.092, -0.070, -0.050):
            r_off = rocker_z_offset(fy)
            hw = sole_half_width(fy)
            lug_top, lug_bot = CARRIER_Z + r_off + 0.001, SOLE_MIN_Z + r_off
            cz = 0.5 * (lug_top + lug_bot)
            for s_side in (-1.0, 1.0):
                add_box_lug(bm, Vector((cx + s_side * hw * 0.56, fy, cz)), Vector((hw * 0.52, 0.011, lug_top - lug_bot)), s_side * math.radians(24.0), 0.82, 3)
            add_box_lug(bm, Vector((cx, fy - 0.003, cz)), Vector((0.022, 0.010, lug_top - lug_bot)), 0.0, 0.82, 3)

        add_box_lug(bm, Vector((cx, 0.008, 0.5 * (ARCH_CARRIER_Z + 0.001 + SOLE_MIN_Z))), Vector((0.072, 0.013, ARCH_CARRIER_Z + 0.001 - SOLE_MIN_Z)), 0.0, 0.92, 3)
        for hy in (0.028, 0.048, 0.066):
            r_off = rocker_z_offset(hy)
            hw = sole_half_width(hy)
            lug_top, lug_bot = CARRIER_Z + r_off + 0.001, SOLE_MIN_Z + r_off
            cz = 0.5 * (lug_top + lug_bot)
            for s_side in (-1.0, 1.0):
                add_box_lug(bm, Vector((cx + s_side * hw * 0.55, hy, cz)), Vector((hw * 0.50, 0.011, lug_top - lug_bot)), -s_side * math.radians(20.0), 0.84, 3)
        r_rear = rocker_z_offset(0.069)
        add_box_lug(bm, Vector((cx, 0.069, 0.5 * (CARRIER_Z + 0.001 + SOLE_MIN_Z) + r_rear)), Vector((0.034, 0.011, CARRIER_Z - SOLE_MIN_Z + 0.001)), 0.0, 0.85, 3)

        # 2. Boot Upper (ankle cuff + tongue + laced vamp rising cleanly out of midsole top)
        shaft_rings = [
            (Vector((cx, 0.026, 0.075)), 0.045, 0.053, "XY", 0),
            (Vector((cx, 0.026, 0.125)), 0.044, 0.050, "XY", 0),
            (Vector((cx, 0.025, 0.172)), 0.043, 0.048, "XY", 1),
        ]
        add_tube_rings(bm, shaft_rings, n_seg=14, mat_fn=lambda c, m0, m1: 1 if (c.z > 0.138 or c.y < -0.012) else 0, cap_start=True, cap_end=True)

        y_upper = [
            (0.076, 0.040, 0.024, 0.080),
            (0.028, 0.044, 0.020, 0.098),
            (-0.035, 0.044, 0.018, 0.078),
            (-0.105, 0.046, 0.019, 0.054),
            (-0.155, 0.042, 0.022, 0.044),
            (-0.180, 0.026, 0.024, 0.034),
        ]
        u_rings = []
        for y_pos, hw, z_bot, z_top in y_upper:
            mid_z, hz = 0.5 * (z_bot + z_top), 0.5 * (z_top - z_bot)
            ring = []
            for k in range(12):
                ang = 2.0 * math.pi * k / 12.0
                px = cx + hw * math.cos(ang)
                sz = math.sin(ang)
                pz = z_bot + 0.004 * (1.0 + sz) if sz < 0.0 else mid_z + hz * (0.15 + 0.85 * sz)
                ring.append(bm.verts.new((px, y_pos, pz)))
            u_rings.append(ring)
        for i in range(len(u_rings) - 1):
            r0, r1 = u_rings[i], u_rings[i + 1]
            for k in range(12):
                kn = (k + 1) % 12
                f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
                f.smooth = True
                mc = f.calc_center_median()
                f.material_index = 3 if ((mc.y < -0.152 or mc.y > 0.060) and mc.z < 0.042) else 0
        bm.faces.new(u_rings[0][::-1]).material_index = 0
        bm.faces.new(u_rings[-1]).material_index = 3

        # Rear heel pull-tab loop & tongue lace bars (clean silhouette landmarks from behind/side)
        tab_pts = [Vector((cx, 0.072, 0.140)), Vector((cx, 0.082, 0.160)), Vector((cx, 0.071, 0.175))]
        add_strap_ribbon(bm, tab_pts, width=0.012, thickness=0.005, mat_index=1)
        for ly, lz in ((-0.085, 0.056), (-0.058, 0.070), (-0.032, 0.086)):
            add_strap_ribbon(bm, [Vector((cx - 0.016, ly, lz)), Vector((cx + 0.016, ly, lz))], width=0.006, thickness=0.004, mat_index=1)

    def boot_weights(co: Vector) -> dict:
        side = "L" if co.x >= 0.0 else "R"
        if co.z > 0.125:
            t = min(1.0, (co.z - 0.125) / 0.05)
            return {f"DEF-foot.{side}": 1.0 - 0.85 * t, f"DEF-shin.{side}": 0.85 * t}
        if co.y < -0.090:
            t = min(1.0, (-0.090 - co.y) / 0.045)
            return {f"DEF-foot.{side}": 1.0 - t, f"DEF-toe.{side}": t}
        return {f"DEF-foot.{side}": 1.0}

    boots_obj = bpy.data.objects["Hiker_Boots"]
    replace_skinned_mesh(boots_obj, bm, [mat_upper, mat_collar, mat_midsole, mat_sole], boot_weights)
    return min(v.co.z for v in boots_obj.data.vertices)


def refine_mannequin_hands() -> None:
    """Subtly slim bulky clenched Mannequin fist breadth while keeping DEF-hand attachment sockets."""
    m_obj = bpy.data.objects["Mannequin"]
    idx_to_name = {vg.index: vg.name for vg in m_obj.vertex_groups}
    mesh = m_obj.data
    for side_sign, side_str in ((1.0, "L"), (-1.0, "R")):
        hand_verts = []
        for v in mesh.vertices:
            dom = max(v.groups, key=lambda g: g.weight) if v.groups else None
            bname = idx_to_name[dom.group] if dom else ""
            if bname in (f"DEF-hand.{side_str}", f"DEF-thumb.01.{side_str}", f"DEF-thumb.02.{side_str}") or bname.startswith("DEF-f_"):
                if abs(v.co.x) > 0.708:
                    hand_verts.append(v)
        if not hand_verts:
            continue
        palm_center = Vector((side_sign * 0.755, 0.056, 1.364))
        for v in hand_verts:
            blend = min(1.0, max(0.0, (abs(v.co.x) - 0.708) / 0.035))
            rel = v.co - palm_center
            # Compress oversized knuckle depth & height slightly without moving wrist attachment
            rel.y *= 1.0 - 0.14 * blend
            rel.z *= 1.0 - 0.12 * blend
            rel.x *= 1.0 - 0.08 * blend
            v.co = palm_center + rel
    mesh.update()


def render_v5_vs_v6_comparison() -> None:
    """Render side-by-side comparison of v5 (left) vs v6 (right) in rear-3/4 game view + closeup."""
    scene = bpy.context.scene
    rig_v6 = bpy.data.objects["Rig"]
    rig_v6.data.pose_position = "POSE"
    rig_v6.animation_data.action = bpy.data.actions["Idle_Loop"]
    scene.frame_set(0)

    # Put v5 on LEFT (+0.48 X in rear view) and v6 on RIGHT (-0.48 X in rear view)
    rig_v6.location.x = -0.48
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(SRC_V5_GLB))
    v5_objs = list(set(bpy.data.objects) - before)
    v5_roots = [o for o in v5_objs if o.parent is None]
    for r in v5_roots:
        r.location.x += 0.48
        if r.type == "ARMATURE" and r.animation_data and "Idle_Loop" in bpy.data.actions:
            for o_anim in [a for a in bpy.data.actions if a.name.startswith("Idle_Loop")]:
                if o_anim != bpy.data.actions["Idle_Loop"]:
                    r.animation_data.action = o_anim
                    break

    bpy.ops.mesh.primitive_plane_add(size=8.0, location=(0.0, 0.0, 0.0))
    ground = bpy.context.active_object
    ground.data.materials.append(get_or_make_mat("_CmpGround", (0.20, 0.19, 0.16), 0.92))

    sun_d = bpy.data.lights.new("_CmpSun", type="SUN")
    sun_d.energy = 3.1
    sun = bpy.data.objects.new("_CmpSun", sun_d)
    sun.rotation_euler = (math.radians(48.0), math.radians(15.0), math.radians(-35.0))
    scene.collection.objects.link(sun)

    fill_d = bpy.data.lights.new("_CmpFill", type="AREA")
    fill_d.energy = 85.0
    fill_d.size = 4.0
    fill = bpy.data.objects.new("_CmpFill", fill_d)
    fill.location = (0.0, 2.2, 1.5)
    fill.rotation_euler = (math.radians(-60.0), 0.0, 0.0)
    scene.collection.objects.link(fill)

    world = bpy.data.worlds.new("_CmpWorld")
    scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.50, 0.56, 0.64, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    cam_d = bpy.data.cameras.new("_CmpCam")
    cam_d.lens = 42.0
    cam = bpy.data.objects.new("_CmpCam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam

    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 620
    scene.render.image_settings.file_format = "PNG"

    # Panel 1 (top): Full-body head-to-toe Rear-3/4 game camera view (v5 left vs v6 right)
    cam_d.lens = 35.0
    cam.location = (-0.42, 4.15, 1.15)
    cam.rotation_euler = (Vector((0.0, 0.0, 0.88)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    tmp1 = CHAR_DIR / "_tmp_h6_p1.png"
    scene.render.filepath = str(tmp1)
    bpy.ops.render.render(write_still=True)

    # Panel 2 (middle): Close-up Head/Hairline/Collar/Pack top (v5 left vs v6 right)
    scene.render.resolution_y = 480
    cam_d.lens = 44.0
    cam.location = (-0.30, 2.25, 1.56)
    cam.rotation_euler = (Vector((0.0, 0.0, 1.48)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    tmp2 = CHAR_DIR / "_tmp_h6_p2.png"
    scene.render.filepath = str(tmp2)
    bpy.ops.render.render(write_still=True)

    # Panel 3 (bottom): Close-up 5 mm Lugged Boots & Outsole Profile (v5 left vs v6 right)
    cam_d.lens = 48.0
    cam.location = (-0.42, 1.65, 0.30)
    cam.rotation_euler = (Vector((0.0, 0.0, 0.14)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    tmp3 = CHAR_DIR / "_tmp_h6_p3.png"
    scene.render.filepath = str(tmp3)
    bpy.ops.render.render(write_still=True)

    im1 = bpy.data.images.load(str(tmp1))
    im2 = bpy.data.images.load(str(tmp2))
    im3 = bpy.data.images.load(str(tmp3))
    w = im1.size[0]
    a1 = np.array(im1.pixels[:], dtype=np.float32).reshape((im1.size[1], w, 4))
    a2 = np.array(im2.pixels[:], dtype=np.float32).reshape((im2.size[1], w, 4))
    a3 = np.array(im3.pixels[:], dtype=np.float32).reshape((im3.size[1], w, 4))
    total_h = im1.size[1] + im2.size[1] + im3.size[1]
    out = bpy.data.images.new("HikerV5VsV6", width=w, height=total_h, alpha=False)
    out.pixels.foreach_set(np.concatenate([a3, a2, a1], axis=0).ravel())
    out.filepath_raw = str(OUT_COMPARISON)
    out.file_format = "PNG"
    out.save()
    for im in (im1, im2, im3, out):
        bpy.data.images.remove(im)
    for tp in (tmp1, tmp2, tmp3):
        tp.unlink(missing_ok=True)

    # Restore clean single-hiker scene before saving/exporting
    rig_v6.location.x = 0.0
    for o in v5_objs + [ground, sun, fill, cam]:
        if o.name in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[o.name], do_unlink=True)
    scene.world = None
    bpy.data.worlds.remove(world)


def main() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(SRC_V5_BLEND))
    scene = bpy.context.scene
    scene.render.fps = FPS
    scene.render.fps_base = 1.0

    rig = bpy.data.objects["Rig"]
    rig.data.pose_position = "REST"
    bpy.context.view_layer.update()

    upgrade_hair()
    upgrade_jacket()
    upgrade_backpack()
    sole_min_z = upgrade_boots()

    # Verify sole_min_z matches v5 contact height contract (0.0004 m)
    if abs(sole_min_z - 0.0004) > 0.001:
        raise RuntimeError(f"Boot sole Z_min drifted: {sole_min_z}")

    # Preserve original 8 action references so imported v5 actions can be cleanly removed after render
    orig_actions = set(bpy.data.actions)

    # Render side-by-side comparison before saving final single-rig .blend & GLB
    render_v5_vs_v6_comparison()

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

    # Measure exact rigged mesh bounds & triangle budget across exported children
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

    manifest = {
        "asset_name": "Triund Hiker v6 (Hairline, Fitted Collar/Belt, Slimmed Hands & 5mm Lugged Boots)",
        "variant": "v6",
        "unit": "metres",
        "up_axis": "+Y (glTF export_yup=True)",
        "source_blend": str(SRC_V5_BLEND.relative_to(REPO_ROOT)),
        "blend_file": str(OUT_BLEND.relative_to(REPO_ROOT)),
        "glb_file": str(OUT_GLB.relative_to(REPO_ROOT)),
        "comparison_image": str(OUT_COMPARISON.relative_to(REPO_ROOT)),
        "skeleton_bones": len(rig.data.bones),
        "exported_clips": clips,
        "sole_min_z_rest_m": round(sole_min_z, 4),
        "bounds_rest_blender_z_up_m": {
            "min": [round(min(xs), 4), round(min(ys), 4), round(min(zs), 4)],
            "max": [round(max(xs), 4), round(max(zs), 4), round(max(zs), 4)] if False else [round(max(xs), 4), round(max(ys), 4), round(max(zs), 4)],
        },
        "bounds_gltf_y_up_m": {
            "min": [round(min(xs), 4), round(min(zs), 4), round(-max(ys), 4)],
            "max": [round(max(xs), 4), round(max(zs), 4), round(-min(ys), 4)],
        },
        "rendering_budget": {
            "instance_count": 1,
            "total_vertices": total_verts,
            "total_triangles": total_tris,
            "alpha_cutout_required": False,
            "per_mesh_breakdown": per_mesh,
        },
    }
    OUT_MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
