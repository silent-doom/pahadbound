"""Build Triund trailside props, dry-stone retaining walls, cairn, signpost, and log obstacle.

Outputs under assets/props/:
- triund_trail_props.blend
- triund_trail_props.glb (+Y up, metres, packed signpost texture)
- triund_trail_props.manifest.json
- triund_trail_props_closeup.png
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
import numpy as np


ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "assets" / "props"
OUT_BLEND = OUT_DIR / "triund_trail_props.blend"
OUT_GLB = OUT_DIR / "triund_trail_props.glb"
OUT_MANIFEST = OUT_DIR / "triund_trail_props.manifest.json"
OUT_CLOSEUP = OUT_DIR / "triund_trail_props_closeup.png"


def clear_scene() -> None:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)
    for im in list(bpy.data.images):
        bpy.data.images.remove(im)


def set_bsdf_input(bsdf: bpy.types.Node, name: str, val) -> None:
    if name in bsdf.inputs:
        bsdf.inputs[name].default_value = val


def make_matte_material(name: str, rgba: tuple[float, float, float, float], roughness: float) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    set_bsdf_input(bsdf, "Base Color", rgba)
    set_bsdf_input(bsdf, "Roughness", roughness)
    set_bsdf_input(bsdf, "Specular IOR Level", 0.18)
    return mat


# Crisp 5x7 pixel font for painted "TRIUND" + arrow on weathered forest signboard
FONT_5X7 = {
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    ">": ["00100", "00010", "00001", "11111", "00001", "00010", "00100"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
}


def make_signboard_material() -> bpy.types.Material:
    """Create procedural weathered forest-green HPFD signboard texture in numpy and pack it."""
    w, h = 512, 256
    rng = np.random.default_rng(707)
    y_idx, x_idx = np.mgrid[0:h, 0:w]

    # Deep weathered forest-green paint base with subtle vertical timber grain & edge wear
    grain = np.sin(y_idx * 0.25 + np.sin(x_idx * 0.03) * 2.5) * 0.015
    noise = rng.normal(0.0, 0.018, (h, w))
    r = np.clip(0.055 + grain + noise, 0.02, 0.25)
    g = np.clip(0.145 + grain * 1.2 + noise, 0.05, 0.35)
    b = np.clip(0.075 + grain * 0.8 + noise, 0.03, 0.25)

    # Cream painted border trim
    border = (
        ((x_idx >= 14) & (x_idx <= w - 15) & ((y_idx >= 14) & (y_idx <= 20) | (y_idx >= h - 21) & (y_idx <= h - 15)))
        | ((y_idx >= 14) & (y_idx <= h - 15) & ((x_idx >= 14) & (x_idx <= 20) | (x_idx >= w - 21) & (x_idx <= w - 15)))
    )
    wear = rng.random((h, w)) > 0.14
    mask = border & wear
    r[mask], g[mask], b[mask] = 0.78, 0.75, 0.62

    # Draw "TRIUND ->" centered in weathered off-white paint
    text = "TRIUND ->"
    scale_x, scale_y = 8, 12
    total_w = len(text) * (6 * scale_x) - scale_x
    x0 = (w - total_w) // 2
    y0 = (h - 7 * scale_y) // 2
    for ci, ch in enumerate(text):
        glyph = FONT_5X7.get(ch)
        if not glyph:
            continue
        gx = x0 + ci * (6 * scale_x)
        for ry_i, row_str in enumerate(glyph):
            # Image pixels in Blender are bottom-to-top, so flip row order
            img_y0 = h - 1 - (y0 + (ry_i + 1) * scale_y)
            img_y1 = h - 1 - (y0 + ry_i * scale_y)
            for rx_i, bit in enumerate(row_str):
                if bit == "1":
                    px0, px1 = gx + rx_i * scale_x, gx + (rx_i + 1) * scale_x
                    patch_wear = rng.random((img_y1 - img_y0, px1 - px0)) > 0.08
                    sub_r = r[img_y0:img_y1, px0:px1]
                    sub_g = g[img_y0:img_y1, px0:px1]
                    sub_b = b[img_y0:img_y1, px0:px1]
                    sub_r[patch_wear] = 0.84
                    sub_g[patch_wear] = 0.82
                    sub_b[patch_wear] = 0.72

    # Edge wood weathering chips
    edge_dist = np.minimum(np.minimum(x_idx, w - 1 - x_idx), np.minimum(y_idx, h - 1 - y_idx))
    chip = (edge_dist < 10) & (rng.random((h, w)) > 0.45)
    r[chip], g[chip], b[chip] = 0.24, 0.19, 0.14

    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, 0] = r
    rgba[:, :, 1] = g
    rgba[:, :, 2] = b

    img = bpy.data.images.new("HPFD_Triund_Signboard_Tex", width=w, height=h, alpha=False)
    img.pixels.foreach_set(rgba.ravel())
    img.pack()

    mat = bpy.data.materials.new("Mat_Triund_Signboard_Painted")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    set_bsdf_input(bsdf, "Roughness", 0.78)
    set_bsdf_input(bsdf, "Specular IOR Level", 0.22)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def add_faceted_slab(
    bm: bmesh.types.BMesh,
    center: Vector,
    size: Vector,
    rot_euler: Euler,
    mat_idx: int,
    rng: random.Random,
    rough_xy: float = 0.035,
    rough_z: float = 0.014,
) -> None:
    """Append a slightly chamfered, irregular Kangra slate slab into bmesh."""
    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res["verts"]
    # Subdivide vertical edges subtly or keep crisp faceted slab & jitter corners
    xform = Matrix.Translation(center) @ rot_euler.to_matrix().to_4x4()
    hx, hy, hz = size.x * 0.5, size.y * 0.5, size.z * 0.5
    for v in verts:
        p = Vector((
            v.co.x * 2.0 * hx + rng.uniform(-rough_xy, rough_xy),
            v.co.y * 2.0 * hy + rng.uniform(-rough_xy, rough_xy),
            v.co.z * 2.0 * hz + rng.uniform(-rough_z, rough_z),
        ))
        # Slight trapezoidal taper toward top face for natural cleaved rock stability
        if v.co.z > 0.0:
            p.x *= rng.uniform(0.90, 0.98)
            p.y *= rng.uniform(0.90, 0.98)
        v.co = xform @ p
    # Assign material index to faces created from these verts
    vert_set = set(verts)
    for f in bm.faces:
        if all(v in vert_set for v in f.verts):
            f.material_index = mat_idx


def create_mesh_object(name: str, bm: bmesh.types.BMesh, mats: list[bpy.types.Material], coll) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    coll.objects.link(obj)
    return obj


def build_retaining_wall(
    name: str,
    length: float,
    arc_angle: float,
    mats: list[bpy.types.Material],
    seed: int,
    coll,
) -> bpy.types.Object:
    """Build dry-stone Kangra slate retaining wall (straight or curved arc) with -0.22 m footing."""
    rng = random.Random(seed)
    bm = bmesh.new()

    # 5 irregular dry-stacked horizontal courses from Z = -0.22 m (buried) up to ~0.68 m
    course_specs = [
        (-0.22, -0.02, 0.56, 5),
        (-0.03, 0.16, 0.52, 6),
        (0.15, 0.34, 0.49, 6),
        (0.33, 0.51, 0.46, 7),
        (0.50, 0.67, 0.47, 5),  # Coping stones
    ]

    radius = length / max(abs(arc_angle), 1e-4) if abs(arc_angle) > 1e-3 else 0.0
    for c_idx, (z0, z1, depth, count) in enumerate(course_specs):
        seg_len = length / float(count)
        stagger = (0.35 * seg_len) if (c_idx % 2 == 1) else 0.0
        for i in range(count):
            u = ((i + 0.5) / float(count)) - 0.5
            s = u * length + (stagger if i < count - 1 else -0.2 * seg_len) * 0.35
            if abs(arc_angle) > 1e-3:
                ang = s / radius
                cx = radius * math.sin(ang)
                cy = radius * (1.0 - math.cos(ang)) - (radius * (1.0 - math.cos(arc_angle * 0.5)) * 0.5)
                yaw = -ang
            else:
                cx = s
                cy = rng.uniform(-0.025, 0.025)
                yaw = rng.uniform(-0.04, 0.04)

            slab_w = seg_len * rng.uniform(0.92, 1.06)
            slab_d = depth * rng.uniform(0.90, 1.08)
            slab_h = (z1 - z0) * rng.uniform(0.96, 1.06)
            cz = 0.5 * (z0 + z1)
            rot = Euler((rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03), yaw), "XYZ")
            mat_idx = 3 if (c_idx <= 1 and rng.random() < 0.35) else rng.randrange(0, 3)
            add_faceted_slab(bm, Vector((cx, cy, cz)), Vector((slab_w, slab_d, slab_h)), rot, mat_idx, rng, 0.028, 0.012)

    return create_mesh_object(name, bm, mats, coll)


def build_slate_cairn(mats: list[bpy.types.Material], coll) -> bpy.types.Object:
    """Build 7-stone stacked Kangra slate trail cairn with -0.12 m embedded base."""
    rng = random.Random(404)
    bm = bmesh.new()
    layers = [
        (-0.12, 0.06, 0.56, 0.50),
        (0.05, 0.21, 0.48, 0.43),
        (0.20, 0.34, 0.40, 0.37),
        (0.33, 0.46, 0.34, 0.30),
        (0.45, 0.57, 0.27, 0.25),
        (0.56, 0.67, 0.21, 0.19),
        (0.66, 0.77, 0.15, 0.14),
    ]
    ox, oy = 0.0, 0.0
    for idx, (z0, z1, wx, wy) in enumerate(layers):
        ox += rng.uniform(-0.015, 0.015)
        oy += rng.uniform(-0.015, 0.015)
        mat_idx = 3 if idx == 0 else (idx % 3)
        add_faceted_slab(
            bm,
            Vector((ox, oy, 0.5 * (z0 + z1))),
            Vector((wx, wy, z1 - z0)),
            Euler((rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04), rng.uniform(0.0, math.tau)), "XYZ"),
            mat_idx,
            rng,
            0.024,
            0.008,
        )
    return create_mesh_object("Triund_Prop_SlateCairn_01", bm, mats, coll)


def build_trail_signpost(mats: list[bpy.types.Material], sign_mat: bpy.types.Material, coll) -> bpy.types.Object:
    """Build weathered deodar post (-0.35 m buried base) + arrow directional signboard."""
    rng = random.Random(505)
    bm = bmesh.new()
    all_mats = mats + [sign_mat]
    wood_idx = len(mats) - 2  # weathered deodar
    sign_idx = len(mats)      # painted signboard

    # Post from z = -0.35 to z = 1.66, slight bevelled top cap
    add_faceted_slab(bm, Vector((0.0, 0.0, 0.655)), Vector((0.115, 0.115, 2.01)), Euler((0.0, 0.0, 0.0), "XYZ"), wood_idx, rng, 0.004, 0.004)
    # Stone packing collar at ground base
    for k in range(4):
        ang = k * math.pi * 0.5 + 0.35
        add_faceted_slab(
            bm,
            Vector((math.cos(ang) * 0.12, math.sin(ang) * 0.12, 0.02)),
            Vector((0.16, 0.14, 0.12)),
            Euler((0.08, -0.05, ang), "XYZ"),
            k % 3,
            rng,
            0.015,
            0.006,
        )

    # Directional arrow plank mounted proud on the front (-Y) face of the post from z = 1.24 to 1.52
    board_res = bmesh.ops.create_cube(bm, size=1.0)
    b_verts = board_res["verts"]
    uv_layer = bm.loops.layers.uv.verify()
    bx0, bx1 = -0.08, 0.62
    by0, by1 = -0.095, -0.057
    bz0, bz1 = 1.24, 1.52
    for v in b_verts:
        v.co.x = bx1 if v.co.x > 0.0 else bx0
        v.co.y = by1 if v.co.y > 0.0 else by0
        v.co.z = bz1 if v.co.z > 0.0 else bz0
    b_set = set(b_verts)
    for f in bm.faces:
        if all(v in b_set for v in f.verts):
            f.material_index = sign_idx
            for loop in f.loops:
                u = (loop.vert.co.x - bx0) / (bx1 - bx0)
                if f.normal.y > 0.5:
                    u = 1.0 - u
                v_coord = (loop.vert.co.z - bz0) / (bz1 - bz0)
                loop[uv_layer].uv = (min(max(u, 0.01), 0.99), min(max(v_coord, 0.02), 0.98))

    return create_mesh_object("Triund_Prop_TrailSignpost_01", bm, all_mats, coll)


def build_fallen_log(mats: list[bpy.types.Material], coll) -> bpy.types.Object:
    """Build 2.65 m weathered deadfall log obstacle (belly -0.08 m, top ~0.18 m at midspan)."""
    rng = random.Random(606)
    bm = bmesh.new()
    wood_bleached = len(mats) - 2
    wood_heart = len(mats) - 1

    # Tapered 9-ring trunk lying along X from -1.32 to +1.33 m, subtle organic curve
    n_rings = 9
    n_sides = 10
    rings = []
    for i in range(n_rings):
        u = i / float(n_rings - 1)
        x = -1.32 + u * 2.65
        root_flare = 0.035 * max(0.0, 1.0 - u * 4.5)
        radius = 0.135 * (1.0 - 0.38 * u) + root_flare
        cy = 0.07 * math.sin(u * math.pi)
        # Keep underside settled at -0.06 m so exposed top height along midspan sits ~0.17 m!
        cz = radius - 0.055 + 0.018 * math.sin(u * math.pi * 1.5)
        ring = []
        for s in range(n_sides):
            ang = (s / float(n_sides)) * math.tau
            r_jit = radius * (1.0 + 0.07 * math.sin(ang * 3.0 + i))
            ring.append(bm.verts.new(Vector((x, cy + math.cos(ang) * r_jit, cz + math.sin(ang) * r_jit))))
        rings.append(ring)

    for i in range(n_rings - 1):
        for s in range(n_sides):
            sn = (s + 1) % n_sides
            f = bm.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]))
            f.material_index = wood_bleached
    for end_ring, rev in ((rings[0], True), (rings[-1], False)):
        verts = list(reversed(end_ring)) if rev else end_ring
        cap = bm.faces.new(verts)
        cap.material_index = wood_heart

    # Add 2 short broken branch stubs at low realistic angles
    for bx, by, bz, yaw, pitch, blen, brad in [
        (-0.82, 0.06, 0.12, 0.55, 1.15, 0.28, 0.036),
        (0.38, -0.05, 0.10, -0.85, 1.10, 0.24, 0.026),
    ]:
        stub = bmesh.ops.create_cone(
            bm,
            cap_ends=True,
            cap_tris=True,
            segments=7,
            radius1=brad,
            radius2=brad * 0.55,
            depth=blen,
        )
        xform = Matrix.Translation((bx, by, bz)) @ Euler((0.0, pitch, yaw), "XYZ").to_matrix().to_4x4() @ Matrix.Translation((0.0, 0.0, blen * 0.45))
        s_set = set(stub["verts"])
        for v in stub["verts"]:
            v.co = xform @ v.co
        for f in bm.faces:
            if all(v in s_set for v in f.verts):
                f.material_index = wood_bleached

    return create_mesh_object("Triund_Prop_FallenLog_01", bm, mats, coll)


def glb_bounds_from_obj(obj: bpy.types.Object) -> dict:
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    xs = [p.x for p in pts]
    ys = [p.y for p in pts]
    zs = [p.z for p in pts]
    # Note: glTF exports Blender (X, Y, Z) -> (+X, +Z, -Y) (+Y up)
    return {
        "glb_size_m": {
            "x_width": round(max(xs) - min(xs), 3),
            "y_height": round(max(zs) - min(zs), 3),
            "z_depth": round(max(ys) - min(ys), 3),
        },
        "exposed_height_m": round(max(zs), 3),
        "collar_below_ground_m": round(min(zs), 3),
        "triangles": sum(max(len(p.vertices) - 2, 1) for p in obj.data.polygons),
    }


def main() -> None:
    clear_scene()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    prop_coll = bpy.data.collections.new("TriundTrailProps")
    bpy.context.scene.collection.children.link(prop_coll)

    mat_slate_dark = make_matte_material("Mat_Kangra_Slate_Dark", (0.145, 0.148, 0.155, 1.0), 0.90)
    mat_slate_mid = make_matte_material("Mat_Kangra_Slate_Mid", (0.245, 0.248, 0.252, 1.0), 0.88)
    mat_slate_pale = make_matte_material("Mat_Kangra_Slate_Pale", (0.355, 0.345, 0.325, 1.0), 0.86)
    mat_slate_moss = make_matte_material("Mat_Kangra_Slate_MossBase", (0.115, 0.132, 0.098, 1.0), 0.92)
    mat_deodar_old = make_matte_material("Mat_Deodar_Weathered", (0.285, 0.245, 0.195, 1.0), 0.89)
    mat_deodar_heart = make_matte_material("Mat_Deodar_Heartwood", (0.345, 0.260, 0.175, 1.0), 0.84)
    base_mats = [mat_slate_dark, mat_slate_mid, mat_slate_pale, mat_slate_moss, mat_deodar_old, mat_deodar_heart]
    sign_mat = make_signboard_material()

    wall1 = build_retaining_wall("Triund_Prop_RetainingWall_01", 2.40, 0.0, base_mats, 101, prop_coll)
    wall2 = build_retaining_wall("Triund_Prop_RetainingWall_Curved_02", 2.65, math.radians(34.0), base_mats, 202, prop_coll)
    cairn = build_slate_cairn(base_mats, prop_coll)
    signpost = build_trail_signpost(base_mats, sign_mat, prop_coll)
    log = build_fallen_log(base_mats, prop_coll)

    props = [wall1, wall2, cairn, signpost, log]
    manifest = {
        "asset": "triund_trail_props.glb",
        "coordinate_system": "Y_up_metres_1to1",
        "total_triangles": 0,
        "props": {},
    }
    for o in props:
        info = glb_bounds_from_obj(o)
        manifest["props"][o.name] = info
        manifest["total_triangles"] += info["triangles"]

    # Pack images and save clean GLB + .blend with all props at origin (0,0,0)
    bpy.ops.file.pack_all()
    bpy.ops.object.select_all(action="DESELECT")
    for o in props:
        o.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=str(OUT_GLB),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
    )
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_BLEND))

    # Layout temporarily side by side above Z = 0 studio ground plane for visual verification render
    offsets = [(-4.2, 0.0, 0.0), (-1.2, 0.0, 0.0), (1.1, 0.0, 0.0), (2.5, 0.0, 0.0), (4.6, 0.0, 0.0)]
    for o, loc in zip(props, offsets):
        o.location = loc
    bpy.ops.mesh.primitive_plane_add(size=18.0, location=(0.2, 0.0, 0.0))
    ground = bpy.context.active_object
    ground.data.materials.append(make_matte_material("Mat_Verify_Ground", (0.23, 0.25, 0.19, 1.0), 0.95))

    sun_data = bpy.data.lights.new("Prop_Sun", type="SUN")
    sun_data.energy = 3.2
    sun = bpy.data.objects.new("Prop_Sun", sun_data)
    sun.rotation_euler = (math.radians(52.0), math.radians(18.0), math.radians(-30.0))
    prop_coll.objects.link(sun)

    world = bpy.data.worlds.new("Prop_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.34, 0.48, 0.70, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    cam_data = bpy.data.cameras.new("Prop_Cam")
    cam_data.lens = 35.0
    cam = bpy.data.objects.new("Prop_Cam", cam_data)
    prop_coll.objects.link(cam)
    cam.location = Vector((0.3, -9.2, 2.35))
    cam.rotation_euler = (Vector((0.3, 0.0, 0.65)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam

    scene = bpy.context.scene
    valid_engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    for candidate in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        if candidate in valid_engines:
            scene.render.engine = candidate
            break
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 540
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(OUT_CLOSEUP)
    bpy.ops.render.render(write_still=True)

    OUT_MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Exported {OUT_GLB} ({manifest['total_triangles']} tris across {len(props)} props)")


if __name__ == "__main__":
    main()
