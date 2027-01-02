#!/usr/bin/env python3
"""Build the Triund Ridge Approach terrain scene in Blender, save .blend, export GLBs, and render previews.

Can be executed inside Blender (e.g. via blender-mcp execute_blender_code or `blender --background --python`).
Reads assets/terrain/triund_mesh_data.json and assets/terrain/triund_terrain_albedo.png.
"""

import argparse
import json
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector
import numpy as np

TERRAIN_DIR = Path("/Users/faizanchoudhary/Documents/the_trekking_game/assets/terrain")


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build Triund Ridge terrain Blender scene.")
    parser.add_argument("--variant", choices=("v1", "v2", "v3", "v4", "v5", "v6", "v7"), default="v1")
    return parser.parse_args(argv)


def variant_paths(variant: str) -> dict:
    if variant == "v1":
        return {
            "mesh_data": TERRAIN_DIR / "triund_mesh_data.json",
            "albedo": TERRAIN_DIR / "triund_terrain_albedo.png",
            "blend": TERRAIN_DIR / "triund_ridge_terrain.blend",
            "glb_visual": TERRAIN_DIR / "triund_ridge_terrain.glb",
            "glb_collision": TERRAIN_DIR / "triund_ridge_collision.glb",
            "preview_overview": TERRAIN_DIR / "triund_viewport_overview.png",
            "preview_trail": TERRAIN_DIR / "triund_viewport_trail.png",
            "comparison": None,
            "manifest": None,
        }
    if variant == "v2":
        return {
            "mesh_data": TERRAIN_DIR / "triund_mesh_data.json",
            "albedo": TERRAIN_DIR / "triund_terrain_albedo_v2.png",
            "blend": TERRAIN_DIR / "triund_ridge_terrain_v2.blend",
            "glb_visual": TERRAIN_DIR / "triund_ridge_terrain_v2.glb",
            "glb_collision": None,
            "preview_overview": TERRAIN_DIR / "triund_viewport_overview_v2.png",
            "preview_trail": TERRAIN_DIR / "triund_viewport_trail_v2.png",
            "comparison": TERRAIN_DIR / "triund_terrain_albedo_v1_vs_v2.png",
            "manifest": TERRAIN_DIR / "triund_ridge_terrain_v2.manifest.json",
        }
    if variant in ("v4", "v5", "v6", "v7"):
        cmp_name = {
            "v4": "triund_terrain_albedo_v3_vs_v4.png",
            "v5": "triund_terrain_albedo_v4_vs_v5.png",
            "v6": "triund_terrain_albedo_v5_vs_v6.png",
            "v7": "triund_terrain_albedo_v6_vs_v7.png",
        }[variant]
        return {
            "mesh_data": TERRAIN_DIR / "triund_mesh_data_v3.json",
            "albedo": TERRAIN_DIR / f"triund_terrain_albedo_{variant}.png",
            "blend": TERRAIN_DIR / f"triund_ridge_terrain_{variant}.blend",
            "glb_visual": TERRAIN_DIR / f"triund_ridge_terrain_{variant}.glb",
            "glb_collision": None,
            "preview_overview": TERRAIN_DIR / f"triund_viewport_overview_{variant}.png",
            "preview_trail": TERRAIN_DIR / f"triund_viewport_trail_{variant}.png",
            "comparison": TERRAIN_DIR / cmp_name,
            "manifest": TERRAIN_DIR / f"triund_ridge_terrain_{variant}.manifest.json",
        }
    return {
        "mesh_data": TERRAIN_DIR / "triund_mesh_data_v3.json",
        "albedo": TERRAIN_DIR / "triund_terrain_albedo_v3.png",
        "blend": TERRAIN_DIR / "triund_ridge_terrain_v3.blend",
        "glb_visual": TERRAIN_DIR / "triund_ridge_terrain_v3.glb",
        "glb_collision": TERRAIN_DIR / "triund_ridge_collision_v3.glb",
        "preview_overview": TERRAIN_DIR / "triund_viewport_overview_v3.png",
        "preview_trail": TERRAIN_DIR / "triund_viewport_trail_v3.png",
        "comparison": TERRAIN_DIR / "triund_terrain_profile_v1_vs_v3_render.png",
        "manifest": TERRAIN_DIR / "triund_ridge_terrain_v3.manifest.json",
    }


def clear_scene() -> None:
    """Clear existing scene objects and orphan data without resetting Blender addons."""
    scene = bpy.context.scene
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(scene.collection.children):
        scene.collection.children.unlink(col)
    for col in list(bpy.data.collections):
        if col.users == 0:
            bpy.data.collections.remove(col)
    for block_coll in (
        bpy.data.meshes,
        bpy.data.materials,
        bpy.data.curves,
        bpy.data.lights,
        bpy.data.cameras,
        bpy.data.images,
        bpy.data.worlds,
    ):
        for block in list(block_coll):
            if block.users == 0:
                block_coll.remove(block)


def get_or_create_collection(name: str, parent=None):
    if name in bpy.data.collections:
        col = bpy.data.collections[name]
    else:
        col = bpy.data.collections.new(name)
        if parent is None:
            bpy.context.scene.collection.children.link(col)
        else:
            parent.children.link(col)
    return col


def link_only_to_collection(obj, col) -> None:
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def find_node(mat, node_type: str):
    return next(n for n in mat.node_tree.nodes if n.type == node_type)


def build_terrain_material(albedo_path: Path):
    mat = bpy.data.materials.new(name="Mat_Triund_Terrain")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = find_node(mat, "BSDF_PRINCIPLED")

    # Set restrained matte terrain properties
    bsdf.inputs["Roughness"].default_value = 0.92
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.25

    tex_node = nt.nodes.new("ShaderNodeTexImage")
    tex_node.location = (-360, 260)
    img = bpy.data.images.load(str(albedo_path), check_existing=True)
    img.pack()
    tex_node.image = img
    nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])

    # Subtle micro-bump in Blender viewport (glTF ignores procedural bump cleanly)
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-780, -80)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-560, -80)
    noise.inputs["Scale"].default_value = 65.0
    noise.inputs["Detail"].default_value = 4.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-260, -80)
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.04
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def build_rock_material():
    mat = bpy.data.materials.new(name="Mat_Dhauladhar_Rock")
    mat.use_nodes = True
    bsdf = find_node(mat, "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.13, 0.125, 0.12, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.88
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.30
    return mat


def build_centerline_material():
    mat = bpy.data.materials.new(name="Mat_Trail_Centerline")
    mat.use_nodes = True
    bsdf = find_node(mat, "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.48, 0.28, 0.09, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.72
    return mat


def build_scale_ref_material():
    mat = bpy.data.materials.new(name="Mat_ScaleRef_Hiker")
    mat.use_nodes = True
    bsdf = find_node(mat, "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.20, 0.45, 0.68, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.60
    return mat


def create_terrain_mesh(grid: dict, col, mat):
    nx = int(grid["nx"])
    ny = int(grid["ny"])
    xmin = float(grid["x_min"])
    xmax = float(grid["x_max"])
    ymin = float(grid["y_min"])
    ymax = float(grid["y_max"])
    sp = float(grid["spacing_m"])
    z_rows = grid["z"]

    mesh = bpy.data.meshes.new("Triund_Terrain_Mesh")
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    verts = []
    for j in range(ny):
        y = ymin + j * sp
        row_v = []
        z_row = z_rows[j]
        for i in range(nx):
            x = xmin + i * sp
            v = bm.verts.new((x, y, float(z_row[i])))
            row_v.append(v)
        verts.append(row_v)

    bm.verts.ensure_lookup_table()
    span_x = xmax - xmin
    span_y = ymax - ymin

    for j in range(ny - 1):
        for i in range(nx - 1):
            v00 = verts[j][i]
            v10 = verts[j][i + 1]
            v11 = verts[j + 1][i + 1]
            v01 = verts[j + 1][i]
            f = bm.faces.new((v00, v10, v11, v01))
            f.smooth = True
            for loop in f.loops:
                co = loop.vert.co
                u = (co.x - xmin) / span_x
                v_coord = (co.y - ymin) / span_y
                loop[uv_layer].uv = (u, v_coord)

    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new("Triund_Terrain", mesh)
    link_only_to_collection(obj, col)
    obj.data.materials.append(mat)
    return obj


def create_centerline_objects(centerline: list, col, mat):
    # 1. Curve object (inspectable in .blend)
    curve_data = bpy.data.curves.new("Triund_Trail_Centerline_Curve", type="CURVE")
    curve_data.dimensions = "3D"
    spline = curve_data.splines.new("POLY")
    spline.points.add(len(centerline) - 1)
    for idx, pt in enumerate(centerline):
        spline.points[idx].co = (pt["x"], pt["y"], pt["z"] + 0.04, 1.0)
    curve_obj = bpy.data.objects.new("Triund_Trail_Centerline_Curve", curve_data)
    link_only_to_collection(curve_obj, col)

    # 2. Thin ribbon mesh (exportable in visual GLB, sits +0.03m above terrain)
    mesh = bpy.data.meshes.new("Triund_Trail_Centerline_Mesh")
    bm = bmesh.new()
    half_w = 0.09
    left_verts = []
    right_verts = []
    n = len(centerline)
    for i, pt in enumerate(centerline):
        p_prev = centerline[max(0, i - 1)]
        p_next = centerline[min(n - 1, i + 1)]
        tx = p_next["x"] - p_prev["x"]
        ty = p_next["y"] - p_prev["y"]
        tlen = math.hypot(tx, ty) or 1.0
        nx_dir, ny_dir = -ty / tlen, tx / tlen
        z_off = pt["z"] + 0.03
        vl = bm.verts.new((pt["x"] + nx_dir * half_w, pt["y"] + ny_dir * half_w, z_off))
        vr = bm.verts.new((pt["x"] - nx_dir * half_w, pt["y"] - ny_dir * half_w, z_off))
        left_verts.append(vl)
        right_verts.append(vr)

    for i in range(n - 1):
        f = bm.faces.new((left_verts[i], right_verts[i], right_verts[i + 1], left_verts[i + 1]))
        f.smooth = True

    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    ribbon_obj = bpy.data.objects.new("Triund_Trail_Centerline", mesh)
    link_only_to_collection(ribbon_obj, col)
    ribbon_obj.data.materials.append(mat)
    return curve_obj, ribbon_obj


def create_rock(spec: dict, col, mat):
    rng = random.Random(spec["seed"])
    mesh = bpy.data.meshes.new(f"{spec['name']}_Mesh")
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)

    rx, ry, rz = spec["radii"]
    # Give each rock distinct faceted Dhauladhar slate/granite irregularity
    planes = [Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.6, 0.9))).normalized() for _ in range(4)]
    for v in bm.verts:
        p = v.co.copy()
        n = p.normalized()
        disp = 1.0 + 0.16 * math.sin(p.x * 3.1 + spec["seed"]) * math.cos(p.y * 2.7 - spec["seed"])
        disp += rng.uniform(-0.10, 0.10)
        p *= disp
        # Slight planar slate facets
        for pl in planes:
            d = p.dot(pl)
            if d > 0.72:
                p -= pl * (d - 0.72) * 0.55
        p.x *= rx
        p.y *= ry
        p.z *= rz
        v.co = p

    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(spec["name"], mesh)
    link_only_to_collection(obj, col)
    obj.location = tuple(spec["location"])
    obj.rotation_euler = (rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12), spec["yaw_rad"])
    obj.data.materials.append(mat)
    return obj


def create_scale_reference(col, mat):
    """1.75 m tall hiker proxy standing with base at (0, 0, 0)."""
    mesh = bpy.data.meshes.new("ScaleRef_Hiker_175cm_Mesh")
    bm = bmesh.new()
    # Body cylinder 1.45m + head sphere centered at 1.60m (top at 1.75m)
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=16,
        radius1=0.22, radius2=0.19, depth=1.45,
        matrix=Matrix.Translation((0.0, 0.0, 0.725)),
    )
    bmesh.ops.create_uvsphere(
        bm, u_segments=16, v_segments=10, radius=0.12,
        matrix=Matrix.Translation((0.0, 0.0, 1.63)),
    )
    for f in bm.faces:
        f.smooth = True
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new("ScaleRef_Hiker_175cm", mesh)
    link_only_to_collection(obj, col)
    obj.location = (0.0, 0.0, 0.0)
    obj.data.materials.append(mat)
    return obj


def setup_lighting_and_cameras(col):
    # Daylight Sun
    sun_data = bpy.data.lights.new(name="Sun_Dhauladhar", type="SUN")
    sun_data.energy = 3.6
    sun_data.color = (1.0, 0.96, 0.90)
    sun_data.angle = math.radians(1.2)
    sun_obj = bpy.data.objects.new("Sun_Dhauladhar", sun_data)
    link_only_to_collection(sun_obj, col)
    sun_obj.location = (50.0, -50.0, 80.0)
    sun_obj.rotation_euler = (math.radians(46.0), math.radians(14.0), math.radians(-38.0))

    # Restrained daylight sky background
    world = bpy.data.worlds.new("World_Daylight")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.48, 0.62, 0.78, 1.0)
    bg.inputs["Strength"].default_value = 0.65

    def aim_camera(cam_obj, target_pt):
        direction = Vector(target_pt) - cam_obj.location
        cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    # Camera 1: Elevated overview showing entire 342 m segment & slope transitions
    cam1_data = bpy.data.cameras.new("Camera_Overview")
    cam1_data.lens = 28.0
    cam1_data.clip_end = 1000.0
    cam1 = bpy.data.objects.new("Camera_Overview", cam1_data)
    link_only_to_collection(cam1, col)
    cam1.location = (-72.0, -142.0, 128.0)
    aim_camera(cam1, (62.0, -32.0, 18.0))

    # Camera 2: Trail-level third-person check at start looking up switchback
    cam2_data = bpy.data.cameras.new("Camera_Trail_Start")
    cam2_data.lens = 35.0
    cam2_data.clip_end = 500.0
    cam2 = bpy.data.objects.new("Camera_Trail_Start", cam2_data)
    link_only_to_collection(cam2, col)
    cam2.location = (-6.5, -8.5, 4.2)
    aim_camera(cam2, (0.5, 6.0, 1.8))

    bpy.context.scene.camera = cam1
    return cam1, cam2


def export_selected_glb(objects: list, out_path: Path, export_materials: str = "EXPORT") -> None:
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.export_scene.gltf(
        filepath=str(out_path),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_materials=export_materials,
    )


def render_v1_vs_variant_comparison(terrain_obj, mat_var, col_lights, comparison_out: Path, variant: str) -> None:
    """Render side-by-side trail-start camera matching Godot runtime view: v1 (top) vs variant (bottom)."""
    scene = bpy.context.scene
    cam_data = bpy.data.cameras.new("Camera_GameMatch")
    cam_data.lens = 28.0
    cam_data.clip_end = 500.0
    cam_cmp = bpy.data.objects.new("Camera_GameMatch", cam_data)
    link_only_to_collection(cam_cmp, col_lights)
    if variant == "v7":
        # Focused tread & verge close-up directly framing centerline waypoint ~87..105 bend & verges
        cam_data.lens = 38.0
        cam_cmp.location = (104.5, -101.0, 22.8)
        direction = Vector((96.0, -86.0, 18.6)) - cam_cmp.location
    elif variant in ("v5", "v6"):
        # Open upper meadow dome view across waypoint 90 -> 135 ridge slope
        cam_cmp.location = (114.0, -104.0, 26.5)
        direction = Vector((102.0, -76.0, 21.0)) - cam_cmp.location
    else:
        cam_cmp.location = (0.0, -5.2, 2.3)
        direction = Vector((0.0, 12.0, 0.8)) - cam_cmp.location
    cam_cmp.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_cmp
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 440

    tmp_var = TERRAIN_DIR / f"_tmp_render_{variant}.png"
    tmp_v1 = TERRAIN_DIR / "_tmp_render_v1.png"

    scene.render.filepath = str(tmp_var)
    bpy.ops.render.render(write_still=True)

    if variant == "v3":
        # Swap both terrain mesh & albedo to v1 so geometric switchback kink difference is shown honestly
        v1_data = json.loads((TERRAIN_DIR / "triund_mesh_data.json").read_text(encoding="utf-8"))
        mat_v1 = build_terrain_material(TERRAIN_DIR / "triund_terrain_albedo.png")
        v1_obj = create_terrain_mesh(v1_data["grid"], bpy.data.collections["Terrain_Walkable"], mat_v1)
        terrain_obj.hide_render = True
        scene.render.filepath = str(tmp_v1)
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(v1_obj, do_unlink=True)
        terrain_obj.hide_render = False
    else:
        baseline_albedo = {
            "v7": "triund_terrain_albedo_v6.png",
            "v6": "triund_terrain_albedo_v5.png",
            "v5": "triund_terrain_albedo_v4.png",
            "v4": "triund_terrain_albedo_v3.png",
        }.get(variant, "triund_terrain_albedo.png")
        mat_base = build_terrain_material(TERRAIN_DIR / baseline_albedo)
        terrain_obj.data.materials[0] = mat_base
        scene.render.filepath = str(tmp_v1)
        bpy.ops.render.render(write_still=True)
        terrain_obj.data.materials[0] = mat_var

    img_v1 = bpy.data.images.load(str(tmp_v1))
    img_var = bpy.data.images.load(str(tmp_var))
    w, h = img_v1.size[0], img_v1.size[1]
    arr_v1 = np.array(img_v1.pixels[:], dtype=np.float32).reshape((h, w, 4))
    arr_var = np.array(img_var.pixels[:], dtype=np.float32).reshape((h, w, 4))
    divider = np.ones((4, w, 4), dtype=np.float32) * 0.90
    divider[:, :, 3] = 1.0
    combined = np.concatenate([arr_var, divider, arr_v1], axis=0)

    out_img = bpy.data.images.new(name="Terrain_Comparison", width=w, height=h * 2 + 4, alpha=True)
    out_img.pixels[:] = combined.ravel().tolist()
    out_img.filepath_raw = str(comparison_out)
    out_img.file_format = "PNG"
    out_img.save()

    bpy.data.images.remove(img_v1)
    bpy.data.images.remove(img_var)
    bpy.data.images.remove(out_img)
    tmp_v1.unlink(missing_ok=True)
    tmp_var.unlink(missing_ok=True)
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720


def main() -> None:
    args = parse_args()
    paths = variant_paths(args.variant)
    clear_scene()
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    with open(paths["mesh_data"], "r", encoding="utf-8") as f:
        data = json.load(f)

    col_walkable = get_or_create_collection("Terrain_Walkable")
    col_guides = get_or_create_collection("Trail_Guides")
    col_ref = get_or_create_collection("Scale_Reference")
    col_lights = get_or_create_collection("Lighting_Cameras")

    mat_terrain = build_terrain_material(paths["albedo"])
    mat_rock = build_rock_material()
    mat_center = build_centerline_material()
    mat_ref = build_scale_ref_material()

    terrain_obj = create_terrain_mesh(data["grid"], col_walkable, mat_terrain)
    rock_objs = [create_rock(r, col_walkable, mat_rock) for r in data["rocks"]]
    _, ribbon_obj = create_centerline_objects(data["centerline"], col_guides, mat_center)
    scale_obj = create_scale_reference(col_ref, mat_ref)
    cam_overview, cam_trail = setup_lighting_and_cameras(col_lights)

    # Set render engine & preview resolution cleanly
    valid_engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    for candidate in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        if candidate in valid_engines:
            scene.render.engine = candidate
            break
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = "PNG"

    # Save portable .blend
    bpy.ops.wm.save_as_mainfile(filepath=str(paths["blend"]))

    # Export visual GLB (terrain + rocks + centerline ribbon + scale ref)
    export_selected_glb([terrain_obj, *rock_objs, ribbon_obj, scale_obj], paths["glb_visual"], export_materials="EXPORT")

    # Export matching collision GLB when specified (v1 or v3)
    if paths["glb_collision"] is not None:
        export_selected_glb([terrain_obj, *rock_objs], paths["glb_collision"], export_materials="NONE")

    # Render camera previews for verification & handoff
    scene.camera = cam_overview
    scene.render.filepath = str(paths["preview_overview"])
    bpy.ops.render.render(write_still=True)

    scene.camera = cam_trail
    scene.render.filepath = str(paths["preview_trail"])
    bpy.ops.render.render(write_still=True)

    if args.variant in ("v2", "v3", "v4", "v5", "v6", "v7"):
        render_v1_vs_variant_comparison(terrain_obj, mat_terrain, col_lights, paths["comparison"], args.variant)
        manifest = {
            "asset_name": f"Triund Ridge Approach Playable Terrain ({args.variant})",
            "variant": args.variant,
            "mesh_data": str(paths["mesh_data"].relative_to(TERRAIN_DIR.parent.parent)),
            "albedo_texture": str(paths["albedo"].relative_to(TERRAIN_DIR.parent.parent)),
            "blend_file": str(paths["blend"].relative_to(TERRAIN_DIR.parent.parent)),
            "glb_visual_file": str(paths["glb_visual"].relative_to(TERRAIN_DIR.parent.parent)),
            "glb_collision_file": (
                str(paths["glb_collision"].relative_to(TERRAIN_DIR.parent.parent))
                if paths["glb_collision"] is not None
                else "assets/terrain/triund_ridge_collision.glb (unchanged)"
            ),
            "preview_overview": str(paths["preview_overview"].relative_to(TERRAIN_DIR.parent.parent)),
            "preview_trail": str(paths["preview_trail"].relative_to(TERRAIN_DIR.parent.parent)),
            "comparison_image": str(paths["comparison"].relative_to(TERRAIN_DIR.parent.parent)),
            "vertex_count": len(terrain_obj.data.vertices),
            "polygon_count": len(terrain_obj.data.polygons),
        }
        paths["manifest"].write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    # Restore overview camera active
    scene.camera = cam_overview
    bpy.ops.wm.save_as_mainfile(filepath=str(paths["blend"]))

    print(
        f"Built Triund scene ({args.variant}): terrain verts={len(terrain_obj.data.vertices)}, "
        f"polys={len(terrain_obj.data.polygons)}, rocks={len(rock_objs)}, "
        f"blend={paths['blend'].name}, visual_glb={paths['glb_visual'].stat().st_size // 1024}KB"
    )


if __name__ == "__main__":
    main()
