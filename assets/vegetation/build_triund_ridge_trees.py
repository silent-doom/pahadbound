"""Generate lightweight, realistically scaled Dhauladhar treeline variants for Triund Ridge.

Species grounded in site photography (Commons refs at local (+26, -53) m, (+122, -5) m):
- Triund_Tree_KharsuOak_01: mature wind-sculpted Quercus semecarpifolia (~8.6 m tall)
- Triund_Tree_KharsuOak_02: gnarled split-stem Quercus semecarpifolia (~6.1 m tall)
- Triund_Tree_Rhododendron_01: crooked arborescent Rhododendron arboreum (~3.8 m tall, sparse spring blooms)

Conventions (matching triund_shrub.glb / triund_grass_tuft.glb):
- Units: metres, +Y up on GLB export (export_yup=True).
- Origin of each variant: ground-level trunk center (Y=0 in GLB / Z=0 in Blender).
- Root collar extends down to -0.85 m (-0.70 m for rhododendron) so upright trees never float on 35-42 deg slopes.
- No alpha-masked leaf cards: faceted matte evergreen foliage clusters tuned for Godot gl_compatibility.

Run cleanly with:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python assets/vegetation/build_triund_ridge_trees.py
"""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector


REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "assets" / "vegetation"


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build Triund Ridge subalpine trees.")
    parser.add_argument("--variant", choices=("v1", "v2"), default="v1")
    return parser.parse_args(argv)


def variant_paths(variant: str) -> Dict[str, Path]:
    if variant == "v1":
        return {
            "blend": OUT_DIR / "triund_ridge_trees.blend",
            "glb": OUT_DIR / "triund_ridge_trees.glb",
            "manifest": OUT_DIR / "triund_ridge_trees.manifest.json",
            "preview": OUT_DIR / "triund_ridge_trees_closeup.png",
        }
    return {
        "blend": OUT_DIR / "triund_ridge_trees_v2.blend",
        "glb": OUT_DIR / "triund_ridge_trees_v2.glb",
        "manifest": OUT_DIR / "triund_ridge_trees_v2.manifest.json",
        "preview": OUT_DIR / "triund_ridge_trees_v2_closeup.png",
    }


def clear_scene() -> None:
    """Clear scene datablocks deterministically."""
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)

    for block_collection in (
        bpy.data.meshes,
        bpy.data.materials,
        bpy.data.cameras,
        bpy.data.lights,
        bpy.data.images,
    ):
        for block in list(block_collection):
            if block.users == 0:
                block_collection.remove(block)

    for coll in list(bpy.data.collections):
        if coll.users == 0:
            bpy.data.collections.remove(coll)


def create_material(
    name: str,
    base_color_linear: Tuple[float, float, float],
    roughness: float,
    specular: float = 0.22,
) -> bpy.types.Material:
    """Create a glTF-friendly matte Principled BSDF material."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*base_color_linear, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    return mat


def add_branch_tube(
    bm: bmesh.types.BMesh,
    points: Sequence[Vector],
    radii: Sequence[float],
    sides: int,
    mat_idx: int,
) -> None:
    """Sweep a low-poly tapered trunk or bough along control points."""
    rings: List[List[bmesh.types.BMVert]] = []
    for idx, pt in enumerate(points):
        tangent = (points[idx + 1] - pt).normalized() if idx < len(points) - 1 else (pt - points[idx - 1]).normalized()
        ref = Vector((0.0, 0.0, 1.0)) if abs(tangent.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        binormal = tangent.cross(ref).normalized()
        normal = binormal.cross(tangent).normalized()

        ring_verts: List[bmesh.types.BMVert] = []
        r = radii[idx]
        for s in range(sides):
            ang = (math.tau * s) / sides
            offset = (binormal * math.cos(ang) + normal * math.sin(ang)) * r
            ring_verts.append(bm.verts.new(pt + offset))
        rings.append(ring_verts)

    for r_i in range(len(rings) - 1):
        ra = rings[r_i]
        rb = rings[r_i + 1]
        for s in range(sides):
            s_next = (s + 1) % sides
            face = bm.faces.new((ra[s], ra[s_next], rb[s_next], rb[s]))
            face.material_index = mat_idx

    tip = bm.faces.new(rings[-1])
    tip.material_index = mat_idx


def add_canopy_cluster(
    bm: bmesh.types.BMesh,
    center: Vector,
    radii: Tuple[float, float, float],
    euler_xyz: Tuple[float, float, float],
    rng: random.Random,
    mat_idx: int,
    subdivisions: int = 1,
    jitter: float = 0.24,
) -> None:
    """Add an irregular faceted foliage mass representing wind-trimmed Himalayan oak/rhodo sprays."""
    res = bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=1.0)
    rot_m = Euler(euler_xyz, "XYZ").to_matrix()
    rx, ry, rz = radii
    for v in res["verts"]:
        p = v.co.copy()
        n = 1.0 + rng.uniform(-jitter, jitter)
        if p.z < -0.2:
            p.z *= 0.78
        p.x *= rx * n
        p.y *= ry * n
        p.z *= rz * n
        v.co = center + (rot_m @ p)

    vert_set = set(res["verts"])
    for f in bm.faces:
        if all(fv in vert_set for fv in f.verts):
            f.material_index = mat_idx
            f.smooth = False


def build_kharsu_oak_01(mats: Dict[str, int]) -> bpy.types.Mesh:
    """Mature wind-sculpted Quercus semecarpifolia (~8.6 m tall, dense irregular alpine oak crown)."""
    rng = random.Random(701)
    bm = bmesh.new()

    trunk = [
        Vector((0.00, 0.00, -0.85)),
        Vector((0.03, -0.02, 0.00)),
        Vector((0.08, 0.05, 1.45)),
        Vector((0.18, 0.12, 3.10)),
        Vector((0.10, 0.22, 4.95)),
        Vector((-0.05, 0.30, 6.75)),
    ]
    add_branch_tube(bm, trunk, [0.34, 0.26, 0.21, 0.17, 0.12, 0.06], sides=6, mat_idx=mats["bark"])

    boughs = [
        ([Vector((0.12, 0.08, 2.35)), Vector((-0.82, -0.38, 3.10)), Vector((-1.60, -0.68, 3.65))], [0.13, 0.085, 0.04]),
        ([Vector((0.16, 0.14, 3.05)), Vector((0.95, 0.45, 3.90)), Vector((1.72, 0.72, 4.45))], [0.115, 0.075, 0.035]),
        ([Vector((0.10, 0.20, 4.55)), Vector((-0.72, 0.88, 5.55)), Vector((-1.42, 1.42, 6.25))], [0.095, 0.065, 0.03]),
        ([Vector((0.02, 0.26, 5.40)), Vector((0.78, -0.58, 6.35)), Vector((1.30, -1.15, 6.95))], [0.085, 0.055, 0.028]),
        ([Vector((0.12, 0.16, 3.95)), Vector((-0.15, -0.95, 4.75))], [0.09, 0.04]),
    ]
    for pts, rads in boughs:
        add_branch_tube(bm, pts, rads, sides=5, mat_idx=mats["bark"])

    clusters = [
        # Lower ragged oak foliage hugging boughs from ~3.0 m upward
        (Vector((-1.35, -0.58, 3.65)), (1.18, 1.02, 0.82), "oak_core"),
        (Vector((-1.95, -0.92, 4.10)), (0.92, 0.80, 0.65), "oak_tip"),
        (Vector((-0.65, -0.25, 4.35)), (1.15, 1.05, 0.85), "oak_core"),
        (Vector((1.45, 0.62, 4.55)), (1.22, 1.05, 0.82), "oak_core"),
        (Vector((2.05, 0.90, 5.00)), (0.90, 0.80, 0.64), "oak_tip"),
        (Vector((-0.12, -0.88, 4.85)), (1.05, 0.95, 0.78), "oak_core"),
        # Dense overlapping mid-crown shelves
        (Vector((0.35, 0.25, 5.20)), (1.35, 1.20, 0.92), "oak_core"),
        (Vector((-0.75, 0.45, 5.75)), (1.25, 1.15, 0.88), "oak_core"),
        (Vector((1.10, 0.20, 5.90)), (1.08, 0.98, 0.78), "oak_tip"),
        (Vector((-1.38, 1.35, 6.45)), (1.18, 1.08, 0.82), "oak_core"),
        (Vector((-1.78, 1.65, 6.85)), (0.86, 0.78, 0.60), "oak_tip"),
        (Vector((1.18, -1.05, 7.00)), (1.14, 0.98, 0.78), "oak_core"),
        (Vector((1.48, -1.28, 7.45)), (0.82, 0.72, 0.56), "oak_tip"),
        # Asymmetric upper crest (~8.5 m)
        (Vector((-0.15, 0.35, 7.10)), (1.28, 1.15, 0.88), "oak_core"),
        (Vector((0.35, 0.55, 7.75)), (0.98, 0.88, 0.68), "oak_tip"),
        (Vector((-0.60, 0.15, 7.85)), (0.88, 0.82, 0.64), "oak_tip"),
    ]
    for pos, rads, mkey in clusters:
        euler = (rng.uniform(-0.28, 0.28), rng.uniform(-0.28, 0.28), rng.uniform(0.0, math.tau))
        add_canopy_cluster(bm, pos, rads, euler, rng, mats[mkey], subdivisions=1, jitter=0.24)

    bm.normal_update()
    mesh = bpy.data.meshes.new("Triund_Tree_KharsuOak_01_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def build_kharsu_oak_02(mats: Dict[str, int]) -> bpy.types.Mesh:
    """Gnarled dual-stem wind-bent Quercus semecarpifolia (~6.1 m tall)."""
    rng = random.Random(702)
    bm = bmesh.new()

    base = Vector((0.0, 0.0, -0.85))
    stem_a = [
        base,
        Vector((0.00, 0.00, 0.00)),
        Vector((-0.12, 0.08, 1.10)),
        Vector((-0.38, 0.22, 2.45)),
        Vector((-0.58, 0.38, 3.85)),
        Vector((-0.42, 0.52, 5.10)),
    ]
    add_branch_tube(bm, stem_a, [0.30, 0.22, 0.17, 0.13, 0.09, 0.045], sides=6, mat_idx=mats["bark"])

    stem_b = [
        Vector((-0.05, 0.02, 0.55)),
        Vector((0.45, -0.22, 1.75)),
        Vector((0.92, -0.45, 3.05)),
        Vector((1.15, -0.52, 4.35)),
    ]
    add_branch_tube(bm, stem_b, [0.15, 0.11, 0.075, 0.04], sides=5, mat_idx=mats["bark"])

    sub_branch = [Vector((-0.42, 0.28, 2.55)), Vector((-1.15, -0.48, 3.35)), Vector((-1.55, -0.82, 3.90))]
    add_branch_tube(bm, sub_branch, [0.085, 0.055, 0.03], sides=5, mat_idx=mats["bark"])

    clusters = [
        (Vector((-1.45, -0.72, 3.75)), (1.02, 0.90, 0.72), "oak_core"),
        (Vector((-1.88, -1.02, 4.20)), (0.78, 0.68, 0.54), "oak_tip"),
        (Vector((-0.65, -0.10, 3.65)), (0.98, 0.88, 0.72), "oak_core"),
        (Vector((0.98, -0.42, 3.85)), (1.05, 0.92, 0.72), "oak_core"),
        (Vector((1.28, -0.55, 4.60)), (1.08, 0.94, 0.74), "oak_tip"),
        (Vector((-0.45, 0.38, 4.45)), (1.22, 1.05, 0.82), "oak_core"),
        (Vector((0.25, 0.10, 4.90)), (1.02, 0.92, 0.72), "oak_core"),
        (Vector((-0.38, 0.55, 5.35)), (1.08, 0.95, 0.72), "oak_tip"),
        (Vector((-1.02, 0.82, 5.05)), (0.88, 0.78, 0.60), "oak_tip"),
    ]
    for pos, rads, mkey in clusters:
        euler = (rng.uniform(-0.26, 0.26), rng.uniform(-0.26, 0.26), rng.uniform(0.0, math.tau))
        add_canopy_cluster(bm, pos, rads, euler, rng, mats[mkey], subdivisions=1, jitter=0.22)

    bm.normal_update()
    mesh = bpy.data.meshes.new("Triund_Tree_KharsuOak_02_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def build_rhododendron_01(mats: Dict[str, int]) -> bpy.types.Mesh:
    """Crooked multi-stem arborescent Rhododendron arboreum (~3.8 m tall, glossy dark foliage + visible spring blooms)."""
    rng = random.Random(703)
    bm = bmesh.new()

    collar = Vector((0.0, 0.0, -0.70))
    stems = [
        ([collar, Vector((0.00, 0.00, 0.00)), Vector((-0.22, 0.15, 0.95)), Vector((-0.55, 0.42, 1.95)), Vector((-0.68, 0.55, 2.95))], [0.22, 0.16, 0.11, 0.075, 0.04]),
        ([Vector((0.02, -0.02, -0.05)), Vector((0.28, -0.18, 0.88)), Vector((0.68, -0.45, 1.85)), Vector((0.88, -0.58, 2.70))], [0.14, 0.10, 0.065, 0.035]),
        ([Vector((-0.02, -0.03, 0.10)), Vector((0.08, 0.35, 1.15)), Vector((0.25, 0.72, 2.25)), Vector((0.18, 0.82, 3.25))], [0.12, 0.085, 0.055, 0.03]),
    ]
    for pts, rads in stems:
        add_branch_tube(bm, pts, rads, sides=5, mat_idx=mats["bark"])

    foliage = [
        (Vector((-0.45, 0.30, 2.05)), (0.85, 0.76, 0.58), "rhodo_leaf"),
        (Vector((0.55, -0.35, 1.95)), (0.80, 0.72, 0.54), "rhodo_leaf"),
        (Vector((-0.68, 0.55, 2.92)), (0.98, 0.88, 0.66), "rhodo_leaf"),
        (Vector((-0.98, 0.72, 3.15)), (0.72, 0.64, 0.50), "rhodo_tip"),
        (Vector((0.88, -0.56, 2.72)), (0.95, 0.84, 0.62), "rhodo_leaf"),
        (Vector((1.12, -0.70, 2.92)), (0.68, 0.60, 0.46), "rhodo_tip"),
        (Vector((0.18, 0.80, 3.25)), (1.02, 0.90, 0.66), "rhodo_leaf"),
        (Vector((0.05, 0.52, 3.50)), (0.76, 0.68, 0.52), "rhodo_tip"),
        (Vector((-0.12, -0.10, 2.45)), (0.92, 0.84, 0.62), "rhodo_leaf"),
    ]
    for pos, rads, mkey in foliage:
        euler = (rng.uniform(-0.24, 0.24), rng.uniform(-0.24, 0.24), rng.uniform(0.0, math.tau))
        add_canopy_cluster(bm, pos, rads, euler, rng, mats[mkey], subdivisions=1, jitter=0.18)

    # Visible outer spring blossom trusses (subtle muted crimson clusters along canopy exterior)
    blooms = [
        Vector((-1.25, 0.35, 3.25)),
        Vector((-0.55, -0.42, 2.75)),
        Vector((1.15, -0.98, 3.05)),
        Vector((0.42, 0.12, 3.72)),
        Vector((-0.25, 0.92, 3.45)),
        Vector((0.68, -0.68, 2.25)),
    ]
    for bp in blooms:
        euler = (rng.uniform(0.0, math.tau), rng.uniform(0.0, math.tau), rng.uniform(0.0, math.tau))
        add_canopy_cluster(bm, bp, (0.18, 0.18, 0.15), euler, rng, mats["rhodo_bloom"], subdivisions=1, jitter=0.14)

    bm.normal_update()
    mesh = bpy.data.meshes.new("Triund_Tree_Rhododendron_01_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def build_himalayan_fir_01(mats: Dict[str, int]) -> bpy.types.Mesh:
    """Tall narrow Western Himalayan Silver Fir (Abies pindrow, ~10.8 m tall, tiered dark evergreen spire)."""
    rng = random.Random(704)
    bm = bmesh.new()

    trunk = [
        Vector((0.00, 0.00, -0.85)),
        Vector((0.01, 0.00, 0.00)),
        Vector((0.03, -0.02, 2.40)),
        Vector((0.01, 0.02, 5.20)),
        Vector((-0.02, 0.03, 7.90)),
        Vector((0.00, 0.00, 10.10)),
    ]
    add_branch_tube(bm, trunk, [0.30, 0.23, 0.17, 0.12, 0.07, 0.025], sides=6, mat_idx=mats["bark"])

    # Overlapping tiered conifer bough whorls tapering naturally to a continuous spire crown (~10.8 m)
    tiers = [
        (2.55, 1.55, 0.72, 5, "fir_core"),
        (3.55, 1.44, 0.68, 5, "fir_core"),
        (4.55, 1.30, 0.65, 5, "fir_core"),
        (5.55, 1.15, 0.62, 4, "fir_tip"),
        (6.50, 0.98, 0.58, 4, "fir_core"),
        (7.45, 0.82, 0.55, 4, "fir_tip"),
        (8.35, 0.64, 0.52, 4, "fir_core"),
        (9.20, 0.46, 0.50, 3, "fir_tip"),
    ]
    for z_tier, rad_xy, rad_z, n_lobes, mkey in tiers:
        ang0 = rng.uniform(0.0, math.tau)
        for k in range(n_lobes):
            ang = ang0 + (math.tau * k) / n_lobes + rng.uniform(-0.22, 0.22)
            dist = rad_xy * rng.uniform(0.40, 0.58)
            cx = math.cos(ang) * dist
            cy = math.sin(ang) * dist
            cz = z_tier - 0.10 + rng.uniform(-0.08, 0.10)
            rx = rad_xy * rng.uniform(0.56, 0.74)
            ry = rad_xy * rng.uniform(0.54, 0.70)
            euler = (rng.uniform(-0.22, 0.22), rng.uniform(-0.22, 0.22), ang)
            add_canopy_cluster(bm, Vector((cx, cy, cz)), (rx, ry, rad_z), euler, rng, mats[mkey], subdivisions=1, jitter=0.24)

    # Overlapping terminal spire crown (~9.8-10.7 m)
    add_canopy_cluster(bm, Vector((0.0, 0.0, 9.85)), (0.46, 0.44, 0.82), (0.0, 0.0, 0.4), rng, mats["fir_tip"], subdivisions=1, jitter=0.18)

    bm.normal_update()
    mesh = bpy.data.meshes.new("Triund_Tree_Fir_01_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def create_scale_posts(coll: bpy.types.Collection, mats_ref: bpy.types.Material, variant: str = "v1") -> None:
    """Create 1.75 m hiker silhouette and dark ground plane ONLY in PreviewRig."""
    hx = -9.5 if variant == "v2" else -7.2
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.22, radius2=0.19, depth=1.45, matrix=Matrix.Translation((hx, 0.0, 0.725)))
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.12, matrix=Matrix.Translation((hx, 0.0, 1.63)))
    mesh = bpy.data.meshes.new("Preview_ScaleRef_Hiker")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("Preview_ScaleRef_Hiker", mesh)
    obj.data.materials.append(mats_ref)
    coll.objects.link(obj)

    # Dark ground plane at Z=0
    bm_g = bmesh.new()
    bmesh.ops.create_grid(bm_g, x_segments=4, y_segments=4, size=18.0)
    mesh_g = bpy.data.meshes.new("Preview_Ground")
    bm_g.to_mesh(mesh_g)
    bm_g.free()
    mat_g = create_material("Mat_Preview_Ground", (0.045, 0.048, 0.038), roughness=0.95, specular=0.10)
    obj_g = bpy.data.objects.new("Preview_Ground", mesh_g)
    obj_g.data.materials.append(mat_g)
    coll.objects.link(obj_g)


def setup_preview_and_render(preview_coll: bpy.types.Collection, preview_path: Path, variant: str = "v1") -> None:
    sun_data = bpy.data.lights.new("Preview_Sun", type="SUN")
    sun_data.energy = 3.2
    sun_data.angle = math.radians(1.8)
    sun_obj = bpy.data.objects.new("Preview_Sun", sun_data)
    sun_obj.rotation_euler = (math.radians(52.0), math.radians(18.0), math.radians(-38.0))
    preview_coll.objects.link(sun_obj)

    world = bpy.data.worlds.new("Preview_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.29, 0.48, 0.75, 1.0)
    bg.inputs["Strength"].default_value = 0.75

    cam_data = bpy.data.cameras.new("Preview_Cam")
    cam_data.lens = 28.0 if variant == "v2" else 30.0
    cam_obj = bpy.data.objects.new("Preview_Cam", cam_data)
    preview_coll.objects.link(cam_obj)
    eye = Vector((0.0, -25.0, 5.4)) if variant == "v2" else Vector((0.2, -20.5, 4.7))
    target = Vector((0.0, 0.0, 4.8)) if variant == "v2" else Vector((0.2, 0.0, 4.2))
    cam_obj.location = eye
    cam_obj.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam_obj

    scene = bpy.context.scene
    valid_engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    for candidate in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        if candidate in valid_engines:
            scene.render.engine = candidate
            break
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 640
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(preview_path)
    bpy.ops.render.render(write_still=True)


def main() -> None:
    args = parse_args()
    paths = variant_paths(args.variant)
    clear_scene()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0

    export_coll = bpy.data.collections.new("Trees_Export")
    bpy.context.scene.collection.children.link(export_coll)
    preview_coll = bpy.data.collections.new("PreviewRig")
    bpy.context.scene.collection.children.link(preview_coll)

    # Restrained Dhauladhar colors calibrated in linear RGB against April/May/June site references
    material_defs = [
        ("Mat_Tree_OakBark", (0.068, 0.056, 0.048), 0.92, 0.16),
        ("Mat_Oak_Foliage_Core", (0.052, 0.072, 0.028), 0.84, 0.18),
        ("Mat_Oak_Foliage_Tip", (0.088, 0.106, 0.036), 0.78, 0.22),
        ("Mat_Rhodo_Foliage_Core", (0.038, 0.068, 0.026), 0.72, 0.26),
        ("Mat_Rhodo_Foliage_Tip", (0.062, 0.102, 0.038), 0.66, 0.28),
        ("Mat_Rhodo_Bloom", (0.340, 0.032, 0.042), 0.56, 0.25),
        ("Mat_Fir_Foliage_Core", (0.024, 0.044, 0.024), 0.86, 0.14),
        ("Mat_Fir_Foliage_Tip", (0.038, 0.066, 0.032), 0.80, 0.18),
    ]
    mat_objs = [create_material(name, col, r, sp) for name, col, r, sp in material_defs]
    mats = {
        "bark": 0,
        "oak_core": 1,
        "oak_tip": 2,
        "rhodo_leaf": 3,
        "rhodo_tip": 4,
        "rhodo_bloom": 5,
        "fir_core": 6,
        "fir_tip": 7,
    }

    if args.variant == "v2":
        specs = [
            ("Triund_Tree_Fir_01", build_himalayan_fir_01(mats), (-6.2, 0.0, 0.0)),
            ("Triund_Tree_KharsuOak_01", build_kharsu_oak_01(mats), (-1.2, 0.0, 0.0)),
            ("Triund_Tree_KharsuOak_02", build_kharsu_oak_02(mats), (4.0, 0.0, 0.0)),
            ("Triund_Tree_Rhododendron_01", build_rhododendron_01(mats), (7.8, 0.0, 0.0)),
        ]
    else:
        specs = [
            ("Triund_Tree_KharsuOak_01", build_kharsu_oak_01(mats), (-3.8, 0.0, 0.0)),
            ("Triund_Tree_KharsuOak_02", build_kharsu_oak_02(mats), (1.8, 0.0, 0.0)),
            ("Triund_Tree_Rhododendron_01", build_rhododendron_01(mats), (6.0, 0.0, 0.0)),
        ]

    export_objs = []
    manifest_variants = []
    total_verts = 0
    total_tris = 0

    for name, mesh, loc in specs:
        for m in mat_objs:
            mesh.materials.append(m)
        obj = bpy.data.objects.new(name, mesh)
        obj.location = loc
        export_coll.objects.link(obj)
        export_objs.append(obj)

        verts_np = [(v.co.x, v.co.y, v.co.z) for v in mesh.vertices]
        xs, ys, zs = zip(*verts_np)
        tris = sum(len(p.vertices) - 2 for p in mesh.polygons)
        total_verts += len(mesh.vertices)
        total_tris += tris
        manifest_variants.append({
            "name": name,
            "mesh_name": mesh.name,
            "scene_location_m": list(loc),
            "vertex_count": len(mesh.vertices),
            "triangle_count": tris,
            "local_bounds_blender_z_up_m": {
                "min": [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)],
                "max": [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)],
            },
            "height_above_ground_m": round(max(zs), 3),
            "root_skirt_depth_m": round(-min(zs), 3),
        })

    ref_mat = create_material("Mat_Preview_HikerRef", (0.20, 0.45, 0.68), 0.60, 0.25)
    create_scale_posts(preview_coll, ref_mat, args.variant)

    bpy.ops.wm.save_as_mainfile(filepath=str(paths["blend"]))

    # Export ONLY the tree variants (+Y up, metres) to GLB
    bpy.ops.object.select_all(action="DESELECT")
    for obj in export_objs:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = export_objs[0]
    bpy.ops.export_scene.gltf(
        filepath=str(paths["glb"]),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
    )

    setup_preview_and_render(preview_coll, paths["preview"], args.variant)
    bpy.ops.wm.save_as_mainfile(filepath=str(paths["blend"]))

    manifest = {
        "asset_name": f"Triund Ridge Subalpine Trees ({args.variant})",
        "variant": args.variant,
        "unit": "metres",
        "up_axis": "+Y (glTF export_yup=True)",
        "blend_file": str(paths["blend"].relative_to(REPO_ROOT)),
        "glb_file": str(paths["glb"].relative_to(REPO_ROOT)),
        "preview_image": str(paths["preview"].relative_to(REPO_ROOT)),
        "total_vertices": total_verts,
        "total_triangles": total_tris,
        "variants": manifest_variants,
        "placement_guidance": {
            "orientation": "Keep trunks upright (+Y world up, max wind tilt <= 6 deg), NOT aligned to steep slope normals; root collars extend 0.70-0.85 m below origin so sinking 0.15 m hides trunk bases on slopes up to ~42 deg.",
            "supported_zones": "Lower-to-mid approach flanks and downslope hollows (Z_world < +22 m / < ~2,817 m ASL), >= 5.5 m from trail centerline, normal.y >= 0.72, >= 9.0 m spacing; prefer Abies pindrow (Fir_01) slightly further off-trail (>= 10 m) on steep flank shoulders framing distant ridge views.",
            "tree_free_zone": "Keep the upper wind-exposed Triund meadow crest (Z_world >= +26 m / > ~2,821 m ASL near trail end) clear of trees, consistent with OSM way/56688966 and Triund (22357041548).jpg.",
        },
    }
    paths["manifest"].write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
