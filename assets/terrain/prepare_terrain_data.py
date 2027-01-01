#!/usr/bin/env python3
"""Prepare Triund Ridge Approach heightfield, smoothed centerline, rock anchors, and albedo map.

Reads measured data from research/data/triund_segment_data.json and outputs:
- assets/terrain/triund_mesh_data.json (1.25 m terrain grid, smoothed centerline, rock transforms)
- assets/terrain/triund_terrain_albedo.png (2048x2048 restrained soil/grass/rock albedo map)
"""

import json
import math
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
DATA_IN = ROOT / "research" / "data" / "triund_segment_data.json"
OUT_DIR = ROOT / "assets" / "terrain"
OUT_JSON = OUT_DIR / "triund_mesh_data.json"
OUT_ALBEDO = OUT_DIR / "triund_terrain_albedo.png"


def smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def gauss_smooth_1d(arr: np.ndarray, ds: float, sigma: float) -> np.ndarray:
    r = int(math.ceil(3.0 * sigma / ds))
    out = np.copy(arr)
    for i in range(len(arr)):
        j0 = max(0, i - r)
        j1 = min(len(arr), i + r + 1)
        w = np.exp(-0.5 * (((np.arange(j0, j1) - i) * ds) / sigma) ** 2)
        out[i] = np.sum(w * arr[j0:j1]) / np.sum(w)
    return out


def gauss_smooth_2d(arr: np.ndarray, sp: float, sigma: float) -> np.ndarray:
    r = int(math.ceil(3.0 * sigma / sp))
    k = np.exp(-0.5 * ((np.arange(-r, r + 1) * sp) / sigma) ** 2)
    k = k / np.sum(k)
    # Separable 1D passes with edge padding
    pad_x = np.pad(arr, ((0, 0), (r, r)), mode="edge")
    tmp = np.apply_along_axis(lambda row: np.convolve(row, k, mode="valid"), 1, pad_x)
    pad_y = np.pad(tmp, ((r, r), (0, 0)), mode="edge")
    return np.apply_along_axis(lambda col: np.convolve(col, k, mode="valid"), 0, pad_y)


def value_noise_2d(h: int, w: int, scale_px: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    gh = max(2, h // scale_px + 2)
    gw = max(2, w // scale_px + 2)
    grid = rng.random((gh, gw), dtype=np.float32)
    ys = np.linspace(0, gh - 1.001, h, dtype=np.float32)
    xs = np.linspace(0, gw - 1.001, w, dtype=np.float32)
    yi = np.floor(ys).astype(int)
    xi = np.floor(xs).astype(int)
    dy = (ys - yi)[:, None]
    dx = (xs - xi)[None, :]
    dy = dy * dy * (3.0 - 2.0 * dy)
    dx = dx * dx * (3.0 - 2.0 * dx)
    n00 = grid[yi[:, None], xi[None, :]]
    n01 = grid[yi[:, None], xi[None, :] + 1]
    n10 = grid[yi[:, None] + 1, xi[None, :]]
    n11 = grid[yi[:, None] + 1, xi[None, :] + 1]
    return (1 - dy) * ((1 - dx) * n00 + dx * n01) + dy * ((1 - dx) * n10 + dx * n11)


def fbm_2d(size: int, seed: int) -> np.ndarray:
    acc = np.zeros((size, size), dtype=np.float32)
    amp = 0.5
    norm = 0.0
    for oct_i, sc in enumerate([256, 128, 64, 32, 16, 8]):
        acc += amp * value_noise_2d(size, size, sc, seed + oct_i * 37)
        norm += amp
        amp *= 0.5
    return acc / norm


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(DATA_IN, "r", encoding="utf-8") as f:
        src = json.load(f)

    g = src["grid"]
    z_raw = np.array(g["z_local"], dtype=np.float64)
    xmin, ymin, sp_raw = float(g["x_min"]), float(g["y_min"]), float(g["spacing_m"])
    xmax, ymax = float(g["x_max"]), float(g["y_max"])

    def sample_raw(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        fx = np.clip((x - xmin) / sp_raw, 0.0, g["nx"] - 1.0001)
        fy = np.clip((y - ymin) / sp_raw, 0.0, g["ny"] - 1.0001)
        ix = np.floor(fx).astype(int)
        iy = np.floor(fy).astype(int)
        dx = fx - ix
        dy = fy - iy
        return (
            (1.0 - dy) * (1.0 - dx) * z_raw[iy, ix]
            + (1.0 - dy) * dx * z_raw[iy, ix + 1]
            + dy * (1.0 - dx) * z_raw[iy + 1, ix]
            + dy * dx * z_raw[iy + 1, ix + 1]
        )

    # 1. Resample & gently smooth centerline Z over 10m to remove 30m DEM pixel steps
    raw_xy = np.array([[p["x"], p["y"]] for p in src["trail_points"]], dtype=np.float64)
    diffs = np.diff(raw_xy, axis=0)
    s_raw = np.concatenate([[0.0], np.cumsum(np.hypot(diffs[:, 0], diffs[:, 1]))])
    total_s = float(s_raw[-1])

    n_center = int(round(total_s / 2.0)) + 1
    s_unif = np.linspace(0.0, total_s, n_center)
    ds_unif = float(s_unif[1] - s_unif[0])
    cx = np.interp(s_unif, s_raw, raw_xy[:, 0])
    cy = np.interp(s_unif, s_raw, raw_xy[:, 1])

    # Mild XY cleanup only on the 1.1m GPS jitter loop (first 16m), preserving switchback turn
    cx_sm = gauss_smooth_1d(cx, ds_unif, sigma=1.2)
    cy_sm = gauss_smooth_1d(cy, ds_unif, sigma=1.2)
    cx_sm[0], cy_sm[0] = cx[0], cy[0]
    cx_sm[-1], cy_sm[-1] = cx[-1], cy[-1]

    cz_raw = sample_raw(cx_sm, cy_sm)
    cz_sm = gauss_smooth_1d(cz_raw, ds_unif, sigma=10.0)
    cz_sm = cz_sm - cz_sm[0]
    end_corr = (cz_raw[-1] - cz_raw[0]) - cz_sm[-1]
    cz_sm = cz_sm + end_corr * (s_unif / total_s)

    # Recompute cumulative 2D distance along smoothed XY
    c_diffs = np.diff(np.column_stack([cx_sm, cy_sm]), axis=0)
    s_final = np.concatenate([[0.0], np.cumsum(np.hypot(c_diffs[:, 0], c_diffs[:, 1]))])

    # 2. Build 1.0 m terrain grid (201 x 201 = 40,000 quads) for clean diagonal benching
    sp = 1.0
    nx = int(round((xmax - xmin) / sp)) + 1
    ny = int(round((ymax - ymin) / sp)) + 1
    xs = np.linspace(xmin, xmax, nx)
    ys = np.linspace(ymin, ymax, ny)
    gx, gy = np.meshgrid(xs, ys)
    # Smooth 30m bilinear grid slightly (sigma=5.0m) so cell-edge derivative seams disappear
    gz_base = gauss_smooth_2d(sample_raw(gx, gy), sp=sp, sigma=5.0)

    # Compute distance to closest segment along trail polyline (vectorized over segments)
    p0 = np.column_stack([cx_sm[:-1], cy_sm[:-1]])  # (M, 2)
    p1 = np.column_stack([cx_sm[1:], cy_sm[1:]])    # (M, 2)
    seg_v = p1 - p0
    seg_l2 = np.sum(seg_v * seg_v, axis=1) + 1e-12

    flat_xy = np.column_stack([gx.ravel(), gy.ravel()])  # (N, 2)
    # Process in chunks to keep memory tiny
    min_dist = np.empty(flat_xy.shape[0], dtype=np.float64)
    nearest_z = np.empty(flat_xy.shape[0], dtype=np.float64)
    chunk = 4096
    for start in range(0, flat_xy.shape[0], chunk):
        pts_c = flat_xy[start : start + chunk][:, None, :]  # (C, 1, 2)
        ap = pts_c - p0[None, :, :]                         # (C, M, 2)
        t = np.clip(np.sum(ap * seg_v[None, :, :], axis=2) / seg_l2[None, :], 0.0, 1.0)
        proj = p0[None, :, :] + t[:, :, None] * seg_v[None, :, :]
        d2 = np.sum((pts_c - proj) ** 2, axis=2)
        best_m = np.argmin(d2, axis=1)
        idx_c = np.arange(pts_c.shape[0])
        min_dist[start : start + chunk] = np.sqrt(d2[idx_c, best_m])
        best_t = t[idx_c, best_m]
        nearest_z[start : start + chunk] = (1.0 - best_t) * cz_sm[best_m] + best_t * cz_sm[best_m + 1]

    min_dist_2d = min_dist.reshape(ny, nx)
    nearest_z_2d = nearest_z.reshape(ny, nx)

    # Bench-cut footpath: full bench inside half-width 0.95m, blending smoothly out to 5.2m
    bench_w = 1.0 - smoothstep(0.95, 5.2, min_dist_2d)
    # Subtle micro-relief outside the trail so 30m bilinear facets don't look flat
    micro = (fbm_2d(nx, seed=42) - 0.5) * 0.40 * (1.0 - bench_w)
    gz_final = (1.0 - bench_w) * (gz_base + micro) + bench_w * nearest_z_2d

    # Exact terrain elevation sampler on gz_final for rock & centerline grounding
    def sample_final(x: float, y: float) -> float:
        fx = np.clip((x - xmin) / sp, 0.0, nx - 1.0001)
        fy = np.clip((y - ymin) / sp, 0.0, ny - 1.0001)
        ix, iy = int(math.floor(fx)), int(math.floor(fy))
        dx, dy = fx - ix, fy - iy
        return float(
            (1.0 - dy) * (1.0 - dx) * gz_final[iy, ix]
            + (1.0 - dy) * dx * gz_final[iy, ix + 1]
            + dy * (1.0 - dx) * gz_final[iy + 1, ix]
            + dy * dx * gz_final[iy + 1, ix + 1]
        )

    # 3. Generate restrained 2048x2048 terrain albedo texture
    tex_size = 2048
    tx = np.linspace(xmin, xmax, tex_size, dtype=np.float32)
    ty = np.linspace(ymin, ymax, tex_size, dtype=np.float32)
    tgx, tgy = np.meshgrid(tx, ty)

    # Compute slope magnitude from gz_final upsampled to tex_size
    gy_grad, gx_grad = np.gradient(gz_final, sp, sp)
    slope_grid = np.hypot(gx_grad, gy_grad).astype(np.float32)
    # Bilinear upsample trail distance and slope to 2048x2048
    fx_t = np.clip((tgx - xmin) / sp, 0.0, nx - 1.001)
    fy_t = np.clip((tgy - ymin) / sp, 0.0, ny - 1.001)
    ix_t = np.floor(fx_t).astype(int)
    iy_t = np.floor(fy_t).astype(int)
    dx_t = fx_t - ix_t
    dy_t = fy_t - iy_t

    def upsample(arr2d: np.ndarray) -> np.ndarray:
        return (
            (1 - dy_t) * ((1 - dx_t) * arr2d[iy_t, ix_t] + dx_t * arr2d[iy_t, ix_t + 1])
            + dy_t * ((1 - dx_t) * arr2d[iy_t + 1, ix_t] + dx_t * arr2d[iy_t + 1, ix_t + 1])
        )

    dist_hi = upsample(min_dist_2d.astype(np.float32))
    slope_hi = upsample(slope_grid)

    n_fine = fbm_2d(tex_size, seed=101)
    n_patch = fbm_2d(tex_size, seed=202)

    # Restrained Dhauladhar palette (sunlit-balanced soil, alpine grass, slate rock)
    col_dirt = np.array([0.50, 0.39, 0.28], dtype=np.float32)[None, None, :]
    col_dirt_edge = np.array([0.39, 0.32, 0.23], dtype=np.float32)[None, None, :]
    col_turf = np.array([0.25, 0.34, 0.17], dtype=np.float32)[None, None, :]
    col_turf_dry = np.array([0.34, 0.34, 0.20], dtype=np.float32)[None, None, :]
    col_rock = np.array([0.42, 0.41, 0.39], dtype=np.float32)[None, None, :]

    # Base hillside: alpine grass/scrub blending to exposed slate/scree on steep slopes
    turf_mix = np.clip((n_patch - 0.3) * 1.6, 0.0, 1.0)[..., None]
    hillside = (1.0 - turf_mix) * col_turf + turf_mix * col_turf_dry
    rock_mask = smoothstep(0.42, 0.78, slope_hi + (n_patch - 0.5) * 0.22)[..., None]
    hillside = (1.0 - rock_mask) * hillside + rock_mask * col_rock

    # Trail mask: ~0.9m packed dirt core, feathered edge out to ~1.7m
    trail_jitter = (n_fine - 0.5) * 0.35
    trail_core = (1.0 - smoothstep(0.65, 1.35, dist_hi + trail_jitter))[..., None]
    trail_shldr = (1.0 - smoothstep(1.10, 2.00, dist_hi + trail_jitter))[..., None]

    dirt_col = (1.0 - trail_core) * col_dirt_edge + trail_core * col_dirt
    albedo = (1.0 - trail_shldr) * hillside + trail_shldr * dirt_col
    # Add restrained fine surface grain
    grain = (0.88 + 0.24 * n_fine)[..., None]
    albedo_u8 = np.clip(albedo * grain * 255.0, 0, 255).astype(np.uint8)
    # Flip Y for standard UV orientation (v=0 at y_min, image top is v=1 / y_max)
    Image.fromarray(albedo_u8[::-1, :, :], mode="RGB").save(OUT_ALBEDO)

    # 4. Select 8 grounded rock obstacle anchors along trail shoulders & slope transition
    # Each rock sits slightly off-center (1.2m - 3.2m from trail or partial trail-edge obstacle)
    rock_specs = [
        {"name": "Triund_Rock_01", "s_idx": 10, "side": 1.4, "rx": 0.9, "ry": 0.7, "rz": 0.55, "seed": 11},
        {"name": "Triund_Rock_02", "s_idx": 24, "side": -1.6, "rx": 1.2, "ry": 0.95, "rz": 0.7, "seed": 22},
        {"name": "Triund_Rock_03", "s_idx": 44, "side": 1.25, "rx": 0.75, "ry": 0.65, "rz": 0.5, "seed": 33},
        {"name": "Triund_Rock_04", "s_idx": 66, "side": -1.8, "rx": 1.5, "ry": 1.1, "rz": 0.85, "seed": 44},
        {"name": "Triund_Rock_05", "s_idx": 88, "side": 1.1, "rx": 0.65, "ry": 0.55, "rz": 0.42, "seed": 55},
        {"name": "Triund_Rock_06", "s_idx": 108, "side": -1.3, "rx": 1.1, "ry": 0.85, "rz": 0.62, "seed": 66},
        {"name": "Triund_Rock_07", "s_idx": 136, "side": 1.5, "rx": 1.35, "ry": 1.0, "rz": 0.75, "seed": 77},
        {"name": "Triund_Rock_08", "s_idx": 160, "side": -1.2, "rx": 0.95, "ry": 0.8, "rz": 0.58, "seed": 88},
    ]
    rocks = []
    for spec in rock_specs:
        i = spec["s_idx"]
        tx_dir = cx_sm[i + 1] - cx_sm[i - 1]
        ty_dir = cy_sm[i + 1] - cy_sm[i - 1]
        tlen = math.hypot(tx_dir, ty_dir)
        nx_dir, ny_dir = -ty_dir / tlen, tx_dir / tlen
        rx_pos = float(cx_sm[i] + nx_dir * spec["side"])
        ry_pos = float(cy_sm[i] + ny_dir * spec["side"])
        rz_surf = sample_final(rx_pos, ry_pos)
        # Embed center slightly below surface so bottom faces are firmly grounded even on steep slopes
        rz_pos = rz_surf + spec["rz"] * 0.12
        rocks.append({
            "name": spec["name"],
            "location": [round(rx_pos, 3), round(ry_pos, 3), round(rz_pos, 3)],
            "surface_z": round(rz_surf, 3),
            "radii": [spec["rx"], spec["ry"], spec["rz"]],
            "yaw_rad": round(math.atan2(ty_dir, tx_dir) + (spec["seed"] * 0.37), 3),
            "seed": spec["seed"],
        })

    # Sample exact final surface Z along centerline for ribbon & verification
    cz_mesh = [round(sample_final(float(x), float(y)), 4) for x, y in zip(cx_sm, cy_sm)]

    out_payload = {
        "local_origin": src["local_origin"],
        "grid": {
            "x_min": xmin,
            "x_max": xmax,
            "y_min": ymin,
            "y_max": ymax,
            "spacing_m": sp,
            "nx": nx,
            "ny": ny,
            "z": np.round(gz_final, 4).tolist(),
        },
        "centerline": [
            {
                "s": round(float(s_final[i]), 3),
                "x": round(float(cx_sm[i]), 4),
                "y": round(float(cy_sm[i]), 4),
                "z": cz_mesh[i],
            }
            for i in range(len(cx_sm))
        ],
        "rocks": rocks,
        "albedo_texture": str(OUT_ALBEDO),
    }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(out_payload, f)

    dz = np.diff(cz_mesh)
    ds = np.diff(s_final)
    grades = dz / np.maximum(ds, 1e-6)
    print(f"Grid: {nx}x{ny} ({(nx-1)*(ny-1)} quads), Z=[{gz_final.min():.2f}, {gz_final.max():.2f}]")
    print(f"Centerline: {len(cx_sm)} pts, len={s_final[-1]:.2f}m, grade=[{grades.min()*100:.1f}%, {grades.max()*100:.1f}%]")
    print(f"Saved {OUT_JSON} ({OUT_JSON.stat().st_size // 1024} KB) and {OUT_ALBEDO}")


if __name__ == "__main__":
    main()
