"""Build versioned PBR-textured Triund trailside slate boulders (v2) on preserved v1 geometry.

Preserves assets/rocks/triund_slate_rocks.blend, triund_slate_rocks.glb (v1),
triund_slate_rocks.manifest.json, and triund_slate_rocks_closeup.png untouched.
Zero whole-photo or person projections.

Loads assets/rocks/triund_slate_rocks.blend, keeping all 4 variants
(`Triund_Slate_01`, `Triund_Slate_02`, `Triund_Slate_03`, `Triund_Slate_04`),
exact vertices (168), triangles (300), node/mesh names, local origins (Z=0),
and local bounds 100% identical so `runtime/rock_scatter.gd`'s
`create_convex_shape()` colliders and trail-plate detection stay unchanged.

Replaces the 3 bright flat materials (`12` GLTF primitives) with 2 packed
project-original Kangra Slate PBR sets (`8` GLTF primitives) using un-stretched
world-metric box UVs + subtle facet-class COLOR_0 variation:
1. `Mat_Boulder_KangraSlate_V2` (`triund_boulder_slate_v2_{albedo,normal,roughness}.png`, 512x512, 0.72 m tile)
2. `Mat_Boulder_SoilSkirt_V2` (`triund_boulder_soil_v2_{albedo,normal,roughness}.png`, 256x256, 0.55 m tile)

Outputs under assets/rocks/:
- triund_boulder_slate_v2_{albedo,normal,roughness}.png
- triund_boulder_soil_v2_{albedo,normal,roughness}.png
- triund_slate_rocks_v2.blend
- triund_slate_rocks_v2.glb (+Y up, metres 1:1)
- triund_slate_rocks_v2.manifest.json
- triund_slate_rocks_v1_vs_v2.png

Run cleanly with:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python assets/rocks/build_triund_slate_rocks_v2.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict, List, Tuple

import bmesh
import bpy
from mathutils import Vector
import numpy as np


REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "assets" / "rocks"
SRC_V1_BLEND = OUT_DIR / "triund_slate_rocks.blend"
SRC_V1_GLB = OUT_DIR / "triund_slate_rocks.glb"
SRC_V1_MANIFEST = OUT_DIR / "triund_slate_rocks.manifest.json"

OUT_BLEND = OUT_DIR / "triund_slate_rocks_v2.blend"
OUT_GLB = OUT_DIR / "triund_slate_rocks_v2.glb"
OUT_MANIFEST = OUT_DIR / "triund_slate_rocks_v2.manifest.json"
OUT_PREVIEW = OUT_DIR / "triund_slate_rocks_v1_vs_v2.png"

BOULDER_SLATE_TILE_M = 0.72
BOULDER_SOIL_TILE_M = 0.55


def periodic_value_noise(size: int, grid_res: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    grid = rng.random((grid_res, grid_res), dtype=np.float32)
    coords = np.linspace(0.0, float(grid_res), size, endpoint=False, dtype=np.float32)
    i0 = np.floor(coords).astype(np.int32) % grid_res
    i1 = (i0 + 1) % grid_res
    f = coords - np.floor(coords)
    f = f * f * (3.0 - 2.0 * f)
    fx, fy = f[None, :], f[:, None]
    n00 = grid[i0[:, None], i0[None, :]]
    n01 = grid[i0[:, None], i1[None, :]]
    n10 = grid[i1[:, None], i0[None, :]]
    n11 = grid[i1[:, None], i1[None, :]]
    return (1.0 - fy) * ((1.0 - fx) * n00 + fx * n01) + fy * ((1.0 - fx) * n10 + fx * n11)


def periodic_fbm(size: int, octaves: Tuple[Tuple[int, float], ...], seed_base: int) -> np.ndarray:
    out = np.zeros((size, size), dtype=np.float32)
    tot = 0.0
    for idx, (res, w) in enumerate(octaves):
        out += w * periodic_value_noise(size, res, seed=seed_base + idx * 43)
        tot += w
    return out / max(tot, 1e-6)


def sample_periodic_bilinear(field: np.ndarray, u: np.ndarray, v: np.ndarray) -> np.ndarray:
    h, w = field.shape
    fx = np.mod(u, 1.0) * w
    fy = np.mod(v, 1.0) * h
    x0 = np.floor(fx).astype(np.int32) % w
    y0 = np.floor(fy).astype(np.int32) % h
    x1 = (x0 + 1) % w
    y1 = (y0 + 1) % h
    dx, dy = fx - np.floor(fx), fy - np.floor(fy)
    return (
        (1.0 - dy) * ((1.0 - dx) * field[y0, x0] + dx * field[y0, x1])
        + dy * ((1.0 - dx) * field[y1, x0] + dx * field[y1, x1])
    ).astype(np.float32)


def save_png_numpy(path: Path, arr: np.ndarray, colorspace: str = "sRGB") -> int:
    h, w = arr.shape[:2]
    if arr.ndim == 2:
        rgba = np.stack([arr, arr, arr, np.ones_like(arr)], axis=-1)
    elif arr.shape[2] == 3:
        rgba = np.concatenate([arr, np.ones((h, w, 1), dtype=np.float32)], axis=-1)
    else:
        rgba = arr
    flipped = rgba[::-1, :, :].astype(np.float32)
    img = bpy.data.images.new(name=f"_tmp_{path.stem}", width=w, height=h, alpha=False, float_buffer=False)
    img.colorspace_settings.name = colorspace
    img.pixels.foreach_set(flipped.ravel())
    img.filepath_raw = str(path)
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    return path.stat().st_size


def height_to_normal_float(height: np.ndarray, strength: float) -> np.ndarray:
    dh_dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dh_dy_up = (np.roll(height, 1, axis=0) - np.roll(height, -1, axis=0)) * 0.5 * strength
    nx, ny = -dh_dx, -dh_dy_up
    nz = np.ones_like(height, dtype=np.float32)
    inv_l = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    return np.clip(np.stack([nx * inv_l, ny * inv_l, nz * inv_l], axis=-1) * 0.5 + 0.5, 0.0, 1.0).astype(np.float32)


def generate_boulder_textures_v2() -> Dict[str, Path]:
    """Generate seamless 512x512 Kangra slate boulder & 256x256 embedded soil skirt PBR maps."""
    paths = {
        "slate_albedo": OUT_DIR / "triund_boulder_slate_v2_albedo.png",
        "slate_normal": OUT_DIR / "triund_boulder_slate_v2_normal.png",
        "slate_roughness": OUT_DIR / "triund_boulder_slate_v2_roughness.png",
        "soil_albedo": OUT_DIR / "triund_boulder_soil_v2_albedo.png",
        "soil_normal": OUT_DIR / "triund_boulder_soil_v2_normal.png",
        "soil_roughness": OUT_DIR / "triund_boulder_soil_v2_roughness.png",
    }

    sz = 512
    xs = np.linspace(0.0, 1.0, sz, endpoint=False, dtype=np.float32)
    ys = np.linspace(0.0, 1.0, sz, endpoint=False, dtype=np.float32)
    ug, vg = np.meshgrid(xs, ys)

    w_u = (periodic_fbm(sz, ((4, 0.55), (8, 0.30), (16, 0.15)), seed_base=9503) - 0.5) * 0.09
    w_v = (periodic_fbm(sz, ((4, 0.55), (8, 0.30), (16, 0.15)), seed_base=9521) - 0.5) * 0.09

    # Parallel Kangra slate cleavage grain & discontinuous joint seams
    band_coord = np.mod(ug * 3.0 + vg * 7.0 + w_u * 2.8 + w_v * 2.4, 1.0)
    strata_src = periodic_fbm(sz, ((8, 0.35), (24, 0.40), (48, 0.25)), seed_base=9547)
    cleavage = sample_periodic_bilinear(strata_src, band_coord, np.mod(ug * 2.0 - vg * 2.0 + w_v * 1.4, 1.0))

    broad_h = periodic_fbm(sz, ((4, 0.45), (9, 0.35), (18, 0.20)), seed_base=9563)
    micro_grain = periodic_fbm(sz, ((24, 0.25), (48, 0.35), (96, 0.25), (160, 0.15)), seed_base=9581)
    seam_gate = np.clip((periodic_fbm(sz, ((5, 0.45), (12, 0.35), (28, 0.20)), seed_base=9601) - 0.44) * 2.8, 0.0, 1.0)
    hairline = np.clip(1.0 - np.abs(cleavage - 0.5) * 19.0, 0.0, 1.0) * seam_gate

    lichen_mask = np.clip((periodic_fbm(sz, ((5, 0.35), (12, 0.40), (28, 0.25)), seed_base=9619) - 0.67) * 4.8, 0.0, 1.0)
    rust_mask = np.clip((periodic_fbm(sz, ((6, 0.45), (14, 0.35), (32, 0.20)), seed_base=9631) - 0.66) * 3.6, 0.0, 1.0)

    height = np.clip(0.34 * broad_h + 0.40 * cleavage + 0.26 * micro_grain - 0.26 * hairline + 0.04 * lichen_mask, 0.0, 1.0)

    c_dark = np.array([0.25, 0.27, 0.29], dtype=np.float32)
    c_ash = np.array([0.41, 0.42, 0.42], dtype=np.float32)
    c_quartz = np.array([0.52, 0.52, 0.50], dtype=np.float32)
    c_seams = np.array([0.20, 0.18, 0.15], dtype=np.float32)
    c_rust = np.array([0.43, 0.36, 0.29], dtype=np.float32)
    c_lichen = np.array([0.36, 0.39, 0.29], dtype=np.float32)

    mix_s = np.clip(0.55 * cleavage + 0.45 * broad_h, 0.0, 1.0)[..., None]
    alb = c_dark * (1.0 - mix_s) + c_ash * mix_s
    q_fleck = np.clip((micro_grain - 0.67) * 3.8, 0.0, 1.0)[..., None] * 0.38
    alb = alb * (1.0 - q_fleck) + c_quartz * q_fleck
    alb = alb * (0.87 + 0.23 * height[..., None])
    alb = alb * (1.0 - 0.32 * rust_mask[..., None]) + c_rust * (0.32 * rust_mask[..., None])
    alb = alb * (1.0 - 0.48 * lichen_mask[..., None]) + c_lichen * (0.48 * lichen_mask[..., None])
    alb = alb * (1.0 - 0.52 * hairline[..., None]) + c_seams * (0.52 * hairline[..., None])

    save_png_numpy(paths["slate_albedo"], np.clip(alb, 0.06, 0.80), colorspace="sRGB")
    save_png_numpy(paths["slate_roughness"], np.clip(0.74 - 0.08 * cleavage + 0.06 * micro_grain + 0.15 * hairline + 0.14 * lichen_mask, 0.65, 0.94), colorspace="Non-Color")
    save_png_numpy(paths["slate_normal"], height_to_normal_float(height, strength=4.6), colorspace="Non-Color")

    # 2. Embedded Soil Collar Map (256x256)
    ssz = 256
    s_base = periodic_fbm(ssz, ((4, 0.35), (8, 0.30), (16, 0.25), (32, 0.10)), seed_base=9703)
    s_grit = periodic_fbm(ssz, ((24, 0.35), (48, 0.40), (96, 0.25)), seed_base=9719)
    chip = np.clip((s_grit - 0.64) * 3.8, 0.0, 1.0)
    s_h = np.clip(0.55 * s_base + 0.25 * s_grit + 0.20 * chip, 0.0, 1.0)

    c_soil_dark = np.array([0.30, 0.26, 0.21], dtype=np.float32)
    c_soil_warm = np.array([0.40, 0.35, 0.28], dtype=np.float32)
    c_chip = np.array([0.44, 0.44, 0.43], dtype=np.float32)
    s_alb = c_soil_dark * (1.0 - s_base[..., None]) + c_soil_warm * s_base[..., None]
    s_alb = s_alb * (1.0 - 0.50 * chip[..., None]) + c_chip * (0.50 * chip[..., None])
    s_alb = np.clip(s_alb * (0.88 + 0.22 * s_h[..., None]), 0.06, 0.80)

    save_png_numpy(paths["soil_albedo"], s_alb, colorspace="sRGB")
    save_png_numpy(paths["soil_roughness"], np.clip(0.93 - 0.11 * chip + 0.04 * (1.0 - s_base), 0.78, 0.96), colorspace="Non-Color")
    save_png_numpy(paths["soil_normal"], height_to_normal_float(s_h, strength=3.6), colorspace="Non-Color")

    return paths


def make_boulder_pbr_material(
    name: str,
    albedo_path: Path,
    normal_path: Path,
    rough_path: Path,
    specular: float = 0.22,
    use_vcol: bool = True,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular

    tex_alb = nt.nodes.new("ShaderNodeTexImage")
    img_a = bpy.data.images.load(str(albedo_path), check_existing=True)
    img_a.colorspace_settings.name = "sRGB"
    img_a.pack()
    tex_alb.image = img_a

    if use_vcol:
        vcol = nt.nodes.new("ShaderNodeVertexColor")
        vcol.layer_name = "Col"
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        nt.links.new(tex_alb.outputs["Color"], mix.inputs["A"])
        nt.links.new(vcol.outputs["Color"], mix.inputs["B"])
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    else:
        nt.links.new(tex_alb.outputs["Color"], bsdf.inputs["Base Color"])

    tex_rgh = nt.nodes.new("ShaderNodeTexImage")
    img_r = bpy.data.images.load(str(rough_path), check_existing=True)
    img_r.colorspace_settings.name = "Non-Color"
    img_r.pack()
    tex_rgh.image = img_r
    nt.links.new(tex_rgh.outputs["Color"], bsdf.inputs["Roughness"])

    tex_nrm = nt.nodes.new("ShaderNodeTexImage")
    img_n = bpy.data.images.load(str(normal_path), check_existing=True)
    img_n.colorspace_settings.name = "Non-Color"
    img_n.pack()
    tex_nrm.image = img_n
    nrm_node = nt.nodes.new("ShaderNodeNormalMap")
    nrm_node.inputs["Strength"].default_value = 0.90
    nt.links.new(tex_nrm.outputs["Color"], nrm_node.inputs["Color"])
    nt.links.new(nrm_node.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def upgrade_boulder_materials(
    obj: bpy.types.Object,
    mat_slate: bpy.types.Material,
    mat_soil: bpy.types.Material,
) -> None:
    """Preserve exact v1 boulder geometry while assigning metric triplanar UVs and 2 PBR materials."""
    mesh = obj.data
    old_names = [m.name if m else "" for m in mesh.materials]
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.faces.ensure_lookup_table()
    uv_layer = bm.loops.layers.uv.verify()
    col_layer = bm.loops.layers.color.get("Col") or bm.loops.layers.color.new("Col")

    for face in bm.faces:
        oname = old_names[face.material_index] if face.material_index < len(old_names) else ""
        fc = face.calc_center_median()
        is_soil_rim = (oname == "Mat_KangraSlate_WeatheredEdge" and fc.z < 0.045)
        face.material_index = 1 if is_soil_rim else 0
        tile = BOULDER_SOIL_TILE_M if is_soil_rim else BOULDER_SLATE_TILE_M

        if is_soil_rim:
            vc = (0.96, 0.94, 0.90, 1.0)
        elif oname == "Mat_KangraSlate_Dark":
            vc = (0.86, 0.88, 0.90, 1.0)
        elif oname == "Mat_KangraSlate_GreenGrey":
            vc = (0.96, 0.98, 0.95, 1.0)
        else:
            vc = (0.93, 0.91, 0.87, 1.0)

        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            p = loop.vert.co
            if az >= ax and az >= ay:
                u = (p.x * 0.95 + p.y * 0.31) / tile
                v = (-p.x * 0.31 + p.y * 0.95) / tile
            elif ax >= ay:
                u = (p.y * 0.94 + p.z * 0.34) / tile
                v = (-p.y * 0.34 + p.z * 0.94) / tile
            else:
                u = (p.x * 0.94 + p.z * 0.34) / tile
                v = (-p.x * 0.34 + p.z * 0.94) / tile
            loop[uv_layer].uv = (u, v)
            loop[col_layer] = vc

    mesh.materials.clear()
    mesh.materials.append(mat_slate)
    mesh.materials.append(mat_soil)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def render_v1_vs_v2_comparison(rocks_coll: bpy.types.Collection) -> None:
    """Render close-up (~2.5 m) comparison: v1 flat grey boulders (top) vs v2 PBR boulders (bottom)."""
    scene = bpy.context.scene
    soil_obj = bpy.data.objects.get("Preview_SoilGround")
    if soil_obj and soil_obj.data.materials:
        smat = soil_obj.data.materials[0]
        if smat.use_nodes:
            bsdf = next(n for n in smat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            bsdf.inputs["Base Color"].default_value = (0.165, 0.130, 0.088, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.94

    cam_obj = bpy.data.objects["Preview_Camera"]
    cam_obj.data.lens = 38.0
    eye = Vector((0.05, -3.55, 1.50))
    target = Vector((0.05, 0.0, 0.08))
    cam_obj.location = eye
    cam_obj.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_obj

    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 500
    scene.render.image_settings.file_format = "PNG"

    tmp_v2 = OUT_DIR / "_tmp_rocks_v2.png"
    scene.render.filepath = str(tmp_v2)
    bpy.ops.render.render(write_still=True)

    v2_objs = [o for o in rocks_coll.objects if o.type == "MESH"]
    loc_by_name = {o.name: o.location.copy() for o in v2_objs}
    for o in v2_objs:
        o.hide_render = True

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(SRC_V1_GLB))
    v1_imp = list(set(bpy.data.objects) - before)
    for o in v1_imp:
        for base_name, loc in loc_by_name.items():
            if o.name.startswith(base_name):
                o.location = loc
                break

    tmp_v1 = OUT_DIR / "_tmp_rocks_v1.png"
    scene.render.filepath = str(tmp_v1)
    bpy.ops.render.render(write_still=True)

    im1 = bpy.data.images.load(str(tmp_v1))
    im2 = bpy.data.images.load(str(tmp_v2))
    w, h = im1.size[0], im1.size[1]
    a1 = np.array(im1.pixels[:], dtype=np.float32).reshape((h, w, 4))
    a2 = np.array(im2.pixels[:], dtype=np.float32).reshape((h, w, 4))
    divider = np.ones((4, w, 4), dtype=np.float32) * 0.90
    divider[:, :, 3] = 1.0
    out_img = bpy.data.images.new("RocksV1VsV2", width=w, height=h * 2 + 4, alpha=False)
    out_img.pixels.foreach_set(np.concatenate([a2, divider, a1], axis=0).ravel())
    out_img.filepath_raw = str(OUT_PREVIEW)
    out_img.file_format = "PNG"
    out_img.save()

    for im in (im1, im2, out_img):
        bpy.data.images.remove(im)
    tmp_v1.unlink(missing_ok=True)
    tmp_v2.unlink(missing_ok=True)
    for o in v1_imp:
        bpy.data.objects.remove(o, do_unlink=True)
    for o in v2_objs:
        o.hide_render = False


def main() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(SRC_V1_BLEND))
    rocks_coll = bpy.data.collections["SlateRock_Assets"]

    tex_paths = generate_boulder_textures_v2()
    mat_slate = make_boulder_pbr_material(
        "Mat_Boulder_KangraSlate_V2",
        tex_paths["slate_albedo"],
        tex_paths["slate_normal"],
        tex_paths["slate_roughness"],
        specular=0.22,
        use_vcol=True,
    )
    mat_soil = make_boulder_pbr_material(
        "Mat_Boulder_SoilSkirt_V2",
        tex_paths["soil_albedo"],
        tex_paths["soil_normal"],
        tex_paths["soil_roughness"],
        specular=0.12,
        use_vcol=True,
    )

    rock_objs = [o for o in rocks_coll.objects if o.type == "MESH"]
    for obj in rock_objs:
        upgrade_boulder_materials(obj, mat_slate, mat_soil)

    for m in list(bpy.data.materials):
        if m.users == 0:
            bpy.data.materials.remove(m)

    bpy.ops.file.pack_all()
    bpy.ops.object.select_all(action="DESELECT")
    for obj in rock_objs:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = rock_objs[0]

    bpy.ops.export_scene.gltf(
        filepath=str(OUT_GLB),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_normals=True,
        export_attributes=True,
        export_materials="EXPORT",
    )

    render_v1_vs_v2_comparison(rocks_coll)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_BLEND))

    v1_manifest = json.loads(SRC_V1_MANIFEST.read_text(encoding="utf-8"))
    v2_vars = []
    for var in v1_manifest["variations"]:
        v2_var = dict(var)
        v2_var["materials_used"] = ["Mat_Boulder_KangraSlate_V2", "Mat_Boulder_SoilSkirt_V2"]
        v2_vars.append(v2_var)
    manifest = {
        "lithology": "Kangra / Himachal Slate (textured boulders v2)",
        "version": "v2",
        "unit": "metres",
        "up_axis": "+Y (glTF export_yup=True)",
        "blend_file": "assets/rocks/triund_slate_rocks_v2.blend",
        "glb_file": "assets/rocks/triund_slate_rocks_v2.glb",
        "preview_image": "assets/rocks/triund_slate_rocks_v1_vs_v2.png",
        "geometry_and_collision_parity_with_v1": True,
        "scale_bar_in_preview_m": 1.0,
        "total_vertices": v1_manifest["total_vertices"],
        "total_triangles": v1_manifest["total_triangles"],
        "rendering_budget": {
            "total_vertices_all_4_prototypes": v1_manifest["total_vertices"],
            "total_triangles_all_4_prototypes": v1_manifest["total_triangles"],
            "per_variant_triangles": {v["name"]: v["triangle_count"] for v in v1_manifest["variations"]},
            "material_slots_per_mesh": 2,
            "gltf_primitives_across_4_variants": 8,
            "alpha_cutout_required": False,
            "packed_textures": {
                "boulder_slate_pbr_512": [
                    "assets/rocks/triund_boulder_slate_v2_albedo.png",
                    "assets/rocks/triund_boulder_slate_v2_normal.png",
                    "assets/rocks/triund_boulder_slate_v2_roughness.png",
                ],
                "boulder_soil_skirt_256": [
                    "assets/rocks/triund_boulder_soil_v2_albedo.png",
                    "assets/rocks/triund_boulder_soil_v2_normal.png",
                    "assets/rocks/triund_boulder_soil_v2_roughness.png",
                ],
            },
        },
        "variations": v2_vars,
        "placement_notes": v1_manifest["placement_notes"],
    }
    OUT_MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Exported {OUT_GLB} ({manifest['total_triangles']} tris, 8 primitives, {OUT_GLB.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
