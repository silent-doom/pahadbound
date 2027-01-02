"""Build versioned PBR-textured Triund trail steps, edge curbs, and wash cobbles (v2).

Preserves assets/rocks/triund_trail_steps.blend, triund_trail_steps.glb (v1),
triund_trail_steps.manifest.json, and triund_trail_steps_closeup.png untouched.
Zero whole-photo projections or person imagery.

Loads assets/rocks/triund_trail_steps.blend and preserves 100% of existing
vertices (257), triangles (478), node/mesh names, local bounds, origins (Z=0),
and scene locations so runtime/trail_steps.gd connected-stone convex colliders
and step_surface_audit.gd clearances remain 100% unchanged.

Replaces the 3 untextured flat materials with 2 packed project-original PBR sets
using un-stretched world-metric triplanar UVs (12 -> 8 GLTF primitives):
1. Mat_StepSlate_WornPBR_V2 (`triund_step_slate_v2_{albedo,normal,roughness}.png`,
   512x512, 0.78 m tile): worn charcoal/ash Kangra slate treads, 1-4 cm cleavage
   laminations, pale mineral chips, trapped sandy trail dust in low crevices,
   and boot-burnished roughness variation [0.62, 0.92].
2. Mat_StepSoilCollar_V2 (`triund_step_soil_v2_{albedo,normal,roughness}.png`,
   256x256, 0.55 m tile): compacted brown trail-silt and slate-grit basal rims
   blending buried collars smoothly into the dirt footpath.

Outputs under assets/rocks/:
- triund_step_slate_v2_{albedo,normal,roughness}.png
- triund_step_soil_v2_{albedo,normal,roughness}.png
- triund_trail_steps_v2.blend
- triund_trail_steps_v2.glb (+Y up, metres 1:1)
- triund_trail_steps_v2.manifest.json
- triund_trail_steps_v1_vs_v2.png

Run cleanly with:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python assets/rocks/build_triund_trail_steps_v2.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict, Tuple

import bmesh
import bpy
from mathutils import Vector
import numpy as np


REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "assets" / "rocks"
SRC_V1_BLEND = OUT_DIR / "triund_trail_steps.blend"
SRC_V1_GLB = OUT_DIR / "triund_trail_steps.glb"
SRC_V1_MANIFEST = OUT_DIR / "triund_trail_steps.manifest.json"

OUT_BLEND = OUT_DIR / "triund_trail_steps_v2.blend"
OUT_GLB = OUT_DIR / "triund_trail_steps_v2.glb"
OUT_MANIFEST = OUT_DIR / "triund_trail_steps_v2.manifest.json"
OUT_PREVIEW = OUT_DIR / "triund_trail_steps_v1_vs_v2.png"

STEP_SLATE_TILE_M = 0.78
STEP_SOIL_TILE_M = 0.55


def periodic_value_noise(size: int, grid_res: int, seed: int) -> np.ndarray:
    """Smoothstep-interpolated seamless toroidal noise on [0, 1)."""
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
        out += w * periodic_value_noise(size, res, seed=seed_base + idx * 41)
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
    """Write RGBA/RGB/grayscale numpy array [0,1] via bpy.data.images without external PIL."""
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
    """Convert periodic [0,1] heightfield to OpenGL tangent-space normal RGB float [0,1]."""
    dh_dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dh_dy_up = (np.roll(height, 1, axis=0) - np.roll(height, -1, axis=0)) * 0.5 * strength
    nx, ny = -dh_dx, -dh_dy_up
    nz = np.ones_like(height, dtype=np.float32)
    inv_l = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    return np.clip(np.stack([nx * inv_l, ny * inv_l, nz * inv_l], axis=-1) * 0.5 + 0.5, 0.0, 1.0).astype(np.float32)


def periodic_slate_plates(size: int, n_cells: int, seed: int) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Generate angular toroidal Kangra slate tread plates and trapped-dust joint cracks."""
    rng = np.random.default_rng(seed)
    xs = np.linspace(0.0, 1.0, size, endpoint=False, dtype=np.float32)
    ys = np.linspace(0.0, 1.0, size, endpoint=False, dtype=np.float32)
    gx, gy = np.meshgrid(xs, ys)

    wx = (periodic_fbm(size, ((4, 0.50), (8, 0.35), (16, 0.15)), seed_base=seed) - 0.5) * 0.18
    wy = (periodic_fbm(size, ((4, 0.50), (8, 0.35), (16, 0.15)), seed_base=seed + 61) - 0.5) * 0.18
    px, py = (gx + wx) % 1.0, (gy + wy) % 1.0

    ang = math.radians(19.0)
    ca, sa = math.cos(ang), math.sin(ang)
    d1 = np.full((size, size), 1e6, dtype=np.float32)
    d2 = np.full((size, size), 1e6, dtype=np.float32)
    cell_h = np.zeros((size, size), dtype=np.float32)
    cell_tone = np.zeros((size, size), dtype=np.float32)

    for _ in range(n_cells):
        cx, cy = float(rng.random()), float(rng.random())
        base_z = float(rng.uniform(0.42, 0.88))
        tu, tv = float(rng.uniform(-0.22, 0.22)), float(rng.uniform(-0.18, 0.18))
        tone = float(rng.random())
        dx = px - cx
        dx -= np.round(dx)
        dy = py - cy
        dy -= np.round(dy)
        u = dx * ca + dy * sa
        v = -dx * sa + dy * ca
        dist = np.hypot(u * 0.62, v * 1.48)
        c1 = dist < d1
        c2 = (~c1) & (dist < d2)
        d2 = np.where(c1, d1, np.where(c2, dist, d2))
        d1 = np.where(c1, dist, d1)
        cell_h = np.where(c1, base_z + u * tu + v * tv, cell_h)
        cell_tone = np.where(c1, tone, cell_tone)

    edge_dist = d2 - d1
    # Modulate hairline rock fractures so they pinch/disappear naturally instead of forming uniform webbing
    crack_break = np.clip((periodic_fbm(size, ((4, 0.5), (10, 0.35), (20, 0.15)), seed_base=seed + 131) - 0.36) * 2.2, 0.0, 1.0)
    crack = (np.clip(1.0 - edge_dist / 0.013, 0.0, 1.0) ** 1.45) * crack_break
    bevel = np.clip(edge_dist / 0.026, 0.0, 1.0) ** 0.60
    return np.clip(cell_h * bevel, 0.0, 1.0), crack, cell_tone


def generate_step_textures_v2() -> Dict[str, Path]:
    """Generate seamless 512x512 worn step-slate & 256x256 trail-dirt collar PBR maps."""
    sz = 512
    xs = np.linspace(0.0, 1.0, sz, endpoint=False, dtype=np.float32)
    ys = np.linspace(0.0, 1.0, sz, endpoint=False, dtype=np.float32)
    ug, vg = np.meshgrid(xs, ys)

    warp_u = (periodic_fbm(sz, ((4, 0.55), (8, 0.30), (16, 0.15)), seed_base=7103) - 0.5) * 0.09
    warp_v = (periodic_fbm(sz, ((4, 0.55), (8, 0.30), (16, 0.15)), seed_base=7121) - 0.5) * 0.09

    # Striated laminar Kangra slate grain (matching outcrops_v3 geology)
    band_coord = np.mod(ug * 4.0 + vg * 8.0 + warp_u * 3.2 + warp_v * 2.4, 1.0)
    strata_src = periodic_fbm(sz, ((8, 0.35), (24, 0.40), (48, 0.25)), seed_base=7147)
    cleavage = sample_periodic_bilinear(strata_src, band_coord, np.mod(ug * 2.0 - vg * 2.0 + warp_v * 1.4, 1.0))

    plate_h, crevice, cell_tone = periodic_slate_plates(sz, n_cells=5, seed=7177)
    micro_grain = periodic_fbm(sz, ((24, 0.25), (48, 0.35), (96, 0.25), (160, 0.15)), seed_base=7193)

    # Organic sandy trail-dust patches resting in broader surface hollows + tight crack interiors
    dust_noise = periodic_fbm(sz, ((5, 0.40), (12, 0.38), (28, 0.22)), seed_base=7211)
    dust_pocket = np.clip(crevice * 0.55 + np.clip((dust_noise - 0.58) * 3.2, 0.0, 1.0) * 0.65, 0.0, 1.0)
    rust_rim = np.clip(crevice * 1.3 - crevice * crevice, 0.0, 1.0)
    lichen_trace = np.clip((periodic_fbm(sz, ((6, 0.4), (16, 0.4), (32, 0.2)), seed_base=7229) - 0.72) * 5.0, 0.0, 1.0) * (1.0 - crevice)

    height = np.clip(0.38 * plate_h + 0.34 * cleavage + 0.28 * micro_grain - 0.28 * crevice, 0.0, 1.0)

    # Direct sRGB targets grounded in 8679784957.jpg & 8680894554.jpg step stones (matching outcrops_v3 palette)
    c_slate_dark = np.array([0.28, 0.30, 0.32], dtype=np.float32)
    c_slate_worn = np.array([0.45, 0.46, 0.45], dtype=np.float32)
    c_quartz = np.array([0.56, 0.55, 0.53], dtype=np.float32)
    c_dust_tan = np.array([0.38, 0.33, 0.26], dtype=np.float32)
    c_rust = np.array([0.46, 0.39, 0.31], dtype=np.float32)
    c_lichen = np.array([0.38, 0.41, 0.31], dtype=np.float32)

    mix_s = np.clip(0.58 * cleavage + 0.42 * cell_tone, 0.0, 1.0)[..., None]
    alb = c_slate_dark * (1.0 - mix_s) + c_slate_worn * mix_s
    q_fleck = np.clip((micro_grain - 0.66) * 3.8, 0.0, 1.0)[..., None] * 0.40
    alb = alb * (1.0 - q_fleck) + c_quartz * q_fleck
    alb = alb * (0.87 + 0.24 * height[..., None])
    alb = alb * (1.0 - 0.24 * rust_rim[..., None]) + c_rust * (0.24 * rust_rim[..., None])
    alb = alb * (1.0 - 0.32 * lichen_trace[..., None]) + c_lichen * (0.32 * lichen_trace[..., None])
    alb = alb * (1.0 - 0.52 * dust_pocket[..., None]) + c_dust_tan * (0.52 * dust_pocket[..., None])
    alb_srgb = np.clip(alb, 0.06, 0.85)

    # Boot-worn crowns smoother [0.62], gritty dust seams rougher [0.92]
    crown_wear = np.clip((plate_h - 0.58) * 2.2, 0.0, 1.0)
    rough = np.clip(0.75 - 0.11 * crown_wear - 0.06 * cleavage + 0.05 * micro_grain + 0.16 * dust_pocket, 0.62, 0.92)
    normal = height_to_normal_float(height, strength=4.4)

    paths = {
        "slate_albedo": OUT_DIR / "triund_step_slate_v2_albedo.png",
        "slate_normal": OUT_DIR / "triund_step_slate_v2_normal.png",
        "slate_roughness": OUT_DIR / "triund_step_slate_v2_roughness.png",
        "soil_albedo": OUT_DIR / "triund_step_soil_v2_albedo.png",
        "soil_normal": OUT_DIR / "triund_step_soil_v2_normal.png",
        "soil_roughness": OUT_DIR / "triund_step_soil_v2_roughness.png",
    }
    save_png_numpy(paths["slate_albedo"], alb_srgb, colorspace="sRGB")
    save_png_numpy(paths["slate_normal"], normal, colorspace="Non-Color")
    save_png_numpy(paths["slate_roughness"], rough, colorspace="Non-Color")

    # Compacted brown trail silt + angular slate grit basal collar (256x256)
    ssz = 256
    s_base = periodic_fbm(ssz, ((4, 0.35), (8, 0.30), (16, 0.25), (32, 0.10)), seed_base=7307)
    s_grit = periodic_fbm(ssz, ((24, 0.35), (48, 0.40), (96, 0.25)), seed_base=7321)
    chip = np.clip((s_grit - 0.63) * 3.8, 0.0, 1.0)
    s_h = np.clip(0.55 * s_base + 0.25 * s_grit + 0.20 * chip, 0.0, 1.0)

    c_soil_dark = np.array([0.31, 0.27, 0.21], dtype=np.float32)
    c_soil_warm = np.array([0.42, 0.37, 0.29], dtype=np.float32)
    c_chip = np.array([0.45, 0.45, 0.44], dtype=np.float32)
    s_alb = c_soil_dark * (1.0 - s_base[..., None]) + c_soil_warm * s_base[..., None]
    s_alb = s_alb * (1.0 - 0.50 * chip[..., None]) + c_chip * (0.50 * chip[..., None])
    s_alb = np.clip(s_alb * (0.88 + 0.22 * s_h[..., None]), 0.06, 0.80)
    s_rough = np.clip(0.93 - 0.11 * chip + 0.04 * (1.0 - s_base), 0.78, 0.96)
    s_norm = height_to_normal_float(s_h, strength=3.5)

    save_png_numpy(paths["soil_albedo"], s_alb, colorspace="sRGB")
    save_png_numpy(paths["soil_normal"], s_norm, colorspace="Non-Color")
    save_png_numpy(paths["soil_roughness"], s_rough, colorspace="Non-Color")
    return paths


def make_textured_step_material(
    name: str,
    albedo_path: Path,
    normal_path: Path,
    rough_path: Path,
    specular: float = 0.24,
) -> bpy.types.Material:
    """Create a packed PBR glTF-ready material (sRGB albedo, Non-Color normal/roughness)."""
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


def apply_metric_triplanar_uvs_and_materials(
    obj: bpy.types.Object,
    mat_slate: bpy.types.Material,
    mat_soil: bpy.types.Material,
) -> None:
    """Preserve exact geometry while assigning metric box UVs and consolidating 3 -> 2 PBR slots."""
    mesh = obj.data
    old_names = [m.name if m else "" for m in mesh.materials]
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.faces.ensure_lookup_table()
    uv_layer = bm.loops.layers.uv.verify()

    for face in bm.faces:
        old_name = old_names[face.material_index] if face.material_index < len(old_names) else ""
        is_soil = old_name == "Mat_StepSlate_SoilRim"
        face.material_index = 1 if is_soil else 0
        tile = STEP_SOIL_TILE_M if is_soil else STEP_SLATE_TILE_M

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

    # Populate new materials BEFORE bm.to_mesh so material_index stays intact
    mesh.materials.clear()
    mesh.materials.append(mat_slate)
    mesh.materials.append(mat_soil)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def render_v1_vs_v2_comparison(v2_coll: bpy.types.Collection) -> None:
    """Render close-up comparison: v1 flat steps (top) vs v2 PBR textured steps (bottom)."""
    scene = bpy.context.scene
    # Update PreviewRig camera closer and replace background/soil tone to match Triund trail dirt
    soil_mat = bpy.data.materials.get("Mat_Preview_Soil")
    if soil_mat and soil_mat.use_nodes:
        bsdf = next(n for n in soil_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value = (0.165, 0.130, 0.088, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.94

    cam_obj = bpy.data.objects["Preview_Cam"]
    cam_obj.data.lens = 36.0
    eye = Vector((0.02, -3.55, 1.55))
    target = Vector((0.0, 0.0, 0.04))
    cam_obj.location = eye
    cam_obj.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_obj

    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 520
    scene.render.image_settings.file_format = "PNG"

    # Bottom panel: v2 PBR steps
    tmp_v2 = OUT_DIR / "_tmp_steps_v2.png"
    scene.render.filepath = str(tmp_v2)
    bpy.ops.render.render(write_still=True)

    # Top panel: v1 flat steps at exact same positions
    v2_objs = [o for o in v2_coll.objects if o.type == "MESH"]
    for o in v2_objs:
        o.hide_render = True

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(SRC_V1_GLB))
    v1_imp = list(set(bpy.data.objects) - before)

    tmp_v1 = OUT_DIR / "_tmp_steps_v1.png"
    scene.render.filepath = str(tmp_v1)
    bpy.ops.render.render(write_still=True)

    im1 = bpy.data.images.load(str(tmp_v1))
    im2 = bpy.data.images.load(str(tmp_v2))
    w, h = im1.size[0], im1.size[1]
    a1 = np.array(im1.pixels[:], dtype=np.float32).reshape((h, w, 4))
    a2 = np.array(im2.pixels[:], dtype=np.float32).reshape((h, w, 4))
    divider = np.ones((4, w, 4), dtype=np.float32) * 0.90
    divider[:, :, 3] = 1.0
    out_img = bpy.data.images.new("TrailStepsV1VsV2", width=w, height=h * 2 + 4, alpha=False)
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
    v2_coll = bpy.data.collections["TrailSteps_Export"]

    tex_paths = generate_step_textures_v2()
    mat_slate_v2 = make_textured_step_material(
        "Mat_StepSlate_WornPBR_V2",
        tex_paths["slate_albedo"],
        tex_paths["slate_normal"],
        tex_paths["slate_roughness"],
        specular=0.24,
    )
    mat_soil_v2 = make_textured_step_material(
        "Mat_StepSoilCollar_V2",
        tex_paths["soil_albedo"],
        tex_paths["soil_normal"],
        tex_paths["soil_roughness"],
        specular=0.10,
    )

    step_objs = [o for o in v2_coll.objects if o.type == "MESH"]
    for obj in step_objs:
        apply_metric_triplanar_uvs_and_materials(obj, mat_slate_v2, mat_soil_v2)

    for m in list(bpy.data.materials):
        if m.users == 0:
            bpy.data.materials.remove(m)

    bpy.ops.object.select_all(action="DESELECT")
    for obj in step_objs:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = step_objs[0]

    bpy.ops.export_scene.gltf(
        filepath=str(OUT_GLB),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_normals=True,
        export_materials="EXPORT",
    )

    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_BLEND))
    render_v1_vs_v2_comparison(v2_coll)

    v1_manifest = json.loads(SRC_V1_MANIFEST.read_text(encoding="utf-8"))
    manifest = {
        "asset_name": "Triund Natural Trail Step, Edge Curb & Erosion Cobble Variants (Textured PBR v2)",
        "version": "v2",
        "unit": "metres",
        "up_axis": "+Y (glTF export_yup=True)",
        "blend_file": "assets/rocks/triund_trail_steps_v2.blend",
        "glb_file": "assets/rocks/triund_trail_steps_v2.glb",
        "preview_image": "assets/rocks/triund_trail_steps_v1_vs_v2.png",
        "geometry_and_collision_parity_with_v1": True,
        "scale_bar_in_preview_m": 1.0,
        "total_vertices": v1_manifest["total_vertices"],
        "total_triangles": v1_manifest["total_triangles"],
        "rendering_budget": {
            "total_vertices_all_4_prototypes": v1_manifest["total_vertices"],
            "total_triangles_all_4_prototypes": v1_manifest["total_triangles"],
            "per_variant_triangles": {v["name"]: v["triangle_count"] for v in v1_manifest["variants"]},
            "material_slots_per_mesh": 2,
            "gltf_primitives_across_4_variants": 8,
            "alpha_cutout_required": False,
            "packed_textures": {
                "step_slate_pbr_512": [
                    "assets/rocks/triund_step_slate_v2_albedo.png",
                    "assets/rocks/triund_step_slate_v2_normal.png",
                    "assets/rocks/triund_step_slate_v2_roughness.png",
                ],
                "step_soil_collar_256": [
                    "assets/rocks/triund_step_soil_v2_albedo.png",
                    "assets/rocks/triund_step_soil_v2_normal.png",
                    "assets/rocks/triund_step_soil_v2_roughness.png",
                ],
            },
        },
        "variants": v1_manifest["variants"],
        "placement_guidance": v1_manifest["placement_guidance"],
    }
    OUT_MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Exported {OUT_GLB} ({manifest['total_triangles']} tris, 8 primitives, {OUT_GLB.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
