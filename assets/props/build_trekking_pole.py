"""Build a lightweight 3-section telescopic trekking pole GLB anchored at grip center.

Coordinate convention:
- GLB +Y up, metres 1:1
- Origin (0, 0, 0) at palm grip center
- Pommel cap at +0.09 m, trekking mud basket at -1.07 m, carbide tip at -1.13 m (1.22 m total length)
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector


ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "assets" / "props"
OUT_BLEND = OUT_DIR / "trekking_pole.blend"
OUT_GLB = OUT_DIR / "trekking_pole.glb"
OUT_MANIFEST = OUT_DIR / "trekking_pole.manifest.json"
OUT_CLOSEUP = OUT_DIR / "trekking_pole_closeup.png"


def clear_scene() -> None:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)


def make_mat(name: str, rgba: tuple[float, float, float, float], roughness: float, metallic: float = 0.0) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    if "Base Color" in bsdf.inputs:
        bsdf.inputs["Base Color"].default_value = rgba
    if "Roughness" in bsdf.inputs:
        bsdf.inputs["Roughness"].default_value = roughness
    if "Metallic" in bsdf.inputs:
        bsdf.inputs["Metallic"].default_value = metallic
    return mat


def add_cyl(bm: bmesh.types.BMesh, z0: float, z1: float, r0: float, r1: float, segs: int, mat_idx: int) -> None:
    """Append vertical cylinder along Blender Z (maps to GLB +Y up)."""
    res = bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=True,
        segments=segs,
        radius1=r0,
        radius2=r1,
        depth=abs(z1 - z0),
    )
    mid_z = 0.5 * (z0 + z1)
    vset = set(res["verts"])
    for v in res["verts"]:
        v.co.z += mid_z
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx


def main() -> None:
    clear_scene()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    coll = bpy.data.collections.new("TrekkingPole")
    bpy.context.scene.collection.children.link(coll)

    mat_eva = make_mat("Mat_Pole_EVA_Grip", (0.09, 0.095, 0.10, 1.0), 0.85, 0.0)
    mat_shaft = make_mat("Mat_Pole_Alu_Olive", (0.20, 0.24, 0.19, 1.0), 0.42, 0.78)
    mat_lower = make_mat("Mat_Pole_Alu_Dark", (0.14, 0.15, 0.16, 1.0), 0.38, 0.82)
    mat_lock = make_mat("Mat_Pole_FlickLock", (0.62, 0.25, 0.08, 1.0), 0.55, 0.10)
    mat_strap = make_mat("Mat_Pole_Strap", (0.12, 0.12, 0.13, 1.0), 0.90, 0.0)
    mat_tip = make_mat("Mat_Pole_CarbideTip", (0.35, 0.36, 0.38, 1.0), 0.25, 0.92)
    mats = [mat_eva, mat_shaft, mat_lower, mat_lock, mat_strap, mat_tip]

    bm = bmesh.new()
    # Note: In Blender Z-up -> glTF +Y up.
    # Pommel & ergonomic EVA foam grip centered around (0,0,0)
    add_cyl(bm, 0.055, 0.090, 0.017, 0.021, 10, 0)   # Pommel flare
    add_cyl(bm, -0.085, 0.055, 0.016, 0.017, 10, 0)  # Upper palm grip
    add_cyl(bm, -0.175, -0.085, 0.013, 0.016, 8, 0)  # Extended foam choker

    # Telescopic shaft sections + flick locks
    add_cyl(bm, -0.49, -0.175, 0.009, 0.0095, 8, 1)  # Upper tube
    add_cyl(bm, -0.52, -0.48, 0.013, 0.013, 8, 3)    # Upper flick lock collar
    add_cyl(bm, -0.82, -0.52, 0.0075, 0.008, 8, 1)   # Mid tube
    add_cyl(bm, -0.85, -0.81, 0.0115, 0.0115, 8, 3)  # Lower flick lock collar
    add_cyl(bm, -1.09, -0.85, 0.0062, 0.0068, 8, 2)  # Lower tube

    # Mud/trail basket & tungsten carbide tip
    add_cyl(bm, -1.072, -1.060, 0.027, 0.012, 10, 0)
    add_cyl(bm, -1.130, -1.072, 0.0022, 0.0065, 8, 5)

    # Compact webbing wrist strap loop extending out behind (+Y in Blender -> -Z in GLB)
    strap_res = bmesh.ops.create_cube(bm, size=1.0)
    s_set = set(strap_res["verts"])
    for v in strap_res["verts"]:
        v.co.x *= 0.014
        v.co.y = (0.045 if v.co.y > 0.0 else 0.008)
        v.co.z = (-0.065 if v.co.z < 0.0 else 0.055)
    for f in bm.faces:
        if all(v in s_set for v in f.verts):
            f.material_index = 4

    mesh = bpy.data.meshes.new("Trekking_Pole_Mesh")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    pole = bpy.data.objects.new("Trekking_Pole", mesh)
    coll.objects.link(pole)

    tris = sum(max(len(p.vertices) - 2, 1) for p in pole.data.polygons)
    pts = [pole.matrix_world @ Vector(c) for c in pole.bound_box]
    zs = [p.z for p in pts]
    manifest = {
        "asset": "trekking_pole.glb",
        "coordinate_system": "Y_up_metres_1to1",
        "grip_origin": [0.0, 0.0, 0.0],
        "pommel_y_m": round(max(zs), 3),
        "tip_y_m": round(min(zs), 3),
        "length_m": round(max(zs) - min(zs), 3),
        "triangles": tris,
    }

    bpy.ops.object.select_all(action="DESELECT")
    pole.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=str(OUT_GLB),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
    )
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_BLEND))

    # Render quick preview angled for visual verification
    sun_data = bpy.data.lights.new("Pole_Sun", type="SUN")
    sun_data.energy = 3.2
    sun = bpy.data.objects.new("Pole_Sun", sun_data)
    sun.rotation_euler = (math.radians(50.0), math.radians(20.0), math.radians(-35.0))
    coll.objects.link(sun)

    world = bpy.data.worlds.new("Pole_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.36, 0.44, 0.56, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    cam_data = bpy.data.cameras.new("Pole_Cam")
    cam_data.lens = 45.0
    cam = bpy.data.objects.new("Pole_Cam", cam_data)
    coll.objects.link(cam)
    cam.location = Vector((0.35, -1.85, -0.45))
    cam.rotation_euler = (Vector((0.0, 0.0, -0.52)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam

    scene = bpy.context.scene
    valid_engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    for candidate in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        if candidate in valid_engines:
            scene.render.engine = candidate
            break
    scene.render.resolution_x = 900
    scene.render.resolution_y = 900
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(OUT_CLOSEUP)
    bpy.ops.render.render(write_still=True)

    OUT_MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Exported {OUT_GLB} ({tris} tris, length {manifest['length_m']} m)")


if __name__ == "__main__":
    main()
