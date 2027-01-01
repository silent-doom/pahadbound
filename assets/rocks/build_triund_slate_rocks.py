"""Generate lightweight, realistic Triund Kangra-slate rock variations.

Produces:
- assets/rocks/triund_slate_rocks.blend
- assets/rocks/triund_slate_rocks.glb (metres, +Y up, 4 clean local-origin variations)
- assets/rocks/triund_slate_rocks.manifest.json
- assets/rocks/triund_slate_rocks_closeup.png (preview render of all 4 variations + 1.0 m scale bar)

Run cleanly with:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python assets/rocks/build_triund_slate_rocks.py
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import bmesh
import bpy
from mathutils import Euler, Vector


REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "assets" / "rocks"
BLEND_PATH = OUT_DIR / "triund_slate_rocks.blend"
GLB_PATH = OUT_DIR / "triund_slate_rocks.glb"
MANIFEST_PATH = OUT_DIR / "triund_slate_rocks.manifest.json"
PREVIEW_PATH = OUT_DIR / "triund_slate_rocks_closeup.png"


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


def create_principled_material(
    name: str,
    base_color: Tuple[float, float, float],
    roughness: float,
    specular: float = 0.25,
) -> bpy.types.Material:
    """Create a restrained, matte Principled BSDF rock material."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    return mat


def add_cleaved_slate_slab(
    bm: bmesh.types.BMesh,
    center: Vector,
    rx: float,
    ry: float,
    thickness: float,
    sides: int,
    euler_xyz: Tuple[float, float, float],
    rng: random.Random,
    top_mat_idx: int,
    side_mat_idx: int,
    taper_top: float = 0.84,
    bevel_step: bool = True,
) -> None:
    """Build a cleaved polygonal slate stratum with stepped top cleavage plane and sharp edges."""
    rot_mat = Euler(euler_xyz, "XYZ").to_matrix()

    # Irregular faceted polygonal footprint (cleavage breaks along straight joint planes)
    angles = sorted(
        [(math.tau * i / sides) + rng.uniform(-0.14, 0.14) for i in range(sides)]
    )
    outline: List[Tuple[float, float]] = []
    for ang in angles:
        # Occasional sheared corner notch via wider radius variance
        rad_scale = rng.uniform(0.76, 1.15)
        outline.append((math.cos(ang) * rx * rad_scale, math.sin(ang) * ry * rad_scale))

    half_h = thickness * 0.5
    mid_h = thickness * rng.uniform(0.18, 0.34) if bevel_step else 0.0

    bot_verts: List[bmesh.types.BMVert] = []
    mid_verts: List[bmesh.types.BMVert] = []
    top_verts: List[bmesh.types.BMVert] = []

    # Subtle planar cleavage ripple across top face
    cleave_tilt_x = rng.uniform(-0.04, 0.04)
    cleave_tilt_y = rng.uniform(-0.04, 0.04)

    for px, py in outline:
        p_bot = Vector((px * 1.03, py * 1.03, -half_h + rng.uniform(-0.012, 0.012)))
        z_top = half_h + px * cleave_tilt_x + py * cleave_tilt_y + rng.uniform(-0.010, 0.010)
        p_top = Vector((px * taper_top, py * taper_top, z_top))
        bot_verts.append(bm.verts.new(center + (rot_mat @ p_bot)))
        if bevel_step:
            p_mid = Vector((px * rng.uniform(0.95, 1.02), py * rng.uniform(0.95, 1.02), mid_h))
            mid_verts.append(bm.verts.new(center + (rot_mat @ p_mid)))
        top_verts.append(bm.verts.new(center + (rot_mat @ p_top)))

    # Bottom cap (recessed underside / soil-stained zone)
    bot_face = bm.faces.new(list(reversed(bot_verts)))
    bot_face.material_index = side_mat_idx
    bot_face.smooth = False

    # Top cleavage face (planar split surface)
    top_face = bm.faces.new(top_verts)
    top_face.material_index = top_mat_idx
    top_face.smooth = False

    # Fracture side walls
    for i in range(sides):
        j = (i + 1) % sides
        if bevel_step:
            f1 = bm.faces.new((bot_verts[i], bot_verts[j], mid_verts[j], mid_verts[i]))
            f1.material_index = side_mat_idx
            f1.smooth = False

            f2 = bm.faces.new((mid_verts[i], mid_verts[j], top_verts[j], top_verts[i]))
            # Alternate subtle cleavage faces vs weathered seam
            f2.material_index = top_mat_idx if (i % 2 == 0) else side_mat_idx
            f2.smooth = False
        else:
            f = bm.faces.new((bot_verts[i], bot_verts[j], top_verts[j], top_verts[i]))
            f.material_index = side_mat_idx
            f.smooth = False


def build_slate_variation(
    name: str,
    seed: int,
    location: Tuple[float, float, float],
    materials: Sequence[bpy.types.Material],
    slabs: Sequence[Dict[str, object]],
    collection: bpy.types.Collection,
) -> Dict[str, object]:
    """Construct one multi-slab Kangra slate rock variation centered near local (0,0,0)."""
    rng = random.Random(seed)
    bm = bmesh.new()

    for slab in slabs:
        add_cleaved_slate_slab(
            bm=bm,
            center=Vector(slab["center"]),
            rx=float(slab["rx"]),
            ry=float(slab["ry"]),
            thickness=float(slab["thickness"]),
            sides=int(slab.get("sides", 7)),
            euler_xyz=tuple(math.radians(a) for a in slab["euler_deg"]),
            rng=rng,
            top_mat_idx=int(slab.get("top_mat", 0)),
            side_mat_idx=int(slab.get("side_mat", 2)),
            taper_top=float(slab.get("taper_top", 0.85)),
            bevel_step=bool(slab.get("bevel_step", True)),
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
        "scene_location_m": [round(v, 3) for v in location],
        "vertex_count": len(mesh.vertices),
        "triangle_count": len(mesh.polygons),
        "local_bounds_min_m": [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)],
        "local_bounds_max_m": [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)],
        "dimensions_m": [round(d, 3) for d in dims],
        "height_above_ground_m": round(max(zs), 3),
        "embedded_base_depth_m": round(max(0.0, -min(zs)), 3),
        "materials_used": [m.name for m in materials],
    }


def setup_preview_rig(preview_coll: bpy.types.Collection) -> None:
    """Add alpine earth ground plinth, 1.0 m scale bar, lighting, and camera."""
    bpy.ops.mesh.primitive_plane_add(size=8.0, location=(0.0, 0.0, 0.0))
    ground = bpy.context.active_object
    ground.name = "Preview_SoilGround"
    ground_mat = create_principled_material("Mat_Preview_Soil", (0.21, 0.195, 0.175), roughness=0.92, specular=0.14)
    ground.data.materials.append(ground_mat)
    for c in list(ground.users_collection):
        c.objects.unlink(ground)
    preview_coll.objects.link(ground)

    # 1.0 m scale bar centered beneath the 4 rocks
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -0.92, 0.012))
    bar = bpy.context.active_object
    bar.name = "Preview_ScaleBar_1m"
    bar.scale = (1.0, 0.032, 0.024)
    bar_mat = create_principled_material("Mat_Preview_ScaleBar", (0.82, 0.80, 0.74), roughness=0.55, specular=0.28)
    bar.data.materials.append(bar_mat)
    for c in list(bar.users_collection):
        c.objects.unlink(bar)
    preview_coll.objects.link(bar)

    sun_data = bpy.data.lights.new(name="Preview_Sun", type="SUN")
    sun_data.energy = 3.2
    sun_data.angle = math.radians(3.0)
    sun_obj = bpy.data.objects.new(name="Preview_Sun", object_data=sun_data)
    sun_obj.rotation_euler = (math.radians(48.0), math.radians(16.0), math.radians(-34.0))
    preview_coll.objects.link(sun_obj)

    fill_data = bpy.data.lights.new(name="Preview_SkyFill", type="AREA")
    fill_data.energy = 90.0
    fill_data.size = 5.0
    fill_data.color = (0.76, 0.86, 1.0)
    fill_obj = bpy.data.objects.new(name="Preview_SkyFill", object_data=fill_data)
    fill_obj.location = (2.2, -2.8, 2.5)
    fill_obj.rotation_euler = (math.radians(52.0), 0.0, math.radians(36.0))
    preview_coll.objects.link(fill_obj)

    world = bpy.data.worlds.new(name="Preview_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.44, 0.52, 0.64, 1.0)
    bg.inputs["Strength"].default_value = 0.75

    cam_data = bpy.data.cameras.new(name="Preview_Camera")
    cam_data.lens = 42.0
    cam_obj = bpy.data.objects.new(name="Preview_Camera", object_data=cam_data)
    cam_obj.location = (0.02, -4.65, 1.65)
    direction = Vector((0.02, 0.0, 0.16)) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    preview_coll.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    clear_scene()

    rocks_coll = bpy.data.collections.new("SlateRock_Assets")
    bpy.context.scene.collection.children.link(rocks_coll)
    preview_coll = bpy.data.collections.new("PreviewRig")
    bpy.context.scene.collection.children.link(preview_coll)

    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0

    # Restrained Dhauladhar / Kangra slate palette:
    # 0 -> Mat_KangraSlate_Dark (charcoal cleaved strata)
    # 1 -> Mat_KangraSlate_GreenGrey (chloritic/mica greenish-grey strata)
    # 2 -> Mat_KangraSlate_WeatheredEdge (iron-oxide / dusty joint seams)
    mat_dark = create_principled_material(
        "Mat_KangraSlate_Dark",
        base_color=(0.095, 0.102, 0.112),
        roughness=0.76,
        specular=0.28,
    )
    mat_green = create_principled_material(
        "Mat_KangraSlate_GreenGrey",
        base_color=(0.145, 0.162, 0.148),
        roughness=0.68,
        specular=0.34,
    )
    mat_edge = create_principled_material(
        "Mat_KangraSlate_WeatheredEdge",
        base_color=(0.185, 0.166, 0.138),
        roughness=0.88,
        specular=0.18,
    )
    materials = [mat_dark, mat_green, mat_edge]

    variations: List[Dict[str, object]] = []

    # Variation 01: Flat Trailside Stepping Slab (~0.66 x 0.48 m, low tabular 0.16 m profile)
    variations.append(
        build_slate_variation(
            name="Triund_Slate_01",
            seed=501,
            location=(-1.72, 0.0, 0.0),
            materials=materials,
            slabs=[
                {
                    "center": (0.0, 0.0, 0.02),
                    "rx": 0.34,
                    "ry": 0.24,
                    "thickness": 0.15,
                    "sides": 7,
                    "euler_deg": (4.0, -6.0, 12.0),
                    "top_mat": 1,
                    "side_mat": 2,
                    "taper_top": 0.86,
                    "bevel_step": True,
                },
                {
                    "center": (-0.08, 0.04, 0.09),
                    "rx": 0.21,
                    "ry": 0.15,
                    "thickness": 0.08,
                    "sides": 6,
                    "euler_deg": (6.0, -8.0, 22.0),
                    "top_mat": 0,
                    "side_mat": 2,
                    "taper_top": 0.88,
                    "bevel_step": False,
                },
            ],
            collection=rocks_coll,
        )
    )

    # Variation 02: Canted Cleavage Scree Block (~0.84 x 0.64 m, twin angled plates)
    variations.append(
        build_slate_variation(
            name="Triund_Slate_02",
            seed=502,
            location=(-0.62, 0.0, 0.0),
            materials=materials,
            slabs=[
                {
                    "center": (0.0, 0.0, 0.05),
                    "rx": 0.40,
                    "ry": 0.31,
                    "thickness": 0.24,
                    "sides": 8,
                    "euler_deg": (11.0, -14.0, -18.0),
                    "top_mat": 0,
                    "side_mat": 2,
                    "taper_top": 0.82,
                    "bevel_step": True,
                },
                {
                    "center": (0.10, -0.05, 0.16),
                    "rx": 0.27,
                    "ry": 0.21,
                    "thickness": 0.16,
                    "sides": 7,
                    "euler_deg": (13.0, -16.0, -8.0),
                    "top_mat": 1,
                    "side_mat": 0,
                    "taper_top": 0.84,
                    "bevel_step": True,
                },
            ],
            collection=rocks_coll,
        )
    )

    # Variation 03: Stepped Ridge Outcrop Ledge (~1.24 x 0.88 m, 3-tiered dipping strata)
    variations.append(
        build_slate_variation(
            name="Triund_Slate_03",
            seed=503,
            location=(0.64, 0.0, 0.0),
            materials=materials,
            slabs=[
                {
                    "center": (0.0, 0.0, 0.05),
                    "rx": 0.58,
                    "ry": 0.42,
                    "thickness": 0.30,
                    "sides": 8,
                    "euler_deg": (8.0, -12.0, 15.0),
                    "top_mat": 0,
                    "side_mat": 2,
                    "taper_top": 0.84,
                    "bevel_step": True,
                },
                {
                    "center": (-0.12, 0.06, 0.22),
                    "rx": 0.42,
                    "ry": 0.31,
                    "thickness": 0.22,
                    "sides": 7,
                    "euler_deg": (10.0, -14.0, 20.0),
                    "top_mat": 1,
                    "side_mat": 0,
                    "taper_top": 0.83,
                    "bevel_step": True,
                },
                {
                    "center": (0.14, -0.09, 0.29),
                    "rx": 0.28,
                    "ry": 0.22,
                    "thickness": 0.16,
                    "sides": 6,
                    "euler_deg": (9.0, -11.0, 8.0),
                    "top_mat": 0,
                    "side_mat": 2,
                    "taper_top": 0.80,
                    "bevel_step": False,
                },
            ],
            collection=rocks_coll,
        )
    )

    # Variation 04: Steeply Dipping Fractured Slate Fin (~0.72 x 0.44 m, upright cleaved spur)
    variations.append(
        build_slate_variation(
            name="Triund_Slate_04",
            seed=504,
            location=(1.82, 0.0, 0.0),
            materials=materials,
            slabs=[
                {
                    "center": (0.0, 0.0, 0.09),
                    "rx": 0.35,
                    "ry": 0.19,
                    "thickness": 0.32,
                    "sides": 7,
                    "euler_deg": (18.0, -24.0, 32.0),
                    "top_mat": 0,
                    "side_mat": 2,
                    "taper_top": 0.78,
                    "bevel_step": True,
                },
                {
                    "center": (-0.11, 0.05, 0.02),
                    "rx": 0.25,
                    "ry": 0.18,
                    "thickness": 0.16,
                    "sides": 6,
                    "euler_deg": (12.0, -15.0, 18.0),
                    "top_mat": 1,
                    "side_mat": 2,
                    "taper_top": 0.84,
                    "bevel_step": False,
                },
            ],
            collection=rocks_coll,
        )
    )

    setup_preview_rig(preview_coll)

    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))

    bpy.ops.object.select_all(action="DESELECT")
    for obj in rocks_coll.objects:
        obj.select_set(True)

    bpy.ops.export_scene.gltf(
        filepath=str(GLB_PATH),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
    )

    scene = bpy.context.scene
    valid_engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    for candidate in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        if candidate in valid_engines:
            scene.render.engine = candidate
            break

    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(PREVIEW_PATH)
    if scene.render.engine == "CYCLES":
        scene.cycles.samples = 32
    bpy.ops.render.render(write_still=True)

    total_verts = sum(int(v["vertex_count"]) for v in variations)
    total_tris = sum(int(v["triangle_count"]) for v in variations)
    manifest = {
        "lithology": "Kangra / Himachal Slate (Dhauladhar metasedimentary series)",
        "unit": "metres",
        "up_axis": "+Y (glTF export_yup=True)",
        "blend_file": str(BLEND_PATH.relative_to(REPO_ROOT)),
        "glb_file": str(GLB_PATH.relative_to(REPO_ROOT)),
        "preview_image": str(PREVIEW_PATH.relative_to(REPO_ROOT)),
        "scale_bar_in_preview_m": 1.0,
        "total_vertices": total_verts,
        "total_triangles": total_tris,
        "materials": [
            {
                "name": "Mat_KangraSlate_Dark",
                "base_color_linear": [0.095, 0.102, 0.112],
                "roughness": 0.76,
            },
            {
                "name": "Mat_KangraSlate_GreenGrey",
                "base_color_linear": [0.145, 0.162, 0.148],
                "roughness": 0.68,
            },
            {
                "name": "Mat_KangraSlate_WeatheredEdge",
                "base_color_linear": [0.185, 0.166, 0.138],
                "roughness": 0.88,
            },
        ],
        "variations": variations,
        "placement_notes": {
            "target_surface": "Steep exposed slate banks (>32% slope), trailside scree shoulders outside active worn tread (>1.15 m lateral clearance from centerline), and occasional Triund_Slate_01 flat plates embedded flush near rocky trail margins.",
            "avoid": "Unnatural uniform grid spacing, mid-air overhang on near-vertical drops, and obstructing narrow tread bottlenecks (Triund_Slate_02/03/04 should stay outside the 1.9 m walkable corridor unless paired with collision).",
            "grounding": "Local origin Z=0.0 sits near the lower collar; embedded base skirts (-0.07 to -0.17 m) prevent floating corners on steep Dhauladhar grades.",
        },
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
