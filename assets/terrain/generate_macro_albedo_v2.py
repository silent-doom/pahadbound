#!/usr/bin/env python3
"""Generate versioned macro terrain albedo refinement (v2) from existing Triund terrain data.

Reads ONLY:
- assets/terrain/triund_mesh_data.json (1.0 m grid heightfield & smoothed centerline; preserved untouched)

Writes ONLY:
- assets/terrain/triund_terrain_albedo_v2.png (2048 x 2048 sRGB albedo; ~9.77 cm/px)
- assets/terrain/triund_terrain_albedo_v2.stats.json (palette, linear shader class, and slope coverage checks)

Shader compatibility contract (runtime/terrain_detail.gdshader):
- Input texture sampled in linear space (`source_color`).
- `soil` class:  R_lin - G_lin in [0.012, 0.065] (ONLY emitted within ~1.4 m of trail centerline).
- `turf` class:  G_lin - R_lin in [0.004, 0.045] and not warm soil.
- `slate` class: remaining neutral/cool/slightly-warm rock & humus pixels with R_lin - G_lin < 0.012
  so off-trail rock/humus tones are never overridden by the runtime shader's distance_to_trail mask.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Dict

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
TERRAIN_DIR = ROOT / "assets" / "terrain"
DEFAULT_MESH_DATA_IN = TERRAIN_DIR / "triund_mesh_data.json"
DEFAULT_ALBEDO_OUT = TERRAIN_DIR / "triund_terrain_albedo_v2.png"
DEFAULT_STATS_OUT = TERRAIN_DIR / "triund_terrain_albedo_v2.stats.json"


def smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / max(edge1 - edge0, 1e-6), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def gauss_smooth_2d(arr: np.ndarray, sp: float, sigma: float) -> np.ndarray:
    r = int(math.ceil(3.0 * sigma / sp))
    k = np.exp(-0.5 * ((np.arange(-r, r + 1) * sp) / sigma) ** 2)
    k = k / np.sum(k)
    pad_x = np.pad(arr, ((0, 0), (r, r)), mode="edge")
    tmp = np.apply_along_axis(lambda row: np.convolve(row, k, mode="valid"), 1, pad_x)
    pad_y = np.pad(tmp, ((r, r), (0, 0)), mode="edge")
    return np.apply_along_axis(lambda col: np.convolve(col, k, mode="valid"), 0, pad_y)


def value_noise_2d(h: int, w: int, scale_px: float, seed: int, periodic: bool = False) -> np.ndarray:
    rng = np.random.default_rng(seed)
    gh = max(3, int(round(h / scale_px)))
    gw = max(3, int(round(w / scale_px)))
    grid = rng.random((gh, gw), dtype=np.float32)
    if periodic:
        # Tile periodically so wrapped domain lookups never show a seam
        ys = np.linspace(0.0, float(gh), h, endpoint=False, dtype=np.float32)
        xs = np.linspace(0.0, float(gw), w, endpoint=False, dtype=np.float32)
        yi = np.floor(ys).astype(int) % gh
        xi = np.floor(xs).astype(int) % gw
        yi1 = (yi + 1) % gh
        xi1 = (xi + 1) % gw
    else:
        ys = np.linspace(0.0, gh - 1.001, h, dtype=np.float32)
        xs = np.linspace(0.0, gw - 1.001, w, dtype=np.float32)
        yi = np.floor(ys).astype(int)
        xi = np.floor(xs).astype(int)
        yi1 = np.minimum(yi + 1, gh - 1)
        xi1 = np.minimum(xi + 1, gw - 1)
    dy = (ys - np.floor(ys))[:, None]
    dx = (xs - np.floor(xs))[None, :]
    dy = dy * dy * (3.0 - 2.0 * dy)
    dx = dx * dx * (3.0 - 2.0 * dx)
    n00 = grid[yi[:, None], xi[None, :]]
    n01 = grid[yi[:, None], xi1[None, :]]
    n10 = grid[yi1[:, None], xi[None, :]]
    n11 = grid[yi1[:, None], xi1[None, :]]
    return (1.0 - dy) * ((1.0 - dx) * n00 + dx * n01) + dy * ((1.0 - dx) * n10 + dx * n11)


def fbm_2d(
    size: int,
    scales_px: list[float],
    seed: int,
    persistence: float = 0.52,
    periodic: bool = False,
) -> np.ndarray:
    acc = np.zeros((size, size), dtype=np.float32)
    amp = 1.0
    norm = 0.0
    for idx, sc in enumerate(scales_px):
        acc += amp * value_noise_2d(size, size, sc, seed + idx * 41, periodic=periodic)
        norm += amp
        amp *= persistence
    return acc / norm


def sample_noise_at_coords(field: np.ndarray, u_coord: np.ndarray, v_coord: np.ndarray) -> np.ndarray:
    """Periodic bilinear lookup into a 2D noise field for domain-warped geological bands."""
    h, w = field.shape
    fx = np.mod(u_coord, 1.0) * (w - 1.0)
    fy = np.mod(v_coord, 1.0) * (h - 1.0)
    ix = np.floor(fx).astype(int)
    iy = np.floor(fy).astype(int)
    ix1 = (ix + 1) % w
    iy1 = (iy + 1) % h
    dx = fx - ix
    dy = fy - iy
    return (
        (1.0 - dy) * ((1.0 - dx) * field[iy, ix] + dx * field[iy, ix1])
        + dy * ((1.0 - dx) * field[iy1, ix] + dx * field[iy1, ix1])
    )


def compute_trail_distance_grid(gx: np.ndarray, gy: np.ndarray, centerline: list[dict]) -> np.ndarray:
    p0 = np.array([[p["x"], p["y"]] for p in centerline[:-1]], dtype=np.float64)
    p1 = np.array([[p["x"], p["y"]] for p in centerline[1:]], dtype=np.float64)
    seg_v = p1 - p0
    seg_l2 = np.sum(seg_v * seg_v, axis=1) + 1e-12
    flat_xy = np.column_stack([gx.ravel(), gy.ravel()])
    min_dist = np.empty(flat_xy.shape[0], dtype=np.float64)
    chunk = 4096
    for start in range(0, flat_xy.shape[0], chunk):
        pts_c = flat_xy[start : start + chunk][:, None, :]
        ap = pts_c - p0[None, :, :]
        t = np.clip(np.sum(ap * seg_v[None, :, :], axis=2) / seg_l2[None, :], 0.0, 1.0)
        proj = p0[None, :, :] + t[:, :, None] * seg_v[None, :, :]
        d2 = np.sum((pts_c - proj) ** 2, axis=2)
        min_dist[start : start + chunk] = np.sqrt(np.min(d2, axis=1))
    return min_dist.reshape(gx.shape).astype(np.float32)


def generate_macro_albedo_v2(
    tex_size: int = 2048,
    mesh_data_in: Path = DEFAULT_MESH_DATA_IN,
    albedo_out: Path = DEFAULT_ALBEDO_OUT,
    stats_out: Path = DEFAULT_STATS_OUT,
    palette: str = "v2",
) -> Dict[str, object]:
    payload = json.loads(mesh_data_in.read_text(encoding="utf-8"))
    g = payload["grid"]
    z_grid = np.array(g["z"], dtype=np.float64)
    xmin, xmax = float(g["x_min"]), float(g["x_max"])
    ymin, ymax = float(g["y_min"]), float(g["y_max"])
    sp = float(g["spacing_m"])
    nx, ny = int(g["nx"]), int(g["ny"])

    xs = np.linspace(xmin, xmax, nx)
    ys = np.linspace(ymin, ymax, ny)
    gx, gy = np.meshgrid(xs, ys)

    # Distance to trail centerline on the 1 m grid
    dist_grid = compute_trail_distance_grid(gx, gy, payload["centerline"])

    # Compute both raw surface slope and macro pre-bench slope/curvature so the 5 m bench cut
    # does not force an artificial green-or-grey border halo along the path.
    gy_raw, gx_raw = np.gradient(z_grid, sp, sp)
    slope_raw = np.hypot(gx_raw, gy_raw).astype(np.float32)

    z_macro = gauss_smooth_2d(z_grid, sp=sp, sigma=6.5)
    gy_mac, gx_mac = np.gradient(z_macro, sp, sp)
    slope_macro = np.hypot(gx_mac, gy_mac).astype(np.float32)

    z_broad = gauss_smooth_2d(z_grid, sp=sp, sigma=16.0)
    # Positive convexity = protruding rocky ribs/spurs; negative = sheltered grassy hollows
    convexity = np.clip((z_macro - z_broad) / 2.2, -1.0, 1.0).astype(np.float32)
    # Cutbank exposure within ~1.0-5.5 m of bench cut
    cutbank = np.clip((slope_raw - slope_macro) * 2.4, 0.0, 1.0).astype(np.float32)

    # Bilinearly upsample topographic fields to 2048 x 2048 (~9.77 cm/texel)
    tx = np.linspace(xmin, xmax, tex_size, dtype=np.float32)
    ty = np.linspace(ymin, ymax, tex_size, dtype=np.float32)
    tgx, tgy = np.meshgrid(tx, ty)

    fx_t = np.clip((tgx - xmin) / sp, 0.0, nx - 1.001)
    fy_t = np.clip((tgy - ymin) / sp, 0.0, ny - 1.001)
    ix_t = np.floor(fx_t).astype(int)
    iy_t = np.floor(fy_t).astype(int)
    dx_t = fx_t - ix_t
    dy_t = fy_t - iy_t

    def upsample(arr2d: np.ndarray) -> np.ndarray:
        return (
            (1.0 - dy_t) * ((1.0 - dx_t) * arr2d[iy_t, ix_t] + dx_t * arr2d[iy_t, ix_t + 1])
            + dy_t * ((1.0 - dx_t) * arr2d[iy_t + 1, ix_t] + dx_t * arr2d[iy_t + 1, ix_t + 1])
        ).astype(np.float32)

    dist_hi = upsample(dist_grid)
    z_hi = upsample(z_macro)
    slope_hi = upsample(slope_macro)
    conv_hi = upsample(convexity)
    cut_hi = upsample(cutbank)

    # Multi-scale isotropic + anisotropic geological fields
    # Approx. WNW-ESE Dhauladhar slate strike (~118 deg) for elongated ledges & ribs
    strike = math.radians(118.0)
    u_world = (tgx - xmin) / (xmax - xmin)
    v_world = (tgy - ymin) / (ymax - ymin)
    n_warp_u = fbm_2d(tex_size, [320, 160, 80], seed=301) - 0.5
    n_warp_v = fbm_2d(tex_size, [320, 160, 80], seed=307) - 0.5
    u_rot = (u_world * math.cos(strike) + v_world * math.sin(strike)) * 1.4 + n_warp_u * 0.18
    v_rot = (-u_world * math.sin(strike) + v_world * math.cos(strike)) * 4.5 + n_warp_v * 0.24

    n_coarse = fbm_2d(tex_size, [512, 256, 128], seed=411)
    n_med = fbm_2d(tex_size, [192, 96, 48, 24], seed=523)
    n_fine = fbm_2d(tex_size, [32, 16, 8], seed=631)
    n_foliation = fbm_2d(tex_size, [256, 128, 64, 32, 16], seed=743, periodic=True)
    bands = sample_noise_at_coords(n_foliation, u_rot, v_rot)

    # 1. Rock vs Turf distribution tuned to Triund field steepness (30-42 deg slopes still hold turf!)
    # Less uniform slope dominance: combine slope with curvature, strike bands, and ledge pockets
    # so 35-42 deg faces display distinct exposed Kangra slate outcrops alongside ~40% olive/straw turf pockets.
    outcrop_driver = (
        0.58 * slope_hi
        + 0.24 * conv_hi
        + 0.42 * (bands - 0.44)
        + 0.32 * (n_coarse - 0.48)
        + 0.26 * (n_med - 0.48)
        + 0.18 * cut_hi * smoothstep(0.9, 2.2, dist_hi) * (1.0 - smoothstep(3.5, 6.0, dist_hi))
    )
    rock_frac = smoothstep(0.26, 0.60, outcrop_driver)
    # Break smooth turf with intermittent slate ribs & talus tongues even near trail cutbanks
    crag_islands = smoothstep(0.50, 0.68, 0.62 * bands + 0.38 * n_med + 0.16 * conv_hi + 0.12 * cut_hi)
    rock_frac = np.clip(np.maximum(rock_frac, 0.92 * crag_islands * smoothstep(0.24, 0.50, slope_hi)), 0.0, 1.0)
    # Allow grass tussocks & earth ledges to persist in pockets on steep 32-43 deg faces (visual audit refs 4 & 5)
    tuft_pockets = smoothstep(0.58, 0.80, 0.58 * n_med + 0.42 * (1.0 - bands) - 0.18 * conv_hi)
    rock_frac = np.clip(rock_frac * (1.0 - 0.48 * tuft_pockets * (1.0 - smoothstep(0.88, 1.08, slope_hi))), 0.0, 1.0)

    # Restrained Dhauladhar palette in sRGB (carefully calibrated in linear RGB against terrain_detail.gdshader):
    if palette in ("v4", "v5", "v6", "v7"):
        # Photo-guided Triund corridor calibration (8680899352 / 8679784957 / 8680894554, CC BY-SA 2.0):
        # Muted olive-straw tussocks (preserving G_lin - R_lin >= 0.008 for Godot turf_normal), dusty taupe-slate tread, high crag contrast.
        c_turf_deep = np.array([0.132, 0.205, 0.098], dtype=np.float32)[None, None, :] if palette in ("v6", "v7") else np.array([0.152, 0.222, 0.112], dtype=np.float32)[None, None, :]
        c_turf_olive = np.array([0.205, 0.275, 0.145], dtype=np.float32)[None, None, :]
        c_turf_straw = (
            np.array([0.295, 0.335, 0.188], dtype=np.float32)[None, None, :]
            if palette in ("v6", "v7")
            else (
                np.array([0.296, 0.302, 0.200], dtype=np.float32)[None, None, :]
                if palette == "v5"
                else np.array([0.272, 0.292, 0.188], dtype=np.float32)[None, None, :]
            )
        )

        c_slate_dark = np.array([0.145, 0.152, 0.158], dtype=np.float32)[None, None, :]
        c_slate_mid = np.array([0.258, 0.264, 0.258], dtype=np.float32)[None, None, :]
        c_slate_warm = np.array([0.338, 0.332, 0.302], dtype=np.float32)[None, None, :]
        c_slate_light = np.array([0.425, 0.420, 0.402], dtype=np.float32)[None, None, :]
        c_earth_humus = (
            np.array([0.232, 0.226, 0.174], dtype=np.float32)[None, None, :]
            if palette in ("v5", "v6", "v7")
            else np.array([0.242, 0.232, 0.184], dtype=np.float32)[None, None, :]
        )
    else:
        # v2/v3 palette: Turf G_lin - R_lin in [0.014, 0.042]; Rock R_lin - G_lin <= 0.008.
        c_turf_deep = np.array([0.140, 0.218, 0.092], dtype=np.float32)[None, None, :]
        c_turf_olive = np.array([0.182, 0.268, 0.118], dtype=np.float32)[None, None, :]
        c_turf_straw = np.array([0.238, 0.265, 0.148], dtype=np.float32)[None, None, :]

        c_slate_dark = np.array([0.165, 0.172, 0.176], dtype=np.float32)[None, None, :]
        c_slate_mid = np.array([0.262, 0.268, 0.254], dtype=np.float32)[None, None, :]
        c_slate_warm = np.array([0.330, 0.322, 0.282], dtype=np.float32)[None, None, :]
        c_slate_light = np.array([0.402, 0.395, 0.372], dtype=np.float32)[None, None, :]
        c_earth_humus = np.array([0.228, 0.220, 0.166], dtype=np.float32)[None, None, :]

    # Compose variegated olive turf + dry straw thatch + dark root-humus pockets
    turf_tone_w = smoothstep(0.30, 0.72, 0.6 * n_med + 0.4 * n_coarse)[..., None]
    straw_w = smoothstep(0.46, 0.78, 0.55 * n_med + 0.45 * n_fine - 0.18 * conv_hi)[..., None]
    humus_w = smoothstep(0.58, 0.80, 0.6 * n_fine + 0.4 * (1.0 - n_med))[..., None] * 0.45
    turf_col = (1.0 - turf_tone_w) * c_turf_deep + turf_tone_w * c_turf_olive
    turf_col = (1.0 - 0.55 * straw_w) * turf_col + (0.55 * straw_w) * c_turf_straw
    turf_col = (1.0 - humus_w) * turf_col + humus_w * c_earth_humus

    if palette in ("v5", "v6", "v7"):
        # Open-meadow organic patch mosaic (wp 90 & 135 gentle turf breakup from 8679784957 / 8680894554):
        # Adds non-banded winter-cured golden straw patches, dark earth wear pockets, and emergent slate knuckles.
        meadow_mask = 1.0 - smoothstep(0.28, 0.62, slope_hi)
        n_patch = fbm_2d(tex_size, [160, 80, 40, 20], seed=821)
        n_detail_patch = fbm_2d(tex_size, [64, 32, 16, 8], seed=853)
        if palette in ("v6", "v7"):
            # Broken, staggered contour tussock clusters + golden-straw/olive mosaic + gravelly grazing lanes (zero tiger-striping)
            terr_phase = z_hi * 0.48 + (n_med - 0.5) * 4.20 + (n_coarse - 0.5) * 3.10 + (n_fine - 0.5) * 1.15
            terr_wave = 0.5 + 0.5 * np.sin(terr_phase * math.tau)
            patch_gate = smoothstep(0.28, 0.72, 0.55 * n_detail_patch + 0.45 * n_med)
            terr_crown = smoothstep(0.45, 0.80, terr_wave * (0.45 + 0.55 * patch_gate) + 0.28 * (n_fine - 0.5))
            terr_riser = smoothstep(0.62, 0.88, (1.0 - terr_wave) * (0.40 + 0.60 * patch_gate) + 0.22 * (n_fine - 0.5))
            swath_straw = smoothstep(0.36, 0.70, 0.52 * n_patch + 0.28 * n_coarse + 0.20 * n_detail_patch)
            straw_blend = np.clip(0.68 * swath_straw + 0.32 * terr_crown, 0.0, 1.0)[..., None] * meadow_mask[..., None]
            riser_shadow = (terr_riser * meadow_mask * 0.34)[..., None]
            c_terr_shadow = np.array([0.125, 0.168, 0.092], dtype=np.float32)[None, None, :]
            turf_col = (1.0 - 0.84 * straw_blend) * turf_col + (0.84 * straw_blend) * c_turf_straw
            turf_col = (1.0 - riser_shadow) * turf_col + riser_shadow * c_terr_shadow

            # Meandering gravelly grazing pockets & exposed earth seams (preserving strong G>=R turf coverage)
            scar_w = (
                meadow_mask
                * smoothstep(0.64, 0.84, 0.48 * (1.0 - n_patch) + 0.34 * n_detail_patch + 0.18 * n_fine)
                * 0.46
            )[..., None]
            c_meadow_humus = np.array([0.210, 0.228, 0.172], dtype=np.float32)[None, None, :]
            turf_col = (1.0 - scar_w) * turf_col + scar_w * c_meadow_humus

            meadow_knuckle = (
                meadow_mask
                * smoothstep(0.60, 0.81, 0.44 * n_detail_patch + 0.34 * bands + 0.22 * conv_hi)
                * 0.62
            )
            rock_frac = np.clip(np.maximum(rock_frac, meadow_knuckle), 0.0, 1.0)
        else:
            meadow_straw_w = (
                meadow_mask
                * smoothstep(0.36, 0.72, 0.52 * n_patch + 0.30 * n_coarse + 0.18 * n_detail_patch)
            )[..., None]
            meadow_earth_w = (
                meadow_mask
                * smoothstep(0.58, 0.82, 0.48 * (1.0 - n_patch) + 0.34 * n_detail_patch + 0.18 * n_fine)
                * 0.52
            )[..., None]
            turf_col = (1.0 - 0.74 * meadow_straw_w) * turf_col + (0.74 * meadow_straw_w) * c_turf_straw
            turf_col = (1.0 - meadow_earth_w) * turf_col + meadow_earth_w * c_earth_humus

            meadow_knuckle = (
                meadow_mask
                * smoothstep(0.62, 0.82, 0.44 * n_detail_patch + 0.34 * bands + 0.22 * conv_hi)
                * 0.58
            )
            rock_frac = np.clip(np.maximum(rock_frac, meadow_knuckle), 0.0, 1.0)

    # Compose stratified Kangra slate (charcoal seams, chlorite grey-green, warm iron/dusty rock, cleavage highlights)
    strata_w = smoothstep(0.28, 0.72, bands)
    crevice_w = (1.0 - smoothstep(0.18, 0.44, 0.65 * bands + 0.35 * n_fine))[..., None]
    warm_slate_w = smoothstep(0.42, 0.76, 0.6 * n_coarse + 0.4 * n_med)[..., None]
    high_slate_w = smoothstep(0.62, 0.86, strata_w * 0.7 + n_fine * 0.3 + 0.15 * conv_hi)[..., None]
    rock_earth_w = smoothstep(0.55, 0.82, (1.0 - strata_w) * 0.5 + n_fine * 0.5)[..., None] * 0.40

    rock_col = (1.0 - warm_slate_w) * c_slate_mid + warm_slate_w * c_slate_warm
    rock_col = (1.0 - 0.75 * crevice_w) * rock_col + (0.75 * crevice_w) * c_slate_dark
    rock_col = (1.0 - 0.55 * high_slate_w) * rock_col + (0.55 * high_slate_w) * c_slate_light
    rock_col = (1.0 - rock_earth_w) * rock_col + rock_earth_w * c_earth_humus

    hillside = (1.0 - rock_frac[..., None]) * turf_col + rock_frac[..., None] * rock_col

    # 2. Natural trail margin (~1.0-1.35 m width, irregular trampled dirt/straw/gravel verge instead of green halo)
    if palette in ("v4", "v5", "v6", "v7"):
        c_dirt_core = np.array([0.382, 0.336, 0.270], dtype=np.float32)[None, None, :]
        c_dirt_trampled = np.array([0.340, 0.318, 0.278], dtype=np.float32)[None, None, :]
    else:
        c_dirt_core = np.array([0.435, 0.335, 0.225], dtype=np.float32)[None, None, :]
        c_dirt_trampled = np.array([0.345, 0.275, 0.195], dtype=np.float32)[None, None, :]

    if palette == "v7":
        # Compacted tread with ragged gravel spill-out and encroaching tussock bites (dist_hi <= 1.45 m for warm soil)
        trail_jitter = (n_fine - 0.5) * 0.50 + (n_med - 0.5) * 0.52 + (n_coarse - 0.5) * 0.28
        trail_core = (1.0 - smoothstep(0.36, 0.84, dist_hi + trail_jitter * 0.85))[..., None]
        trail_shldr = (1.0 - smoothstep(0.76, 1.30, dist_hi + trail_jitter))[..., None]
        # Verge spills (clipped at 1.42 m for warm soil while extending slate/straw grit bites out to ~2.2 m cleanly)
        verge_band = smoothstep(0.55, 1.02, dist_hi + trail_jitter * 0.65) * (1.0 - smoothstep(1.35, 2.25, dist_hi))
        verge_pocket = smoothstep(0.32, 0.68, 0.56 * n_fine + 0.44 * bands)
        verge_mix = (verge_band * verge_pocket)[..., None] * 0.86
        # Neutral dark earth & slate-grit verge (G >= R so it triggers slate grit & turf rather than soil leak!)
        verge_col = 0.42 * c_slate_light + 0.34 * c_turf_straw + 0.24 * c_slate_dark
        hillside = (1.0 - verge_mix) * hillside + verge_mix * verge_col

        # Tread micro-texture: warm dusty loam (strong R_lin - G_lin -> soil_v2 detail) + angular slate rubble lag
        c_rut_dark = np.array([0.325, 0.275, 0.212], dtype=np.float32)[None, None, :]
        c_tread_warm = np.array([0.412, 0.342, 0.256], dtype=np.float32)[None, None, :]
        rut_var = smoothstep(0.28, 0.72, 0.52 * n_med + 0.48 * n_fine)[..., None]
        dirt_col = (1.0 - rut_var) * c_rut_dark + rut_var * c_tread_warm
        dirt_col = (1.0 - trail_core) * c_dirt_trampled + trail_core * dirt_col
        grit_mask = smoothstep(0.60, 0.78, n_fine * 0.68 + bands * 0.32)[..., None] * 0.40
        dirt_col = (1.0 - grit_mask) * dirt_col + grit_mask * c_slate_light
        # Scattered stray slate pebbles & dust tufts along the shoulder edge
        spill_pebble = (
            trail_shldr
            * (1.0 - trail_core)
            * smoothstep(0.45, 0.70, n_fine * 0.65 + (1.0 - bands) * 0.35)[..., None]
            * 0.58
        )
        dirt_col = (1.0 - spill_pebble) * dirt_col + spill_pebble * c_slate_mid
        albedo = (1.0 - trail_shldr) * hillside + trail_shldr * dirt_col
    else:
        trail_jitter = (n_fine - 0.5) * 0.30 + (n_med - 0.5) * 0.24
        trail_core = (1.0 - smoothstep(0.45, 0.92, dist_hi + trail_jitter))[..., None]
        trail_shldr = (1.0 - smoothstep(0.82, 1.32, dist_hi + trail_jitter))[..., None]
        verge_band = smoothstep(0.80, 1.25, dist_hi) * (1.0 - smoothstep(1.30, 2.35, dist_hi))
        verge_mix = (verge_band * smoothstep(0.32, 0.78, n_fine))[..., None] * 0.65

        verge_col = 0.55 * c_earth_humus + 0.30 * c_turf_straw + 0.15 * c_slate_mid
        hillside = (1.0 - verge_mix) * hillside + verge_mix * verge_col

        dirt_col = (1.0 - trail_core) * c_dirt_trampled + trail_core * c_dirt_core
        if palette in ("v4", "v5", "v6"):
            # Add scattered fractured pale slate rubble grit & flagstones across compacted trailbed
            grit_mask = smoothstep(0.58, 0.76, n_fine * 0.72 + bands * 0.28)[..., None] * 0.55
            dirt_col = (1.0 - grit_mask) * dirt_col + grit_mask * c_slate_light
        albedo = (1.0 - trail_shldr) * hillside + trail_shldr * dirt_col

    # Restrained fine macro micro-modulation (+/-10%) without exceeding linear encoding bounds
    grain = (0.90 + 0.20 * n_fine)[..., None]
    albedo_srgb = np.clip(albedo * grain, 0.0, 1.0)
    albedo_u8 = np.round(albedo_srgb * 255.0).astype(np.uint8)

    # Flip Y so v=0 aligns with y_min (identical UV orientation to triund_terrain_albedo.png)
    img_out = albedo_u8[::-1, :, :]
    Image.fromarray(img_out, mode="RGB").save(albedo_out, optimize=True)

    # Compute verification metrics in linear RGB matching runtime/terrain_detail.gdshader
    lin = (albedo_srgb.astype(np.float64)) ** 2.2
    rg = lin[:, :, 0] - lin[:, :, 1]
    gr = lin[:, :, 1] - lin[:, :, 0]
    soil_w = np.clip((rg - 0.012) / (0.065 - 0.012), 0.0, 1.0)
    soil_w = soil_w * soil_w * (3.0 - 2.0 * soil_w)
    turf_w = np.clip((gr - 0.004) / (0.045 - 0.004), 0.0, 1.0)
    turf_w = turf_w * turf_w * (3.0 - 2.0 * turf_w) * (1.0 - soil_w)
    slate_w = np.maximum(0.0, 1.0 - soil_w - turf_w)

    # Near-start FOV slice: X in [-30, 40], Y in [-10, 60]
    c0, c1 = int((-30.0 - xmin) / (xmax - xmin) * tex_size), int((40.0 - xmin) / (xmax - xmin) * tex_size)
    r0, r1 = int((-10.0 - ymin) / (ymax - ymin) * tex_size), int((60.0 - ymin) / (ymax - ymin) * tex_size)
    stats = {
        "output_texture": str(albedo_out.resolve().relative_to(ROOT)),
        "resolution": [tex_size, tex_size],
        "texel_scale_cm": round((xmax - xmin) / tex_size * 100.0, 2),
        "source_mesh_data": str(mesh_data_in.resolve().relative_to(ROOT)),
        "full_patch_class_fractions": {
            "soil": round(float(soil_w.mean()), 4),
            "turf": round(float(turf_w.mean()), 4),
            "slate_and_humus": round(float(slate_w.mean()), 4),
            "off_trail_warm_soil_leak": round(float(((rg > 0.012) & (dist_hi > 1.45)).mean()), 6),
        },
        "near_start_view_class_fractions": {
            "bounds_xy_m": [[-30, 40], [-10, 60]],
            "soil": round(float(soil_w[r0:r1, c0:c1].mean()), 4),
            "turf": round(float(turf_w[r0:r1, c0:c1].mean()), 4),
            "slate_and_humus": round(float(slate_w[r0:r1, c0:c1].mean()), 4),
        },
        "srgb_mean_off_trail": [round(float(albedo_srgb[dist_hi > 2.0, c].mean()), 3) for c in range(3)],
    }
    stats_out.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    return stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate v2/v3/v4 macro hillside albedo from terrain mesh data.")
    parser.add_argument("--mesh-in", type=Path, default=DEFAULT_MESH_DATA_IN)
    parser.add_argument("--out-albedo", type=Path, default=DEFAULT_ALBEDO_OUT)
    parser.add_argument("--out-stats", type=Path, default=DEFAULT_STATS_OUT)
    parser.add_argument("--palette", choices=("v2", "v4", "v5", "v6", "v7"), default="v2")
    args = parser.parse_args()
    result = generate_macro_albedo_v2(
        mesh_data_in=args.mesh_in,
        albedo_out=args.out_albedo,
        stats_out=args.out_stats,
        palette=args.palette,
    )
    print(json.dumps(result, indent=2))
