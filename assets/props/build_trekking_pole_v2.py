"""Build versioned, independently telescoping 3-section trekking pole GLB (v2).

Preserves assets/props/trekking_pole.glb (v1) untouched.

Hierarchy in GLB (+Y up, metres 1:1, origin (0,0,0) at upper palm grip center):
  Pole_Upper_Grip (fixed, pommel +0.090 m, tube bottom collar -0.540 m, 18 mm OD)
    -> Pole_Mid_Section (movable Y offset in [0.0, -0.360] relative to collapsed Y=0; 16 mm OD)
         -> Pole_Lower_Tip (movable Y offset in [0.0, -0.320] relative to collapsed Y=0; 14 mm OD, tip at -0.580 m local)
              -> Pole_Tip_Marker (Empty locator at exact carbide tip)

Default GLB export pose is set to nominal 1.75 m hiker flat stance:
  mid_offset_y = -0.260 m, lower_offset_y = -0.260 m -> total = 1.190 m (grip-to-tip = 1.100 m).

To telescope dynamically in Godot from collapsed offsets (Y_mid = -mid_ext, Y_low = -lower_ext):
  - Collapsed packed: mid_ext = 0.000, lower_ext = 0.000 -> overall 0.670 m (grip-to-tip 0.580 m)
  - Min usable:       mid_ext = 0.165, lower_ext = 0.165 -> overall 1.000 m (grip-to-tip 0.910 m)
  - Nominal 175cm:    mid_ext = 0.260, lower_ext = 0.260 -> overall 1.190 m (grip-to-tip 1.100 m)
  - Max usable:       mid_ext = 0.360, lower_ext = 0.320 -> overall 1.350 m (grip-to-tip 1.260 m)

Outputs under assets/props/:
- trekking_pole_v2.blend
- trekking_pole_v2.glb
- trekking_pole_v2.manifest.json
- trekking_pole_v2_scale_preview.png
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "assets" / "props"
OUT_BLEND = OUT_DIR / "trekking_pole_v2.blend"
OUT_GLB = OUT_DIR / "trekking_pole_v2.glb"
OUT_MANIFEST = OUT_DIR / "trekking_pole_v2.manifest.json"
OUT_PREVIEW = OUT_DIR / "trekking_pole_v2_scale_preview.png"
SCALE_REF_TERRAIN = ROOT / "assets" / "terrain" / "triund_ridge_terrain_v3.glb"

# Exact segment geometry in Blender Z-up metres (maps to GLB +Y up)
POMMEL_TOP_Z = 0.090
UPPER_BOTTOM_Z = -0.540
MID_TOP_LOCAL_Z = 0.020
MID_BOTTOM_LOCAL_Z = -0.560
LOWER_TOP_LOCAL_Z = -0.040
LOWER_BASKET_LOCAL_Z = -0.555
LOWER_TIP_LOCAL_Z = -0.580

MAX_MID_EXT = 0.360
MAX_LOWER_EXT = 0.320
NOMINAL_MID_EXT = 0.260
NOMINAL_LOWER_EXT = 0.260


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


def create_mesh_obj(name: str, bm: bmesh.types.BMesh, mats: list[bpy.types.Material], coll) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    coll.objects.link(obj)
    return obj


def build_pole_hierarchy(mats: list[bpy.types.Material], coll, prefix: str = "") -> dict[str, bpy.types.Object]:
    """Create 3-part telescoping hierarchy plus Tip locator."""
    # 1. Upper Grip + 18 mm outer tube + upper flick lock
    bm_u = bmesh.new()
    add_cyl(bm_u, 0.055, POMMEL_TOP_Z, 0.017, 0.021, 10, 0)       # Pommel flare
    add_cyl(bm_u, -0.085, 0.055, 0.016, 0.017, 10, 0)              # Primary EVA grip
    add_cyl(bm_u, -0.180, -0.085, 0.0125, 0.0155, 10, 0)           # Extended climb choker
    add_cyl(bm_u, UPPER_BOTTOM_Z, 0.055, 0.0090, 0.0090, 10, 1)    # 18 mm OD upper shaft
    add_cyl(bm_u, UPPER_BOTTOM_Z - 0.005, UPPER_BOTTOM_Z + 0.025, 0.0130, 0.0130, 10, 3)  # Upper flick lock
    strap_res = bmesh.ops.create_cube(bm_u, size=1.0)
    s_set = set(strap_res["verts"])
    for v in strap_res["verts"]:
        v.co.x *= 0.014
        v.co.y = 0.044 if v.co.y > 0.0 else 0.009
        v.co.z = -0.060 if v.co.z < 0.0 else 0.055
    for f in bm_u.faces:
        if all(v in s_set for v in f.verts):
            f.material_index = 4
    upper = create_mesh_obj(f"{prefix}Pole_Upper_Grip", bm_u, mats, coll)

    # 2. Mid Section: 16 mm OD shaft + subtle STOP warning ring + lower flick lock
    bm_m = bmesh.new()
    add_cyl(bm_m, MID_BOTTOM_LOCAL_Z, MID_TOP_LOCAL_Z, 0.0080, 0.0080, 10, 1)  # 16 mm OD
    # STOP ring at 12 cm below top edge (-0.100 local) so max extension (-0.360) keeps it hidden inside Upper
    add_cyl(bm_m, MID_TOP_LOCAL_Z - 0.130, MID_TOP_LOCAL_Z - 0.115, 0.0082, 0.0082, 10, 6)
    add_cyl(bm_m, MID_BOTTOM_LOCAL_Z - 0.005, MID_BOTTOM_LOCAL_Z + 0.025, 0.0120, 0.0120, 10, 3)  # Lower flick lock
    mid = create_mesh_obj(f"{prefix}Pole_Mid_Section", bm_m, mats, coll)
    mid.parent = upper
    mid.location = (0.0, 0.0, -NOMINAL_MID_EXT)

    # 3. Lower Section: 14 mm OD shaft + STOP ring + trekking mud basket + carbide tip
    bm_l = bmesh.new()
    add_cyl(bm_l, LOWER_BASKET_LOCAL_Z + 0.010, LOWER_TOP_LOCAL_Z, 0.0070, 0.0070, 10, 2)  # 14 mm OD
    # STOP ring at 12 cm below top edge (-0.160 local)
    add_cyl(bm_l, LOWER_TOP_LOCAL_Z - 0.130, LOWER_TOP_LOCAL_Z - 0.115, 0.0072, 0.0072, 10, 6)
    add_cyl(bm_l, LOWER_BASKET_LOCAL_Z - 0.005, LOWER_BASKET_LOCAL_Z + 0.008, 0.028, 0.012, 12, 0)  # Mud basket
    add_cyl(bm_l, LOWER_TIP_LOCAL_Z, LOWER_BASKET_LOCAL_Z - 0.005, 0.0020, 0.0068, 8, 5)  # Carbide tip
    lower = create_mesh_obj(f"{prefix}Pole_Lower_Tip", bm_l, mats, coll)
    lower.parent = mid
    lower.location = (0.0, 0.0, -NOMINAL_LOWER_EXT)

    # 4. Exact tip locator empty inside Pole_Lower_Tip
    tip_marker = bpy.data.objects.new(f"{prefix}Pole_Tip_Marker", None)
    tip_marker.empty_display_type = "PLAIN_AXES"
    tip_marker.empty_display_size = 0.05
    tip_marker.parent = lower
    tip_marker.location = (0.0, 0.0, LOWER_TIP_LOCAL_Z)
    coll.objects.link(tip_marker)

    return {"upper": upper, "mid": mid, "lower": lower, "tip": tip_marker}


def main() -> None:
    clear_scene()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    coll = bpy.data.collections.new("TrekkingPoleV2")
    bpy.context.scene.collection.children.link(coll)

    mats = [
        make_mat("Mat_Pole_EVA_Grip", (0.09, 0.095, 0.10, 1.0), 0.85, 0.0),
        make_mat("Mat_Pole_Alu_Olive", (0.20, 0.24, 0.19, 1.0), 0.42, 0.78),
        make_mat("Mat_Pole_Alu_Dark", (0.14, 0.15, 0.16, 1.0), 0.38, 0.82),
        make_mat("Mat_Pole_FlickLock", (0.62, 0.25, 0.08, 1.0), 0.55, 0.10),
        make_mat("Mat_Pole_Strap", (0.12, 0.12, 0.13, 1.0), 0.90, 0.0),
        make_mat("Mat_Pole_CarbideTip", (0.36, 0.37, 0.40, 1.0), 0.24, 0.92),
        make_mat("Mat_Pole_StopBand", (0.82, 0.24, 0.12, 1.0), 0.55, 0.0),
    ]

    parts = build_pole_hierarchy(mats, coll)
    tris_by_part = {
        k: sum(max(len(p.vertices) - 2, 1) for p in parts[k].data.polygons)
        for k in ("upper", "mid", "lower")
    }

    # Verify mathematical overlap at max extension
    overlap_upper_mid = abs(UPPER_BOTTOM_Z - (MID_TOP_LOCAL_Z - MAX_MID_EXT))
    overlap_mid_lower = abs(MID_BOTTOM_LOCAL_Z - (LOWER_TOP_LOCAL_Z - MAX_LOWER_EXT))
    nominal_tip_z = LOWER_TIP_LOCAL_Z - NOMINAL_MID_EXT - NOMINAL_LOWER_EXT
    min_usable_tip_z = LOWER_TIP_LOCAL_Z - 0.165 - 0.165
    max_usable_tip_z = LOWER_TIP_LOCAL_Z - MAX_MID_EXT - MAX_LOWER_EXT

    manifest = {
        "asset": "trekking_pole_v2.glb",
        "coordinate_system": "Y_up_metres_1to1",
        "hierarchy": "Pole_Upper_Grip -> Pole_Mid_Section -> Pole_Lower_Tip -> Pole_Tip_Marker",
        "tube_diameters_mm": {"upper": 18.0, "mid": 16.0, "lower": 14.0},
        "total_triangles": sum(tris_by_part.values()),
        "triangles_by_segment": tris_by_part,
        "dimensions_m": {
            "pommel_above_grip_m": POMMEL_TOP_Z,
            "collapsed_grip_to_tip_m": round(abs(LOWER_TIP_LOCAL_Z), 3),
            "collapsed_overall_m": round(POMMEL_TOP_Z - LOWER_TIP_LOCAL_Z, 3),
            "usable_grip_to_tip_range_m": [round(abs(min_usable_tip_z), 3), round(abs(max_usable_tip_z), 3)],
            "usable_overall_range_m": [round(POMMEL_TOP_Z - min_usable_tip_z, 3), round(POMMEL_TOP_Z - max_usable_tip_z, 3)],
            "default_export_grip_to_tip_m": round(abs(nominal_tip_z), 3),
            "default_export_overall_m": round(POMMEL_TOP_Z - nominal_tip_z, 3),
        },
        "extension_bounds_m": {
            "Pole_Mid_Section_local_y": [-MAX_MID_EXT, 0.0],
            "Pole_Lower_Tip_local_y": [-MAX_LOWER_EXT, 0.0],
            "default_offsets_y": {"Pole_Mid_Section": -NOMINAL_MID_EXT, "Pole_Lower_Tip": -NOMINAL_LOWER_EXT},
            "min_overlap_at_max_extension_m": {
                "upper_mid": round(overlap_upper_mid, 3),
                "mid_lower": round(overlap_mid_lower, 3),
            },
        },
    }

    bpy.ops.object.select_all(action="DESELECT")
    for o in parts.values():
        o.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=str(OUT_GLB),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=False,  # Keep nested hierarchy transforms intact!
        export_materials="EXPORT",
    )
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_BLEND))

    # Build 4-configuration + 1.75m ScaleRef comparison render with ground at Z = 0
    bpy.ops.mesh.primitive_plane_add(size=10.0, location=(0.0, 0.0, 0.0))
    ground = bpy.context.active_object
    ground.data.materials.append(make_mat("Mat_ScaleFloor", (0.25, 0.27, 0.22, 1.0), 0.94))

    if SCALE_REF_TERRAIN.is_file():
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(SCALE_REF_TERRAIN))
        for o in set(bpy.data.objects) - before:
            if o.name.startswith("ScaleRef_Hiker"):
                o.location = (-0.75, 0.0, 0.0)
                o.rotation_euler = (0.0, 0.0, 0.0)
            else:
                bpy.data.objects.remove(o, do_unlink=True)

    # Configurations seated cleanly with tip on floor Z = 0:
    # Collapsed (0.67m), Min Usable (1.00m), Nominal 175cm (1.19m), Max Usable (1.35m)
    configs = [
        ("Collapsed_", 0.000, 0.000, -0.25),
        ("UphillMin_", 0.165, 0.165, 0.15),
        ("Nominal_",   NOMINAL_MID_EXT, NOMINAL_LOWER_EXT, 0.55),
        ("DownMax_",   MAX_MID_EXT, MAX_LOWER_EXT, 0.95),
    ]
    for pfx, m_ext, l_ext, x_pos in configs:
        p = build_pole_hierarchy(mats, coll, pfx)
        p["mid"].location = (0.0, 0.0, -m_ext)
        p["lower"].location = (0.0, 0.0, -l_ext)
        tip_local_z = LOWER_TIP_LOCAL_Z - m_ext - l_ext
        p["upper"].location = (x_pos, 0.0, -tip_local_z)
    # Hide canonical origin pole off-camera for clean 4-state lineup
    parts["upper"].location = (0.0, 0.0, -10.0)
    parts["upper"].hide_render = True

    sun_data = bpy.data.lights.new("PoleV2_Sun", type="SUN")
    sun_data.energy = 3.2
    sun = bpy.data.objects.new("PoleV2_Sun", sun_data)
    sun.rotation_euler = (math.radians(52.0), math.radians(18.0), math.radians(-30.0))
    coll.objects.link(sun)

    world = bpy.data.worlds.new("PoleV2_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.34, 0.46, 0.64, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    cam_data = bpy.data.cameras.new("PoleV2_Cam")
    cam_data.lens = 40.0
    cam = bpy.data.objects.new("PoleV2_Cam", cam_data)
    coll.objects.link(cam)
    cam.location = Vector((0.10, -3.55, 0.95))
    cam.rotation_euler = (Vector((0.10, 0.0, 0.82)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam

    scene = bpy.context.scene
    valid_engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    for candidate in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        if candidate in valid_engines:
            scene.render.engine = candidate
            break
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(OUT_PREVIEW)
    bpy.ops.render.render(write_still=True)

    OUT_MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Exported {OUT_GLB} ({manifest['total_triangles']} tris, usable {manifest['dimensions_m']['usable_overall_range_m']} m)")


if __name__ == "__main__":
    main()
