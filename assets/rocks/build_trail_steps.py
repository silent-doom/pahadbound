"""Generate natural, unbuilt Kangra slate trail step, rim-curb, and erosion-cobble assets.

Backed by geotagged site evidence (research/trail_erosion.md):
- Triund_TrailStep_Slab_01: broad flat-topped slate stepping slab (~0.84 x 0.58 m, +0.13 m rise)
- Triund_TrailStep_SteppedOutcrop_02: natural two-tier bedrock shelf (~0.95 x 0.72 m, +0.09 -> +0.21 m rise)
- Triund_TrailEdge_Curb_03: downhill bench-rim stabilizing boulder (~0.88 x 0.45 m, +0.18 m proud)
- Triund_TrailWash_Cobble_04: low exposed cobble rib inside shallow runoff furrow (~0.98 x 0.54 m, +0.04..0.09 m)

Conventions (matching triund_slate_rocks.glb):
- Units: metres, +Y up on glTF export (export_yup=True).
- Origin: local ground contact center (Z=0 in Blender / Y=0 in GLB), buried anchor skirts down to -0.14..-0.22 m.
- Smoothly beveled flat-topped step surfaces (< 24 deg top incline) for reliable CharacterBody3D traversal.

Run cleanly with:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python assets/rocks/build_trail_steps.py
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Dict, List, Tuple

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector


REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "assets" / "rocks"
BLEND_PATH = OUT_DIR / "triund_trail_steps.blend"
GLB_PATH = OUT_DIR / "triund_trail_steps.glb"
MANIFEST_PATH = OUT_DIR / "triund_trail_steps.manifest.json"
PREVIEW_PATH = OUT_DIR / "triund_trail_steps_closeup.png"


def clear_scene() -> None:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for block_collection in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights, bpy.data.images):
        for block in list(block_collection):
            if block.users == 0:
                block_collection.remove(block)
    for coll in list(bpy.data.collections):
        if coll.users == 0:
            bpy.data.collections.remove(coll)


def create_material(name: str, base_color_linear: Tuple[float, float, float], roughness: float, specular: float = 0.28) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*base_color_linear, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    return mat


def add_beveled_slab_prism(
    bm: bmesh.types.BMesh,
    center: Vector,
    radii: Tuple[float, float],
    z_bottom: float,
    z_top: float,
    top_bevel: float,
    yaw: float,
    seed: int,
    sides: int = 8,
    top_tilt: Tuple[float, float] = (0.0, 0.0),
    mats: Dict[str, int] | None = None,
) -> None:
    """Create a multi-ring tabular slate slab with buried skirt, beveled riser, and walkable flat top."""
    rng = random.Random(seed)
    rx, ry = radii
    c_yaw, s_yaw = math.cos(yaw), math.sin(yaw)

    # Generate asymmetric angular slate-cleavage polygon outline (avoid regular octagon look)
    angles = []
    radial_profile = []
    for i in range(sides):
        ang = (math.tau * i) / sides + rng.uniform(-0.24, 0.24)
        angles.append(ang)
        scale_r = rng.uniform(0.68, 1.28)
        radial_profile.append((rx * scale_r, ry * rng.uniform(0.72, 1.24)))

    z_mid = z_top - top_bevel
    z_collar = min(0.035, z_mid * 0.45)
    ring_specs = [
        (z_bottom, 1.08, "skirt"),     # Wide buried skirt for firm slope anchoring
        (z_collar, 1.03, "weathered"), # Soil-stained ground collar
        (z_mid, 0.94, "riser"),        # Irregular angular fracture wall
        (z_top, 0.76, "top"),          # Walkable gently beveled cleavage top
    ]

    rings: List[List[bmesh.types.BMVert]] = []
    for r_level, (z_val, scale_xy, kind) in enumerate(ring_specs):
        ring = []
        for idx, ang in enumerate(angles):
            jit_xy = 1.0 + (rng.uniform(-0.08, 0.08) if r_level >= 2 else 0.0)
            px = math.cos(ang) * radial_profile[idx][0] * scale_xy * jit_xy
            py = math.sin(ang) * radial_profile[idx][1] * scale_xy * jit_xy
            if kind == "top":
                local_z = z_val + px * top_tilt[0] + py * top_tilt[1] + rng.uniform(-0.014, 0.014)
            elif kind == "riser":
                local_z = z_val + px * top_tilt[0] * 0.7 + py * top_tilt[1] * 0.7 + rng.uniform(-0.022, 0.020)
            elif kind == "weathered":
                local_z = z_val + rng.uniform(-0.010, 0.012)
            else:
                local_z = z_val
            wx = center.x + px * c_yaw - py * s_yaw
            wy = center.y + px * s_yaw + py * c_yaw
            ring.append(bm.verts.new((wx, wy, center.z + local_z)))
        rings.append(ring)

    # Bottom cap
    f_bot = bm.faces.new(list(reversed(rings[0])))
    if mats:
        f_bot.material_index = mats["weathered"]

    # Side walls
    for r_i in range(len(rings) - 1):
        ra = rings[r_i]
        rb = rings[r_i + 1]
        m_key = "weathered" if r_i == 0 else ("dark" if r_i == 1 else "top")
        for i in range(sides):
            j = (i + 1) % sides
            f = bm.faces.new((ra[i], ra[j], rb[j], rb[i]))
            if mats:
                f.material_index = mats[m_key]
            f.smooth = False

    # Walkable top cap (triangulate cleanly to an interior cleavage point for subtle relief)
    top_ring = rings[-1]
    top_center_z = sum(v.co.z for v in top_ring) / sides + rng.uniform(-0.004, 0.006)
    cx = sum(v.co.x for v in top_ring) / sides
    cy = sum(v.co.y for v in top_ring) / sides
    v_ctr = bm.verts.new((cx, cy, top_center_z))
    for i in range(sides):
        j = (i + 1) % sides
        f = bm.faces.new((top_ring[i], top_ring[j], v_ctr))
        if mats:
            f.material_index = mats["top"]
        f.smooth = False


def build_trail_step_slab_01(mats: Dict[str, int]) -> bpy.types.Mesh:
    """Broad natural slate stepping slab (~0.84 x 0.58 m, +0.13 m step top, -0.17 m skirt)."""
    bm = bmesh.new()
    add_beveled_slab_prism(
        bm,
        center=Vector((0.0, 0.0, 0.0)),
        radii=(0.40, 0.27),
        z_bottom=-0.165,
        z_top=0.132,
        top_bevel=0.045,
        yaw=0.12,
        seed=811,
        sides=8,
        top_tilt=(-0.03, 0.04),
        mats=mats,
    )
    bm.normal_update()
    mesh = bpy.data.meshes.new("Triund_TrailStep_Slab_01_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def build_stepped_outcrop_02(mats: Dict[str, int]) -> bpy.types.Mesh:
    """Fractured two-tier bedrock riser (~0.95 x 0.72 m, lower +0.09 m shelf -> upper +0.21 m shelf)."""
    bm = bmesh.new()
    # Lower front step shelf (towards -Y approach side)
    add_beveled_slab_prism(
        bm,
        center=Vector((-0.05, -0.14, 0.0)),
        radii=(0.41, 0.22),
        z_bottom=-0.175,
        z_top=0.095,
        top_bevel=0.035,
        yaw=-0.10,
        seed=821,
        sides=8,
        top_tilt=(0.02, 0.03),
        mats=mats,
    )
    # Upper back bedrock tier (+Y uphill side)
    add_beveled_slab_prism(
        bm,
        center=Vector((0.04, 0.13, 0.0)),
        radii=(0.43, 0.23),
        z_bottom=-0.180,
        z_top=0.208,
        top_bevel=0.050,
        yaw=0.15,
        seed=822,
        sides=8,
        top_tilt=(-0.02, 0.03),
        mats=mats,
    )
    bm.normal_update()
    mesh = bpy.data.meshes.new("Triund_TrailStep_SteppedOutcrop_02_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def build_trail_edge_curb_03(mats: Dict[str, int]) -> bpy.types.Mesh:
    """Elongated downhill bench-edge stabilizing boulder (~0.88 x 0.45 m, +0.18 m proud, -0.22 m buried)."""
    bm = bmesh.new()
    add_beveled_slab_prism(
        bm,
        center=Vector((0.0, 0.0, 0.0)),
        radii=(0.42, 0.21),
        z_bottom=-0.215,
        z_top=0.182,
        top_bevel=0.070,
        yaw=-0.06,
        seed=831,
        sides=8,
        top_tilt=(0.04, -0.08),
        mats=mats,
    )
    bm.normal_update()
    mesh = bpy.data.meshes.new("Triund_TrailEdge_Curb_03_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def build_trail_wash_cobble_04(mats: Dict[str, int]) -> bpy.types.Mesh:
    """Exposed angular cobble rib inside a shallow washed soil rut (~0.98 x 0.54 m, +0.04..0.09 m relief)."""
    bm = bmesh.new()
    stones = [
        (Vector((-0.30, -0.05, 0.0)), (0.16, 0.12), 0.072, 0.25, 841),
        (Vector((-0.06, 0.04, 0.0)), (0.19, 0.14), 0.088, -0.18, 842),
        (Vector((0.18, -0.03, 0.0)), (0.17, 0.13), 0.068, 0.42, 843),
        (Vector((0.36, 0.06, 0.0)), (0.12, 0.10), 0.054, -0.35, 844),
        (Vector((-0.14, -0.15, 0.0)), (0.11, 0.09), 0.046, 0.55, 845),
    ]
    for pos, rads, z_top, yaw, seed in stones:
        add_beveled_slab_prism(
            bm,
            center=pos,
            radii=rads,
            z_bottom=-0.135,
            z_top=z_top,
            top_bevel=0.024,
            yaw=yaw,
            seed=seed,
            sides=6,
            top_tilt=(0.02, 0.02),
            mats=mats,
        )
    bm.normal_update()
    mesh = bpy.data.meshes.new("Triund_TrailWash_Cobble_04_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def create_preview_rig(coll: bpy.types.Collection) -> None:
    """Add compact soil ground bed + 1.0 m scale bar ONLY in PreviewRig."""
    bm_g = bmesh.new()
    bmesh.ops.create_grid(bm_g, x_segments=4, y_segments=4, size=3.5)
    mesh_g = bpy.data.meshes.new("Preview_SoilBed")
    bm_g.to_mesh(mesh_g)
    bm_g.free()
    mat_g = create_material("Mat_Preview_Soil", (0.135, 0.088, 0.048), roughness=0.95, specular=0.12)
    obj_g = bpy.data.objects.new("Preview_SoilBed", mesh_g)
    obj_g.data.materials.append(mat_g)
    coll.objects.link(obj_g)

    # 1.0 m horizontal scale bar cleanly in foreground (translate AFTER scaling!)
    bm_b = bmesh.new()
    bmesh.ops.create_cube(
        bm_b,
        size=1.0,
        matrix=Matrix.Translation((0.0, -0.78, 0.02)) @ Matrix.Diagonal((1.0, 0.05, 0.04, 1.0)),
    )
    mesh_b = bpy.data.meshes.new("Preview_ScaleBar_1m")
    bm_b.to_mesh(mesh_b)
    bm_b.free()
    mat_b = create_material("Mat_Preview_ScaleBar", (0.72, 0.65, 0.25), roughness=0.65, specular=0.25)
    obj_b = bpy.data.objects.new("Preview_ScaleBar_1m", mesh_b)
    obj_b.data.materials.append(mat_b)
    coll.objects.link(obj_b)


def setup_preview_and_render(coll: bpy.types.Collection) -> None:
    sun_data = bpy.data.lights.new("Preview_Sun", type="SUN")
    sun_data.energy = 3.4
    sun_data.angle = math.radians(1.6)
    sun_obj = bpy.data.objects.new("Preview_Sun", sun_data)
    sun_obj.rotation_euler = (math.radians(48.0), math.radians(16.0), math.radians(-35.0))
    coll.objects.link(sun_obj)

    world = bpy.data.worlds.new("Preview_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.29, 0.48, 0.75, 1.0)
    bg.inputs["Strength"].default_value = 0.72

    cam_data = bpy.data.cameras.new("Preview_Cam")
    cam_data.lens = 34.0
    cam_obj = bpy.data.objects.new("Preview_Cam", cam_data)
    coll.objects.link(cam_obj)
    eye = Vector((0.0, -4.15, 1.75))
    target = Vector((0.0, -0.05, 0.06))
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
    scene.render.resolution_y = 540
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(PREVIEW_PATH)
    bpy.ops.render.render(write_still=True)


def main() -> None:
    clear_scene()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0

    export_coll = bpy.data.collections.new("TrailSteps_Export")
    bpy.context.scene.collection.children.link(export_coll)
    preview_coll = bpy.data.collections.new("PreviewRig")
    bpy.context.scene.collection.children.link(preview_coll)

    # Calibrated Kangra Slate & worn cleavage top colors matching assets/rocks/triund_slate_rocks.glb
    mat_top = create_material("Mat_StepSlate_WornTop", (0.152, 0.160, 0.152), roughness=0.66, specular=0.28)
    mat_dark = create_material("Mat_StepSlate_RiserDark", (0.098, 0.105, 0.114), roughness=0.78, specular=0.25)
    mat_weathered = create_material("Mat_StepSlate_SoilRim", (0.178, 0.145, 0.108), roughness=0.90, specular=0.18)
    mat_list = [mat_top, mat_dark, mat_weathered]
    mats = {"top": 0, "dark": 1, "weathered": 2}

    specs = [
        ("Triund_TrailStep_Slab_01", build_trail_step_slab_01(mats), (-1.55, 0.0, 0.0)),
        ("Triund_TrailStep_SteppedOutcrop_02", build_stepped_outcrop_02(mats), (-0.50, 0.0, 0.0)),
        ("Triund_TrailEdge_Curb_03", build_trail_edge_curb_03(mats), (0.55, 0.0, 0.0)),
        ("Triund_TrailWash_Cobble_04", build_trail_wash_cobble_04(mats), (1.60, 0.0, 0.0)),
    ]

    export_objs = []
    manifest_variants = []
    total_verts = 0
    total_tris = 0

    for name, mesh, loc in specs:
        for m in mat_list:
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
            "buried_skirt_depth_m": round(-min(zs), 3),
        })

    create_preview_rig(preview_coll)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))

    bpy.ops.object.select_all(action="DESELECT")
    for obj in export_objs:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = export_objs[0]
    bpy.ops.export_scene.gltf(
        filepath=str(GLB_PATH),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
    )

    setup_preview_and_render(preview_coll)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))

    manifest = {
        "asset_name": "Triund Natural Trail Step, Edge Curb & Erosion Cobble Variants",
        "unit": "metres",
        "up_axis": "+Y (glTF export_yup=True)",
        "blend_file": str(BLEND_PATH.relative_to(REPO_ROOT)),
        "glb_file": str(GLB_PATH.relative_to(REPO_ROOT)),
        "preview_image": str(PREVIEW_PATH.relative_to(REPO_ROOT)),
        "scale_bar_in_preview_m": 1.0,
        "total_vertices": total_verts,
        "total_triangles": total_tris,
        "variants": manifest_variants,
        "placement_guidance": {
            "steps": "Place Slab_01 & SteppedOutcrop_02 along steep pitches (grade >= 10%), dist <= 0.35 m from centerline, perpendicular (+/-25 deg) to trail tangent, >= 4.5 m spacing, sink 0.02-0.04 m, convex collider enabled.",
            "edge_curb": "Place TrailEdge_Curb_03 along the downhill trail shoulder (0.55-0.95 m lateral offset), parallel (+/-20 deg) to tangent, >= 3.0 m spacing.",
            "erosion_wash": "Place TrailWash_Cobble_04 diagonally (35-55 deg skew across tread) on 7-18% slopes, dist <= 0.25 m, >= 7.5 m spacing.",
        },
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
