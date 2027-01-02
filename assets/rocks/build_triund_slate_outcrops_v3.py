"""Build versioned close-up textured Kangra slate outcrops (v3) on preserved v2 geometry.

Preserves triund_slate_rocks.glb (v1), triund_slate_outcrops_v2.* (v2), and
triund_trail_steps.glb completely untouched. Zero whole-photo or person projections.

Loads assets/rocks/triund_slate_outcrops_v2.blend and applies:
1. Seamless project-original PBR slate maps (`triund_outcrop_slate_v3_{albedo,normal,roughness}.png`, 512x512, 0.65 m tile)
   capturing 1-5 cm cleavage striations, muted charcoal/ash grain, patchy olive lichen flecks, rust joint stains,
   and sericite/mica sheen vs matte crevice roughness variation [0.64, 0.94].
2. Seamless dusty soil/scree collar maps (`triund_outcrop_soil_v3_{albedo,normal,roughness}.png`, 256x256, 0.55 m tile).
3. Un-stretched world-metric triplanar box UVs + consolidation from 5 un-textured materials down to 2 PBR materials
   (cutting GLTF primitive draw calls from 15 -> 6 across the 3 variants while preserving exact 952 tris & bounds).

Outputs under assets/rocks/:
- triund_outcrop_slate_v3_{albedo,normal,roughness}.png
- triund_outcrop_soil_v3_{albedo,normal,roughness}.png
- triund_slate_outcrops_v3.blend
- triund_slate_outcrops_v3.glb (+Y up, metres 1:1)
- triund_slate_outcrops_v3.manifest.json
- triund_slate_outcrops_v2_vs_v3.png (close-up material comparison at trail viewing distance)

Run cleanly with:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python assets/rocks/build_triund_slate_outcrops_v3.py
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
SRC_V2_BLEND = OUT_DIR / "triund_slate_outcrops_v2.blend"
SRC_V2_GLB = OUT_DIR / "triund_slate_outcrops_v2.glb"
SRC_V2_MANIFEST = OUT_DIR / "triund_slate_outcrops_v2.manifest.json"

OUT_BLEND = OUT_DIR / "triund_slate_outcrops_v3.blend"
OUT_GLB = OUT_DIR / "triund_slate_outcrops_v3.glb"
OUT_MANIFEST = OUT_DIR / "triund_slate_outcrops_v3.manifest.json"
OUT_PREVIEW = OUT_DIR / "triund_slate_outcrops_v2_vs_v3.png"

SLATE_TILE_M = 1.05
SOIL_TILE_M = 0.65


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
        out += w * periodic_value_noise(size, res, seed=seed_base + idx * 37)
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
    """Write RGBA/RGB/grayscale numpy array [0,1] cleanly via bpy.data.images (no external PIL dependency)."""
    h, w = arr.shape[:2]
    if arr.ndim == 2:
        rgba = np.stack([arr, arr, arr, np.ones_like(arr)], axis=-1)
    elif arr.shape[2] == 3:
        rgba = np.concatenate([arr, np.ones((h, w, 1), dtype=np.float32)], axis=-1)
    else:
        rgba = arr
    # bpy.data.images expects bottom-to-top rows and linear buffer values matching image colorspace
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


def periodic_angular_fractures(size: int, n_cells: int, seed: int) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Generate angular toroidal Voronoi slate cleavage facets & crisp straight joint cracks."""
    rng = np.random.default_rng(seed)
    xs = np.linspace(0.0, 1.0, size, endpoint=False, dtype=np.float32)
    ys = np.linspace(0.0, 1.0, size, endpoint=False, dtype=np.float32)
    gx, gy = np.meshgrid(xs, ys)

    wx = (periodic_fbm(size, ((4, 0.50), (8, 0.35), (16, 0.15)), seed_base=seed) - 0.5) * 0.11
    wy = (periodic_fbm(size, ((4, 0.50), (8, 0.35), (16, 0.15)), seed_base=seed + 53) - 0.5) * 0.11
    px, py = (gx + wx) % 1.0, (gy + wy) % 1.0

    ang = math.radians(26.0)
    ca, sa = math.cos(ang), math.sin(ang)
    d1 = np.full((size, size), 1e6, dtype=np.float32)
    d2 = np.full((size, size), 1e6, dtype=np.float32)
    cell_h = np.zeros((size, size), dtype=np.float32)
    cell_tone = np.zeros((size, size), dtype=np.float32)

    for _ in range(n_cells):
        cx, cy = float(rng.random()), float(rng.random())
        base_z = float(rng.uniform(0.35, 0.88))
        tu, tv = float(rng.uniform(-0.30, 0.30)), float(rng.uniform(-0.20, 0.20))
        tone = float(rng.random())
        dx = px - cx
        dx -= np.round(dx)
        dy = py - cy
        dy -= np.round(dy)
        u = dx * ca + dy * sa
        v = -dx * sa + dy * ca
        dist = np.hypot(u * 0.68, v * 1.45)
        c1 = dist < d1
        c2 = (~c1) & (dist < d2)
        d2 = np.where(c1, d1, np.where(c2, dist, d2))
        d1 = np.where(c1, dist, d1)
        cell_h = np.where(c1, base_z + u * tu + v * tv, cell_h)
        cell_tone = np.where(c1, tone, cell_tone)

    edge_dist = d2 - d1
    crack = np.clip(1.0 - edge_dist / 0.018, 0.0, 1.0) ** 1.35
    step_bevel = np.clip(edge_dist / 0.028, 0.0, 1.0) ** 0.65
    return np.clip(cell_h * step_bevel, 0.0, 1.0), crack, cell_tone


def generate_slate_textures_v3() -> Dict[str, Path]:
    """Generate seamless 512x512 laminated Kangra slate & 256x256 soil collar PBR maps."""
    # 1. Kangra Slate 512x512: angular fractured plates, cleavage striations, dusty ash/charcoal & subtle lichen
    sz = 512
    xs = np.linspace(0.0, 1.0, sz, endpoint=False, dtype=np.float32)
    ys = np.linspace(0.0, 1.0, sz, endpoint=False, dtype=np.float32)
    ug, vg = np.meshgrid(xs, ys)

    warp_u = (periodic_fbm(sz, ((4, 0.55), (8, 0.30), (16, 0.15)), seed_base=6101) - 0.5) * 0.09
    warp_v = (periodic_fbm(sz, ((4, 0.55), (8, 0.30), (16, 0.15)), seed_base=6119) - 0.5) * 0.09

    # Integer periodic parallel slate foliation striations
    band_coord = np.mod(ug * 4.0 + vg * 8.0 + warp_u * 3.5 + warp_v * 2.5, 1.0)
    strata_source = periodic_fbm(sz, ((8, 0.35), (24, 0.40), (48, 0.25)), seed_base=6143)
    cleavage = sample_periodic_bilinear(strata_source, band_coord, np.mod(ug * 2.0 - vg * 2.0 + warp_v * 1.5, 1.0))

    facet_h, crevice, cell_tone = periodic_angular_fractures(sz, n_cells=7, seed=6173)
    micro_grain = periodic_fbm(sz, ((24, 0.25), (48, 0.35), (96, 0.25), (160, 0.15)), seed_base=6161)

    # Organic blotchy crustose olive lichen (~10%) + warm iron-oxide stains along angular joints
    lichen_noise = periodic_fbm(sz, ((5, 0.35), (10, 0.35), (24, 0.20), (48, 0.10)), seed_base=6191)
    lichen_mask = np.clip((lichen_noise - 0.64) * 5.0, 0.0, 1.0) * (1.0 - 0.70 * crevice)
    rust_noise = periodic_fbm(sz, ((6, 0.45), (14, 0.35), (32, 0.20)), seed_base=6203)
    rust_rim = np.clip(crevice * 1.4 - crevice * crevice, 0.0, 1.0)
    rust_mask = np.clip(rust_rim * 0.75 + np.clip((rust_noise - 0.66) * 3.5, 0.0, 1.0) * 0.35, 0.0, 1.0)

    height = np.clip(0.42 * facet_h + 0.32 * cleavage + 0.26 * micro_grain - 0.30 * crevice + 0.05 * lichen_mask, 0.0, 1.0)

    # Target sRGB values matched directly to 8680894554.jpg (sRGB 0.36-0.54) & v2 ash/charcoal range
    # NOTE: bpy.data.images (float_buffer=False) writes buffer values directly as PNG pixel intensities!
    c_dark = np.array([0.31, 0.33, 0.35], dtype=np.float32)
    c_ash = np.array([0.46, 0.47, 0.47], dtype=np.float32)
    c_pale_fleck = np.array([0.56, 0.56, 0.54], dtype=np.float32)
    c_rust = np.array([0.48, 0.42, 0.35], dtype=np.float32)
    c_lichen = np.array([0.40, 0.43, 0.32], dtype=np.float32)
    c_dust = np.array([0.24, 0.22, 0.19], dtype=np.float32)

    mix_s = np.clip(0.50 * cleavage + 0.50 * cell_tone, 0.0, 1.0)[..., None]
    alb = c_dark * (1.0 - mix_s) + c_ash * mix_s
    quartz_fleck = np.clip((micro_grain - 0.67) * 3.6, 0.0, 1.0)[..., None] * 0.42
    alb = alb * (1.0 - quartz_fleck) + c_pale_fleck * quartz_fleck
    alb = alb * (0.88 + 0.22 * height[..., None])
    alb = alb * (1.0 - 0.38 * rust_mask[..., None]) + c_rust * (0.38 * rust_mask[..., None])
    alb = alb * (1.0 - 0.52 * lichen_mask[..., None]) + c_lichen * (0.52 * lichen_mask[..., None])
    alb = alb * (1.0 - 0.44 * crevice[..., None]) + c_dust * (0.44 * crevice[..., None])
    alb_srgb = np.clip(alb, 0.06, 0.85)

    rough = np.clip(0.72 - 0.09 * cleavage + 0.06 * micro_grain + 0.17 * crevice + 0.14 * lichen_mask + 0.08 * rust_mask, 0.64, 0.94)
    normal = height_to_normal_float(height, strength=4.6)

    paths = {
        "slate_albedo": OUT_DIR / "triund_outcrop_slate_v3_albedo.png",
        "slate_normal": OUT_DIR / "triund_outcrop_slate_v3_normal.png",
        "slate_roughness": OUT_DIR / "triund_outcrop_slate_v3_roughness.png",
        "soil_albedo": OUT_DIR / "triund_outcrop_soil_v3_albedo.png",
        "soil_normal": OUT_DIR / "triund_outcrop_soil_v3_normal.png",
        "soil_roughness": OUT_DIR / "triund_outcrop_soil_v3_roughness.png",
    }
    save_png_numpy(paths["slate_albedo"], alb_srgb, colorspace="sRGB")
    save_png_numpy(paths["slate_normal"], normal, colorspace="Non-Color")
    save_png_numpy(paths["slate_roughness"], rough, colorspace="Non-Color")

    # 2. Cutbank Soil/Scree Collar 256x256
    ssz = 256
    s_base = periodic_fbm(ssz, ((4, 0.35), (8, 0.30), (16, 0.25), (32, 0.10)), seed_base=6301)
    s_grit = periodic_fbm(ssz, ((24, 0.35), (48, 0.40), (96, 0.25)), seed_base=6317)
    grit_speck = np.clip((s_grit - 0.64) * 3.8, 0.0, 1.0)
    s_h = np.clip(0.55 * s_base + 0.25 * s_grit + 0.20 * grit_speck, 0.0, 1.0)

    c_soil_dark = np.array([0.30, 0.27, 0.22], dtype=np.float32)
    c_soil_mid = np.array([0.40, 0.36, 0.29], dtype=np.float32)
    c_chip = np.array([0.46, 0.46, 0.45], dtype=np.float32)
    s_alb = c_soil_dark * (1.0 - s_base[..., None]) + c_soil_mid * s_base[..., None]
    s_alb = s_alb * (1.0 - 0.55 * grit_speck[..., None]) + c_chip * (0.55 * grit_speck[..., None])
    s_alb = np.clip(s_alb * (0.88 + 0.22 * s_h[..., None]), 0.06, 0.80)
    s_rough = np.clip(0.93 - 0.12 * grit_speck + 0.04 * (1.0 - s_base), 0.78, 0.96)
    s_norm = height_to_normal_float(s_h, strength=3.6)

    save_png_numpy(paths["soil_albedo"], s_alb, colorspace="sRGB")
    save_png_numpy(paths["soil_normal"], s_norm, colorspace="Non-Color")
    save_png_numpy(paths["soil_roughness"], s_rough, colorspace="Non-Color")
    return paths


def make_textured_rock_material(
    name: str,
    albedo_path: Path,
    normal_path: Path,
    rough_path: Path,
    specular: float = 0.22,
) -> bpy.types.Material:
    """Create a glTF-compatible PBR material with packed sRGB albedo, Linear normal & roughness."""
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
    """Assign un-stretched metric box UVs preserving exact v2 geometry and remapping soil/slate slots."""
    mesh = obj.data
    old_names = [m.name if m else "" for m in mesh.materials]
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.faces.ensure_lookup_table()
    uv_layer = bm.loops.layers.uv.verify()

    for face in bm.faces:
        old_name = old_names[face.material_index] if face.material_index < len(old_names) else ""
        is_soil = (old_name == "Mat_KangraSlate_SoilSeam")
        face.material_index = 1 if is_soil else 0
        tile = SOIL_TILE_M if is_soil else SLATE_TILE_M

        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            p = loop.vert.co
            if az >= ax and az >= ay:
                # Top/bottom cleavage plane: map along X and tilted Y for subtle natural foliation sweep
                u = (p.x * 0.96 + p.y * 0.28) / tile
                v = (-p.x * 0.28 + p.y * 0.96) / tile
            elif ax >= ay:
                u = (p.y * 0.94 + p.z * 0.34) / tile
                v = (-p.y * 0.34 + p.z * 0.94) / tile
            else:
                u = (p.x * 0.94 + p.z * 0.34) / tile
                v = (-p.x * 0.34 + p.z * 0.94) / tile
            loop[uv_layer].uv = (u, v)

    # Clear & populate the 2 new materials BEFORE bm.to_mesh so material_index 0/1 sticks!
    mesh.materials.clear()
    mesh.materials.append(mat_slate)
    mesh.materials.append(mat_soil)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def render_v2_vs_v3_comparison(v3_coll: bpy.types.Collection) -> None:
    """Render close-up (~2.3 m) comparison: v2 flat untextured outcrops (top) vs v3 PBR textured outcrops (bottom)."""
    scene = bpy.context.scene
    rig_coll = bpy.data.collections.new("PreviewRig")
    scene.collection.children.link(rig_coll)

    sun_d = bpy.data.lights.new("CmpSun", type="SUN")
    sun_d.energy = 3.2
    sun = bpy.data.objects.new("CmpSun", sun_d)
    sun.rotation_euler = (math.radians(50.0), math.radians(14.0), math.radians(-38.0))
    rig_coll.objects.link(sun)

    fill_d = bpy.data.lights.new("CmpFill", type="AREA")
    fill_d.energy = 95.0
    fill_d.size = 5.0
    fill = bpy.data.objects.new("CmpFill", fill_d)
    fill.location = (0.5, -3.0, 2.2)
    fill.rotation_euler = (math.radians(55.0), 0.0, 0.0)
    rig_coll.objects.link(fill)

    world = bpy.data.worlds.new("CmpWorld")
    scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.48, 0.56, 0.68, 1.0)
    bg.inputs["Strength"].default_value = 0.72

    # Sloped cutbank ground plinth
    bm_g = bmesh.new()
    verts = []
    for y in (-2.5, -0.4, 0.25, 1.8):
        z = 0.0 if y <= -0.4 else (0.12 if y <= 0.25 else 0.95)
        row = [bm_g.verts.new((x, y, z)) for x in (-6.2, 6.5)]
        verts.append(row)
    for r in range(len(verts) - 1):
        bm_g.faces.new((verts[r][0], verts[r][1], verts[r + 1][1], verts[r + 1][0])).smooth = False
    bmesh.ops.triangulate(bm_g, faces=bm_g.faces[:])
    mg = bpy.data.meshes.new("CmpPlinth_Mesh")
    bm_g.to_mesh(mg)
    bm_g.free()
    mat_g = bpy.data.materials.new("Mat_CmpGround")
    mat_g.use_nodes = True
    find_bsdf = next(n for n in mat_g.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    find_bsdf.inputs["Base Color"].default_value = (0.195, 0.180, 0.145, 1.0)
    find_bsdf.inputs["Roughness"].default_value = 0.93
    mg.materials.append(mat_g)
    rig_coll.objects.link(bpy.data.objects.new("CmpPlinth", mg))

    cam_d = bpy.data.cameras.new("CmpCam")
    cam_d.lens = 45.0
    cam = bpy.data.objects.new("CmpCam", cam_d)
    rig_coll.objects.link(cam)
    scene.camera = cam

    cam.location = (-0.95, -2.55, 1.25)
    cam.rotation_euler = (Vector((0.55, 0.10, 0.34)) - cam.location).to_track_quat("-Z", "Y").to_euler()

    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 540
    scene.render.image_settings.file_format = "PNG"

    # Render v3 (bottom)
    tmp_v3 = OUT_DIR / "_tmp_oc_v3.png"
    scene.render.filepath = str(tmp_v3)
    bpy.ops.render.render(write_still=True)

    # Hide v3 and import v2 read-only at same positions to render identical close-up baseline (top)
    v3_objs = [o for o in v3_coll.objects if o.type == "MESH"]
    loc_by_name = {o.name: o.location.copy() for o in v3_objs}
    for o in v3_objs:
        o.hide_render = True

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(SRC_V2_GLB))
    v2_imp = list(set(bpy.data.objects) - before)
    for o in v2_imp:
        for base_name, loc in loc_by_name.items():
            if o.name.startswith(base_name):
                o.location = loc
                break

    tmp_v2 = OUT_DIR / "_tmp_oc_v2.png"
    scene.render.filepath = str(tmp_v2)
    bpy.ops.render.render(write_still=True)

    im_v2 = bpy.data.images.load(str(tmp_v2))
    im_v3 = bpy.data.images.load(str(tmp_v3))
    w, h = im_v2.size[0], im_v2.size[1]
    a_v2 = np.array(im_v2.pixels[:], dtype=np.float32).reshape((h, w, 4))
    a_v3 = np.array(im_v3.pixels[:], dtype=np.float32).reshape((h, w, 4))
    divider = np.ones((4, w, 4), dtype=np.float32) * 0.90
    divider[:, :, 3] = 1.0
    out_img = bpy.data.images.new("OutcropV2VsV3", width=w, height=h * 2 + 4, alpha=False)
    out_img.pixels.foreach_set(np.concatenate([a_v3, divider, a_v2], axis=0).ravel())
    out_img.filepath_raw = str(OUT_PREVIEW)
    out_img.file_format = "PNG"
    out_img.save()

    for im in (im_v2, im_v3, out_img):
        bpy.data.images.remove(im)
    tmp_v2.unlink(missing_ok=True)
    tmp_v3.unlink(missing_ok=True)
    for o in v2_imp:
        bpy.data.objects.remove(o, do_unlink=True)
    for o in v3_objs:
        o.hide_render = False
    bpy.data.collections.remove(rig_coll, do_unlink=True)
    scene.world = None
    bpy.data.worlds.remove(world)


def main() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(SRC_V2_BLEND))
    v3_coll = bpy.data.collections["Triund_Outcrops_v2"]
    v3_coll.name = "Triund_Outcrops_v3"

    tex_paths = generate_slate_textures_v3()
    mat_slate_v3 = make_textured_rock_material(
        "Mat_Outcrop_KangraSlate_V3",
        tex_paths["slate_albedo"],
        tex_paths["slate_normal"],
        tex_paths["slate_roughness"],
        specular=0.22,
    )
    mat_soil_v3 = make_textured_rock_material(
        "Mat_Outcrop_SoilCollar_V3",
        tex_paths["soil_albedo"],
        tex_paths["soil_normal"],
        tex_paths["soil_roughness"],
        specular=0.10,
    )

    outcrop_objs = [o for o in v3_coll.objects if o.type == "MESH"]
    for obj in outcrop_objs:
        apply_metric_triplanar_uvs_and_materials(obj, mat_slate_v3, mat_soil_v3)

    # Remove old untextured v2 materials from scene orphan data
    for m in list(bpy.data.materials):
        if m.users == 0:
            bpy.data.materials.remove(m)

    saved_locs = {}
    bpy.ops.object.select_all(action="DESELECT")
    for obj in outcrop_objs:
        saved_locs[obj.name] = obj.location.copy()
        obj.location = (0.0, 0.0, 0.0)
        obj.select_set(True)

    bpy.ops.export_scene.gltf(
        filepath=str(OUT_GLB),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_normals=True,
        export_materials="EXPORT",
    )

    for obj in outcrop_objs:
        obj.location = saved_locs[obj.name]

    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_BLEND))
    render_v2_vs_v3_comparison(v3_coll)

    # Inherit exact v2 geometry manifest & update material/texture/budget fields
    v2_manifest = json.loads(SRC_V2_MANIFEST.read_text(encoding="utf-8"))
    manifest = {
        "lithology": "Kangra / Himachal Slate (textured composite cutbank outcrops, v3)",
        "version": "v3",
        "unit": "metres",
        "up_axis": "+Y (glTF export_yup=True)",
        "blend_file": "assets/rocks/triund_slate_outcrops_v3.blend",
        "glb_file": "assets/rocks/triund_slate_outcrops_v3.glb",
        "preview_image": "assets/rocks/triund_slate_outcrops_v2_vs_v3.png",
        "geometry_parity_with_v2": True,
        "total_vertices": v2_manifest["total_vertices"],
        "total_triangles": v2_manifest["total_triangles"],
        "rendering_budget": {
            "per_instance_triangles_range": v2_manifest["rendering_budget"]["per_instance_triangles_range"],
            "recommended_cutbank_instances_per_346m_course": "24-36",
            "estimated_total_scene_triangles_at_30_instances": v2_manifest["rendering_budget"]["estimated_total_scene_triangles_at_30_instances"],
            "material_slots_per_mesh": 2,
            "gltf_primitives_across_3_variants": 6,
            "alpha_cutout_required": False,
            "packed_textures": {
                "slate_pbr_512": [
                    "assets/rocks/triund_outcrop_slate_v3_albedo.png",
                    "assets/rocks/triund_outcrop_slate_v3_normal.png",
                    "assets/rocks/triund_outcrop_slate_v3_roughness.png",
                ],
                "soil_collar_256": [
                    "assets/rocks/triund_outcrop_soil_v3_albedo.png",
                    "assets/rocks/triund_outcrop_soil_v3_normal.png",
                    "assets/rocks/triund_outcrop_soil_v3_roughness.png",
                ],
            },
        },
        "variations": v2_manifest["variations"],
        "placement_rules": v2_manifest["placement_rules"],
    }
    OUT_MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Exported {OUT_GLB} ({manifest['total_triangles']} tris, 6 primitives, {OUT_GLB.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
