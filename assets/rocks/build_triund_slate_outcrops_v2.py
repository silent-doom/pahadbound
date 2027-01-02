"""Generate versioned, lightweight Triund trailside layered Kangra slate outcrops (v2).

Preserves existing assets/rocks/triund_slate_rocks.glb (v1) and triund_trail_steps.glb untouched.

Produces:
- assets/rocks/triund_slate_outcrops_v2.blend
- assets/rocks/triund_slate_outcrops_v2.glb (metres, +Y up, 3 composite outcrop clusters)
- assets/rocks/triund_slate_outcrops_v2.manifest.json (bounds, triangle budget, placement rules)
- assets/rocks/triund_slate_outcrops_v1_vs_v2.png (v1 vs v2 sloped cutbank & close-up comparison)

Run cleanly with:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python assets/rocks/build_triund_slate_outcrops_v2.py
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector


REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "assets" / "rocks"
V1_GLB_PATH = OUT_DIR / "triund_slate_rocks.glb"
BLEND_PATH = OUT_DIR / "triund_slate_outcrops_v2.blend"
GLB_PATH = OUT_DIR / "triund_slate_outcrops_v2.glb"
MANIFEST_PATH = OUT_DIR / "triund_slate_outcrops_v2.manifest.json"
PREVIEW_PATH = OUT_DIR / "triund_slate_outcrops_v1_vs_v2.png"


def clear_scene() -> None:
    """Remove all objects and orphan datablocks for deterministic generation."""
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


def create_rock_material(
    name: str,
    base_color: Tuple[float, float, float],
    roughness: float,
    specular: float = 0.22,
) -> bpy.types.Material:
    """Create a restrained matte Principled BSDF slate/soil material."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    return mat


def add_fractured_slate_plate(
    bm: bmesh.types.BMesh,
    center: Vector,
    rx: float,
    ry: float,
    thickness: float,
    sides: int,
    euler_deg: Tuple[float, float, float],
    rng: random.Random,
    top_mat_idx: int,
    side_mat_idx: int,
    edge_mat_idx: int,
    wedge_taper_x: float = 0.0,
    split_step: bool = True,
) -> None:
    """Add an irregular cleaved slate plate with jagged fracture outline and stepped cleavage top."""
    rot = Euler(tuple(math.radians(a) for a in euler_deg), "XYZ").to_matrix()

    # Non-uniform angular spacing produces authentic asymmetric cross-joints
    raw_steps = [rng.uniform(0.65, 1.45) for _ in range(sides)]
    total = sum(raw_steps)
    angles: List[float] = []
    acc = rng.uniform(0.0, math.tau)
    for step in raw_steps:
        angles.append(acc)
        acc += math.tau * (step / total)

    outline: List[Tuple[float, float]] = []
    for idx, ang in enumerate(angles):
        # Sharp angular cleavage corners & occasional recessed cross-joint notch
        rad_jit = rng.uniform(0.58, 1.24)
        if idx % 2 == 0:
            rad_jit *= rng.uniform(0.82, 1.12)
        px = math.cos(ang) * rx * rad_jit
        py = math.sin(ang) * ry * rad_jit
        outline.append((px, py))

    half_h = thickness * 0.5
    cleave_dx = rng.uniform(-0.065, 0.065)
    cleave_dy = rng.uniform(-0.055, 0.055)
    step_axis_angle = rng.uniform(-0.5, 0.5)
    step_dir_x = math.cos(step_axis_angle)
    step_dir_y = math.sin(step_axis_angle)
    step_drop = thickness * rng.uniform(0.18, 0.34) if split_step else 0.0

    bot_verts: List[bmesh.types.BMVert] = []
    mid_verts: List[bmesh.types.BMVert] = []
    top_verts: List[bmesh.types.BMVert] = []

    for px, py in outline:
        # Optional along-strike thickness tapering (wedge-out)
        wedge = 1.0 + wedge_taper_x * (px / max(rx, 0.05))
        local_half = max(0.015, half_h * wedge)

        p_bot = Vector((px * 1.04, py * 1.04, -local_half + rng.uniform(-0.010, 0.010)))
        step_term = -step_drop if (split_step and (px * step_dir_x + py * step_dir_y) > 0.0) else 0.0
        z_top = local_half + px * cleave_dx + py * cleave_dy + step_term + rng.uniform(-0.008, 0.008)
        p_top = Vector((px * rng.uniform(0.82, 0.94), py * rng.uniform(0.82, 0.94), z_top))

        bot_verts.append(bm.verts.new(center + (rot @ p_bot)))
        if split_step:
            z_mid = local_half * rng.uniform(0.10, 0.42) + step_term * 0.35
            p_mid = Vector((px * rng.uniform(0.95, 1.04), py * rng.uniform(0.94, 1.02), z_mid))
            mid_verts.append(bm.verts.new(center + (rot @ p_mid)))
        top_verts.append(bm.verts.new(center + (rot @ p_top)))

    f_bot = bm.faces.new(list(reversed(bot_verts)))
    f_bot.material_index = side_mat_idx
    f_bot.smooth = False

    f_top = bm.faces.new(top_verts)
    f_top.material_index = top_mat_idx
    f_top.smooth = False

    for i in range(sides):
        j = (i + 1) % sides
        mat_wall = edge_mat_idx if (i % 2 == 1) else side_mat_idx
        if split_step:
            f1 = bm.faces.new((bot_verts[i], bot_verts[j], mid_verts[j], mid_verts[i]))
            f1.material_index = mat_wall
            f1.smooth = False
            f2 = bm.faces.new((mid_verts[i], mid_verts[j], top_verts[j], top_verts[i]))
            f2.material_index = top_mat_idx if (i % 3 == 0) else mat_wall
            f2.smooth = False
        else:
            f = bm.faces.new((bot_verts[i], bot_verts[j], top_verts[j], top_verts[i]))
            f.material_index = mat_wall
            f.smooth = False


def add_soil_anchor_collar(
    bm: bmesh.types.BMesh,
    center: Vector,
    rx: float,
    ry: float,
    top_z: float,
    bottom_z: float,
    tilt_y_deg: float,
    rng: random.Random,
    soil_mat_idx: int,
) -> None:
    """Build a buried earth/scree anchor prism to prevent floating seams on steep cutbanks."""
    sides = 8
    rot = Euler((math.radians(tilt_y_deg), 0.0, 0.0), "XYZ").to_matrix()
    bot_v: List[bmesh.types.BMVert] = []
    top_v: List[bmesh.types.BMVert] = []
    for i in range(sides):
        ang = (math.tau * i / sides) + rng.uniform(-0.10, 0.10)
        jit = rng.uniform(0.84, 1.10)
        px = math.cos(ang) * rx * jit
        py = math.sin(ang) * ry * jit
        p_b = Vector((px * 1.12, py * 1.12, bottom_z))
        p_t = Vector((px * 0.86, py * 0.86, top_z + rng.uniform(-0.025, 0.025)))
        bot_v.append(bm.verts.new(center + (rot @ p_b)))
        top_v.append(bm.verts.new(center + (rot @ p_t)))

    f_b = bm.faces.new(list(reversed(bot_v)))
    f_b.material_index = soil_mat_idx
    f_b.smooth = False
    f_t = bm.faces.new(top_v)
    f_t.material_index = soil_mat_idx
    f_t.smooth = False
    for i in range(sides):
        j = (i + 1) % sides
        f = bm.faces.new((bot_v[i], bot_v[j], top_v[j], top_v[i]))
        f.material_index = soil_mat_idx
        f.smooth = False


def build_outcrop_variation(
    name: str,
    seed: int,
    location: Tuple[float, float, float],
    materials: Sequence[bpy.types.Material],
    collar_spec: Dict[str, object],
    plates: Sequence[Dict[str, object]],
    collection: bpy.types.Collection,
) -> Dict[str, object]:
    """Assemble one composite multi-strata Kangra slate cutbank outcrop."""
    rng = random.Random(seed)
    bm = bmesh.new()

    add_soil_anchor_collar(
        bm=bm,
        center=Vector(collar_spec["center"]),
        rx=float(collar_spec["rx"]),
        ry=float(collar_spec["ry"]),
        top_z=float(collar_spec["top_z"]),
        bottom_z=float(collar_spec["bottom_z"]),
        tilt_y_deg=float(collar_spec.get("tilt_y_deg", 12.0)),
        rng=rng,
        soil_mat_idx=4,
    )

    for plate in plates:
        add_fractured_slate_plate(
            bm=bm,
            center=Vector(plate["center"]),
            rx=float(plate["rx"]),
            ry=float(plate["ry"]),
            thickness=float(plate["thickness"]),
            sides=int(plate.get("sides", 7)),
            euler_deg=tuple(float(v) for v in plate["euler_deg"]),
            rng=rng,
            top_mat_idx=int(plate.get("top_mat", 0)),
            side_mat_idx=int(plate.get("side_mat", 1)),
            edge_mat_idx=int(plate.get("edge_mat", 2)),
            wedge_taper_x=float(plate.get("wedge_taper_x", 0.0)),
            split_step=bool(plate.get("split_step", True)),
        )

    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

    mesh = bpy.data.meshes.new(name=f"{name}_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    for mat in materials:
        mesh.materials.append(mat)

    obj = bpy.data.objects.new(name=name, object_data=mesh)
    obj.location = location
    collection.objects.link(obj)

    xs = [v.co.x for v in mesh.vertices]
    ys = [v.co.y for v in mesh.vertices]
    zs = [v.co.z for v in mesh.vertices]
    dims = (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))

    return {
        "name": name,
        "mesh_name": mesh.name,
        "scene_location_blender_m": [round(v, 3) for v in location],
        "vertex_count": len(mesh.vertices),
        "triangle_count": len(mesh.polygons),
        "plate_count": len(plates),
        "bounds_blender_min_m": [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)],
        "bounds_blender_max_m": [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)],
        "glb_bounds_min_m": [round(min(xs), 3), round(min(zs), 3), round(-max(ys), 3)],
        "glb_bounds_max_m": [round(max(xs), 3), round(max(zs), 3), round(-min(ys), 3)],
        "dimensions_yup_m": [round(dims[0], 3), round(dims[2], 3), round(dims[1], 3)],
        "height_above_ground_m": round(max(zs), 3),
        "embedded_base_depth_m": round(max(0.0, -min(zs)), 3),
    }


def setup_materials() -> List[bpy.types.Material]:
    """Create 5 restrained matte slate/weathering/soil materials calibrated to Triund trail swatches."""
    # Linear RGB values matched to dry Triund slate cleavage, shadowed seams, and dusty soil collars.
    return [
        create_rock_material("Mat_KangraSlate_DustyAsh", (0.145, 0.148, 0.144), roughness=0.80, specular=0.22),
        create_rock_material("Mat_KangraSlate_Dark", (0.088, 0.094, 0.102), roughness=0.75, specular=0.26),
        create_rock_material("Mat_KangraSlate_WeatheredRust", (0.168, 0.146, 0.122), roughness=0.89, specular=0.16),
        create_rock_material("Mat_KangraSlate_LichenOlive", (0.132, 0.142, 0.108), roughness=0.87, specular=0.15),
        create_rock_material("Mat_KangraSlate_SoilSeam", (0.112, 0.098, 0.082), roughness=0.95, specular=0.10),
    ]


def build_all_outcrops(materials: List[bpy.types.Material], coll: bpy.types.Collection) -> List[Dict[str, object]]:
    """Construct 3 composite trailside outcrop clusters cleanly spaced along X for preview."""
    variations: List[Dict[str, object]] = []

    # 1. Triund_Outcrop_Cutbank_01: ~1.85 m wide stepped dipping slate cutbank rib
    variations.append(
        build_outcrop_variation(
            name="Triund_Outcrop_Cutbank_01",
            seed=9101,
            location=(-0.70, 0.0, 0.0),
            materials=materials,
            collar_spec={
                "center": (0.0, 0.20, -0.06),
                "rx": 0.72,
                "ry": 0.36,
                "top_z": 0.14,
                "bottom_z": -0.36,
                "tilt_y_deg": 18.0,
            },
            plates=[
                # Deep rear beds anchoring into the steep cutbank
                {"center": (-0.22, 0.18, 0.24), "rx": 0.56, "ry": 0.30, "thickness": 0.18, "sides": 8, "euler_deg": (26.0, -8.0, 12.0), "top_mat": 0, "side_mat": 1, "edge_mat": 2, "wedge_taper_x": -0.22},
                {"center": (0.34, 0.16, 0.32), "rx": 0.50, "ry": 0.26, "thickness": 0.16, "sides": 7, "euler_deg": (28.0, -6.0, -14.0), "top_mat": 3, "side_mat": 1, "edge_mat": 2, "wedge_taper_x": 0.20},
                # Upper thin cleaved crest cap slabs
                {"center": (0.04, 0.24, 0.52), "rx": 0.50, "ry": 0.25, "thickness": 0.13, "sides": 8, "euler_deg": (24.0, -9.0, 5.0), "top_mat": 0, "side_mat": 1, "edge_mat": 3, "wedge_taper_x": -0.14},
                {"center": (-0.36, 0.22, 0.44), "rx": 0.38, "ry": 0.22, "thickness": 0.11, "sides": 7, "euler_deg": (29.0, -5.0, 20.0), "top_mat": 3, "side_mat": 0, "edge_mat": 2},
                # Front stepped protruding slate shelves covering the collar
                {"center": (-0.36, -0.04, 0.12), "rx": 0.46, "ry": 0.26, "thickness": 0.12, "sides": 7, "euler_deg": (22.0, -7.0, 15.0), "top_mat": 0, "side_mat": 1, "edge_mat": 2},
                {"center": (0.14, -0.08, 0.14), "rx": 0.48, "ry": 0.26, "thickness": 0.14, "sides": 7, "euler_deg": (26.0, -6.0, -7.0), "top_mat": 1, "side_mat": 0, "edge_mat": 2, "wedge_taper_x": 0.22},
                {"center": (-0.06, 0.02, 0.30), "rx": 0.40, "ry": 0.20, "thickness": 0.10, "sides": 7, "euler_deg": (23.0, -4.0, -11.0), "top_mat": 0, "side_mat": 1, "edge_mat": 2},
                # Lower sharp platy fracture shards & scree aprons
                {"center": (0.58, -0.06, 0.05), "rx": 0.32, "ry": 0.20, "thickness": 0.09, "sides": 6, "euler_deg": (32.0, 5.0, -25.0), "top_mat": 0, "side_mat": 2, "edge_mat": 1, "split_step": False},
                {"center": (-0.18, -0.24, 0.01), "rx": 0.26, "ry": 0.17, "thickness": 0.08, "sides": 6, "euler_deg": (16.0, -4.0, 26.0), "top_mat": 0, "side_mat": 2, "edge_mat": 4, "split_step": False},
                {"center": (0.34, -0.22, -0.01), "rx": 0.24, "ry": 0.16, "thickness": 0.08, "sides": 6, "euler_deg": (19.0, 6.0, -18.0), "top_mat": 2, "side_mat": 1, "edge_mat": 4, "split_step": False},
            ],
            collection=coll,
        )
    )

    # 2. Triund_Outcrop_LedgeButtress_02: ~2.10 m tall rocky shoulder rib for steeper flanks
    variations.append(
        build_outcrop_variation(
            name="Triund_Outcrop_LedgeButtress_02",
            seed=9102,
            location=(1.85, 0.0, 0.0),
            materials=materials,
            collar_spec={
                "center": (0.0, 0.22, -0.06),
                "rx": 0.84,
                "ry": 0.42,
                "top_z": 0.18,
                "bottom_z": -0.42,
                "tilt_y_deg": 20.0,
            },
            plates=[
                # Rear fractured tiers
                {"center": (-0.28, 0.22, 0.46), "rx": 0.56, "ry": 0.32, "thickness": 0.20, "sides": 8, "euler_deg": (29.0, -9.0, 9.0), "top_mat": 3, "side_mat": 1, "edge_mat": 2},
                {"center": (0.32, 0.20, 0.56), "rx": 0.54, "ry": 0.30, "thickness": 0.19, "sides": 8, "euler_deg": (32.0, -6.0, -11.0), "top_mat": 0, "side_mat": 1, "edge_mat": 2, "wedge_taper_x": -0.18},
                {"center": (0.02, 0.28, 0.78), "rx": 0.46, "ry": 0.26, "thickness": 0.15, "sides": 7, "euler_deg": (26.0, -8.0, 2.0), "top_mat": 0, "side_mat": 3, "edge_mat": 2},
                {"center": (-0.56, 0.16, 0.30), "rx": 0.42, "ry": 0.24, "thickness": 0.16, "sides": 7, "euler_deg": (33.0, -11.0, 19.0), "top_mat": 1, "side_mat": 2, "edge_mat": 0},
                # Forward overhanging & mid split beds
                {"center": (-0.16, -0.02, 0.24), "rx": 0.54, "ry": 0.28, "thickness": 0.15, "sides": 8, "euler_deg": (25.0, -5.0, -5.0), "top_mat": 0, "side_mat": 1, "edge_mat": 2},
                {"center": (0.46, -0.02, 0.26), "rx": 0.44, "ry": 0.24, "thickness": 0.14, "sides": 7, "euler_deg": (30.0, 4.0, -18.0), "top_mat": 3, "side_mat": 1, "edge_mat": 2},
                {"center": (0.14, -0.16, 0.10), "rx": 0.50, "ry": 0.24, "thickness": 0.13, "sides": 7, "euler_deg": (22.0, -6.0, 10.0), "top_mat": 0, "side_mat": 2, "edge_mat": 1},
                {"center": (-0.36, -0.18, 0.08), "rx": 0.34, "ry": 0.20, "thickness": 0.11, "sides": 7, "euler_deg": (20.0, 6.0, 22.0), "top_mat": 1, "side_mat": 0, "edge_mat": 2},
                # Base angular scree wedges
                {"center": (0.58, -0.18, 0.02), "rx": 0.28, "ry": 0.18, "thickness": 0.10, "sides": 6, "euler_deg": (24.0, -3.0, -28.0), "top_mat": 2, "side_mat": 1, "edge_mat": 4, "split_step": False},
                {"center": (-0.04, -0.30, -0.02), "rx": 0.24, "ry": 0.16, "thickness": 0.08, "sides": 6, "euler_deg": (16.0, -4.0, 14.0), "top_mat": 0, "side_mat": 4, "edge_mat": 2, "split_step": False},
            ],
            collection=coll,
        )
    )

    # 3. Triund_Outcrop_TalusShelf_03: ~1.25 m compact low platy outcrop for closer trail edges
    variations.append(
        build_outcrop_variation(
            name="Triund_Outcrop_TalusShelf_03",
            seed=9103,
            location=(4.05, 0.0, 0.0),
            materials=materials,
            collar_spec={
                "center": (0.0, 0.14, -0.06),
                "rx": 0.50,
                "ry": 0.30,
                "top_z": 0.07,
                "bottom_z": -0.28,
                "tilt_y_deg": 12.0,
            },
            plates=[
                {"center": (-0.12, 0.10, 0.16), "rx": 0.44, "ry": 0.24, "thickness": 0.11, "sides": 7, "euler_deg": (20.0, -5.0, 8.0), "top_mat": 0, "side_mat": 1, "edge_mat": 2},
                {"center": (0.24, 0.06, 0.20), "rx": 0.38, "ry": 0.22, "thickness": 0.10, "sides": 7, "euler_deg": (23.0, -4.0, -14.0), "top_mat": 3, "side_mat": 1, "edge_mat": 2},
                {"center": (0.02, 0.14, 0.28), "rx": 0.34, "ry": 0.18, "thickness": 0.08, "sides": 6, "euler_deg": (22.0, -6.0, 3.0), "top_mat": 0, "side_mat": 1, "edge_mat": 3},
                {"center": (-0.28, -0.10, 0.05), "rx": 0.28, "ry": 0.17, "thickness": 0.08, "sides": 6, "euler_deg": (16.0, -4.0, 20.0), "top_mat": 0, "side_mat": 2, "edge_mat": 4, "split_step": False},
                {"center": (0.14, -0.14, 0.03), "rx": 0.30, "ry": 0.17, "thickness": 0.08, "sides": 6, "euler_deg": (17.0, 3.0, -11.0), "top_mat": 2, "side_mat": 1, "edge_mat": 0, "split_step": False},
                {"center": (-0.04, -0.22, -0.01), "rx": 0.20, "ry": 0.13, "thickness": 0.06, "sides": 6, "euler_deg": (13.0, 2.0, 14.0), "top_mat": 0, "side_mat": 4, "edge_mat": 2, "split_step": False},
            ],
            collection=coll,
        )
    )

    return variations


def export_clean_glb(export_coll: bpy.types.Collection) -> None:
    """Export only v2 outcrop objects with local origins shifted to (0,0,0), Y-up."""
    saved_locs: Dict[str, Vector] = {}
    bpy.ops.object.select_all(action="DESELECT")
    for obj in export_coll.objects:
        if obj.type == "MESH":
            saved_locs[obj.name] = obj.location.copy()
            obj.location = (0.0, 0.0, 0.0)
            obj.select_set(True)

    bpy.ops.export_scene.gltf(
        filepath=str(GLB_PATH),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_normals=True,
        export_materials="EXPORT",
    )

    for obj in export_coll.objects:
        if obj.name in saved_locs:
            obj.location = saved_locs[obj.name]


def setup_world_and_lights(rig_coll: bpy.types.Collection) -> None:
    """Configure neutral mountain daylight sky and key/fill lights."""
    sun_data = bpy.data.lights.new(name="Outcrop_Sun", type="SUN")
    sun_data.energy = 3.1
    sun_data.angle = math.radians(4.0)
    sun_obj = bpy.data.objects.new(name="Outcrop_Sun", object_data=sun_data)
    sun_obj.rotation_euler = (math.radians(50.0), math.radians(14.0), math.radians(-38.0))
    rig_coll.objects.link(sun_obj)

    fill_data = bpy.data.lights.new(name="Outcrop_SkyFill", type="AREA")
    fill_data.energy = 110.0
    fill_data.size = 6.0
    fill_data.color = (0.78, 0.87, 1.0)
    fill_obj = bpy.data.objects.new(name="Outcrop_SkyFill", object_data=fill_data)
    fill_obj.location = (1.0, -3.5, 2.8)
    fill_obj.rotation_euler = (math.radians(54.0), 0.0, math.radians(12.0))
    rig_coll.objects.link(fill_obj)

    world = bpy.data.worlds.new(name="Outcrop_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.48, 0.56, 0.68, 1.0)
    bg.inputs["Strength"].default_value = 0.72


def render_comparison(v2_coll: bpy.types.Collection) -> None:
    """Render 2-panel comparison: v1 vs v2 lineup (top) and steep cutbank close-up (bottom)."""
    import numpy as np

    rig_coll = bpy.data.collections.new("PreviewRig")
    bpy.context.scene.collection.children.link(rig_coll)
    setup_world_and_lights(rig_coll)

    # Import v1 Triund_Slate_03 read-only into PreviewRig for side-by-side baseline comparison
    v1_ref_obj = None
    if V1_GLB_PATH.exists():
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(V1_GLB_PATH))
        for obj in set(bpy.data.objects) - before:
            for c in list(obj.users_collection):
                c.objects.unlink(obj)
            if obj.name.startswith("Triund_Slate_03"):
                obj.name = "Preview_V1_Slate_03"
                obj.location = (-2.65, 0.0, 0.0)
                obj.rotation_euler = (0.0, 0.0, 0.0)
                rig_coll.objects.link(obj)
                v1_ref_obj = obj
            else:
                bpy.data.objects.remove(obj, do_unlink=True)

    # Build a gently sloped cutbank earth plinth behind outcrops + 1.0 m scale bar + 1.75 m reference
    bm_g = bmesh.new()
    verts = []
    for y in (-2.5, -0.4, 0.25, 1.8):
        z = 0.0 if y <= -0.4 else (0.12 if y <= 0.25 else 0.95)
        row = []
        for x in (-6.2, 6.5):
            row.append(bm_g.verts.new((x, y, z)))
        verts.append(row)
    for r in range(len(verts) - 1):
        f = bm_g.faces.new((verts[r][0], verts[r][1], verts[r + 1][1], verts[r + 1][0]))
        f.smooth = False
    bmesh.ops.triangulate(bm_g, faces=bm_g.faces[:])
    mesh_g = bpy.data.meshes.new("Preview_CutbankPlinth_Mesh")
    bm_g.to_mesh(mesh_g)
    bm_g.free()
    mat_ground = create_rock_material("Mat_Preview_CutbankSoil", (0.195, 0.180, 0.145), roughness=0.93, specular=0.10)
    mesh_g.materials.append(mat_ground)
    ground_obj = bpy.data.objects.new("Preview_CutbankPlinth", mesh_g)
    rig_coll.objects.link(ground_obj)

    # 1.0 m foreground scale bar
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -1.15, 0.014))
    bar = bpy.context.active_object
    bar.name = "Preview_ScaleBar_1m"
    bar.scale = (1.0, 0.036, 0.028)
    bar.data.materials.append(create_rock_material("Mat_Preview_Bar", (0.82, 0.80, 0.74), roughness=0.55))
    for c in list(bar.users_collection):
        c.objects.unlink(bar)
    rig_coll.objects.link(bar)

    # Hiker 1.75 m reference capsule left of v1
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.22, depth=1.52, location=(-3.90, -0.35, 0.76))
    hiker_body = bpy.context.active_object
    hiker_body.name = "Preview_HikerScale_175cm"
    mat_hiker = create_rock_material("Mat_Preview_HikerRef", (0.28, 0.44, 0.62), roughness=0.6)
    hiker_body.data.materials.append(mat_hiker)
    for c in list(hiker_body.users_collection):
        c.objects.unlink(hiker_body)
    rig_coll.objects.link(hiker_body)

    cam_data = bpy.data.cameras.new(name="Outcrop_Preview_Cam")
    cam_data.lens = 40.0
    cam_obj = bpy.data.objects.new(name="Outcrop_Preview_Cam", object_data=cam_data)
    rig_coll.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 540
    scene.render.image_settings.file_format = "PNG"

    # Panel 1: Side-by-side lineup (Hiker Ref | v1 Slate_03 | v2 Cutbank_01 | v2 Buttress_02 | v2 Talus_03)
    cam_obj.location = (0.35, -9.80, 2.40)
    direction1 = Vector((0.35, 0.10, 0.44)) - cam_obj.location
    cam_obj.rotation_euler = direction1.to_track_quat("-Z", "Y").to_euler()
    tmp1 = OUT_DIR / "_tmp_outcrop_p1.png"
    scene.render.filepath = str(tmp1)
    bpy.ops.render.render(write_still=True)

    # Panel 2: Trailside close-up of Triund_Outcrop_Cutbank_01 & Buttress_02 at ~2.8 m perspective
    cam_data.lens = 44.0
    cam_obj.location = (-1.60, -3.15, 1.40)
    direction2 = Vector((0.55, 0.10, 0.36)) - cam_obj.location
    cam_obj.rotation_euler = direction2.to_track_quat("-Z", "Y").to_euler()
    tmp2 = OUT_DIR / "_tmp_outcrop_p2.png"
    scene.render.filepath = str(tmp2)
    bpy.ops.render.render(write_still=True)

    img1 = bpy.data.images.load(str(tmp1))
    img2 = bpy.data.images.load(str(tmp2))
    w, h = img1.size[0], img1.size[1]
    arr1 = np.array(img1.pixels[:], dtype=np.float32).reshape((h, w, 4))
    arr2 = np.array(img2.pixels[:], dtype=np.float32).reshape((h, w, 4))
    # Blender pixel arrays store bottom row first -> img2 sits in bottom half, img1 in top half
    stacked_arr = np.concatenate([arr2, arr1], axis=0)
    out_img = bpy.data.images.new("OutcropComparison", width=w, height=h * 2, alpha=False)
    out_img.pixels.foreach_set(stacked_arr.ravel())
    out_img.filepath_raw = str(PREVIEW_PATH)
    out_img.file_format = "PNG"
    out_img.save()
    bpy.data.images.remove(img1)
    bpy.data.images.remove(img2)
    bpy.data.images.remove(out_img)

    for p in (tmp1, tmp2):
        if p.exists():
            p.unlink()

    if v1_ref_obj is not None:
        bpy.data.objects.remove(v1_ref_obj, do_unlink=True)
    bpy.data.collections.remove(rig_coll, do_unlink=True)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    clear_scene()

    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0

    outcrop_coll = bpy.data.collections.new("Triund_Outcrops_v2")
    bpy.context.scene.collection.children.link(outcrop_coll)

    materials = setup_materials()
    variations = build_all_outcrops(materials, outcrop_coll)

    export_clean_glb(outcrop_coll)

    total_verts = sum(int(v["vertex_count"]) for v in variations)
    total_tris = sum(int(v["triangle_count"]) for v in variations)

    manifest = {
        "lithology": "Kangra / Himachal Slate (composite trailside cutbank outcrops)",
        "version": "v2",
        "unit": "metres",
        "up_axis": "+Y (glTF export_yup=True)",
        "blend_file": "assets/rocks/triund_slate_outcrops_v2.blend",
        "glb_file": "assets/rocks/triund_slate_outcrops_v2.glb",
        "preview_image": "assets/rocks/triund_slate_outcrops_v1_vs_v2.png",
        "total_vertices": total_verts,
        "total_triangles": total_tris,
        "rendering_budget": {
            "per_instance_triangles_range": [
                min(int(v["triangle_count"]) for v in variations),
                max(int(v["triangle_count"]) for v in variations),
            ],
            "recommended_cutbank_instances_per_346m_course": "24-36",
            "estimated_total_scene_triangles_at_30_instances": int(round(total_tris / len(variations) * 30)),
            "alpha_cutout_required": False,
        },
        "materials": [
            {"name": "Mat_KangraSlate_DustyAsh", "base_color_linear": [0.145, 0.148, 0.144], "roughness": 0.80},
            {"name": "Mat_KangraSlate_Dark", "base_color_linear": [0.088, 0.094, 0.102], "roughness": 0.75},
            {"name": "Mat_KangraSlate_WeatheredRust", "base_color_linear": [0.168, 0.146, 0.122], "roughness": 0.89},
            {"name": "Mat_KangraSlate_LichenOlive", "base_color_linear": [0.132, 0.142, 0.108], "roughness": 0.87},
            {"name": "Mat_KangraSlate_SoilSeam", "base_color_linear": [0.112, 0.098, 0.082], "roughness": 0.95},
        ],
        "variations": variations,
        "placement_rules": {
            "preserve_walkable_corridor_m": "Keep >= 1.65 m centerline clearance for Cutbank_01 and LedgeButtress_02; allow >= 1.25 m centerline clearance for low TalusShelf_03 on bank margins so the ~1.0-1.5 m tread remains unobstructed.",
            "slope_filter": "Target steep cutbanks & eroded trail shoulders (normal.y in [0.54, 0.88]); avoid flat meadow crests (normal.y > 0.92).",
            "orientation": "Align local +Z_yup (back collar) uphill into the slope contour or align long strike axis roughly parallel (+/- 20 deg) to contour with coherent regional dip (~20-32 deg) and subtle +/- 12 deg jitter.",
            "ground_embedding": "Sink local Y=0 origin ~0.06-0.14 m into hillside normal (root collar extends -0.28 to -0.42 m below Y=0 to prevent downhill floating corners).",
            "collision": "Use static convex hulls on Cutbank_01 and LedgeButtress_02 (and TalusShelf_03 when within 2.5 m of centerline); keep >= 3.2 m min spacing between major outcrops to avoid wall-like repetition.",
        },
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))
    render_comparison(outcrop_coll)
    print(f"Exported {GLB_PATH} ({total_tris} tris across {len(variations)} variants)")


if __name__ == "__main__":
    main()
