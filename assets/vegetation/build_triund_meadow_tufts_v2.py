"""Generate lightweight versioned multi-tuft Triund open meadow grass clusters (v2).

Preserves existing assets/vegetation/triund_grass_tuft.glb (v1) untouched.

Produces:
- assets/vegetation/triund_meadow_tufts_v2.blend
- assets/vegetation/triund_meadow_tufts_v2.glb (metres, +Y up, 3 multi-tuft cluster mats)
- assets/vegetation/triund_meadow_tufts_v2.manifest.json
- assets/vegetation/triund_meadow_tufts_v1_vs_v2.png (v1 single tuft vs v2 spreading meadow mats)

Run cleanly with:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python assets/vegetation/build_triund_meadow_tufts_v2.py
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector


REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "assets" / "vegetation"
V1_GLB_PATH = OUT_DIR / "triund_grass_tuft.glb"
BLEND_PATH = OUT_DIR / "triund_meadow_tufts_v2.blend"
GLB_PATH = OUT_DIR / "triund_meadow_tufts_v2.glb"
MANIFEST_PATH = OUT_DIR / "triund_meadow_tufts_v2.manifest.json"
PREVIEW_PATH = OUT_DIR / "triund_meadow_tufts_v1_vs_v2.png"


def clear_scene() -> None:
    """Remove all objects and orphan datablocks cleanly."""
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for col in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights, bpy.data.images):
        for block in list(col):
            if block.users == 0:
                col.remove(block)
    for c in list(bpy.data.collections):
        if c.users == 0:
            bpy.data.collections.remove(c)


def make_mat(name: str, color: Tuple[float, float, float], roughness: float, double_sided: bool = False) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.18
    mat.use_backface_culling = not double_sided
    return mat


def add_ground_mound(
    bm: bmesh.types.BMesh,
    center: Vector,
    rx: float,
    ry: float,
    top_z: float,
    skirt_z: float,
    rng: random.Random,
    mat_idx: int,
) -> None:
    """Add a low flattened earth-and-thatch basal pad anchoring the tuft cluster on sloped meadow."""
    sides = 7
    bot_v = []
    top_v = []
    for i in range(sides):
        ang = (math.tau * i / sides) + rng.uniform(-0.14, 0.14)
        jit = rng.uniform(0.78, 1.15)
        px = center.x + math.cos(ang) * rx * jit
        py = center.y + math.sin(ang) * ry * jit
        bot_v.append(bm.verts.new((px * 1.04, py * 1.04, skirt_z)))
        top_v.append(bm.verts.new((px * 0.85, py * 0.85, top_z + rng.uniform(-0.008, 0.012))))
    bm.faces.new(list(reversed(bot_v))).material_index = mat_idx
    top_f = bm.faces.new(top_v)
    top_f.material_index = mat_idx
    top_f.smooth = False
    for i in range(sides):
        j = (i + 1) % sides
        f = bm.faces.new((bot_v[i], bot_v[j], top_v[j], top_v[i]))
        f.material_index = mat_idx
        f.smooth = False


def add_blade_ribbon(
    bm: bmesh.types.BMesh,
    base: Vector,
    azim: float,
    tilt_rad: float,
    length: float,
    width: float,
    droop: float,
    mat_idx: int,
) -> None:
    """Add a lightweight 4-triangle arched grass blade ribbon."""
    ca, sa = math.cos(azim), math.sin(azim)
    dir_xy = Vector((ca, sa, 0.0))
    side_xy = Vector((-sa, ca, 0.0))

    p0 = base + Vector((0.0, 0.0, -0.015))
    r1 = math.sin(tilt_rad * 0.65) * length * 0.50
    z1 = math.cos(tilt_rad * 0.65) * length * 0.50
    p1 = base + dir_xy * r1 + Vector((0.0, 0.0, z1))

    r2 = math.sin(tilt_rad + droop) * length
    z2 = max(0.025, math.cos(tilt_rad + droop) * length * 0.86)
    p2 = base + dir_xy * r2 + Vector((0.0, 0.0, z2))

    v0l = bm.verts.new(p0 - side_xy * (width * 0.5))
    v0r = bm.verts.new(p0 + side_xy * (width * 0.5))
    v1l = bm.verts.new(p1 - side_xy * (width * 0.34))
    v1r = bm.verts.new(p1 + side_xy * (width * 0.34))
    v2 = bm.verts.new(p2)

    for tri in ((v0l, v0r, v1r), (v0l, v1r, v1l), (v1l, v1r, v2)):
        f = bm.faces.new(tri)
        f.material_index = mat_idx
        f.smooth = False


def add_pebble_chip(bm: bmesh.types.BMesh, center: Vector, rad: float, rng: random.Random, mat_idx: int) -> None:
    """Add a small angular 5-sided slate gravel fragment nestled beside meadow thatch."""
    sides = 5
    bot = []
    top = []
    for i in range(sides):
        ang = math.tau * i / sides + rng.uniform(-0.15, 0.15)
        r = rad * rng.uniform(0.75, 1.2)
        bot.append(bm.verts.new((center.x + math.cos(ang) * r, center.y + math.sin(ang) * r, center.z - 0.025)))
        top.append(bm.verts.new((center.x + math.cos(ang) * r * 0.72, center.y + math.sin(ang) * r * 0.72, center.z + rad * rng.uniform(0.32, 0.55))))
    bm.faces.new(list(reversed(bot))).material_index = mat_idx
    bm.faces.new(top).material_index = mat_idx
    for i in range(sides):
        j = (i + 1) % sides
        f = bm.faces.new((bot[i], bot[j], top[j], top[i]))
        f.material_index = mat_idx
        f.smooth = False


def build_meadow_cluster(
    name: str,
    seed: int,
    location: Tuple[float, float, float],
    materials: Sequence[bpy.types.Material],
    subtufts: Sequence[Tuple[float, float, float, int, float]],
    skirt_z: float,
    pebble_count: int,
    coll: bpy.types.Collection,
) -> Dict[str, object]:
    """Build a low spreading cluster of 4-6 multi-tone Poa/Carex tussocks + thatch mat."""
    rng = random.Random(seed)
    bm = bmesh.new()

    # Tuck low earth/thatch root pads inside tuft footprint so slopes never expose coaster edges
    max_r = max(math.hypot(cx, cy) + sc * 0.25 for cx, cy, sc, _, _ in subtufts)
    add_ground_mound(bm, Vector((0.0, 0.0, 0.0)), max_r * 0.58, max_r * 0.48, top_z=0.012, skirt_z=skirt_z, rng=rng, mat_idx=3)

    for cx, cy, scale_h, n_blades, straw_prob in subtufts:
        add_ground_mound(bm, Vector((cx, cy, 0.0)), 0.11 * scale_h, 0.09 * scale_h, top_z=0.024, skirt_z=skirt_z * 0.85, rng=rng, mat_idx=2)
        for i in range(n_blades):
            az = (math.tau * i / n_blades) + rng.uniform(-0.28, 0.28)
            r_off = rng.uniform(0.012, 0.10) * scale_h
            base = Vector((cx + math.cos(az) * r_off, cy + math.sin(az) * r_off, 0.014))
            is_outer = (i % 2 == 0)
            tilt = rng.uniform(0.50, 0.82) if is_outer else rng.uniform(0.24, 0.48)
            droop = rng.uniform(0.28, 0.50) if is_outer else rng.uniform(0.14, 0.30)
            length = rng.uniform(0.18, 0.34) * scale_h
            width = rng.uniform(0.026, 0.042)
            # Material: 0 olive green, 1 pale golden straw, 2 dried thatch tan
            if rng.random() < straw_prob:
                mat_i = 1 if rng.random() < 0.65 else 2
            else:
                mat_i = 0
            add_blade_ribbon(bm, base, az, tilt, length, width, droop, mat_i)

    for _ in range(pebble_count):
        ang = rng.uniform(0.0, math.tau)
        dist = rng.uniform(max_r * 0.30, max_r * 0.62)
        add_pebble_chip(bm, Vector((math.cos(ang) * dist, math.sin(ang) * dist, 0.004)), rng.uniform(0.040, 0.068), rng, mat_idx=4)

    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

    mesh = bpy.data.meshes.new(name=f"{name}_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in materials:
        mesh.materials.append(m)

    obj = bpy.data.objects.new(name=name, object_data=mesh)
    obj.location = location
    coll.objects.link(obj)

    xs = [v.co.x for v in mesh.vertices]
    ys = [v.co.y for v in mesh.vertices]
    zs = [v.co.z for v in mesh.vertices]
    return {
        "name": name,
        "mesh_name": mesh.name,
        "vertex_count": len(mesh.vertices),
        "triangle_count": len(mesh.polygons),
        "subtuft_count": len(subtufts),
        "glb_bounds_min_m": [round(min(xs), 3), round(min(zs), 3), round(-max(ys), 3)],
        "glb_bounds_max_m": [round(max(xs), 3), round(max(zs), 3), round(-min(ys), 3)],
        "dimensions_yup_m": [round(max(xs) - min(xs), 3), round(max(zs) - min(zs), 3), round(max(ys) - min(ys), 3)],
        "height_above_ground_m": round(max(zs), 3),
        "root_skirt_depth_m": round(max(0.0, -min(zs)), 3),
    }


def export_glb(coll: bpy.types.Collection) -> None:
    saved: Dict[str, Vector] = {}
    bpy.ops.object.select_all(action="DESELECT")
    for obj in coll.objects:
        if obj.type == "MESH":
            saved[obj.name] = obj.location.copy()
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
    for obj in coll.objects:
        if obj.name in saved:
            obj.location = saved[obj.name]


def render_comparison(coll: bpy.types.Collection) -> None:
    """Render 2-panel comparison: v1 single tuft vs 3 v2 spreading meadow mats."""
    rig = bpy.data.collections.new("PreviewRig")
    bpy.context.scene.collection.children.link(rig)

    sun_d = bpy.data.lights.new("Sun", type="SUN")
    sun_d.energy = 3.1
    sun = bpy.data.objects.new("Sun", sun_d)
    sun.rotation_euler = (math.radians(48.0), math.radians(15.0), math.radians(-35.0))
    rig.objects.link(sun)

    fill_d = bpy.data.lights.new("Fill", type="AREA")
    fill_d.energy = 90.0
    fill_d.size = 5.0
    fill = bpy.data.objects.new("Fill", fill_d)
    fill.location = (0.5, -3.5, 2.5)
    fill.rotation_euler = (math.radians(55.0), 0.0, 0.0)
    rig.objects.link(fill)

    world = bpy.data.worlds.new("MeadowWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.50, 0.60, 0.72, 1.0)
    bg.inputs["Strength"].default_value = 0.72

    if V1_GLB_PATH.exists():
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(V1_GLB_PATH))
        for obj in set(bpy.data.objects) - before:
            for c in list(obj.users_collection):
                c.objects.unlink(obj)
            if obj.name.startswith("Triund_Grass_02"):
                obj.name = "Preview_V1_Grass_02"
                obj.location = (-2.05, 0.0, 0.0)
                rig.objects.link(obj)
            else:
                bpy.data.objects.remove(obj, do_unlink=True)

    bpy.ops.mesh.primitive_plane_add(size=12.0, location=(0.4, 0.0, 0.0))
    ground = bpy.context.active_object
    ground.data.materials.append(make_mat("Mat_Ground", (0.145, 0.165, 0.105), 0.94))
    for c in list(ground.users_collection):
        c.objects.unlink(ground)
    rig.objects.link(ground)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -0.95, 0.014))
    bar = bpy.context.active_object
    bar.scale = (1.0, 0.032, 0.024)
    bar.data.materials.append(make_mat("Mat_Bar", (0.85, 0.84, 0.78), 0.55))
    for c in list(bar.users_collection):
        c.objects.unlink(bar)
    rig.objects.link(bar)

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 42.0
    cam = bpy.data.objects.new("Cam", cam_d)
    rig.objects.link(cam)
    bpy.context.scene.camera = cam

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 540
    scene.render.image_settings.file_format = "PNG"

    # Top panel: v1 Grass_02 vs v2 Meadow Mats (01, 02, 03) + 1.0 m scale bar
    cam.location = (0.35, -5.80, 1.55)
    cam.rotation_euler = (Vector((0.35, 0.0, 0.12)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    tmp1 = OUT_DIR / "_tmp_mt1.png"
    scene.render.filepath = str(tmp1)
    bpy.ops.render.render(write_still=True)

    # Bottom panel: ~2.0 m close-up across Meadow_Mat_01 & Meadow_Mat_02
    cam.location = (-0.25, -2.15, 0.95)
    cam.rotation_euler = (Vector((0.10, 0.05, 0.12)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    tmp2 = OUT_DIR / "_tmp_mt2.png"
    scene.render.filepath = str(tmp2)
    bpy.ops.render.render(write_still=True)

    img1 = bpy.data.images.load(str(tmp1))
    img2 = bpy.data.images.load(str(tmp2))
    w, h = img1.size[0], img1.size[1]
    a1 = np.array(img1.pixels[:], dtype=np.float32).reshape((h, w, 4))
    a2 = np.array(img2.pixels[:], dtype=np.float32).reshape((h, w, 4))
    out = bpy.data.images.new("MeadowComparison", width=w, height=h * 2, alpha=False)
    out.pixels.foreach_set(np.concatenate([a2, a1], axis=0).ravel())
    out.filepath_raw = str(PREVIEW_PATH)
    out.file_format = "PNG"
    out.save()
    bpy.data.images.remove(img1)
    bpy.data.images.remove(img2)
    bpy.data.images.remove(out)
    tmp1.unlink(missing_ok=True)
    tmp2.unlink(missing_ok=True)
    bpy.data.collections.remove(rig, do_unlink=True)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    clear_scene()
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0

    coll = bpy.data.collections.new("Triund_MeadowTufts_v2")
    bpy.context.scene.collection.children.link(coll)

    # Materials matched to 8679784957.jpg / 8680894554.jpg dry olive-straw meadow tussocks
    mats = [
        make_mat("Mat_Meadow_OliveShoot", (0.142, 0.215, 0.088), 0.78, double_sided=True),
        make_mat("Mat_Meadow_StrawBlade", (0.285, 0.245, 0.125), 0.84, double_sided=True),
        make_mat("Mat_Meadow_DryThatch", (0.215, 0.175, 0.105), 0.90, double_sided=True),
        make_mat("Mat_Meadow_HumusPad", (0.115, 0.098, 0.072), 0.95, double_sided=False),
        make_mat("Mat_Meadow_SlateGrit", (0.165, 0.168, 0.162), 0.82, double_sided=False),
    ]

    variants = [
        build_meadow_cluster(
            name="Triund_Meadow_Mat_01",
            seed=7201,
            location=(-0.70, 0.0, 0.0),
            materials=mats,
            subtufts=[
                (-0.34, -0.14, 0.88, 12, 0.55),
                (0.05, -0.22, 0.95, 12, 0.45),
                (0.36, -0.02, 0.90, 12, 0.60),
                (-0.12, 0.22, 1.05, 13, 0.50),
                (0.24, 0.24, 0.85, 11, 0.65),
            ],
            skirt_z=-0.045,
            pebble_count=3,
            coll=coll,
        ),
        build_meadow_cluster(
            name="Triund_Meadow_Mat_02",
            seed=7202,
            location=(0.95, 0.0, 0.0),
            materials=mats,
            subtufts=[
                (-0.42, -0.18, 1.00, 13, 0.60),
                (-0.02, -0.28, 0.92, 12, 0.50),
                (0.42, -0.14, 1.06, 13, 0.55),
                (-0.22, 0.20, 1.15, 14, 0.45),
                (0.18, 0.26, 1.10, 13, 0.65),
                (0.48, 0.18, 0.88, 11, 0.70),
            ],
            skirt_z=-0.050,
            pebble_count=4,
            coll=coll,
        ),
        build_meadow_cluster(
            name="Triund_Meadow_Mat_03",
            seed=7203,
            location=(2.45, 0.0, 0.0),
            materials=mats,
            subtufts=[
                (-0.24, -0.10, 0.68, 11, 0.65),
                (0.16, -0.14, 0.72, 11, 0.55),
                (-0.08, 0.18, 0.76, 12, 0.50),
                (0.26, 0.16, 0.65, 10, 0.70),
            ],
            skirt_z=-0.040,
            pebble_count=2,
            coll=coll,
        ),
    ]

    export_glb(coll)
    total_tris = sum(int(v["triangle_count"]) for v in variants)
    total_verts = sum(int(v["vertex_count"]) for v in variants)

    manifest = {
        "name": "Triund Open-Meadow Multi-Tuft Ground Cover Clusters (v2)",
        "version": "v2",
        "unit": "metres",
        "up_axis": "+Y (glTF export_yup=True)",
        "blend_file": "assets/vegetation/triund_meadow_tufts_v2.blend",
        "glb_file": "assets/vegetation/triund_meadow_tufts_v2.glb",
        "preview_image": "assets/vegetation/triund_meadow_tufts_v1_vs_v2.png",
        "total_vertices": total_verts,
        "total_triangles": total_tris,
        "rendering_budget": {
            "per_instance_triangles_range": [
                min(int(v["triangle_count"]) for v in variants),
                max(int(v["triangle_count"]) for v in variants),
            ],
            "recommended_meadow_instances_range": "900-1400",
            "estimated_scene_triangles_at_1100_instances": int(round(total_tris / len(variants) * 1100)),
            "alpha_cutout_required": False,
        },
        "variations": variants,
        "placement_guidance": {
            "corridor_clearance_m": "Keep >= 1.15 m from trail centerline (preserve the ~1.0-1.5 m walkable tread); use low Meadow_Mat_03 for inner trail edges.",
            "slope_filter": "Scatter on grassy gentle-to-moderate meadow slopes (normal.y >= 0.76) up to ~28 m off-trail in open upper ridges (Z_world > 15 m / waypoints 90-135).",
            "patchiness": "Modulate density with 2D noise so clusters coalesce into contoured terraces rather than a uniform grid.",
        },
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))
    render_comparison(coll)
    print(f"Exported {GLB_PATH} ({total_tris} tris across {len(variants)} meadow mat clusters)")


if __name__ == "__main__":
    main()
