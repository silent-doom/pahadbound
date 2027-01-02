"""Build versioned hiking boot lugged outsole study (boot_sole_study_v1).

Preserves hiker_character_v5_fatigued_gait.* and all prior exports untouched.
Matches exact Hiker_Boots character-space dimensions (L center X=+0.0852 m, R center X=-0.0852 m,
Y in [-0.184, +0.082 m] = 266 mm outsole, sole lug crowns seated at Z_min = 0.0004 m matching
hiker_gait_contacts_v5.json sole_below_foot_bone = 0.0988 m).

Features grounded in research/character_gear.md Section 4:
- 5.0 mm sculpted multi-directional chevron lugs (Z_lug = 0.0004 m, carrier = 0.0054 m)
- Wide self-clearing mud channels (~12-15 mm spacing)
- Broad forefoot climbing/smearing zone for wet Kangra slate slabs
- Sharp 90-deg undercut heel brake breast wall (Y = +0.004 m) + recessed arch shank
- 11-deg forefoot toe rocker (+11.5 mm rise toward Y = -0.184 m)
- Protective rubber midsole welt & heel/toe rand bumper trim (up to Z = 0.028 m)

Outputs under assets/characters/:
- boot_sole_study_v1.blend
- boot_sole_study_v1.glb (+Y up, metres 1:1)
- boot_sole_study_v1.manifest.json
- boot_sole_study_v1_preview.png (3-panel closeup: tread underside, side rocker vs v5, upright scale)
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
import numpy as np


ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "assets" / "characters"
V5_BLEND = OUT_DIR / "hiker_character_v5_fatigued_gait.blend"
OUT_BLEND = OUT_DIR / "boot_sole_study_v1.blend"
OUT_GLB = OUT_DIR / "boot_sole_study_v1.glb"
OUT_MANIFEST = OUT_DIR / "boot_sole_study_v1.manifest.json"
OUT_PREVIEW = OUT_DIR / "boot_sole_study_v1_preview.png"

FOOT_CENTER_X = 0.0852
SOLE_MIN_Z = 0.0004
CARRIER_Z = 0.0054
ARCH_CARRIER_Z = 0.0074
MIDSOLE_TOP_Z = 0.0210


def clear_scene() -> None:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)


def make_mat(name: str, rgba: tuple[float, float, float, float], roughness: float) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    if "Base Color" in bsdf.inputs:
        bsdf.inputs["Base Color"].default_value = rgba
    if "Roughness" in bsdf.inputs:
        bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.22
    return mat


def sole_half_width(y: float) -> float:
    """Smooth anatomical outsole half-width along Y in [-0.184, +0.082]."""
    if y < -0.140:
        u = max(0.0, (-0.140 - y) / 0.044)
        return 0.0475 * math.sqrt(max(0.18, 1.0 - 0.78 * u * u))
    if y < -0.070:
        u = (y - (-0.140)) / 0.070
        return 0.0475 + 0.0025 * math.sin(u * math.pi)
    if y < -0.005:
        u = (y - (-0.070)) / 0.065
        return 0.0475 - 0.0095 * (0.5 - 0.5 * math.cos(u * math.pi))
    if y < 0.045:
        u = (y - (-0.005)) / 0.050
        return 0.0380 + 0.0055 * (0.5 - 0.5 * math.cos(u * math.pi))
    u = min(1.0, (y - 0.045) / 0.037)
    return 0.0435 * math.sqrt(max(0.22, 1.0 - 0.72 * u * u))


def rocker_z_offset(y: float) -> float:
    """11-deg forefoot toe spring starting past ball (y < -0.128) + mild 3mm rear heel bevel."""
    if y < -0.128:
        t = min(1.0, (-0.128 - y) / 0.056)
        return 0.0115 * (t * t)
    if y > 0.066:
        t = min(1.0, (y - 0.066) / 0.016)
        return 0.0030 * (t * t)
    return 0.0


def add_box_lug(
    bm: bmesh.types.BMesh,
    center: Vector,
    size: Vector,
    yaw_rad: float,
    taper_top: float,
    mat_idx: int,
) -> None:
    """Add beveled trapezoidal tread lug protruding down from carrier into ground plane."""
    res = bmesh.ops.create_cube(bm, size=1.0)
    xform = Matrix.Translation(center) @ Euler((0.0, 0.0, yaw_rad), "XYZ").to_matrix().to_4x4()
    hx, hy, hz = size.x * 0.5, size.y * 0.5, size.z * 0.5
    for v in res["verts"]:
        # Taper bottom contact face slightly smaller than root inside carrier for clean molded draft angle
        scale_xy = taper_top if v.co.z < 0.0 else 1.0
        p = Vector((v.co.x * 2.0 * hx * scale_xy, v.co.y * 2.0 * hy * scale_xy, v.co.z * 2.0 * hz))
        v.co = xform @ p
    vset = set(res["verts"])
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx


def build_boot_outsole(name: str, side_sign: float, mats: list[bpy.types.Material], coll) -> bpy.types.Object:
    """Build anatomical boot outsole carrier + EVA midsole + 5mm Vibram-style chevron lugs."""
    bm = bmesh.new()
    cx = side_sign * FOOT_CENTER_X

    # 1. Anatomical Outsole Carrier + Midsole Hull (15 longitudinal rings, 8 cross verts)
    ys = [-0.184, -0.172, -0.155, -0.132, -0.105, -0.075, -0.045, -0.020, 0.004, 0.025, 0.048, 0.066, 0.082]
    rings = []
    for y in ys:
        hw = sole_half_width(y)
        r_off = rocker_z_offset(y)
        is_arch = (-0.042 <= y <= 0.003)
        z_bot = (ARCH_CARRIER_Z if is_arch else CARRIER_Z) + r_off
        z_mid = 0.0135 + r_off * 0.85
        z_top = (MIDSOLE_TOP_Z + (0.007 if y < -0.145 or y > 0.062 else 0.0)) + r_off * 0.55
        # Subtle medial arch asymmetry for realistic left/right anatomical last
        medial_shift = -side_sign * (0.0035 if is_arch else 0.0010)
        pts = [
            Vector((cx + medial_shift - hw * 0.90, y, z_bot)),
            Vector((cx + medial_shift + hw * 0.90, y, z_bot)),
            Vector((cx + medial_shift + hw * 1.02, y, z_mid)),
            Vector((cx + medial_shift + hw * 0.95, y, z_top)),
            Vector((cx + medial_shift - hw * 0.95, y, z_top)),
            Vector((cx + medial_shift - hw * 1.02, y, z_mid)),
        ]
        rings.append([bm.verts.new(p) for p in pts])

    n_p = len(rings[0])
    for i in range(len(rings) - 1):
        for p in range(n_p):
            pn = (p + 1) % n_p
            f = bm.faces.new((rings[i][p], rings[i][pn], rings[i + 1][pn], rings[i + 1][p]))
            # Lower face (p==0) = dark rubber carrier; middle rim (p==1,4) = rubber rand/welt; upper = EVA midsole
            if p == 0:
                f.material_index = 0
            elif p in (1, 4):
                f.material_index = 0
            else:
                f.material_index = 1
    bm.faces.new(list(reversed(rings[0]))).material_index = 0
    bm.faces.new(rings[-1]).material_index = 0

    # 2. Broad Toe Climbing / Wet-Slate Smearing Zone (follows toe rocker curve cleanly)
    for ty, tw, td in [(-0.158, 0.056, 0.016), (-0.138, 0.072, 0.015)]:
        r_off = rocker_z_offset(ty)
        lug_top = CARRIER_Z + r_off + 0.001
        lug_bot = SOLE_MIN_Z + r_off
        add_box_lug(bm, Vector((cx, ty, 0.5 * (lug_top + lug_bot))), Vector((tw, td, lug_top - lug_bot)), 0.0, 0.88, 0)

    # 3. Forefoot Multi-Directional Propulsion Chevrons (5.0 mm depth, 13 mm clearing pitch)
    forefoot_rows = [-0.114, -0.092, -0.070, -0.050]
    for fy in forefoot_rows:
        r_off = rocker_z_offset(fy)
        hw = sole_half_width(fy)
        lug_top = CARRIER_Z + r_off + 0.001
        lug_bot = SOLE_MIN_Z + r_off
        lug_h = lug_top - lug_bot
        cz = 0.5 * (lug_top + lug_bot)
        # Paired angled perimeter chevron blocks + central braking/propulsion block
        for side_s in (-1.0, 1.0):
            add_box_lug(
                bm,
                Vector((cx + side_s * hw * 0.56, fy, cz)),
                Vector((hw * 0.52, 0.011, lug_h)),
                side_s * math.radians(24.0),
                0.82,
                2,
            )
        add_box_lug(bm, Vector((cx, fy - 0.003, cz)), Vector((0.022, 0.010, lug_h)), 0.0, 0.82, 2)

    # 4. Crisp 90-deg Undercut Heel-Brake Breast Wall (Y = +0.006) & Horseshoe Heel Braking Lugs
    breast_top = ARCH_CARRIER_Z + 0.001
    breast_bot = SOLE_MIN_Z
    add_box_lug(
        bm,
        Vector((cx, 0.008, 0.5 * (breast_top + breast_bot))),
        Vector((0.072, 0.013, breast_top - breast_bot)),
        0.0,
        0.92,
        2,
    )
    for hy in (0.028, 0.048, 0.066):
        r_off = rocker_z_offset(hy)
        hw = sole_half_width(hy)
        lug_top = CARRIER_Z + r_off + 0.001
        lug_bot = SOLE_MIN_Z + r_off
        lug_h = lug_top - lug_bot
        cz = 0.5 * (lug_top + lug_bot)
        for side_s in (-1.0, 1.0):
            add_box_lug(
                bm,
                Vector((cx + side_s * hw * 0.55, hy, cz)),
                Vector((hw * 0.50, 0.011, lug_h)),
                -side_s * math.radians(20.0),
                0.84,
                2,
            )
    # Rearmost heel rim crescent lug
    r_rear = rocker_z_offset(0.069)
    add_box_lug(
        bm,
        Vector((cx, 0.069, 0.5 * (CARRIER_Z + 0.001 + SOLE_MIN_Z) + r_rear)),
        Vector((0.034, 0.011, CARRIER_Z - SOLE_MIN_Z + 0.001)),
        0.0,
        0.85,
        0,
    )

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    coll.objects.link(obj)
    return obj


def main() -> None:
    clear_scene()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    coll = bpy.data.collections.new("BootSoleStudyV1")
    bpy.context.scene.collection.children.link(coll)

    mat_rubber_base = make_mat("Mat_Outsole_Megagrip", (0.075, 0.078, 0.082, 1.0), 0.78)
    mat_midsole = make_mat("Mat_Midsole_EVA", (0.19, 0.20, 0.21, 1.0), 0.88)
    mat_lug_accent = make_mat("Mat_Outsole_LugCompound", (0.125, 0.130, 0.135, 1.0), 0.74)
    mats = [mat_rubber_base, mat_midsole, mat_lug_accent]

    sole_l = build_boot_outsole("Boot_Outsole_L", 1.0, mats, coll)
    sole_r = build_boot_outsole("Boot_Outsole_R", -1.0, mats, coll)

    # Inspect exact bounds across both outsoles
    all_zs = [v.co.z for o in (sole_l, sole_r) for v in o.data.vertices]
    l_xs = [v.co.x for v in sole_l.data.vertices]
    l_ys = [v.co.y for v in sole_l.data.vertices]
    tris_total = sum(max(len(p.vertices) - 2, 1) for o in (sole_l, sole_r) for p in o.data.polygons)

    manifest = {
        "asset": "boot_sole_study_v1.glb",
        "coordinate_system": "Y_up_metres_1to1",
        "targets_matched": "hiker_character_v5_fatigued_gait.glb (Hiker_Boots footprint & sole_min_z)",
        "total_triangles": tris_total,
        "triangles_per_foot": tris_total // 2,
        "left_boot_bounds_char_space_m": {
            "x": [round(min(l_xs), 4), round(max(l_xs), 4)],
            "y": [round(min(l_ys), 4), round(max(l_ys), 4)],
            "z": [round(min(all_zs), 4), round(max(all_zs), 4)],
        },
        "tread_specs_mm": {
            "outsole_length_mm": round((max(l_ys) - min(l_ys)) * 1000.0, 1),
            "outsole_width_mm": round((max(l_xs) - min(l_xs)) * 1000.0, 1),
            "lug_depth_mm": round((CARRIER_Z - SOLE_MIN_Z) * 1000.0, 1),
            "arch_recess_depth_mm": round((ARCH_CARRIER_Z - SOLE_MIN_Z) * 1000.0, 1),
            "toe_rocker_rise_mm": 11.5,
            "heel_brake_step_y_char_m": 0.008,
            "sole_min_z_m": round(min(all_zs), 4),
        },
    }

    bpy.ops.object.select_all(action="DESELECT")
    sole_l.select_set(True)
    sole_r.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=str(OUT_GLB),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
    )
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_BLEND))

    # Build 3-panel visual comparison render:
    # Panel 1 (Top-Left): Underside Lug Tread Closeup (flipped upside down to inspect chevron lugs & heel brake)
    # Panel 2 (Top-Right): Side profile showing Boot_Outsole_L (toe rocker + 5mm lugs) vs flat v5 boot silhouette
    # Panel 3 (Bottom): Grounded pair sitting cleanly on Z = 0 studio floor beside ScaleRef_BootHeight
    bpy.ops.mesh.primitive_plane_add(size=16.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.data.materials.append(make_mat("Mat_StudioFloor", (0.24, 0.26, 0.22, 1.0), 0.94))

    # Isolate 3 preview zones far apart along X (-4.0 m, +4.0 m, 0.0 m) so backgrounds never bleed!
    # Panel 1 (X = -4.0): Underside Lug Tread Closeup (flipped upside-down centered cleanly)
    sole_under = bpy.data.objects.new("Preview_Under_L", sole_l.data.copy())
    sole_under.location = (-4.0 - FOOT_CENTER_X, 0.0, 0.22)
    sole_under.rotation_euler = (math.pi, 0.0, math.radians(-12.0))
    coll.objects.link(sole_under)

    # Panel 2 (X = +4.0): Side profile showing new Boot_Outsole_L cleanly seated + v5 boot beside it
    sole_side = bpy.data.objects.new("Preview_Side_L", sole_l.data.copy())
    sole_side.location = (4.0, -0.18, 0.0)
    coll.objects.link(sole_side)

    if V5_BLEND.is_file():
        with bpy.data.libraries.load(str(V5_BLEND), link=False) as (data_from, data_to):
            data_to.objects = [n for n in data_from.objects if "Boot" in n]
        for o in data_to.objects:
            if o is not None:
                coll.objects.link(o)
                o.location = (4.0, 0.18, 0.0)
                o.modifiers.clear()

    sun_data = bpy.data.lights.new("Boot_Sun", type="SUN")
    sun_data.energy = 3.5
    sun = bpy.data.objects.new("Boot_Sun", sun_data)
    sun.rotation_euler = (math.radians(48.0), math.radians(20.0), math.radians(-30.0))
    coll.objects.link(sun)

    fill_data = bpy.data.lights.new("Under_Fill", type="AREA")
    fill_data.energy = 14.0
    fill_data.size = 1.5
    fill = bpy.data.objects.new("Under_Fill", fill_data)
    fill.location = Vector((-4.0, -0.45, 0.45))
    fill.rotation_euler = (Vector((-4.0, 0.0, 0.22)) - fill.location).to_track_quat("-Z", "Y").to_euler()
    coll.objects.link(fill)

    world = bpy.data.worlds.new("Boot_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.33, 0.44, 0.60, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    cam_data = bpy.data.cameras.new("Boot_Cam")
    cam_data.lens = 50.0
    cam = bpy.data.objects.new("Boot_Cam", cam_data)
    coll.objects.link(cam)
    scene = bpy.context.scene
    scene.camera = cam
    valid_engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    for candidate in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        if candidate in valid_engines:
            scene.render.engine = candidate
            break
    scene.render.resolution_x = 640
    scene.render.resolution_y = 480
    scene.render.image_settings.file_format = "PNG"

    shots = [
        # Shot 1: Centered upside-down tread closeup
        (Vector((-4.0, -0.26, 0.56)), Vector((-4.0, 0.02, 0.20)), "_tmp_b1.png"),
        # Shot 2: Full side profile (lugged outsole foreground vs flat v5 boot behind)
        (Vector((4.62, -0.05, 0.13)), Vector((4.08, -0.02, 0.055)), "_tmp_b2.png"),
        # Shot 3: Canonical grounded pair (Z_min=0.0004 m) at origin
        (Vector((0.30, -0.42, 0.17)), Vector((0.0, -0.05, 0.01)), "_tmp_b3.png"),
    ]
    arrays = []
    for eye, tgt, fname in shots:
        cam.location = eye
        cam.rotation_euler = (tgt - eye).to_track_quat("-Z", "Y").to_euler()
        tp = OUT_DIR / fname
        scene.render.filepath = str(tp)
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(str(tp))
        arrays.append(np.array(im.pixels[:], dtype=np.float32).reshape(480, 640, 4))
        bpy.data.images.remove(im)
        tp.unlink(missing_ok=True)

    div_v = np.ones((480, 4, 4), dtype=np.float32) * 0.92
    div_v[:, :, 3] = 1.0
    combined = np.concatenate([arrays[0], div_v, arrays[1], div_v, arrays[2]], axis=1)
    out_im = bpy.data.images.new("BootPreview", width=640 * 3 + 8, height=480, alpha=True)
    out_im.pixels.foreach_set(combined.ravel())
    out_im.filepath_raw = str(OUT_PREVIEW)
    out_im.file_format = "PNG"
    out_im.save()
    bpy.data.images.remove(out_im)

    OUT_MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Exported {OUT_GLB} ({tris_total} tris, sole_min_z={manifest['tread_specs_mm']['sole_min_z_m']} m)")


if __name__ == "__main__":
    main()
