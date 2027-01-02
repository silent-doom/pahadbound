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

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import bpy
from mathutils import Vector
import numpy as np


REPO_ROOT = Path(__file__).resolve().parents[2]
BACKDROP_DIR = REPO_ROOT / "assets" / "backdrop"
ALBEDO_PATH = BACKDROP_DIR / "dhauladhar_backdrop_albedo.png"
ALBEDO_V3_PATH = BACKDROP_DIR / "dhauladhar_backdrop_albedo_v3.png"
NORMAL_V3_PATH = BACKDROP_DIR / "dhauladhar_backdrop_normal_v3.png"
ALBEDO_V4_PATH = BACKDROP_DIR / "dhauladhar_backdrop_albedo_v4.png"
NORMAL_V4_PATH = BACKDROP_DIR / "dhauladhar_backdrop_normal_v4.png"
TERRAIN_DATA_PATH = REPO_ROOT / "assets" / "terrain" / "triund_mesh_data.json"
COMPARISON_PATH = BACKDROP_DIR / "triund_dhauladhar_backdrop_v1_vs_v2.png"
COMPARISON_V3_PATH = BACKDROP_DIR / "triund_dhauladhar_backdrop_v2_vs_v3.png"
COMPARISON_V4_PATH = BACKDROP_DIR / "triund_dhauladhar_backdrop_v3_vs_v4.png"


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build Dhauladhar mountain backdrop in Blender.")
    parser.add_argument(
        "--variant",
        choices=("v1", "v2", "v3", "v4"),
        default="v1",
        help="Backdrop revision: 'v1', 'v2', 'v3', or 'v4' (world-metric forest, crisp rock/snow & 1024px normal).",
    )
    return parser.parse_args(argv)


def variant_paths(variant: str) -> Dict[str, Path]:
    if variant == "v1":
        return {
            "mesh_data": BACKDROP_DIR / "dhauladhar_backdrop_mesh_data.json",
            "blend": BACKDROP_DIR / "triund_dhauladhar_backdrop.blend",
            "glb": BACKDROP_DIR / "triund_dhauladhar_backdrop.glb",
            "manifest": BACKDROP_DIR / "triund_dhauladhar_backdrop.manifest.json",
            "preview": BACKDROP_DIR / "triund_dhauladhar_backdrop_preview.png",
            "albedo": ALBEDO_PATH,
            "normal": None,
        }
    if variant == "v4":
        return {
            "mesh_data": BACKDROP_DIR / "dhauladhar_backdrop_mesh_data_v4.json",
            "blend": BACKDROP_DIR / "triund_dhauladhar_backdrop_v4.blend",
            "glb": BACKDROP_DIR / "triund_dhauladhar_backdrop_v4.glb",
            "manifest": BACKDROP_DIR / "triund_dhauladhar_backdrop_v4.manifest.json",
            "preview": BACKDROP_DIR / "triund_dhauladhar_backdrop_v4_preview.png",
            "albedo": ALBEDO_V4_PATH,
            "normal": NORMAL_V4_PATH,
        }
    if variant == "v3":
        return {
            "mesh_data": BACKDROP_DIR / "dhauladhar_backdrop_mesh_data_v3.json",
            "blend": BACKDROP_DIR / "triund_dhauladhar_backdrop_v3.blend",
            "glb": BACKDROP_DIR / "triund_dhauladhar_backdrop_v3.glb",
            "manifest": BACKDROP_DIR / "triund_dhauladhar_backdrop_v3.manifest.json",
            "preview": BACKDROP_DIR / "triund_dhauladhar_backdrop_v3_preview.png",
            "albedo": ALBEDO_V3_PATH,
            "normal": None,
        }
    return {
        "mesh_data": BACKDROP_DIR / "dhauladhar_backdrop_mesh_data_v2.json",
        "blend": BACKDROP_DIR / "triund_dhauladhar_backdrop_v2.blend",
        "glb": BACKDROP_DIR / "triund_dhauladhar_backdrop_v2.glb",
        "manifest": BACKDROP_DIR / "triund_dhauladhar_backdrop_v2.manifest.json",
        "preview": BACKDROP_DIR / "triund_dhauladhar_backdrop_v2_preview.png",
        "albedo": ALBEDO_PATH,
        "normal": None,
    }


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


def build_backdrop_object(
    mesh_data: Dict[str, object],
    coll: bpy.types.Collection,
    *,
    albedo_path: Path = ALBEDO_PATH,
    normal_path: Path | None = None,
    single_sided: bool = False,
    assert_upward_normals: bool = False,
) -> bpy.types.Object:
    """Create the single Triund_Dhauladhar_Backdrop mesh with UVs and packed albedo."""
    verts = [tuple(v) for v in mesh_data["vertices"]]
    faces = [tuple(f) for f in mesh_data["faces"]]
    uvs = mesh_data["uvs"]

    mesh = bpy.data.meshes.new(name="Triund_Dhauladhar_Backdrop_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()

    up_count = sum(1 for p in mesh.polygons if p.normal.z > 0.0)
    down_count = len(mesh.polygons) - up_count
    if assert_upward_normals and down_count > 0:
        raise RuntimeError(
            f"Backdrop winding check failed: {up_count} upward vs {down_count} downward polygons"
        )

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
    mat.use_backface_culling = single_sided
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.94
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.08

    img = bpy.data.images.load(str(albedo_path), check_existing=True)
    img.pack()
    tex_node = nt.nodes.new(type="ShaderNodeTexImage")
    tex_node.image = img
    tex_node.extension = "CLIP"
    nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])

    if normal_path is not None and normal_path.exists():
        n_img = bpy.data.images.load(str(normal_path), check_existing=True)
        n_img.colorspace_settings.name = "Non-Color"
        n_img.pack()
        n_tex = nt.nodes.new(type="ShaderNodeTexImage")
        n_tex.image = n_img
        n_tex.extension = "CLIP"
        n_map = nt.nodes.new(type="ShaderNodeNormalMap")
        n_map.inputs["Strength"].default_value = 0.85
        nt.links.new(n_tex.outputs["Color"], n_map.inputs["Color"])
        nt.links.new(n_map.outputs["Normal"], bsdf.inputs["Normal"])

    mesh.materials.append(mat)

    obj = bpy.data.objects.new(name="Triund_Dhauladhar_Backdrop", object_data=mesh)
    obj.location = (0.0, 0.0, 0.0)
    coll.objects.link(obj)
    return obj


def build_course_proxy_for_preview(preview_coll: bpy.types.Collection, include_skirt: bool = False) -> None:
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

    if include_skirt:
        # Mirror runtime/terrain_skirt.gd (8 m outward + 24 m downward) for authentic seam comparison
        cx = xmin + 0.5 * (nx - 1) * sp
        cy = ymin + 0.5 * (ny - 1) * sp
        skirt_verts = []
        skirt_faces = []
        boundary_coords = (
            [(xmin + ix * sp, ymin, float(z_grid[0][ix])) for ix in range(0, nx - 1, step)]
            + [(xmin + (nx - 1) * sp, ymin + iy * sp, float(z_grid[iy][nx - 1])) for iy in range(0, ny - 1, step)]
            + [(xmin + ix * sp, ymin + (ny - 1) * sp, float(z_grid[ny - 1][ix])) for ix in range(nx - 1, 0, -step)]
            + [(xmin, ymin + iy * sp, float(z_grid[iy][0])) for iy in range(ny - 1, 0, -step)]
        )
        for bx, by, bz in boundary_coords:
            ox = bx - cx
            oy = by - cy
            ol = math.hypot(ox, oy) or 1.0
            skirt_verts.append((bx, by, bz))
            skirt_verts.append((bx + (ox / ol) * 8.0, by + (oy / ol) * 8.0, bz - 24.0))
        nb = len(boundary_coords)
        for i in range(nb):
            j = (i + 1) % nb
            skirt_faces.append((2 * i, 2 * i + 1, 2 * j + 1, 2 * j))

        smesh = bpy.data.meshes.new(name="Preview_TerrainSkirt_Proxy")
        smesh.from_pydata(skirt_verts, [], skirt_faces)
        smesh.update()
        smat = bpy.data.materials.new(name="Mat_Preview_TerrainSkirt")
        smat.use_nodes = True
        sbsdf = next(n for n in smat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        sbsdf.inputs["Base Color"].default_value = (0.145, 0.130, 0.105, 1.0)
        sbsdf.inputs["Roughness"].default_value = 0.96
        smesh.materials.append(smat)
        sobj = bpy.data.objects.new(name="Preview_TerrainSkirt_Proxy", object_data=smesh)
        preview_coll.objects.link(sobj)


def setup_lighting_and_render_views(preview_coll: bpy.types.Collection, preview_path: Path) -> None:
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
    out_img.filepath_raw = str(preview_path)
    out_img.file_format = "PNG"
    out_img.save()

    bpy.data.images.remove(img_n)
    bpy.data.images.remove(img_s)
    bpy.data.images.remove(out_img)
    tmp_north.unlink(missing_ok=True)
    tmp_south.unlink(missing_ok=True)


def _apply_preview_backface_culling(obj: bpy.types.Object) -> None:
    """Enforce true single-sided backface culling in Blender render (matching Godot CULL_BACK)."""
    mat = obj.data.materials[0]
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    geom = nt.nodes.new(type="ShaderNodeNewGeometry")
    transp = nt.nodes.new(type="ShaderNodeBsdfTransparent")
    mix = nt.nodes.new(type="ShaderNodeMixShader")
    nt.links.new(geom.outputs["Backfacing"], mix.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])


def render_v1_vs_v2_seam_comparison(
    backdrop_coll: bpy.types.Collection,
    backdrop_v2_obj: bpy.types.Object,
) -> None:
    """Render single-sided Godot-parity west-rim seam comparison: v1 (top) vs v2 (bottom)."""
    scene = bpy.context.scene
    cam_obj = bpy.data.objects["Preview_Viewpoint_Cam"]
    # Sample playable patch cleanly using true grid spacing (1.0 m) above the trail near (8, -25)
    tdata = json.loads(TERRAIN_DATA_PATH.read_text(encoding="utf-8"))
    g = tdata["grid"]
    ex, ey = 8.0, -25.0
    ix = int(round((ex - float(g["x_min"])) / float(g["spacing_m"])))
    iy = int(round((ey - float(g["y_min"])) / float(g["spacing_m"])))
    gz = float(g["z"][iy][ix])
    eye = Vector((ex, ey, gz + 12.0))
    # Look WNW across the X=-40 m playable rim toward Kangra valley & distant ridge
    target = Vector((-240.0, 25.0, gz - 42.0))
    cam_obj.location = eye
    cam_obj.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.lens = 24.0
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 440

    tmp_v2 = BACKDROP_DIR / "_tmp_seam_v2.png"
    tmp_v1 = BACKDROP_DIR / "_tmp_seam_v1.png"

    _apply_preview_backface_culling(backdrop_v2_obj)
    scene.render.filepath = str(tmp_v2)
    bpy.ops.render.render(write_still=True)

    # Swap in v1 mesh with single-sided culling enabled to match Godot StandardMaterial3D
    bpy.data.objects.remove(backdrop_v2_obj, do_unlink=True)
    v1_data = json.loads((BACKDROP_DIR / "dhauladhar_backdrop_mesh_data.json").read_text(encoding="utf-8"))
    v1_obj = build_backdrop_object(v1_data, backdrop_coll, single_sided=True, assert_upward_normals=False)
    _apply_preview_backface_culling(v1_obj)
    scene.render.filepath = str(tmp_v1)
    bpy.ops.render.render(write_still=True)

    img_v1 = bpy.data.images.load(str(tmp_v1))
    img_v2 = bpy.data.images.load(str(tmp_v2))
    w, h = img_v1.size[0], img_v1.size[1]
    arr_v1 = np.array(img_v1.pixels[:], dtype=np.float32).reshape((h, w, 4))
    arr_v2 = np.array(img_v2.pixels[:], dtype=np.float32).reshape((h, w, 4))
    divider = np.ones((4, w, 4), dtype=np.float32) * 0.90
    divider[:, :, 3] = 1.0
    # Blender pixel arrays are bottom-up: v2 on bottom, v1 on top
    combined = np.concatenate([arr_v2, divider, arr_v1], axis=0)

    out_img = bpy.data.images.new(name="Seam_V1_vs_V2", width=w, height=h * 2 + 4, alpha=True)
    out_img.pixels[:] = combined.ravel().tolist()
    out_img.filepath_raw = str(COMPARISON_PATH)
    out_img.file_format = "PNG"
    out_img.save()

    bpy.data.images.remove(img_v1)
    bpy.data.images.remove(img_v2)
    bpy.data.images.remove(out_img)
    tmp_v1.unlink(missing_ok=True)
    tmp_v2.unlink(missing_ok=True)


def render_v2_vs_v3_detail_comparison(
    backdrop_coll: bpy.types.Collection,
    backdrop_v3_obj: bpy.types.Object,
    mesh_data: Dict[str, object],
) -> None:
    """Render flank-spur & Dhauladhar crest comparison matching waypoint 40/90 view: v2 (top) vs v3 (bottom)."""
    scene = bpy.context.scene
    cam_obj = bpy.data.objects["Preview_Viewpoint_Cam"]
    # Looking ENE across near/mid flanking spur (~0.5-4 km) toward Dhauladhar wall (waypoint 40/90 vista)
    eye = Vector((88.55, 42.42, 68.0))
    target = Vector((1200.0, 950.0, 210.0))
    cam_obj.location = eye
    cam_obj.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.lens = 24.0
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 440

    tmp_v3 = BACKDROP_DIR / "_tmp_detail_v3.png"
    tmp_v2 = BACKDROP_DIR / "_tmp_detail_v2.png"

    _apply_preview_backface_culling(backdrop_v3_obj)
    scene.render.filepath = str(tmp_v3)
    bpy.ops.render.render(write_still=True)

    bpy.data.objects.remove(backdrop_v3_obj, do_unlink=True)
    v2_mesh_data = json.loads((BACKDROP_DIR / "dhauladhar_backdrop_mesh_data_v2.json").read_text(encoding="utf-8"))
    v2_obj = build_backdrop_object(
        v2_mesh_data,
        backdrop_coll,
        albedo_path=ALBEDO_PATH,
        normal_path=None,
        single_sided=True,
        assert_upward_normals=True,
    )
    _apply_preview_backface_culling(v2_obj)
    scene.render.filepath = str(tmp_v2)
    bpy.ops.render.render(write_still=True)

    img_v2 = bpy.data.images.load(str(tmp_v2))
    img_v3 = bpy.data.images.load(str(tmp_v3))
    w, h = img_v2.size[0], img_v2.size[1]
    arr_v2 = np.array(img_v2.pixels[:], dtype=np.float32).reshape((h, w, 4))
    arr_v3 = np.array(img_v3.pixels[:], dtype=np.float32).reshape((h, w, 4))
    divider = np.ones((4, w, 4), dtype=np.float32) * 0.90
    divider[:, :, 3] = 1.0
    combined = np.concatenate([arr_v3, divider, arr_v2], axis=0)

    out_img = bpy.data.images.new(name="Detail_V2_vs_V3", width=w, height=h * 2 + 4, alpha=True)
    out_img.pixels[:] = combined.ravel().tolist()
    out_img.filepath_raw = str(COMPARISON_V3_PATH)
    out_img.file_format = "PNG"
    out_img.save()

    bpy.data.images.remove(img_v2)
    bpy.data.images.remove(img_v3)
    bpy.data.images.remove(out_img)
    tmp_v2.unlink(missing_ok=True)
    tmp_v3.unlink(missing_ok=True)


def render_v3_vs_v4_detail_comparison(
    backdrop_coll: bpy.types.Collection,
    backdrop_v4_obj: bpy.types.Object,
) -> None:
    """Render 4-viewpoint comparison: NNE Dhauladhar rock/snow wall + SSW gorge flank (v3 top vs v4 bottom)."""
    scene = bpy.context.scene
    cam_obj = bpy.data.objects["Preview_Viewpoint_Cam"]
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 460
    cam_obj.data.lens = 26.0

    # View A (left): NNE high Dhauladhar rock/snow ridges; View B (right): left-gorge near/mid flank matching latest.png
    views = [
        (Vector((88.55, 42.42, 68.0)), Vector((1200.0, 950.0, 210.0))),
        (Vector((45.0, -35.0, 38.0)), Vector((-680.0, 520.0, -140.0))),
    ]

    def _render_pair(prefix: str) -> np.ndarray:
        strips = []
        scene.render.resolution_x = 720
        for idx, (eye, tgt) in enumerate(views):
            cam_obj.location = eye
            cam_obj.rotation_euler = (tgt - eye).to_track_quat("-Z", "Y").to_euler()
            tmp_p = BACKDROP_DIR / f"_tmp_{prefix}_{idx}.png"
            scene.render.filepath = str(tmp_p)
            bpy.ops.render.render(write_still=True)
            im = bpy.data.images.load(str(tmp_p))
            arr = np.array(im.pixels[:], dtype=np.float32).reshape((im.size[1], im.size[0], 4))
            strips.append(arr)
            bpy.data.images.remove(im)
            tmp_p.unlink(missing_ok=True)
        vdiv = np.ones((strips[0].shape[0], 4, 4), dtype=np.float32) * 0.90
        vdiv[:, :, 3] = 1.0
        return np.concatenate([strips[0], vdiv, strips[1]], axis=1)

    _apply_preview_backface_culling(backdrop_v4_obj)
    row_v4 = _render_pair("v4")

    bpy.data.objects.remove(backdrop_v4_obj, do_unlink=True)
    v3_mesh_data = json.loads((BACKDROP_DIR / "dhauladhar_backdrop_mesh_data_v3.json").read_text(encoding="utf-8"))
    v3_obj = build_backdrop_object(
        v3_mesh_data,
        backdrop_coll,
        albedo_path=ALBEDO_V3_PATH,
        normal_path=None,
        single_sided=True,
        assert_upward_normals=True,
    )
    _apply_preview_backface_culling(v3_obj)
    row_v3 = _render_pair("v3")

    hdiv = np.ones((4, row_v4.shape[1], 4), dtype=np.float32) * 0.90
    hdiv[:, :, 3] = 1.0
    combined = np.concatenate([row_v4, hdiv, row_v3], axis=0)
    out_img = bpy.data.images.new(name="Detail_V3_vs_V4", width=combined.shape[1], height=combined.shape[0], alpha=True)
    out_img.pixels[:] = combined.ravel().tolist()
    out_img.filepath_raw = str(COMPARISON_V4_PATH)
    out_img.file_format = "PNG"
    out_img.save()
    bpy.data.images.remove(out_img)


def main() -> None:
    args = parse_args()
    paths = variant_paths(args.variant)
    clear_scene()
    mesh_data = json.loads(paths["mesh_data"].read_text(encoding="utf-8"))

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

    is_single_sided = args.variant in ("v2", "v3", "v4")
    backdrop_obj = build_backdrop_object(
        mesh_data,
        backdrop_coll,
        albedo_path=paths["albedo"],
        normal_path=paths["normal"],
        single_sided=is_single_sided,
        assert_upward_normals=is_single_sided,
    )
    up_normals = sum(1 for p in backdrop_obj.data.polygons if p.normal.z > 0.0)
    down_normals = len(backdrop_obj.data.polygons) - up_normals
    build_course_proxy_for_preview(preview_coll, include_skirt=is_single_sided)

    # Save editable .blend source
    bpy.ops.wm.save_as_mainfile(filepath=str(paths["blend"]))

    # Export ONLY the backdrop mesh (+Y up, metres) to GLB
    bpy.ops.object.select_all(action="DESELECT")
    backdrop_obj.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=str(paths["glb"]),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
    )

    setup_lighting_and_render_views(preview_coll, paths["preview"])
    if args.variant == "v2":
        render_v1_vs_v2_seam_comparison(backdrop_coll, backdrop_obj)
    elif args.variant == "v3":
        render_v2_vs_v3_detail_comparison(backdrop_coll, backdrop_obj, mesh_data)
    elif args.variant == "v4":
        render_v3_vs_v4_detail_comparison(backdrop_coll, backdrop_obj)

    b_min = mesh_data["bounds_blender_z_up_m"]["min"]
    b_max = mesh_data["bounds_blender_z_up_m"]["max"]
    # Convert Blender (X_E, Y_N, Z_Up) -> glTF (X_E, Z_Up, -Y_N)
    gltf_min = [b_min[0], b_min[2], round(-b_max[1], 2)]
    gltf_max = [b_max[0], b_max[2], round(-b_min[1], 2)]

    cutout_note = (
        "Inner collar tucked cleanly beneath playable patch [-40, 160] x [-130, 70]: ring0 at r=95 m (edge-2.2 m), ring1 at r=100 m (edge-0.35 m), blending smoothly into Copernicus DEM by r=440 m."
        if args.variant in ("v2", "v3", "v4")
        else "Strictly outside the 200x200 m playable patch [-40, 160] x [-130, 70] with -3.8 m inner rim dip."
    )
    manifest = {
        "asset_name": f"Triund Distant Dhauladhar & Kangra Valley Backdrop ({args.variant})",
        "variant": args.variant,
        "unit": "metres",
        "scale_metres_per_unit": 1.0,
        "local_origin_alignment": {
            "place_at_world_origin": [0.0, 0.0, 0.0],
            "reference_lat_lon_asl": [32.2622609, 76.3531713, 2795.52],
            "playable_patch_cutout_blender_m": {
                "x_range": [-35.0, 155.0] if args.variant in ("v2", "v3", "v4") else [-44.0, 164.0],
                "y_range": [-125.0, 65.0] if args.variant in ("v2", "v3", "v4") else [-134.0, 74.0],
                "note": cutout_note,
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
            "upward_normal_quads": up_normals,
            "downward_normal_quads": down_normals,
        },
        "rendering_budget": {
            "instance_count": 1,
            "total_triangles": mesh_data["triangle_count"],
            "materials": 1,
            "alpha_cutout_required": False,
            "collision_shapes": 0,
            "albedo_resolution_px": [2048, 2048] if args.variant in ("v3", "v4") else [1024, 1024],
            "normal_resolution_px": [1024, 1024] if args.variant == "v4" else None,
        },
        "materials": [
            {
                "name": "Mat_Dhauladhar_Backdrop",
                "albedo_texture": str(paths["albedo"].relative_to(REPO_ROOT)),
                "normal_texture": str(paths["normal"].relative_to(REPO_ROOT)) if paths["normal"] is not None else None,
                "roughness": 0.94,
                "specular": 0.08,
                "single_sided_backface_culled": args.variant in ("v2", "v3", "v4"),
                "collision": "none (visual backdrop only)",
            }
        ],
        "files": {
            "blend_file": str(paths["blend"].relative_to(REPO_ROOT)),
            "glb_file": str(paths["glb"].relative_to(REPO_ROOT)),
            "albedo_texture": str(paths["albedo"].relative_to(REPO_ROOT)),
            "normal_texture": str(paths["normal"].relative_to(REPO_ROOT)) if paths["normal"] is not None else None,
            "preview_image": str(paths["preview"].relative_to(REPO_ROOT)),
            "comparison_image": (
                str(COMPARISON_V4_PATH.relative_to(REPO_ROOT))
                if args.variant == "v4"
                else (
                    str(COMPARISON_V3_PATH.relative_to(REPO_ROOT))
                    if args.variant == "v3"
                    else (str(COMPARISON_PATH.relative_to(REPO_ROOT)) if args.variant == "v2" else None)
                )
            ),
            "mesh_data": str(paths["mesh_data"].relative_to(REPO_ROOT)),
            "dem_source": "research/data/copernicus_glo30_dhauladhar_backdrop.json",
        },
        "godot_integration_notes": {
            "camera_far_clip_m": "Raise Camera3D.far from default 4000 m to >= 45000 m so 7-25 km peaks render without clipping.",
            "placement": f"Instantiate {paths['glb'].name} at (0, 0, 0) without creating collision shapes.",
            "atmosphere": "Optional exponential distance fog matching Color(0.57, 0.72, 0.88) complements the baked horizon haze.",
        },
    }
    paths["manifest"].write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
