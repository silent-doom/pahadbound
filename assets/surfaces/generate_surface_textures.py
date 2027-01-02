"""Generate lightweight, seamlessly tileable PBR surface textures for Triund soil, turf, and slate.

Produces under assets/surfaces/:
- soil_albedo.png (sRGB), soil_normal.png (Linear OpenGL +Y up), soil_roughness.png (Linear)
- turf_albedo.png (sRGB), turf_normal.png (Linear OpenGL +Y up), turf_roughness.png (Linear)
- slate_albedo.png (sRGB), slate_normal.png (Linear OpenGL +Y up), slate_roughness.png (Linear)
- surfaces.manifest.json

Preserves all existing assets/terrain/* exports untouched.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Dict, Tuple

import numpy as np
from PIL import Image


REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "assets" / "surfaces"
MANIFEST_PATH = OUT_DIR / "surfaces.manifest.json"

TEX_SIZE = 512
TILE_WORLD_M = 2.0  # 1 UV tile = 2.0 m x 2.0 m -> 100 repeats across 200 m terrain


def periodic_value_noise(size: int, grid_res: int, seed: int) -> np.ndarray:
    """Smoothstep-interpolated seamless periodic noise on a torus [0, 1)^2."""
    rng = np.random.default_rng(seed)
    grid = rng.random((grid_res, grid_res), dtype=np.float32)
    coords = np.linspace(0.0, float(grid_res), size, endpoint=False, dtype=np.float32)
    i0 = np.floor(coords).astype(np.int32) % grid_res
    i1 = (i0 + 1) % grid_res
    f = coords - np.floor(coords)
    f = f * f * (3.0 - 2.0 * f)
    fx = f[None, :]
    fy = f[:, None]
    n00 = grid[i0[:, None], i0[None, :]]
    n01 = grid[i0[:, None], i1[None, :]]
    n10 = grid[i1[:, None], i0[None, :]]
    n11 = grid[i1[:, None], i1[None, :]]
    return (1.0 - fy) * ((1.0 - fx) * n00 + fx * n01) + fy * ((1.0 - fx) * n10 + fx * n11)


def periodic_fbm(
    size: int,
    octaves: Tuple[Tuple[int, float], ...],
    seed_base: int,
) -> np.ndarray:
    """Combine weighted periodic value noise octaves without low-freq hot spots."""
    out = np.zeros((size, size), dtype=np.float32)
    total_w = 0.0
    for idx, (res, weight) in enumerate(octaves):
        out += weight * periodic_value_noise(size, res, seed=seed_base + idx * 31)
        total_w += weight
    return out / max(total_w, 1e-6)


def periodic_angular_grit(size: int, count: int, seed: int) -> Tuple[np.ndarray, np.ndarray]:
    """Generate angular, faceted slate/quartzite gravel chips wrapped toroidally."""
    rng = np.random.default_rng(seed)
    xs = np.linspace(0.0, 1.0, size, endpoint=False, dtype=np.float32)[None, :]
    ys = np.linspace(0.0, 1.0, size, endpoint=False, dtype=np.float32)[:, None]
    height = np.zeros((size, size), dtype=np.float32)
    mask = np.zeros((size, size), dtype=np.float32)

    for _ in range(count):
        cx = float(rng.random())
        cy = float(rng.random())
        ang = float(rng.uniform(0.0, math.tau))
        ca, sa = math.cos(ang), math.sin(ang)
        rx = float(rng.uniform(0.010, 0.030))
        ry = rx * float(rng.uniform(0.45, 0.85))
        amp = float(rng.uniform(0.35, 0.90))

        dx = xs - cx
        dx -= np.round(dx)
        dy = ys - cy
        dy -= np.round(dy)

        u = (dx * ca + dy * sa) / rx
        v = (-dx * sa + dy * ca) / ry
        # Faceted diamond-elliptical metric gives angular broken stone chips
        d = 0.60 * np.hypot(u, v) + 0.40 * (np.abs(u) + np.abs(v)) * 0.72
        chip = np.clip(1.0 - d, 0.0, 1.0)
        chip_h = amp * np.power(chip, 0.55)
        height = np.maximum(height, chip_h)
        mask = np.maximum(mask, np.clip((chip - 0.12) * 3.5, 0.0, 1.0))

    return height, mask


def periodic_grass_strands(size: int, count: int, seed: int) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Generate matted criss-crossing alpine turf blade relief and thatch variation."""
    rng = np.random.default_rng(seed)
    xs = np.linspace(0.0, 1.0, size, endpoint=False, dtype=np.float32)[None, :]
    ys = np.linspace(0.0, 1.0, size, endpoint=False, dtype=np.float32)[:, None]

    blade_h = np.zeros((size, size), dtype=np.float32)
    blade_mask = np.zeros((size, size), dtype=np.float32)
    thatch_mask = np.zeros((size, size), dtype=np.float32)

    for _ in range(count):
        cx = float(rng.random())
        cy = float(rng.random())
        ang = float(rng.uniform(0.0, math.tau))
        ca, sa = math.cos(ang), math.sin(ang)
        half_len = float(rng.uniform(0.022, 0.055))
        half_w = float(rng.uniform(0.0035, 0.0075))
        is_thatch = rng.random() < 0.28
        amp = float(rng.uniform(0.35, 0.85))

        dx = xs - cx
        dx -= np.round(dx)
        dy = ys - cy
        dy -= np.round(dy)

        along = dx * ca + dy * sa
        across = -dx * sa + dy * ca
        # Slight curve along blade length
        across_curved = across - 0.28 * (along / half_len) ** 2 * half_w * 2.5

        u = np.abs(along) / half_len
        taper_w = half_w * np.clip(1.0 - 0.65 * u, 0.15, 1.0)
        v = np.abs(across_curved) / taper_w

        dist = np.maximum(u, v)
        # Crowned ridge down blade midrib
        strand = np.clip(1.0 - np.hypot(np.maximum(0.0, u - 0.45) * 1.8, v), 0.0, 1.0)
        val = amp * strand
        blade_h = np.maximum(blade_h, val)
        m = np.clip((1.0 - dist) * 2.5, 0.0, 1.0)
        if is_thatch:
            thatch_mask = np.maximum(thatch_mask, m)
        else:
            blade_mask = np.maximum(blade_mask, m)

    return blade_h, blade_mask, thatch_mask


def periodic_slate_cleavage(size: int, seed: int) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Generate natural irregular toroidal Voronoi fractured slate plates + cleavage steps."""
    rng = np.random.default_rng(seed)
    xs = np.linspace(0.0, 1.0, size, endpoint=False, dtype=np.float32)
    ys = np.linspace(0.0, 1.0, size, endpoint=False, dtype=np.float32)
    gx, gy = np.meshgrid(xs, ys)

    # Organic domain warp (strictly periodic via FBM) breaks up straight cellular lines
    wx = (periodic_fbm(size, ((4, 0.45), (8, 0.35), (16, 0.20)), seed_base=seed) - 0.5) * 0.095
    wy = (periodic_fbm(size, ((4, 0.45), (8, 0.35), (16, 0.20)), seed_base=seed + 77) - 0.5) * 0.095
    px = (gx + wx) % 1.0
    py = (gy + wy) % 1.0

    # Anisotropic metric favors elongated slate slabs roughly aligned along regional strike (~25 deg)
    ang = math.radians(24.0)
    ca, sa = math.cos(ang), math.sin(ang)

    n_cells = 26
    d1 = np.full((size, size), 1e6, dtype=np.float32)
    d2 = np.full((size, size), 1e6, dtype=np.float32)
    cell_tilt_h = np.zeros((size, size), dtype=np.float32)
    cell_tone = np.zeros((size, size), dtype=np.float32)

    for _ in range(n_cells):
        cx = float(rng.random())
        cy = float(rng.random())
        base_z = float(rng.uniform(0.32, 0.88))
        tilt_u = float(rng.uniform(-0.35, 0.35))
        tilt_v = float(rng.uniform(-0.22, 0.22))
        tone = float(rng.uniform(0.0, 1.0))

        dx = px - cx
        dx -= np.round(dx)
        dy = py - cy
        dy -= np.round(dy)

        u = dx * ca + dy * sa
        v = -dx * sa + dy * ca
        # Stretched elliptical distance makes tabular/platy slate plates
        dist = np.hypot(u * 0.72, v * 1.38)

        closer_than_1 = dist < d1
        between_1_2 = (~closer_than_1) & (dist < d2)
        d2 = np.where(closer_than_1, d1, np.where(between_1_2, dist, d2))
        d1 = np.where(closer_than_1, dist, d1)

        slab_h = base_z + u * tilt_u + v * tilt_v
        cell_tilt_h = np.where(closer_than_1, slab_h, cell_tilt_h)
        cell_tone = np.where(closer_than_1, tone, cell_tone)

    edge_dist = d2 - d1
    seam_mask = np.clip(1.0 - edge_dist / 0.022, 0.0, 1.0) ** 1.4
    bevel_step = np.clip(edge_dist / 0.032, 0.0, 1.0) ** 0.65

    micro = periodic_fbm(size, ((16, 0.25), (32, 0.30), (64, 0.25), (128, 0.20)), seed_base=seed + 300)
    # Fine foliation striations along cleavage strike
    stria = periodic_fbm(size, ((8, 0.25), (24, 0.45), (48, 0.30)), seed_base=seed + 450)
    height = np.clip(0.58 * cell_tilt_h * bevel_step + 0.28 * micro + 0.14 * stria - 0.32 * seam_mask, 0.0, 1.0)
    return height, seam_mask, cell_tone


def height_to_opengl_normal_u8(height: np.ndarray, strength: float) -> np.ndarray:
    """Convert periodic [0,1] heightfield to OpenGL tangent-space normal RGB uint8."""
    dh_dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    # Image row increases downward -> +Y tangent (upward) corresponds to (row - 1) - (row + 1)
    dh_dy_up = (np.roll(height, 1, axis=0) - np.roll(height, -1, axis=0)) * 0.5 * strength

    nx = -dh_dx
    ny = -dh_dy_up
    nz = np.ones_like(height, dtype=np.float32)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)

    rgb = np.stack([nx * inv_len, ny * inv_len, nz * inv_len], axis=-1)
    return np.clip((rgb * 0.5 + 0.5) * 255.0, 0.0, 255.0).astype(np.uint8)


def save_surface_maps(
    prefix: str,
    albedo_srgb_float: np.ndarray,
    height: np.ndarray,
    normal_strength: float,
    roughness_float: np.ndarray,
) -> Dict[str, object]:
    """Save sRGB albedo, Linear OpenGL normal, and Linear grayscale roughness PNGs."""
    alb_path = OUT_DIR / f"{prefix}_albedo.png"
    nrm_path = OUT_DIR / f"{prefix}_normal.png"
    rgh_path = OUT_DIR / f"{prefix}_roughness.png"

    alb_u8 = np.clip(albedo_srgb_float * 255.0, 0.0, 255.0).astype(np.uint8)
    nrm_u8 = height_to_opengl_normal_u8(height, strength=normal_strength)
    rgh_u8 = np.clip(roughness_float * 255.0, 0.0, 255.0).astype(np.uint8)

    Image.fromarray(alb_u8, mode="RGB").save(alb_path, optimize=True)
    Image.fromarray(nrm_u8, mode="RGB").save(nrm_path, optimize=True)
    Image.fromarray(rgh_u8, mode="L").save(rgh_path, optimize=True)

    return {
        "albedo": {
            "file": str(alb_path.relative_to(REPO_ROOT)),
            "color_space": "sRGB",
            "bytes": alb_path.stat().st_size,
            "mean_srgb": [round(float(albedo_srgb_float[..., c].mean()), 3) for c in range(3)],
        },
        "normal": {
            "file": str(nrm_path.relative_to(REPO_ROOT)),
            "color_space": "Linear (OpenGL +X right, +Y up, +Z out)",
            "bytes": nrm_path.stat().st_size,
        },
        "roughness": {
            "file": str(rgh_path.relative_to(REPO_ROOT)),
            "color_space": "Linear grayscale",
            "bytes": rgh_path.stat().st_size,
            "range": [round(float(roughness_float.min()), 3), round(float(roughness_float.max()), 3)],
        },
    }


def generate_soil() -> Dict[str, object]:
    """Generate compacted Triund trail dirt & dust-embedded slate-grit textures."""
    base_fbm = periodic_fbm(TEX_SIZE, ((4, 0.12), (8, 0.22), (16, 0.26), (32, 0.22), (64, 0.18)), seed_base=1101)
    fine_grain = periodic_fbm(TEX_SIZE, ((32, 0.30), (64, 0.35), (128, 0.35)), seed_base=1201)
    grit_h, grit_mask = periodic_angular_grit(TEX_SIZE, count=150, seed=1301)

    # Partially bury grit under soil dust so pebbles look naturally embedded
    dust_cover = np.clip((fine_grain - 0.25) * 1.4, 0.25, 0.90)
    visible_grit = grit_mask * dust_cover
    height = np.clip(0.52 * base_fbm + 0.22 * fine_grain + 0.26 * grit_h, 0.0, 1.0)

    # Warm dusty mountain trail loam matched to triund_terrain_albedo.png (mean ~ (0.45, 0.36, 0.26))
    loam_dark = np.array([0.38, 0.30, 0.22], dtype=np.float32)
    loam_mid = np.array([0.50, 0.40, 0.29], dtype=np.float32)
    gravel_col = np.array([0.46, 0.42, 0.37], dtype=np.float32)

    mix_t = np.clip((base_fbm - 0.22) * 1.65, 0.0, 1.0)[..., None]
    albedo = loam_dark * (1.0 - mix_t) + loam_mid * mix_t
    albedo = albedo * (0.88 + 0.24 * fine_grain[..., None])
    albedo = albedo * (1.0 - 0.72 * visible_grit[..., None]) + gravel_col * (0.72 * visible_grit[..., None])

    roughness = 0.89 + 0.06 * (1.0 - base_fbm) - 0.08 * visible_grit
    roughness = np.clip(roughness, 0.81, 0.96)

    return save_surface_maps("soil", albedo, height, normal_strength=5.2, roughness_float=roughness)


def generate_turf() -> Dict[str, object]:
    """Generate dense Triund subalpine pasture turf + dry straw thatch textures."""
    soil_under = periodic_fbm(TEX_SIZE, ((4, 0.12), (8, 0.24), (16, 0.28), (32, 0.22), (64, 0.14)), seed_base=2101)
    blade_h, blade_mask, thatch_mask = periodic_grass_strands(TEX_SIZE, count=2200, seed=2201)

    height = np.clip(0.30 * soil_under + 0.70 * blade_h, 0.0, 1.0)

    # Lush-yet-muted subalpine turf harmonized with triund_terrain_albedo.png (mean ~ (0.28, 0.34, 0.18))
    moss_under = np.array([0.24, 0.29, 0.15], dtype=np.float32)
    green_deep = np.array([0.25, 0.34, 0.17], dtype=np.float32)
    green_olive = np.array([0.33, 0.39, 0.21], dtype=np.float32)
    straw_col = np.array([0.41, 0.37, 0.23], dtype=np.float32)

    t_grass = np.clip(soil_under * 1.4 - 0.18, 0.0, 1.0)[..., None]
    blade_col = green_deep * (1.0 - t_grass) + green_olive * t_grass
    albedo = moss_under * (1.0 - 0.85 * blade_mask[..., None]) + blade_col * (0.85 * blade_mask[..., None])
    albedo = albedo * (1.0 - 0.65 * thatch_mask[..., None]) + straw_col * (0.65 * thatch_mask[..., None])
    albedo = albedo * (0.88 + 0.22 * blade_h[..., None])

    roughness = 0.90 - 0.10 * blade_mask + 0.03 * thatch_mask
    roughness = np.clip(roughness, 0.78, 0.95)

    return save_surface_maps("turf", albedo, height, normal_strength=5.4, roughness_float=roughness)


def generate_slate() -> Dict[str, object]:
    """Generate natural fractured Kangra / Dhauladhar slate slab textures."""
    height, seam_mask, cell_tone = periodic_slate_cleavage(TEX_SIZE, seed=3101)
    mineral_var = periodic_fbm(TEX_SIZE, ((8, 0.20), (16, 0.30), (32, 0.30), (64, 0.20)), seed_base=3401)

    # Restrained slate charcoal + chloritic greenish-grey + dusty fracture seams
    slate_dark = np.array([0.33, 0.35, 0.36], dtype=np.float32)
    slate_green = np.array([0.42, 0.44, 0.42], dtype=np.float32)
    seam_dust = np.array([0.25, 0.24, 0.22], dtype=np.float32)
    edge_rust = np.array([0.45, 0.41, 0.35], dtype=np.float32)

    mix_s = np.clip(0.55 * cell_tone + 0.45 * mineral_var, 0.0, 1.0)[..., None]
    albedo = slate_dark * (1.0 - mix_s) + slate_green * mix_s
    albedo = albedo * (0.90 + 0.20 * height[..., None])
    # Warm soil/iron tint along fracture borders
    rim = np.clip(seam_mask * 1.4 - seam_mask * seam_mask, 0.0, 1.0)[..., None]
    albedo = albedo * (1.0 - 0.30 * rim) + edge_rust * (0.30 * rim)
    albedo = albedo * (1.0 - 0.72 * seam_mask[..., None]) + seam_dust * (0.72 * seam_mask[..., None])

    roughness = 0.69 + 0.07 * mineral_var + 0.17 * seam_mask
    roughness = np.clip(roughness, 0.66, 0.91)

    return save_surface_maps("slate", albedo, height, normal_strength=5.8, roughness_float=roughness)


def generate_turf_v2() -> Dict[str, object]:
    """Generate patchy Triund open-meadow turf + dry straw tussock mounds + humus/grit pockets."""
    macro_clump = periodic_fbm(TEX_SIZE, ((3, 0.34), (6, 0.34), (12, 0.20), (24, 0.12)), seed_base=2501)
    soil_under = periodic_fbm(TEX_SIZE, ((4, 0.16), (8, 0.26), (16, 0.28), (32, 0.18), (64, 0.12)), seed_base=2109)
    blade_h, blade_mask, thatch_mask = periodic_grass_strands(TEX_SIZE, count=2600, seed=2209)
    pebble_h, pebble_mask = periodic_angular_grit(TEX_SIZE, count=42, seed=2609)

    # Tussock mounds sit proud while worn earth crevices dip cleanly between clumps
    clump_mound = np.clip((macro_clump - 0.34) * 1.9, 0.0, 1.0)
    earth_gap = np.clip((0.40 - macro_clump) * 2.4, 0.0, 1.0)
    height = np.clip(0.24 * soil_under + 0.30 * clump_mound + 0.48 * blade_h + 0.18 * pebble_h, 0.0, 1.0)

    earth_dark = np.array([0.21, 0.19, 0.14], dtype=np.float32)
    moss_under = np.array([0.22, 0.26, 0.14], dtype=np.float32)
    green_olive = np.array([0.27, 0.33, 0.17], dtype=np.float32)
    straw_crown = np.array([0.44, 0.40, 0.25], dtype=np.float32)
    gravel_col = np.array([0.42, 0.41, 0.38], dtype=np.float32)

    t_grass = np.clip(soil_under * 1.35 - 0.15, 0.0, 1.0)[..., None]
    blade_col = moss_under * (1.0 - t_grass) + green_olive * t_grass
    albedo = moss_under * (1.0 - 0.85 * blade_mask[..., None]) + blade_col * (0.85 * blade_mask[..., None])
    crown_thatch = np.clip(0.65 * thatch_mask + 0.48 * clump_mound * blade_mask, 0.0, 1.0)[..., None]
    albedo = albedo * (1.0 - 0.62 * crown_thatch) + straw_crown * (0.62 * crown_thatch)
    # Mix exposed dark alpine humus crevices and embedded gravel chips
    albedo = albedo * (1.0 - 0.68 * earth_gap[..., None]) + earth_dark * (0.68 * earth_gap[..., None])
    albedo = albedo * (1.0 - 0.55 * pebble_mask[..., None]) + gravel_col * (0.55 * pebble_mask[..., None])
    albedo = albedo * (0.82 + 0.34 * height[..., None])

    roughness = 0.91 - 0.09 * blade_mask + 0.04 * earth_gap - 0.06 * pebble_mask
    roughness = np.clip(roughness, 0.78, 0.96)

    return save_surface_maps("turf_v2", albedo, height, normal_strength=6.8, roughness_float=roughness)


def generate_turf_v3() -> Dict[str, object]:
    """Generate high-contrast terracette-tufted Triund turf tuned to terrain_detail.gdshader reference_luma=0.068."""
    # Elongated contour-aligned tussock ribs (~2 m tile) + exposed humus & gravel chips
    macro_clump = periodic_fbm(TEX_SIZE, ((2, 0.30), (5, 0.38), (11, 0.22), (22, 0.10)), seed_base=2701)
    soil_under = periodic_fbm(TEX_SIZE, ((4, 0.16), (8, 0.26), (16, 0.28), (32, 0.18), (64, 0.12)), seed_base=2719)
    blade_h, blade_mask, thatch_mask = periodic_grass_strands(TEX_SIZE, count=2900, seed=2741)
    pebble_h, pebble_mask = periodic_angular_grit(TEX_SIZE, count=52, seed=2767)

    clump_mound = np.clip((macro_clump - 0.32) * 1.95, 0.0, 1.0)
    earth_gap = np.clip((0.42 - macro_clump) * 2.5, 0.0, 1.0)
    height = np.clip(0.22 * soil_under + 0.32 * clump_mound + 0.48 * blade_h + 0.18 * pebble_h, 0.0, 1.0)

    # Spans sRGB [0.18..0.48] so shader luma grain cleanly utilizes [0.65..1.35] around reference_luma=0.068
    earth_dark = np.array([0.19, 0.17, 0.13], dtype=np.float32)
    moss_under = np.array([0.21, 0.26, 0.14], dtype=np.float32)
    green_olive = np.array([0.29, 0.35, 0.18], dtype=np.float32)
    straw_crown = np.array([0.47, 0.43, 0.27], dtype=np.float32)
    gravel_col = np.array([0.43, 0.42, 0.39], dtype=np.float32)

    t_grass = np.clip(soil_under * 1.35 - 0.15, 0.0, 1.0)[..., None]
    blade_col = moss_under * (1.0 - t_grass) + green_olive * t_grass
    albedo = moss_under * (1.0 - 0.85 * blade_mask[..., None]) + blade_col * (0.85 * blade_mask[..., None])
    crown_thatch = np.clip(0.62 * thatch_mask + 0.56 * clump_mound * blade_mask, 0.0, 1.0)[..., None]
    albedo = albedo * (1.0 - 0.66 * crown_thatch) + straw_crown * (0.66 * crown_thatch)
    albedo = albedo * (1.0 - 0.72 * earth_gap[..., None]) + earth_dark * (0.72 * earth_gap[..., None])
    albedo = albedo * (1.0 - 0.58 * pebble_mask[..., None]) + gravel_col * (0.58 * pebble_mask[..., None])
    albedo = albedo * (0.78 + 0.42 * height[..., None])

    roughness = 0.92 - 0.11 * blade_mask + 0.04 * earth_gap - 0.07 * pebble_mask
    roughness = np.clip(roughness, 0.76, 0.96)

    return save_surface_maps("turf_v3", albedo, height, normal_strength=7.4, roughness_float=roughness)


def generate_soil_v2() -> Dict[str, object]:
    """Generate compacted Triund trail tread with angular slate/quartz gravel lag & boot-scuffed ruts."""
    base_fbm = periodic_fbm(TEX_SIZE, ((3, 0.16), (7, 0.24), (16, 0.28), (32, 0.20), (64, 0.12)), seed_base=1409)
    fine_grain = periodic_fbm(TEX_SIZE, ((32, 0.30), (64, 0.35), (128, 0.35)), seed_base=1427)
    rut_u = periodic_fbm(TEX_SIZE, ((2, 0.45), (5, 0.35), (12, 0.20)), seed_base=1447)
    grit_h, grit_mask = periodic_angular_grit(TEX_SIZE, count=220, seed=1471)

    # Exposed slate/quartz clasts along boot-compacted hollows + dusty silt accumulation
    dust_fill = np.clip((fine_grain - 0.18) * 1.25, 0.25, 0.95)
    visible_grit = np.clip(grit_mask * (0.45 + 0.55 * dust_fill), 0.0, 1.0)
    height = np.clip(0.42 * base_fbm + 0.16 * rut_u + 0.16 * fine_grain + 0.36 * grit_h, 0.0, 1.0)

    # Spans linear luminance [0.068..0.155] around terrain_detail.gdshader reference_luma=0.11
    loam_dark = np.array([0.29, 0.23, 0.17], dtype=np.float32)
    loam_mid = np.array([0.45, 0.37, 0.28], dtype=np.float32)
    loam_dust = np.array([0.51, 0.43, 0.33], dtype=np.float32)
    gravel_slate = np.array([0.41, 0.41, 0.39], dtype=np.float32)
    gravel_pale = np.array([0.54, 0.52, 0.48], dtype=np.float32)

    mix_t = np.clip((0.65 * base_fbm + 0.35 * rut_u - 0.18) * 1.5, 0.0, 1.0)[..., None]
    albedo = loam_dark * (1.0 - mix_t) + loam_mid * mix_t
    dry_crest = np.clip((height - 0.54) * 2.2, 0.0, 1.0)[..., None]
    albedo = albedo * (1.0 - 0.45 * dry_crest) + loam_dust * (0.45 * dry_crest)
    albedo = albedo * (0.86 + 0.28 * fine_grain[..., None])

    gravel_mix = np.where((fine_grain > 0.56)[..., None], gravel_pale, gravel_slate)
    albedo = albedo * (1.0 - 0.78 * visible_grit[..., None]) + gravel_mix * (0.78 * visible_grit[..., None])

    roughness = 0.90 + 0.06 * (1.0 - base_fbm) - 0.18 * visible_grit
    roughness = np.clip(roughness, 0.68, 0.96)

    return save_surface_maps("soil_v2", albedo, height, normal_strength=6.6, roughness_float=roughness)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Triund ground surface PBR textures.")
    parser.add_argument("--variant", choices=("v1", "v2", "v3", "soil_v2"), default="v1")
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if args.variant == "soil_v2":
        soil_v2 = generate_soil_v2()
        manifest_soil_v2 = {
            "name": "Triund Compacted Trail Soil & Gravel Lag Pack (soil_v2)",
            "license": "Project-original procedural assets (CC0-compatible)",
            "resolution_px": [TEX_SIZE, TEX_SIZE],
            "tile_world_scale_m": TILE_WORLD_M,
            "recommended_godot_repeats_on_200m_terrain": 100.0,
            "normal_convention": "OpenGL tangent-space (+X right, +Y up, +Z out)",
            "surfaces": {"soil_v2": soil_v2},
            "notes": "Preserves soil_*, turf_*, turf_v2_*, turf_v3_*, slate_* unchanged. Calibrated to runtime/terrain_detail.gdshader soil reference_luma=0.11.",
        }
        s_path = OUT_DIR / "surfaces_soil_v2.manifest.json"
        s_path.write_text(json.dumps(manifest_soil_v2, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(manifest_soil_v2, indent=2))
        return
    if args.variant == "v3":
        turf_v3 = generate_turf_v3()
        manifest_v3 = {
            "name": "Triund Terracette-Tussock Turf Detail Pack (v3)",
            "license": "Project-original procedural assets (CC0-compatible)",
            "resolution_px": [TEX_SIZE, TEX_SIZE],
            "tile_world_scale_m": TILE_WORLD_M,
            "recommended_godot_repeats_on_200m_terrain": 100.0,
            "normal_convention": "OpenGL tangent-space (+X right, +Y up, +Z out)",
            "surfaces": {"turf_v3": turf_v3},
            "notes": "Preserves soil_*, turf_*, turf_v2_*, slate_* unchanged. Calibrated to runtime/terrain_detail.gdshader reference_luma=0.068.",
        }
        v3_path = OUT_DIR / "surfaces_v3.manifest.json"
        v3_path.write_text(json.dumps(manifest_v3, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(manifest_v3, indent=2))
        return
    if args.variant == "v2":
        turf_v2 = generate_turf_v2()
        manifest_v2 = {
            "name": "Triund Open-Meadow Turf Detail Pack (v2)",
            "license": "Project-original procedural assets (CC0-compatible)",
            "resolution_px": [TEX_SIZE, TEX_SIZE],
            "tile_world_scale_m": TILE_WORLD_M,
            "recommended_godot_repeats_on_200m_terrain": 100.0,
            "normal_convention": "OpenGL tangent-space (+X right, +Y up, +Z out)",
            "surfaces": {"turf_v2": turf_v2},
            "notes": "Preserves soil_*, turf_*, slate_* v1 unchanged. Compatible with runtime/terrain_detail.gdshader turf_color / turf_normal / turf_roughness slots.",
        }
        v2_path = OUT_DIR / "surfaces_v2.manifest.json"
        v2_path.write_text(json.dumps(manifest_v2, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(manifest_v2, indent=2))
        return

    surfaces = {
        "soil": generate_soil(),
        "turf": generate_turf(),
        "slate": generate_slate(),
    }

    manifest = {
        "name": "Triund Ground Surface Material Pack (Soil, Alpine Turf, Kangra Slate)",
        "license": "Project-original procedural assets (CC0-compatible)",
        "resolution_px": [TEX_SIZE, TEX_SIZE],
        "tile_world_scale_m": TILE_WORLD_M,
        "recommended_godot_repeats_on_200m_terrain": 100.0,
        "normal_convention": "OpenGL tangent-space (+X right, +Y up, +Z out)",
        "color_spaces": {
            "albedo": "sRGB (Godot hint source_color)",
            "normal": "Linear RGB (Godot hint_normal)",
            "roughness": "Linear grayscale (sampled directly in shader or StandardMaterial3D roughness_texture)",
        },
        "surfaces": surfaces,
        "preview_script": "assets/surfaces/render_surfaces_preview.py",
        "preview_image": "assets/surfaces/surfaces_comparison_preview.png",
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
