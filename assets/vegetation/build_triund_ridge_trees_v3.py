"""Build versioned PBR-textured Triund Ridge trees (v3) on preserved v2 trunks & bounds.

Preserves assets/vegetation/triund_ridge_trees.glb (v1) and
triund_ridge_trees_v2.* (v2) untouched. Zero whole-photo or person imagery.

Loads assets/vegetation/triund_ridge_trees_v2.blend and preserves:
- Exact 4 variant node & mesh names (`Triund_Tree_Fir_01`, `Triund_Tree_KharsuOak_01`,
  `Triund_Tree_KharsuOak_02`, `Triund_Tree_Rhododendron_01`)
- Exact origins (Z=0 Blender / Y=0 GLB), scene locations, local dimensions/bounds
- Exact unchanged trunk & branch tube geometry (`0.27 m` StaticBody3D trunk collider)

Upgrades bark & foliage for walking-distance realism cleanly within budget:
1. `Mat_Tree_BarkPBR_V3` (512x512 furrowed oak/fir bark PBR + lower-trunk moss tint via COLOR_0)
2. `Mat_Tree_BroadleafPBR_V3` (512x512 oak/rhododendron leaf-spray PBR + core-to-tip crown AO)
3. `Mat_Tree_FirPBR_V3` (256x256 whorled Abies pindrow conifer needle PBR + crown AO)
4. `Mat_Tree_RhodoBloom_V3` (compact crimson spring truss clusters)
5. Restrained 1-level canopy edge subdivision with clamped organic twig silhouette breakup

Outputs under assets/vegetation/:
- triund_tree_bark_v3_{albedo,normal,roughness}.png
- triund_tree_broadleaf_v3_{albedo,normal,roughness}.png
- triund_tree_conifer_v3_{albedo,normal,roughness}.png
- triund_ridge_trees_v3.blend
- triund_ridge_trees_v3.glb (+Y up, metres 1:1)
- triund_ridge_trees_v3.manifest.json
- triund_ridge_trees_v2_vs_v3.png (3-panel lineup + walking-distance trunk/canopy comparison)

Run cleanly with:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python assets/vegetation/build_triund_ridge_trees_v3.py
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Dict, List, Set, Tuple

import bmesh
import bpy
from mathutils import Vector
import numpy as np


REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "assets" / "vegetation"
SRC_V2_BLEND = OUT_DIR / "triund_ridge_trees_v2.blend"
SRC_V2_GLB = OUT_DIR / "triund_ridge_trees_v2.glb"
SRC_V2_MANIFEST = OUT_DIR / "triund_ridge_trees_v2.manifest.json"

OUT_BLEND = OUT_DIR / "triund_ridge_trees_v3.blend"
OUT_GLB = OUT_DIR / "triund_ridge_trees_v3.glb"
OUT_MANIFEST = OUT_DIR / "triund_ridge_trees_v3.manifest.json"
OUT_PREVIEW = OUT_DIR / "triund_ridge_trees_v2_vs_v3.png"

BARK_TILE_U_M = 0.85
BARK_TILE_V_M = 1.25
LEAF_TILE_M = 1.15
FIR_TILE_M = 1.05


def periodic_value_noise(size: int, grid_res: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    grid = rng.random((grid_res, grid_res), dtype=np.float32)
    coords = np.linspace(0.0, float(grid_res), size, endpoint=False, dtype=np.float32)
    i0 = np.floor(coords).astype(np.int32) % grid_res
    i1 = (i0 + 1) % grid_res
    f = coords - np.floor(coords)
    f = f * f * (3.0 - 2.0 * f)
    fx, fy = f[None, :], f[:, None]
    return (
        (1.0 - fy) * ((1.0 - fx) * grid[i0[:, None], i0[None, :]] + fx * grid[i0[:, None], i1[None, :]])
        + fy * ((1.0 - fx) * grid[i1[:, None], i0[None, :]] + fx * grid[i1[:, None], i1[None, :]])
    )


def periodic_fbm(size: int, octaves: Tuple[Tuple[int, float], ...], seed_base: int) -> np.ndarray:
    out = np.zeros((size, size), dtype=np.float32)
    tot = 0.0
    for idx, (res, w) in enumerate(octaves):
        out += w * periodic_value_noise(size, res, seed=seed_base + idx * 47)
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


def generate_tree_textures_v3() -> Dict[str, Path]:
    """Generate seamless project-original bark, broadleaf oak/rhodo, and fir needle PBR maps."""
    paths = {
        "bark_albedo": OUT_DIR / "triund_tree_bark_v3_albedo.png",
        "bark_normal": OUT_DIR / "triund_tree_bark_v3_normal.png",
        "bark_roughness": OUT_DIR / "triund_tree_bark_v3_roughness.png",
        "leaf_albedo": OUT_DIR / "triund_tree_broadleaf_v3_albedo.png",
        "leaf_normal": OUT_DIR / "triund_tree_broadleaf_v3_normal.png",
        "leaf_roughness": OUT_DIR / "triund_tree_broadleaf_v3_roughness.png",
        "fir_albedo": OUT_DIR / "triund_tree_conifer_v3_albedo.png",
        "fir_normal": OUT_DIR / "triund_tree_conifer_v3_normal.png",
        "fir_roughness": OUT_DIR / "triund_tree_conifer_v3_roughness.png",
    }

    # 1. Furrowed Kharsu Oak / Rhodo / Fir Bark (512x512)
    sz = 512
    xs = np.linspace(0.0, 1.0, sz, endpoint=False, dtype=np.float32)
    ys = np.linspace(0.0, 1.0, sz, endpoint=False, dtype=np.float32)
    ug, vg = np.meshgrid(xs, ys)

    w_u = (periodic_fbm(sz, ((4, 0.55), (8, 0.30), (16, 0.15)), seed_base=9101) - 0.5) * 0.10
    w_v = (periodic_fbm(sz, ((4, 0.55), (8, 0.30), (16, 0.15)), seed_base=9119) - 0.5) * 0.08

    # Vertical furrowed ridges stretched vertically (14 bands in U x 2 in V)
    ridge_src = periodic_fbm(sz, ((16, 0.45), (32, 0.35), (64, 0.20)), seed_base=9137)
    furrows = sample_periodic_bilinear(ridge_src, np.mod(ug * 2.0 + w_u, 1.0), np.mod(vg * 0.5 + w_v, 1.0))
    plate_break = periodic_fbm(sz, ((6, 0.35), (16, 0.40), (36, 0.25)), seed_base=9151)
    fine_grain = periodic_fbm(sz, ((32, 0.40), (64, 0.35), (128, 0.25)), seed_base=9173)
    lichen_spot = np.clip((periodic_fbm(sz, ((6, 0.4), (16, 0.4), (32, 0.2)), seed_base=9187) - 0.65) * 4.5, 0.0, 1.0)
    deep_crack = np.clip((0.46 - furrows) * 3.8, 0.0, 1.0)

    bark_h = np.clip(0.55 * furrows + 0.25 * plate_break + 0.20 * fine_grain - 0.32 * deep_crack, 0.0, 1.0)

    c_crevice = np.array([0.14, 0.12, 0.10], dtype=np.float32)
    c_bark_mid = np.array([0.27, 0.24, 0.21], dtype=np.float32)
    c_plate = np.array([0.36, 0.34, 0.31], dtype=np.float32)
    c_lichen = np.array([0.32, 0.36, 0.24], dtype=np.float32)

    t_b = np.clip(0.6 * furrows + 0.4 * plate_break, 0.0, 1.0)[..., None]
    b_alb = c_bark_mid * (1.0 - t_b) + c_plate * t_b
    b_alb = b_alb * (0.84 + 0.28 * bark_h[..., None])
    b_alb = b_alb * (1.0 - 0.68 * deep_crack[..., None]) + c_crevice * (0.68 * deep_crack[..., None])
    b_alb = b_alb * (1.0 - 0.50 * lichen_spot[..., None]) + c_lichen * (0.50 * lichen_spot[..., None])
    save_png_numpy(paths["bark_albedo"], np.clip(b_alb, 0.04, 0.72), colorspace="sRGB")
    save_png_numpy(paths["bark_roughness"], np.clip(0.84 + 0.10 * deep_crack - 0.05 * plate_break + 0.06 * lichen_spot, 0.76, 0.96), colorspace="Non-Color")
    save_png_numpy(paths["bark_normal"], height_to_normal_float(bark_h, strength=5.0), colorspace="Non-Color")

    # 2. Broadleaf Kharsu Oak / Rhododendron Foliate Spray Mosaic (512x512)
    rng = np.random.default_rng(9203)
    leaf_h = np.zeros((sz, sz), dtype=np.float32)
    leaf_tone = np.full((sz, sz), 0.5, dtype=np.float32)
    for _ in range(380):
        cx = rng.uniform(0.0, 1.0)
        cy = rng.uniform(0.0, 1.0)
        ang = rng.uniform(0.0, math.pi)
        rx = rng.uniform(0.045, 0.095)
        ry = rng.uniform(0.018, 0.036)
        tone = rng.uniform(0.15, 0.95)
        dx = ug - cx
        dx -= np.round(dx)
        dy = vg - cy
        dy -= np.round(dy)
        ca, sa = math.cos(ang), math.sin(ang)
        lu = (dx * ca + dy * sa) / rx
        lv = (-dx * sa + dy * ca) / ry
        r2 = lu * lu + lv * lv
        inside = r2 < 1.0
        profile = np.clip(1.0 - r2, 0.0, 1.0) ** 0.55 * (1.0 - 0.15 * np.abs(lv))
        new_h = 0.25 + 0.75 * profile * (0.6 + 0.4 * tone)
        better = inside & (new_h > leaf_h)
        leaf_h = np.where(better, new_h, leaf_h)
        leaf_tone = np.where(better, tone, leaf_tone)

    fine_v = periodic_fbm(sz, ((16, 0.4), (48, 0.4), (96, 0.2)), seed_base=9221)
    leaf_h = np.clip(leaf_h * 0.85 + fine_v * 0.15, 0.0, 1.0)
    shadow_gap = np.clip((0.36 - leaf_h) * 3.0, 0.0, 1.0)

    c_leaf_dark = np.array([0.13, 0.19, 0.09], dtype=np.float32)
    c_leaf_olive = np.array([0.23, 0.28, 0.12], dtype=np.float32)
    c_leaf_warm = np.array([0.30, 0.33, 0.15], dtype=np.float32)
    c_gap = np.array([0.07, 0.10, 0.05], dtype=np.float32)

    lt = leaf_tone[..., None]
    l_alb = np.where(lt < 0.65, c_leaf_dark * (1.0 - lt / 0.65) + c_leaf_olive * (lt / 0.65), c_leaf_olive * (1.0 - (lt - 0.65) / 0.35) + c_leaf_warm * ((lt - 0.65) / 0.35))
    l_alb = l_alb * (0.78 + 0.34 * leaf_h[..., None])
    l_alb = l_alb * (1.0 - 0.75 * shadow_gap[..., None]) + c_gap * (0.75 * shadow_gap[..., None])
    save_png_numpy(paths["leaf_albedo"], np.clip(l_alb, 0.03, 0.65), colorspace="sRGB")
    save_png_numpy(paths["leaf_roughness"], np.clip(0.84 - 0.22 * leaf_h + 0.10 * shadow_gap, 0.58, 0.90), colorspace="Non-Color")
    save_png_numpy(paths["leaf_normal"], height_to_normal_float(leaf_h, strength=3.8), colorspace="Non-Color")

    # 3. Abies pindrow Whorled Conifer Needle Sprays (256x256)
    csz = 256
    cxs = np.linspace(0.0, 1.0, csz, endpoint=False, dtype=np.float32)
    cys = np.linspace(0.0, 1.0, csz, endpoint=False, dtype=np.float32)
    cug, cvg = np.meshgrid(cxs, cys)
    rng_f = np.random.default_rng(9307)
    fir_h = np.zeros((csz, csz), dtype=np.float32)
    fir_tone = np.full((csz, csz), 0.4, dtype=np.float32)
    for _ in range(520):
        cx = rng_f.uniform(0.0, 1.0)
        cy = rng_f.uniform(0.0, 1.0)
        ang = rng_f.uniform(0.0, math.tau)
        rx = rng_f.uniform(0.055, 0.11)
        ry = rng_f.uniform(0.008, 0.015)
        tone = rng_f.uniform(0.1, 0.95)
        dx = cug - cx
        dx -= np.round(dx)
        dy = cvg - cy
        dy -= np.round(dy)
        ca, sa = math.cos(ang), math.sin(ang)
        lu = (dx * ca + dy * sa) / rx
        lv = (-dx * sa + dy * ca) / ry
        r2 = lu * lu + lv * lv
        inside = r2 < 1.0
        new_h = 0.20 + 0.80 * np.clip(1.0 - r2, 0.0, 1.0) ** 0.5 * (0.65 + 0.35 * tone)
        better = inside & (new_h > fir_h)
        fir_h = np.where(better, new_h, fir_h)
        fir_tone = np.where(better, tone, fir_tone)

    f_gap = np.clip((0.32 - fir_h) * 3.0, 0.0, 1.0)
    c_f_dark = np.array([0.08, 0.14, 0.08], dtype=np.float32)
    c_f_tip = np.array([0.17, 0.25, 0.13], dtype=np.float32)
    c_f_gap = np.array([0.04, 0.07, 0.04], dtype=np.float32)
    f_alb = (c_f_dark * (1.0 - fir_tone[..., None]) + c_f_tip * fir_tone[..., None]) * (0.76 + 0.36 * fir_h[..., None])
    f_alb = f_alb * (1.0 - 0.72 * f_gap[..., None]) + c_f_gap * (0.72 * f_gap[..., None])
    save_png_numpy(paths["fir_albedo"], np.clip(f_alb, 0.02, 0.55), colorspace="sRGB")
    save_png_numpy(paths["fir_roughness"], np.clip(0.88 - 0.18 * fir_h + 0.08 * f_gap, 0.64, 0.92), colorspace="Non-Color")
    save_png_numpy(paths["fir_normal"], height_to_normal_float(fir_h, strength=4.2), colorspace="Non-Color")

    return paths


def make_pbr_tree_material(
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
    nrm_node.inputs["Strength"].default_value = 0.88
    nt.links.new(tex_nrm.outputs["Color"], nrm_node.inputs["Color"])
    nt.links.new(nrm_node.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def refine_and_texture_tree(
    obj: bpy.types.Object,
    mat_bark: bpy.types.Material,
    mat_leaf: bpy.types.Material,
    mat_fir: bpy.types.Material,
    mat_bloom: bpy.types.Material,
    seed: int,
) -> None:
    """Preserve trunk geometry & local bounds while refining foliage silhouette and applying PBR maps + UVs."""
    mesh = obj.data
    old_names = [m.name if m else "" for m in mesh.materials]

    # Record exact v2 local bounding box so refined foliage stays strictly inside [min_b, max_b]
    v2_pts = [v.co for v in mesh.vertices]
    min_b = Vector((min(p.x for p in v2_pts), min(p.y for p in v2_pts), min(p.z for p in v2_pts)))
    max_b = Vector((max(p.x for p in v2_pts), max(p.y for p in v2_pts), max(p.z for p in v2_pts)))
    center_xy = Vector(((min_b.x + max_b.x) * 0.5, (min_b.y + max_b.y) * 0.5, (max(0.0, min_b.z) + max_b.z) * 0.5))

    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    # Classify original vertices touched by bark vs canopy vs bloom
    bark_verts: Set[bmesh.types.BMVert] = set()
    bloom_verts: Set[bmesh.types.BMVert] = set()
    foliage_edges: Set[bmesh.types.BMEdge] = set()
    orig_face_kind: Dict[int, str] = {}

    for f in bm.faces:
        oname = old_names[f.material_index] if f.material_index < len(old_names) else ""
        orig_face_kind[f.index] = oname
        if "Bark" in oname:
            bark_verts.update(f.verts)
        elif "Bloom" in oname:
            bloom_verts.update(f.verts)
        else:
            for e in f.edges:
                if not any(v in bark_verts for v in e.verts):
                    foliage_edges.add(e)

    # Compact crimson rhododendron blooms to ~0.78x around each blossom centroid
    if bloom_verts:
        visited: Set[bmesh.types.BMVert] = set()
        for bv in list(bloom_verts):
            if bv in visited:
                continue
            comp = []
            stack = [bv]
            visited.add(bv)
            while stack:
                cur = stack.pop()
                comp.append(cur)
                for e in cur.link_edges:
                    ov = e.other_vert(cur)
                    if ov in bloom_verts and ov not in visited:
                        visited.add(ov)
                        stack.append(ov)
            ctr = sum((v.co for v in comp), Vector((0.0, 0.0, 0.0))) / float(len(comp))
            for v in comp:
                v.co = ctr + (v.co - ctr) * 0.78

    # Subdivide ONLY canopy edges by 1 cut and add restrained organic spray relief, clamped to v2 bounds
    pre_verts = set(bm.verts)
    foliage_edge_list = [e for e in foliage_edges if all(v not in bark_verts and v not in bloom_verts for v in e.verts)]
    if foliage_edge_list:
        bmesh.ops.subdivide_edges(bm, edges=foliage_edge_list, cuts=1, use_grid_fill=False, smooth=0.18)

    rng = random.Random(seed)
    for v in bm.verts:
        if v in bark_verts or v in bloom_verts:
            continue
        is_new = v not in pre_verts
        jitter = 0.14 if is_new else 0.07
        n_dir = (v.co - Vector((0.0, 0.0, v.co.z))).normalized() if (v.co.xy).length > 0.05 else Vector((1.0, 0.0, 0.0))
        v.co.x += n_dir.x * rng.uniform(-jitter * 0.5, jitter) + rng.uniform(-jitter * 0.4, jitter * 0.4)
        v.co.y += n_dir.y * rng.uniform(-jitter * 0.5, jitter) + rng.uniform(-jitter * 0.4, jitter * 0.4)
        v.co.z += rng.uniform(-jitter * 0.7, jitter * 0.7)
        # Strictly clamp within original v2 bounds
        v.co.x = min(max(v.co.x, min_b.x), max_b.x)
        v.co.y = min(max(v.co.y, min_b.y), max_b.y)
        v.co.z = min(max(v.co.z, min_b.z), max_b.z)

    # Triangulate cleanly so face material counts are crisp triangles
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.normal_update()
    bm.faces.ensure_lookup_table()

    uv_layer = bm.loops.layers.uv.verify()
    col_layer = bm.loops.layers.color.get("Col") or bm.loops.layers.color.new("Col")

    used_mats: List[bpy.types.Material] = []
    is_fir = "Fir" in obj.name
    is_rhodo = "Rhodo" in obj.name

    for face in bm.faces:
        oname = old_names[face.material_index] if face.material_index < len(old_names) else ""
        if "Bark" in oname:
            nmat = mat_bark
        elif "Bloom" in oname:
            nmat = mat_bloom
        elif "Fir" in oname:
            nmat = mat_fir
        else:
            nmat = mat_leaf

        if nmat not in used_mats:
            used_mats.append(nmat)
        face.material_index = used_mats.index(nmat)
        face.smooth = False

        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        fc = face.calc_center_median()

        for loop in face.loops:
            p = loop.vert.co
            if nmat is mat_bark:
                # Cylindrical-friendly bark coordinates
                ang = math.atan2(p.y, p.x)
                u = (ang * 0.35 + p.x * 0.65 + p.y * 0.65) / BARK_TILE_U_M
                v = p.z / BARK_TILE_V_M
                loop[uv_layer].uv = (u, v)
                # Lower-collar mossy patina (z < 1.8m) matching gnarled oak photo 8680894554.jpg
                moss_w = max(0.0, min(1.0, (1.85 - p.z) / 1.55))
                if is_fir:
                    base_c = (0.72, 0.70, 0.68)
                elif is_rhodo:
                    base_c = (0.86, 0.78, 0.72)
                else:
                    base_c = (0.94, 0.92, 0.88)
                vc = (
                    base_c[0] * (1.0 - 0.28 * moss_w),
                    base_c[1] * (1.0 - 0.06 * moss_w),
                    base_c[2] * (1.0 - 0.42 * moss_w),
                    1.0,
                )
                loop[col_layer] = vc
            elif nmat is mat_bloom:
                loop[uv_layer].uv = (0.5, 0.5)
                loop[col_layer] = (0.88, 0.82, 0.84, 1.0)
            else:
                tile = FIR_TILE_M if nmat is mat_fir else LEAF_TILE_M
                if az >= ax and az >= ay:
                    u, v = (p.x + p.z * 0.25) / tile, (p.y - p.z * 0.20) / tile
                elif ax >= ay:
                    u, v = p.y / tile, p.z / tile
                else:
                    u, v = p.x / tile, p.z / tile
                loop[uv_layer].uv = (u, v)

                # Sunlit outer spray tips vs deeper interior crown shading via COLOR_0
                is_tip = "Tip" in oname
                radial_t = min(1.0, fc.xy.length / max(0.5, max(max_b.x, max_b.y)))
                z_norm = min(1.0, max(0.0, p.z / max(1.0, max_b.z)))
                ao = (0.76 if not is_tip else 0.95) + 0.14 * radial_t + 0.10 * z_norm
                ao = min(max(ao, 0.68), 1.08)
                if is_rhodo:
                    vc = (ao * 0.92, ao * 1.02, ao * 0.88, 1.0)
                elif is_fir:
                    vc = (ao * 0.88, ao * 0.96, ao * 0.90, 1.0)
                else:
                    vc = (ao * 1.02, ao * 1.00, ao * 0.86, 1.0)
                loop[col_layer] = vc

    mesh.materials.clear()
    for m in used_mats:
        mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def render_v2_vs_v3_comparison(v3_coll: bpy.types.Collection) -> None:
    """Render 3-panel comparison: v2 lineup (top), v3 lineup (middle), walking-distance oak & rhodo close-up (bottom)."""
    scene = bpy.context.scene
    cam_obj = bpy.data.objects["Preview_Cam"]
    ground_obj = bpy.data.objects.get("Preview_Ground")
    if ground_obj and ground_obj.data.materials:
        mat_g = ground_obj.data.materials[0]
        if mat_g.use_nodes:
            bsdf_g = next(n for n in mat_g.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            bsdf_g.inputs["Base Color"].default_value = (0.145, 0.135, 0.105, 1.0)

    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 520
    scene.render.image_settings.file_format = "PNG"

    # Lineup camera matching v2_closeup framing
    cam_obj.data.lens = 28.0
    eye = Vector((0.4, -24.5, 5.2))
    target = Vector((0.4, 0.0, 4.7))
    cam_obj.location = eye
    cam_obj.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_obj

    # Panel 2 (middle): v3 full lineup
    tmp_p2 = OUT_DIR / "_tmp_t_v3_lineup.png"
    scene.render.filepath = str(tmp_p2)
    bpy.ops.render.render(write_still=True)

    # Panel 3 (bottom): walking-distance close-up (~5.8 m) on KharsuOak_01 trunk + lower crown + Rhodo_01
    v3_objs = {o.name: o for o in v3_coll.objects if o.type == "MESH"}
    cam_obj.data.lens = 40.0
    eye3 = Vector((-2.4, -6.2, 2.25))
    target3 = Vector((-0.9, 0.0, 2.35))
    cam_obj.location = eye3
    cam_obj.rotation_euler = (target3 - eye3).to_track_quat("-Z", "Y").to_euler()
    tmp_p3 = OUT_DIR / "_tmp_t_v3_close.png"
    scene.render.filepath = str(tmp_p3)
    bpy.ops.render.render(write_still=True)

    # Panel 1 (top): v2 flat lineup from identical lineup camera
    for o in v3_objs.values():
        o.hide_render = True
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(SRC_V2_GLB))
    v2_imp = list(set(bpy.data.objects) - before)
    # glTF exports preserved scene positions at origin or loc; align imported v2 trees to v3 locations
    for o in v2_imp:
        for base_name, v3o in v3_objs.items():
            if o.name.startswith(base_name):
                o.location = v3o.location.copy()
                break

    cam_obj.data.lens = 28.0
    cam_obj.location = eye
    cam_obj.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()
    tmp_p1 = OUT_DIR / "_tmp_t_v2_lineup.png"
    scene.render.filepath = str(tmp_p1)
    bpy.ops.render.render(write_still=True)

    im1 = bpy.data.images.load(str(tmp_p1))
    im2 = bpy.data.images.load(str(tmp_p2))
    im3 = bpy.data.images.load(str(tmp_p3))
    w, h = im1.size[0], im1.size[1]
    a1 = np.array(im1.pixels[:], dtype=np.float32).reshape((h, w, 4))
    a2 = np.array(im2.pixels[:], dtype=np.float32).reshape((h, w, 4))
    a3 = np.array(im3.pixels[:], dtype=np.float32).reshape((h, w, 4))
    div = np.ones((4, w, 4), dtype=np.float32) * 0.90
    div[:, :, 3] = 1.0
    out_img = bpy.data.images.new("TreesV2VsV3", width=w, height=h * 3 + 8, alpha=False)
    out_img.pixels.foreach_set(np.concatenate([a3, div, a2, div, a1], axis=0).ravel())
    out_img.filepath_raw = str(OUT_PREVIEW)
    out_img.file_format = "PNG"
    out_img.save()

    for im in (im1, im2, im3, out_img):
        bpy.data.images.remove(im)
    for p in (tmp_p1, tmp_p2, tmp_p3):
        p.unlink(missing_ok=True)
    for o in v2_imp:
        bpy.data.objects.remove(o, do_unlink=True)
    for o in v3_objs.values():
        o.hide_render = False


def main() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(SRC_V2_BLEND))
    v3_coll = bpy.data.collections["Trees_Export"]

    tex_paths = generate_tree_textures_v3()
    mat_bark = make_pbr_tree_material("Mat_Tree_BarkPBR_V3", tex_paths["bark_albedo"], tex_paths["bark_normal"], tex_paths["bark_roughness"], specular=0.14, use_vcol=True)
    mat_leaf = make_pbr_tree_material("Mat_Tree_BroadleafPBR_V3", tex_paths["leaf_albedo"], tex_paths["leaf_normal"], tex_paths["leaf_roughness"], specular=0.24, use_vcol=True)
    mat_fir = make_pbr_tree_material("Mat_Tree_FirPBR_V3", tex_paths["fir_albedo"], tex_paths["fir_normal"], tex_paths["fir_roughness"], specular=0.16, use_vcol=True)

    mat_bloom = bpy.data.materials.new("Mat_Tree_RhodoBloom_V3")
    mat_bloom.use_nodes = True
    bsdf_bl = next(n for n in mat_bloom.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_bl.inputs["Base Color"].default_value = (0.31, 0.032, 0.045, 1.0)
    bsdf_bl.inputs["Roughness"].default_value = 0.58

    tree_objs = [o for o in v3_coll.objects if o.type == "MESH"]
    for idx, obj in enumerate(tree_objs):
        refine_and_texture_tree(obj, mat_bark, mat_leaf, mat_fir, mat_bloom, seed=3100 + idx * 53)

    for m in list(bpy.data.materials):
        if m.users == 0:
            bpy.data.materials.remove(m)

    bpy.ops.file.pack_all()
    bpy.ops.object.select_all(action="DESELECT")
    for obj in tree_objs:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = tree_objs[0]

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

    render_v2_vs_v3_comparison(v3_coll)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_BLEND))

    v2_manifest = json.loads(SRC_V2_MANIFEST.read_text(encoding="utf-8"))
    manifest_variants = []
    total_verts = 0
    total_tris = 0
    total_prims = 0
    for obj in tree_objs:
        mesh = obj.data
        verts_co = [(v.co.x, v.co.y, v.co.z) for v in mesh.vertices]
        xs, ys, zs = zip(*verts_co)
        tris = sum(max(len(p.vertices) - 2, 1) for p in mesh.polygons)
        total_verts += len(mesh.vertices)
        total_tris += tris
        total_prims += len(mesh.materials)
        manifest_variants.append({
            "name": obj.name,
            "mesh_name": mesh.name,
            "scene_location_m": [round(float(x), 3) for x in obj.location],
            "vertex_count": len(mesh.vertices),
            "triangle_count": tris,
            "gltf_primitives": len(mesh.materials),
            "local_bounds_blender_z_up_m": {
                "min": [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)],
                "max": [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)],
            },
            "height_above_ground_m": round(max(zs), 3),
            "root_skirt_depth_m": round(-min(zs), 3),
        })

    manifest = {
        "asset_name": "Triund Ridge Subalpine Trees (PBR Bark, Foliate Sprays & Refined Canopy v3)",
        "variant": "v3",
        "unit": "metres",
        "up_axis": "+Y (glTF export_yup=True)",
        "blend_file": "assets/vegetation/triund_ridge_trees_v3.blend",
        "glb_file": "assets/vegetation/triund_ridge_trees_v3.glb",
        "preview_image": "assets/vegetation/triund_ridge_trees_v2_vs_v3.png",
        "trunk_collider_and_bounds_parity_with_v2": True,
        "total_vertices": total_verts,
        "total_triangles": total_tris,
        "rendering_budget": {
            "total_vertices_all_4_prototypes": total_verts,
            "total_triangles_all_4_prototypes": total_tris,
            "recommended_scene_instances": 14,
            "estimated_scene_triangles_at_14_instances": int(round(total_tris / 4.0 * 14)),
            "gltf_primitives_across_4_variants": total_prims,
            "alpha_cutout_required": False,
            "packed_textures": {
                "bark_pbr_512": [
                    "assets/vegetation/triund_tree_bark_v3_albedo.png",
                    "assets/vegetation/triund_tree_bark_v3_normal.png",
                    "assets/vegetation/triund_tree_bark_v3_roughness.png",
                ],
                "broadleaf_pbr_512": [
                    "assets/vegetation/triund_tree_broadleaf_v3_albedo.png",
                    "assets/vegetation/triund_tree_broadleaf_v3_normal.png",
                    "assets/vegetation/triund_tree_broadleaf_v3_roughness.png",
                ],
                "conifer_pbr_256": [
                    "assets/vegetation/triund_tree_conifer_v3_albedo.png",
                    "assets/vegetation/triund_tree_conifer_v3_normal.png",
                    "assets/vegetation/triund_tree_conifer_v3_roughness.png",
                ],
            },
        },
        "variants": manifest_variants,
        "placement_guidance": v2_manifest["placement_guidance"],
    }
    OUT_MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Exported {OUT_GLB} ({total_tris} tris across 4 trees, {total_prims} primitives, {OUT_GLB.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
