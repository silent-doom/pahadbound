#!/usr/bin/env python3
"""Build the Triund Ridge Approach terrain scene in Blender, save .blend, export GLBs, and render previews.

Can be executed inside Blender (e.g. via blender-mcp execute_blender_code or `blender --background --python`).
Reads assets/terrain/triund_mesh_data.json and assets/terrain/triund_terrain_albedo.png.
"""

import json
import math
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

TERRAIN_DIR = Path("/Users/faizanchoudhary/Documents/the_trekking_game/assets/terrain")
MESH_DATA_PATH = TERRAIN_DIR / "triund_mesh_data.json"
ALBEDO_PATH = TERRAIN_DIR / "triund_terrain_albedo.png"
BLEND_OUT = TERRAIN_DIR / "triund_ridge_terrain.blend"
GLB_VISUAL_OUT = TERRAIN_DIR / "triund_ridge_terrain.glb"
GLB_COLLISION_OUT = TERRAIN_DIR / "triund_ridge_collision.glb"
PREVIEW_OVERVIEW_OUT = TERRAIN_DIR / "triund_viewport_overview.png"
PREVIEW_TRAIL_OUT = TERRAIN_DIR / "triund_viewport_trail.png"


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


def main() -> None:
    clear_scene()
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    with open(MESH_DATA_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    col_walkable = get_or_create_collection("Terrain_Walkable")
    col_guides = get_or_create_collection("Trail_Guides")
    col_ref = get_or_create_collection("Scale_Reference")
    col_lights = get_or_create_collection("Lighting_Cameras")

    mat_terrain = build_terrain_material(ALBEDO_PATH)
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
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT))

    # Export visual GLB (terrain + rocks + centerline ribbon + scale ref)
    export_selected_glb([terrain_obj, *rock_objs, ribbon_obj, scale_obj], GLB_VISUAL_OUT, export_materials="EXPORT")

    # Export collision GLB (walkable terrain + grounded rock obstacles only)
    export_selected_glb([terrain_obj, *rock_objs], GLB_COLLISION_OUT, export_materials="NONE")

    # Render camera previews for verification & handoff
    scene.camera = cam_overview
    scene.render.filepath = str(PREVIEW_OVERVIEW_OUT)
    bpy.ops.render.render(write_still=True)

    scene.camera = cam_trail
    scene.render.filepath = str(PREVIEW_TRAIL_OUT)
    bpy.ops.render.render(write_still=True)

    # Restore overview camera active
    scene.camera = cam_overview
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT))

    print(
        f"Built Triund scene: terrain verts={len(terrain_obj.data.vertices)}, "
        f"polys={len(terrain_obj.data.polygons)}, rocks={len(rock_objs)}, "
        f"blend={BLEND_OUT.name}, visual_glb={GLB_VISUAL_OUT.stat().st_size // 1024}KB, "
        f"collision_glb={GLB_COLLISION_OUT.stat().st_size // 1024}KB"
    )


if __name__ == "__main__":
    main()
