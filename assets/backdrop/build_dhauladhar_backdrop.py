"""Build the distant Dhauladhar mountain backdrop in Blender and export GLB + viewpoint preview.

Produces:
- assets/backdrop/triund_dhauladhar_backdrop.blend
- assets/backdrop/triund_dhauladhar_backdrop.glb (metres, +Y up, strictly outside playable patch)
- assets/backdrop/triund_dhauladhar_backdrop.manifest.json
- assets/backdrop/triund_dhauladhar_backdrop_preview.png (split NNE Dhauladhar Wall & SSW Kangra view from course)

Run cleanly with:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python assets/backdrop/build_dhauladhar_backdrop.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict, List, Tuple

import bpy
from mathutils import Vector
import numpy as np


REPO_ROOT = Path(__file__).resolve().parents[2]
BACKDROP_DIR = REPO_ROOT / "assets" / "backdrop"
MESH_DATA_PATH = BACKDROP_DIR / "dhauladhar_backdrop_mesh_data.json"
ALBEDO_PATH = BACKDROP_DIR / "dhauladhar_backdrop_albedo.png"
TERRAIN_DATA_PATH = REPO_ROOT / "assets" / "terrain" / "triund_mesh_data.json"

BLEND_PATH = BACKDROP_DIR / "triund_dhauladhar_backdrop.blend"
GLB_PATH = BACKDROP_DIR / "triund_dhauladhar_backdrop.glb"
MANIFEST_PATH = BACKDROP_DIR / "triund_dhauladhar_backdrop.manifest.json"
PREVIEW_PATH = BACKDROP_DIR / "triund_dhauladhar_backdrop_preview.png"


def clear_scene() -> None:
    """Clear default objects and orphan datablocks for deterministic builds."""
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)

    for coll_blocks in (
        bpy.data.meshes,
        bpy.data.materials,
        bpy.data.cameras,
        bpy.data.lights,
        bpy.data.images,
    ):
        for block in list(coll_blocks):
            if block.users == 0:
                coll_blocks.remove(block)

    for coll in list(bpy.data.collections):
        if coll.users == 0:
            bpy.data.collections.remove(coll)


def build_backdrop_object(mesh_data: Dict[str, object], coll: bpy.types.Collection) -> bpy.types.Object:
    """Create the single Triund_Dhauladhar_Backdrop mesh with UVs and packed albedo."""
    verts = [tuple(v) for v in mesh_data["vertices"]]
    faces = [tuple(f) for f in mesh_data["faces"]]
    uvs = mesh_data["uvs"]

    mesh = bpy.data.meshes.new(name="Triund_Dhauladhar_Backdrop_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()

    # Smooth-shade terrain facets for clean distant silhouettes
    for poly in mesh.polygons:
        poly.use_smooth = True

    uv_layer = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        for loop_idx in poly.loop_indices:
            v_idx = mesh.loops[loop_idx].vertex_index
            uv_layer.data[loop_idx].uv = tuple(uvs[v_idx])

    mat = bpy.data.materials.new(name="Mat_Dhauladhar_Backdrop")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.94
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.08

    img = bpy.data.images.load(str(ALBEDO_PATH), check_existing=True)
    img.pack()
    tex_node = nt.nodes.new(type="ShaderNodeTexImage")
    tex_node.image = img
    tex_node.extension = "CLIP"
    nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])

    mesh.materials.append(mat)

    obj = bpy.data.objects.new(name="Triund_Dhauladhar_Backdrop", object_data=mesh)
    obj.location = (0.0, 0.0, 0.0)
    coll.objects.link(obj)
    return obj


def build_course_proxy_for_preview(preview_coll: bpy.types.Collection) -> None:
    """Create a light local proxy of the 200x200 m playable patch ONLY inside PreviewRig."""
    tdata = json.loads(TERRAIN_DATA_PATH.read_text(encoding="utf-8"))
    g = tdata["grid"]
    nx, ny = int(g["nx"]), int(g["ny"])
    xmin, ymin, sp = float(g["x_min"]), float(g["y_min"]), float(g["spacing_m"])
    z_grid = g["z"]

    # Subsample 4x (51x51) strictly for lightweight viewpoint context in preview render
    step = 4
    verts = []
    idx_map: Dict[Tuple[int, int], int] = {}
    for iy in range(0, ny, step):
        for ix in range(0, nx, step):
            idx_map[(ix, iy)] = len(verts)
            verts.append((xmin + ix * sp, ymin + iy * sp, float(z_grid[iy][ix])))

    faces = []
    for iy in range(0, ny - step, step):
        for ix in range(0, nx - step, step):
            faces.append((
                idx_map[(ix, iy)],
                idx_map[(ix + step, iy)],
                idx_map[(ix + step, iy + step)],
                idx_map[(ix, iy + step)],
            ))

    mesh = bpy.data.meshes.new(name="Preview_PlayablePatch_Proxy")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    for p in mesh.polygons:
        p.use_smooth = True

    mat = bpy.data.materials.new(name="Mat_Preview_PatchProxy")
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.145, 0.165, 0.088, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.90
    mesh.materials.append(mat)

    obj = bpy.data.objects.new(name="Preview_PlayablePatch_Proxy", object_data=mesh)
    preview_coll.objects.link(obj)


def setup_lighting_and_render_views(preview_coll: bpy.types.Collection) -> None:
    """Render both NNE Dhauladhar Wall & SSW Kangra Valley views from the Triund ridge course."""
    sun_data = bpy.data.lights.new(name="Preview_Sun", type="SUN")
    sun_data.energy = 3.2
    sun_data.angle = math.radians(2.0)
    sun_obj = bpy.data.objects.new(name="Preview_Sun", object_data=sun_data)
    sun_obj.rotation_euler = (math.radians(52.0), math.radians(15.0), math.radians(-35.0))
    preview_coll.objects.link(sun_obj)

    world = bpy.data.worlds.new(name="Preview_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    # Match Godot Color(0.57, 0.72, 0.88) sRGB -> linear approx
    bg.inputs["Color"].default_value = (0.29, 0.48, 0.75, 1.0)
    bg.inputs["Strength"].default_value = 0.95

    cam_data = bpy.data.cameras.new(name="Preview_Viewpoint_Cam")
    cam_data.lens = 22.0
    cam_data.clip_start = 0.5
    cam_data.clip_end = 45000.0
    cam_obj = bpy.data.objects.new(name="Preview_Viewpoint_Cam", object_data=cam_data)
    preview_coll.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    scene = bpy.context.scene
    valid_engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    for candidate in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        if candidate in valid_engines:
            scene.render.engine = candidate
            break

    scene.render.resolution_x = 1280
    scene.render.resolution_y = 400
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    if scene.render.engine == "CYCLES":
        scene.cycles.samples = 16

    # Viewpoint above the upper Triund trail end (X=88.55, Y=42.42, Z=45.75 + ~18 m ridge overview)
    tmp_north = BACKDROP_DIR / "_tmp_view_north.png"
    tmp_south = BACKDROP_DIR / "_tmp_view_south.png"

    # Shot 1: Looking North-Northeast (~35 deg az) toward the Dhauladhar crest & snow wall with sky margin
    eye_n = Vector((88.55, 42.42, 72.0))
    cam_obj.location = eye_n
    dir_n = Vector((88.55 + 6800.0, 42.42 + 9500.0, 1850.0)) - eye_n
    cam_obj.rotation_euler = dir_n.to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(tmp_north)
    bpy.ops.render.render(write_still=True)

    # Shot 2: Looking South-Southwest (~212 deg az) across the playable patch down into Kangra Valley
    eye_s = Vector((88.55, 42.42, 56.0))
    cam_obj.location = eye_s
    dir_s = Vector((-4500.0, -7500.0, -850.0)) - eye_s
    cam_obj.rotation_euler = dir_s.to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(tmp_south)
    bpy.ops.render.render(write_still=True)

    # Stack both half-height strips cleanly using Blender's bundled numpy + bpy.data.images (no PIL needed inside Blender)
    img_n = bpy.data.images.load(str(tmp_north))
    img_s = bpy.data.images.load(str(tmp_south))
    w, h = img_n.size[0], img_n.size[1]
    arr_n = np.array(img_n.pixels[:], dtype=np.float32).reshape((h, w, 4))
    arr_s = np.array(img_s.pixels[:], dtype=np.float32).reshape((h, w, 4))
    # White 4px divider between NNE (top) and SSW (bottom); Blender pixels are bottom-up!
    divider = np.ones((4, w, 4), dtype=np.float32) * 0.85
    divider[:, :, 3] = 1.0
    combined = np.concatenate([arr_s, divider, arr_n], axis=0)

    out_img = bpy.data.images.new(name="Combined_Preview", width=w, height=h * 2 + 4, alpha=True)
    out_img.pixels[:] = combined.ravel().tolist()
    out_img.filepath_raw = str(PREVIEW_PATH)
    out_img.file_format = "PNG"
    out_img.save()

    bpy.data.images.remove(img_n)
    bpy.data.images.remove(img_s)
    bpy.data.images.remove(out_img)
    tmp_north.unlink(missing_ok=True)
    tmp_south.unlink(missing_ok=True)


def main() -> None:
    clear_scene()
    mesh_data = json.loads(MESH_DATA_PATH.read_text(encoding="utf-8"))

    backdrop_coll = bpy.data.collections.new("Backdrop_Export")
    bpy.context.scene.collection.children.link(backdrop_coll)
    preview_coll = bpy.data.collections.new("PreviewRig")
    bpy.context.scene.collection.children.link(preview_coll)

    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0
    # Ensure viewport clipping supports distant ridges cleanly when opened interactively in Blender
    for area in bpy.context.screen.areas if bpy.context.screen else []:
        for space in area.spaces:
            if space.type == "VIEW_3D":
                space.clip_end = 50000.0

    backdrop_obj = build_backdrop_object(mesh_data, backdrop_coll)
    build_course_proxy_for_preview(preview_coll)

    # Save editable .blend source
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))

    # Export ONLY the backdrop mesh (+Y up, metres) to GLB
    bpy.ops.object.select_all(action="DESELECT")
    backdrop_obj.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=str(GLB_PATH),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
    )

    setup_lighting_and_render_views(preview_coll)

    b_min = mesh_data["bounds_blender_z_up_m"]["min"]
    b_max = mesh_data["bounds_blender_z_up_m"]["max"]
    # Convert Blender (X_E, Y_N, Z_Up) -> glTF (X_E, Z_Up, -Y_N)
    gltf_min = [b_min[0], b_min[2], round(-b_max[1], 2)]
    gltf_max = [b_max[0], b_max[2], round(-b_min[1], 2)]

    manifest = {
        "asset_name": "Triund Distant Dhauladhar & Kangra Valley Backdrop",
        "unit": "metres",
        "scale_metres_per_unit": 1.0,
        "local_origin_alignment": {
            "place_at_world_origin": [0.0, 0.0, 0.0],
            "reference_lat_lon_asl": [32.2622609, 76.3531713, 2795.52],
            "playable_patch_cutout_blender_m": {
                "x_range": [-44.0, 164.0],
                "y_range": [-134.0, 74.0],
                "note": "Strictly outside the 200x200 m playable patch [-40, 160] x [-130, 70] with -3.8 m inner rim dip.",
            },
        },
        "bounds_blender_z_up_m": {"min": b_min, "max": b_max},
        "bounds_gltf_y_up_m": {"min": gltf_min, "max": gltf_max},
        "mesh_stats": {
            "object_name": "Triund_Dhauladhar_Backdrop",
            "vertex_count": mesh_data["vertex_count"],
            "quad_count": mesh_data["quad_count"],
            "triangle_count": mesh_data["triangle_count"],
            "n_rad": mesh_data["n_rad"],
            "n_ang": mesh_data["n_ang"],
        },
        "materials": [
            {
                "name": "Mat_Dhauladhar_Backdrop",
                "albedo_texture": str(ALBEDO_PATH.relative_to(REPO_ROOT)),
                "roughness": 0.94,
                "specular": 0.08,
                "collision": "none (visual backdrop only)",
            }
        ],
        "files": {
            "blend_file": str(BLEND_PATH.relative_to(REPO_ROOT)),
            "glb_file": str(GLB_PATH.relative_to(REPO_ROOT)),
            "albedo_texture": str(ALBEDO_PATH.relative_to(REPO_ROOT)),
            "preview_image": str(PREVIEW_PATH.relative_to(REPO_ROOT)),
            "mesh_data": str(MESH_DATA_PATH.relative_to(REPO_ROOT)),
            "dem_source": "research/data/copernicus_glo30_dhauladhar_backdrop.json",
        },
        "godot_integration_notes": {
            "camera_far_clip_m": "Raise Camera3D.far from default 4000 m to >= 45000 m so 7-25 km peaks render without clipping.",
            "placement": "Instantiate triund_dhauladhar_backdrop.glb at (0, 0, 0) without creating collision shapes.",
            "atmosphere": "Optional exponential distance fog matching Color(0.57, 0.72, 0.88) complements the baked horizon haze.",
        },
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
