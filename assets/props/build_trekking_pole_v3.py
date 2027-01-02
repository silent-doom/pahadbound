"""Build versioned v3 trekking pole with ergonomic contoured cork grip & bottom-up strap loop.

Preserves trekking_pole.glb (v1) and trekking_pole_v2.glb (v2) untouched.
Preserves exact v2 telescoping hierarchy, bounds, and Pole_Tip_Marker compatibility:
  Pole_Upper_Grip (origin (0,0,0) palm center; 135 mm cork palm swell + 140 mm EVA choker)
    -> Pole_Strap_Anchor (Empty marker at top-rear strap cam exit slot [0, 0.064, -0.016] in GLB +Y up)
    -> Pole_Strap_Loop (Contoured curved bottom-up webbing cradle loop with padded palm liner)
    -> Pole_Mid_Section (16 mm OD, local Y in [-0.360, 0.0], default -0.260 m)
         -> Pole_Lower_Tip (14 mm OD, local Y in [-0.320, 0.0], default -0.260 m)
              -> Pole_Tip_Marker (Empty locator at exact carbide tip [0, -0.580, 0])

Outputs under assets/props/:
- trekking_pole_v3.blend
- trekking_pole_v3.glb
- trekking_pole_v3.manifest.json
- trekking_pole_v3_grip_preview.png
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
OUT_BLEND = OUT_DIR / "trekking_pole_v3.blend"
OUT_GLB = OUT_DIR / "trekking_pole_v3.glb"
OUT_MANIFEST = OUT_DIR / "trekking_pole_v3.manifest.json"
OUT_PREVIEW = OUT_DIR / "trekking_pole_v3_grip_preview.png"
SCALE_REF_TERRAIN = ROOT / "assets" / "terrain" / "triund_ridge_terrain_v3.glb"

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

# Strap anchor in Blender Z-up coords (Y = +0.016 maps to GLB -0.016 Z rear face)
STRAP_ANCHOR_BLENDER = (0.0, 0.016, 0.064)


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


def add_ergonomic_grip(bm: bmesh.types.BMesh, mat_cork: int, mat_cap: int, mat_eva: int) -> None:
    """Build contoured 135 mm cork grip (palm swell, +8 deg forward pommel tilt) + 140 mm EVA choker."""
    # Note: In Blender Z-up -> glTF +Y up, -Y Blender = +Z GLB forward!
    # Profile rings from z = -0.060 (grip base) up to z = +0.090 (rounded downhill pommel cap):
    # (z, rx, ry, y_offset_forward_neg, mat_idx)
    grip_rings = [
        (-0.060, 0.0132, 0.0136, 0.0000, mat_cork),
        (-0.032, 0.0144, 0.0156, -0.0010, mat_cork),
        (0.000,  0.0158, 0.0176, -0.0022, mat_cork),  # Widest palm swell (~33 mm)
        (0.028,  0.0154, 0.0172, -0.0032, mat_cork),
        (0.052,  0.0148, 0.0165, -0.0040, mat_cork),  # Neck under strap cam
        (0.068,  0.0172, 0.0195, -0.0055, mat_cap),   # Pommel flare
        (0.084,  0.0178, 0.0205, -0.0070, mat_cap),   # Pommel crown (~8 deg forward overhang)
        (0.090,  0.0120, 0.0140, -0.0075, mat_cap),   # Domed top
    ]
    n_seg = 12
    rings = []
    for z, rx, ry, y_off, _ in grip_rings:
        ring = []
        for s in range(n_seg):
            ang = (s / float(n_seg)) * math.tau
            ring.append(bm.verts.new(Vector((math.cos(ang) * rx, y_off + math.sin(ang) * ry, z))))
        rings.append(ring)

    for i in range(len(rings) - 1):
        mat_idx = grip_rings[i][4]
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            f = bm.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]))
            f.material_index = mat_idx
    cap_bot = bm.faces.new(list(reversed(rings[0])))
    cap_bot.material_index = mat_cork
    cap_top = bm.faces.new(rings[-1])
    cap_top.material_index = mat_cap

    # Extended matte dark EVA foam climb-choker sleeve (140 mm: -0.060 down to -0.200)
    add_cyl(bm, -0.200, -0.060, 0.0118, 0.0130, 10, mat_eva)


def build_strap_loop(mat_strap: bpy.types.Material, mat_pad: bpy.types.Material, coll) -> bpy.types.Object:
    """Build sculpted bottom-up webbing wrist loop originating at STRAP_ANCHOR_BLENDER."""
    bm = bmesh.new()
    # Closed D-loop centerline curve starting at top-rear anchor (0, +0.016, +0.064),
    # arching rearward (+Y Blender -> -Z GLB), downward to palm-heel cradle (-0.052 Z), and back up into anchor.
    ax, ay, az = STRAP_ANCHOR_BLENDER
    n_steps = 16
    loop_pts = []
    for i in range(n_steps + 1):
        u = i / float(n_steps)
        th = u * math.tau
        # Parametric teardrop loop exiting toward +Y rear and cradling at z ~ -0.045..+0.064
        rear = 0.046 * (1.0 - math.cos(th)) + 0.014 * math.sin(th)
        z_loop = az - 0.062 * (1.0 - math.cos(th))
        # Subtle symmetrical D-loop width; minimal lateral flare keeps ribbon clean and untwisted
        x_flare = 0.004 * math.sin(th)
        loop_pts.append(Vector((ax + x_flare, ay + rear, z_loop)))

    half_w = 0.0105  # 21 mm webbing width
    thick = 0.0022
    rings = []
    for i, p in enumerate(loop_pts):
        p_prev = loop_pts[max(i - 1, 0)]
        p_next = loop_pts[min(i + 1, len(loop_pts) - 1)]
        tang = (p_next - p_prev).normalized()
        side_x = Vector((1.0, 0.0, 0.0))
        norm = side_x.cross(tang).normalized()
        # Keep strap oriented flat against wrist loop ribbon
        v0 = bm.verts.new(p - side_x * half_w + norm * thick)
        v1 = bm.verts.new(p + side_x * half_w + norm * thick)
        v2 = bm.verts.new(p + side_x * half_w - norm * thick)
        v3 = bm.verts.new(p - side_x * half_w - norm * thick)
        rings.append((v0, v1, v2, v3))

    for i in range(len(rings) - 1):
        a0, a1, a2, a3 = rings[i]
        b0, b1, b2, b3 = rings[i + 1]
        is_cradle = (0.30 <= (i / float(n_steps)) <= 0.72)
        m_outer = 0
        m_inner = 1 if is_cradle else 0
        f_out = bm.faces.new((a0, a1, b1, b0))
        f_out.material_index = m_outer
        f_in = bm.faces.new((a2, a3, b3, b2))
        f_in.material_index = m_inner
        f_r = bm.faces.new((a1, a2, b2, b1))
        f_r.material_index = m_outer
        f_l = bm.faces.new((a3, a0, b0, b3))
        f_l.material_index = m_outer

    mesh = bpy.data.meshes.new("Pole_Strap_Loop_Mesh")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat_strap)
    mesh.materials.append(mat_pad)
    obj = bpy.data.objects.new("Pole_Strap_Loop", mesh)
    coll.objects.link(obj)
    return obj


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


def build_pole_v3(mats: list[bpy.types.Material], coll, prefix: str = "") -> dict[str, bpy.types.Object]:
    # 1. Upper Grip (0=EVA/cap, 1=AluOlive, 2=AluDark, 3=FlickLock, 4=Strap, 5=Tip, 6=Stop, 7=Cork, 8=StrapPad)
    bm_u = bmesh.new()
    add_ergonomic_grip(bm_u, mat_cork=7, mat_cap=0, mat_eva=0)
    add_cyl(bm_u, UPPER_BOTTOM_Z, -0.020, 0.0090, 0.0090, 10, 1)  # 18 mm OD upper tube
    add_cyl(bm_u, UPPER_BOTTOM_Z - 0.005, UPPER_BOTTOM_Z + 0.025, 0.0130, 0.0130, 10, 3)  # Flick lock
    # Top-rear strap exit cam wedge housing on grip neck
    add_cyl(bm_u, 0.058, 0.072, 0.008, 0.008, 8, 3)
    upper = create_mesh_obj(f"{prefix}Pole_Upper_Grip", bm_u, mats, coll)

    strap_anchor = bpy.data.objects.new(f"{prefix}Pole_Strap_Anchor", None)
    strap_anchor.empty_display_type = "PLAIN_AXES"
    strap_anchor.empty_display_size = 0.03
    strap_anchor.parent = upper
    strap_anchor.location = STRAP_ANCHOR_BLENDER
    coll.objects.link(strap_anchor)

    strap_loop = build_strap_loop(mats[4], mats[8], coll)
    strap_loop.name = f"{prefix}Pole_Strap_Loop"
    strap_loop.parent = upper

    # 2. Mid Section (exact v2 dims)
    bm_m = bmesh.new()
    add_cyl(bm_m, MID_BOTTOM_LOCAL_Z, MID_TOP_LOCAL_Z, 0.0080, 0.0080, 10, 1)
    add_cyl(bm_m, MID_TOP_LOCAL_Z - 0.130, MID_TOP_LOCAL_Z - 0.115, 0.0082, 0.0082, 10, 6)
    add_cyl(bm_m, MID_BOTTOM_LOCAL_Z - 0.005, MID_BOTTOM_LOCAL_Z + 0.025, 0.0120, 0.0120, 10, 3)
    mid = create_mesh_obj(f"{prefix}Pole_Mid_Section", bm_m, mats, coll)
    mid.parent = upper
    mid.location = (0.0, 0.0, -NOMINAL_MID_EXT)

    # 3. Lower Section (exact v2 dims)
    bm_l = bmesh.new()
    add_cyl(bm_l, LOWER_BASKET_LOCAL_Z + 0.010, LOWER_TOP_LOCAL_Z, 0.0070, 0.0070, 10, 2)
    add_cyl(bm_l, LOWER_TOP_LOCAL_Z - 0.130, LOWER_TOP_LOCAL_Z - 0.115, 0.0072, 0.0072, 10, 6)
    add_cyl(bm_l, LOWER_BASKET_LOCAL_Z - 0.005, LOWER_BASKET_LOCAL_Z + 0.008, 0.028, 0.012, 12, 0)
    add_cyl(bm_l, LOWER_TIP_LOCAL_Z, LOWER_BASKET_LOCAL_Z - 0.005, 0.0020, 0.0068, 8, 5)
    lower = create_mesh_obj(f"{prefix}Pole_Lower_Tip", bm_l, mats, coll)
    lower.parent = mid
    lower.location = (0.0, 0.0, -NOMINAL_LOWER_EXT)

    tip_marker = bpy.data.objects.new(f"{prefix}Pole_Tip_Marker", None)
    tip_marker.empty_display_type = "PLAIN_AXES"
    tip_marker.empty_display_size = 0.05
    tip_marker.parent = lower
    tip_marker.location = (0.0, 0.0, LOWER_TIP_LOCAL_Z)
    coll.objects.link(tip_marker)

    return {
        "upper": upper,
        "strap_anchor": strap_anchor,
        "strap_loop": strap_loop,
        "mid": mid,
        "lower": lower,
        "tip": tip_marker,
    }


def main() -> None:
    clear_scene()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    coll = bpy.data.collections.new("TrekkingPoleV3")
    bpy.context.scene.collection.children.link(coll)

    mats = [
        make_mat("Mat_Pole_EVA_Choker", (0.09, 0.095, 0.10, 1.0), 0.86, 0.0),   # 0
        make_mat("Mat_Pole_Alu_Olive", (0.20, 0.24, 0.19, 1.0), 0.42, 0.78),     # 1
        make_mat("Mat_Pole_Alu_Dark", (0.14, 0.15, 0.16, 1.0), 0.38, 0.82),      # 2
        make_mat("Mat_Pole_FlickLock", (0.62, 0.25, 0.08, 1.0), 0.55, 0.10),     # 3
        make_mat("Mat_Pole_Strap_Web", (0.11, 0.115, 0.125, 1.0), 0.88, 0.0),    # 4
        make_mat("Mat_Pole_CarbideTip", (0.36, 0.37, 0.40, 1.0), 0.24, 0.92),    # 5
        make_mat("Mat_Pole_StopBand", (0.82, 0.24, 0.12, 1.0), 0.55, 0.0),       # 6
        make_mat("Mat_Pole_Cork_Grip", (0.46, 0.34, 0.22, 1.0), 0.88, 0.0),      # 7
        make_mat("Mat_Pole_Strap_Fleece", (0.18, 0.19, 0.20, 1.0), 0.94, 0.0),   # 8
    ]

    parts = build_pole_v3(mats, coll)
    tris_by_part = {
        k: sum(max(len(p.vertices) - 2, 1) for p in parts[k].data.polygons)
        for k in ("upper", "strap_loop", "mid", "lower")
    }

    manifest = {
        "asset": "trekking_pole_v3.glb",
        "coordinate_system": "Y_up_metres_1to1",
        "hierarchy": "Pole_Upper_Grip -> {Pole_Strap_Anchor, Pole_Strap_Loop, Pole_Mid_Section -> Pole_Lower_Tip -> Pole_Tip_Marker}",
        "grip_and_strap": {
            "grip_origin_m": [0.0, 0.0, 0.0],
            "cork_palm_grip_y_range_m": [-0.060, 0.068],
            "eva_choker_sleeve_y_range_m": [-0.200, -0.060],
            "pommel_forward_tilt_deg": 8.0,
            "peak_palm_swell_diameter_mm": 33.4,
            "strap_anchor_marker_local_y_up_m": [0.0, 0.064, -0.016],
            "strap_loop_drop_m": 0.124,
            "strap_webbing_width_mm": 21.0,
        },
        "tube_diameters_mm": {"upper": 18.0, "mid": 16.0, "lower": 14.0},
        "total_triangles": sum(tris_by_part.values()),
        "triangles_by_segment": tris_by_part,
        "dimensions_m": {
            "pommel_above_grip_m": POMMEL_TOP_Z,
            "collapsed_overall_m": 0.67,
            "usable_grip_to_tip_range_m": [0.91, 1.26],
            "usable_overall_range_m": [1.00, 1.35],
            "default_export_grip_to_tip_m": 1.10,
            "default_export_overall_m": 1.19,
        },
        "extension_bounds_m": {
            "Pole_Mid_Section_local_y": [-MAX_MID_EXT, 0.0],
            "Pole_Lower_Tip_local_y": [-MAX_LOWER_EXT, 0.0],
            "default_offsets_y": {"Pole_Mid_Section": -NOMINAL_MID_EXT, "Pole_Lower_Tip": -NOMINAL_LOWER_EXT},
            "min_overlap_at_max_extension_m": {"upper_mid": 0.2, "mid_lower": 0.2},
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
        export_apply=False,
        export_materials="EXPORT",
    )
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_BLEND))

    # Build 2-panel studio verification render:
    # Left 3/4 closeup of grip, pommel, choker & bottom-up strap + Right full 1.19m pole beside 1.75m ScaleRef
    bpy.ops.mesh.primitive_plane_add(size=10.0, location=(0.0, 0.0, 0.0))
    ground = bpy.context.active_object
    ground.data.materials.append(make_mat("Mat_Floor", (0.25, 0.27, 0.22, 1.0), 0.94))

    if SCALE_REF_TERRAIN.is_file():
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(SCALE_REF_TERRAIN))
        for o in set(bpy.data.objects) - before:
            if o.name.startswith("ScaleRef_Hiker"):
                o.location = (0.65, 0.0, 0.0)
                o.rotation_euler = (0.0, 0.0, 0.0)
            else:
                bpy.data.objects.remove(o, do_unlink=True)

    # Canonical pole at x = 0.22 beside 1.75 m ScaleRef; isolated Hero profile at x = -1.25
    parts["upper"].location = (0.22, 0.0, 1.10)
    parts["upper"].rotation_euler = (0.0, 0.0, math.radians(-85.0))
    hero = build_pole_v3(mats, coll, "Hero_")
    hero["upper"].location = (-1.25, 0.0, 1.10)
    hero["upper"].rotation_euler = (0.0, 0.0, math.radians(-90.0))

    sun_data = bpy.data.lights.new("V3_Sun", type="SUN")
    sun_data.energy = 3.2
    sun = bpy.data.objects.new("V3_Sun", sun_data)
    sun.rotation_euler = (math.radians(52.0), math.radians(18.0), math.radians(-30.0))
    coll.objects.link(sun)

    world = bpy.data.worlds.new("V3_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.34, 0.46, 0.64, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    cam_data = bpy.data.cameras.new("V3_Cam")
    cam_data.lens = 42.0
    cam = bpy.data.objects.new("V3_Cam", cam_data)
    coll.objects.link(cam)
    scene = bpy.context.scene
    scene.camera = cam
    valid_engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    for candidate in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        if candidate in valid_engines:
            scene.render.engine = candidate
            break
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = "PNG"

    # Left-side closeup on grip/strap + Right-side full scale view stitched into 2-panel PNG
    import numpy as np
    scene.render.resolution_x = 640
    scene.render.resolution_y = 720

    # Shot 1: Hero Grip + Strap Loop macro in clean side-3/4 profile
    cam.location = Vector((-1.14, -0.44, 1.07))
    cam.rotation_euler = (Vector((-1.21, 0.0, 1.05)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    t1 = OUT_DIR / "_tmp_v3_1.png"
    scene.render.filepath = str(t1)
    bpy.ops.render.render(write_still=True)

    # Shot 2: Full nominal 1.19 m v3 pole beside 1.75 m ScaleRef_Hiker
    cam.location = Vector((0.44, -2.95, 0.96))
    cam.rotation_euler = (Vector((0.44, 0.0, 0.85)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    t2 = OUT_DIR / "_tmp_v3_2.png"
    scene.render.filepath = str(t2)
    bpy.ops.render.render(write_still=True)

    im1 = bpy.data.images.load(str(t1))
    im2 = bpy.data.images.load(str(t2))
    a1 = np.array(im1.pixels[:], dtype=np.float32).reshape(720, 640, 4)
    a2 = np.array(im2.pixels[:], dtype=np.float32).reshape(720, 640, 4)
    div = np.ones((720, 4, 4), dtype=np.float32) * 0.92
    div[:, :, 3] = 1.0
    combined = np.concatenate([a1, div, a2], axis=1)

    out_im = bpy.data.images.new("GripPreview", width=640 * 2 + 4, height=720, alpha=True)
    out_im.pixels.foreach_set(combined.ravel())
    out_im.filepath_raw = str(OUT_PREVIEW)
    out_im.file_format = "PNG"
    out_im.save()

    bpy.data.images.remove(im1)
    bpy.data.images.remove(im2)
    bpy.data.images.remove(out_im)
    t1.unlink(missing_ok=True)
    t2.unlink(missing_ok=True)

    OUT_MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Exported {OUT_GLB} ({manifest['total_triangles']} tris)")


if __name__ == "__main__":
    main()
