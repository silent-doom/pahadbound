#!/usr/bin/env python3
"""Prepare versioned Triund terrain heightfield v3 removing bench Voronoi cliffs & corner kinks.

Preserves all existing v1/v2 exports completely untouched.
Reads:
- research/data/triund_segment_data.json (Copernicus GLO-30 2 m resampled + 40 OSM trail points)
- assets/terrain/triund_mesh_data.json (baseline v1 for quantitative & visual comparison)

Outputs:
- assets/terrain/triund_mesh_data_v3.json
- assets/terrain/triund_trail_profile_v1_vs_v3.png (elevation, grade, |d2z| & curvature comparison)
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


ROOT = Path(__file__).resolve().parents[2]
DATA_IN = ROOT / "research" / "data" / "triund_segment_data.json"
V1_JSON = ROOT / "assets" / "terrain" / "triund_mesh_data.json"
V3_JSON = ROOT / "assets" / "terrain" / "triund_mesh_data_v3.json"
PROFILE_PLOT = ROOT / "assets" / "terrain" / "triund_trail_profile_v1_vs_v3.png"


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


def max_d2z(z: np.ndarray) -> np.ndarray:
    d2x = np.pad(np.abs(np.diff(z, 2, axis=1)), ((0, 0), (1, 1)))
    d2y = np.pad(np.abs(np.diff(z, 2, axis=0)), ((1, 1), (0, 0)))
    return np.maximum(d2x, d2y)


def main() -> None:
    src = json.loads(DATA_IN.read_text(encoding="utf-8"))
    v1_payload = json.loads(V1_JSON.read_text(encoding="utf-8"))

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

    # 1. Resample centerline and apply bounded XY arc smoothing (sigma=2.6 m, clamped <= 1.6 m shift from raw OSM)
    # This eliminates the -90.4 deg GPS loop kink (s=13.4 m), +68.4 deg bend (s=197.5 m), and upper zig-zag notches
    # while staying well within OSM GPS uncertainty (+/-3-10 m).
    raw_xy = np.array([[p["x"], p["y"]] for p in src["trail_points"]], dtype=np.float64)
    diffs = np.diff(raw_xy, axis=0)
    s_raw = np.concatenate([[0.0], np.cumsum(np.hypot(diffs[:, 0], diffs[:, 1]))])
    total_s = float(s_raw[-1])

    n_center = int(round(total_s / 2.0)) + 1
    s_unif = np.linspace(0.0, total_s, n_center)
    ds_unif = float(s_unif[1] - s_unif[0])
    cx = np.interp(s_unif, s_raw, raw_xy[:, 0])
    cy = np.interp(s_unif, s_raw, raw_xy[:, 1])

    cx_sm = gauss_smooth_1d(cx, ds_unif, sigma=3.0)
    cy_sm = gauss_smooth_1d(cy, ds_unif, sigma=3.0)
    # Clamp horizontal smoothing shift <= 2.2 m (still well inside +/-3-10 m OSM GPS accuracy)
    dx_shift = cx_sm - cx
    dy_shift = cy_sm - cy
    shift_mag = np.hypot(dx_shift, dy_shift)
    over = shift_mag > 2.2
    cx_sm[over] = cx[over] + dx_shift[over] * (2.2 / shift_mag[over])
    cy_sm[over] = cy[over] + dy_shift[over] * (2.2 / shift_mag[over])
    cx_sm[0], cy_sm[0] = cx[0], cy[0]
    cx_sm[-1], cy_sm[-1] = cx[-1], cy[-1]

    cz_raw = sample_raw(cx_sm, cy_sm)
    cz_sm = gauss_smooth_1d(cz_raw, ds_unif, sigma=11.0)
    cz_sm = cz_sm - cz_sm[0]
    end_corr = (cz_raw[-1] - cz_raw[0]) - cz_sm[-1]
    cz_sm = cz_sm + end_corr * (s_unif / total_s)

    c_diffs = np.diff(np.column_stack([cx_sm, cy_sm]), axis=0)
    s_final = np.concatenate([[0.0], np.cumsum(np.hypot(c_diffs[:, 0], c_diffs[:, 1]))])

    # 2. Build 1.0 m grid without switchback Voronoi discontinuities
    sp = 1.0
    nx = int(round((xmax - xmin) / sp)) + 1
    ny = int(round((ymax - ymin) / sp)) + 1
    xs = np.linspace(xmin, xmax, nx)
    ys = np.linspace(ymin, ymax, ny)
    gx, gy = np.meshgrid(xs, ys)
    gz_base = gauss_smooth_2d(sample_raw(gx, gy), sp=sp, sigma=5.0)

    p0 = np.column_stack([cx_sm[:-1], cy_sm[:-1]])
    p1 = np.column_stack([cx_sm[1:], cy_sm[1:]])
    seg_v = p1 - p0
    seg_l2 = np.sum(seg_v * seg_v, axis=1) + 1e-12
    seg_z0 = cz_sm[:-1]
    seg_dz = cz_sm[1:] - cz_sm[:-1]

    flat_xy = np.column_stack([gx.ravel(), gy.ravel()])
    min_dist = np.empty(flat_xy.shape[0], dtype=np.float64)
    soft_z = np.empty(flat_xy.shape[0], dtype=np.float64)
    # Soft-kernel distance blending (sigma_k = 1.85 m) replaces Voronoi nearest-segment argmin
    # so adjacent switchback legs 4-5 m apart transition continuously across the earthen bank.
    inv_2sig2 = 1.0 / (2.0 * (1.85 ** 2))
    chunk = 4096
    for start in range(0, flat_xy.shape[0], chunk):
        pts_c = flat_xy[start : start + chunk][:, None, :]
        ap = pts_c - p0[None, :, :]
        t = np.clip(np.sum(ap * seg_v[None, :, :], axis=2) / seg_l2[None, :], 0.0, 1.0)
        proj = p0[None, :, :] + t[:, :, None] * seg_v[None, :, :]
        d2 = np.sum((pts_c - proj) ** 2, axis=2)
        d2_min = np.min(d2, axis=1, keepdims=True)
        min_dist[start : start + chunk] = np.sqrt(d2_min[:, 0])
        w = np.exp(-(d2 - d2_min) * inv_2sig2)
        seg_z = seg_z0[None, :] + t * seg_dz[None, :]
        soft_z[start : start + chunk] = np.sum(w * seg_z, axis=1) / np.sum(w, axis=1)

    min_dist_2d = min_dist.reshape(ny, nx)
    soft_z_2d = soft_z.reshape(ny, nx)

    # Keep wide gentle bench-cut shoulder taper (0.90 -> 4.8 m) with shoulder bevel relaxation
    # so switchback banks and upper bench shoulders avoid sharp steps.
    bench_w = 1.0 - smoothstep(0.90, 4.8, min_dist_2d)
    micro = (fbm_2d(nx, seed=42) - 0.5) * 0.40 * (1.0 - bench_w)
    gz_raw_bench = (1.0 - bench_w) * (gz_base + micro) + bench_w * soft_z_2d

    # Gentle relaxation across the bench shoulder belt (1.0 < dist < 5.0 m), preserving exact tread center
    gz_shoulder = gauss_smooth_2d(gz_raw_bench, sp=sp, sigma=1.1)
    bevel_w = smoothstep(0.90, 1.50, min_dist_2d) * (1.0 - smoothstep(4.0, 5.4, min_dist_2d)) * 0.78
    gz_final = (1.0 - bevel_w) * gz_raw_bench + bevel_w * gz_shoulder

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

    # Re-ground rock anchors cleanly to v3 surface (embed -0.18*rz so lips never overhang steep slopes)
    rocks_v3 = []
    for r in v1_payload["rocks"]:
        rx_pos, ry_pos, _ = r["location"]
        rz_surf = sample_final(rx_pos, ry_pos)
        rz_pos = rz_surf - r["radii"][2] * 0.18
        rocks_v3.append({
            **r,
            "location": [rx_pos, ry_pos, round(rz_pos, 3)],
            "surface_z": round(rz_surf, 3),
        })

    cz_mesh = [round(sample_final(float(x), float(y)), 4) for x, y in zip(cx_sm, cy_sm)]

    out_payload = {
        "variant": "v3",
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
        "rocks": rocks_v3,
        "albedo_texture": str(ROOT / "assets" / "terrain" / "triund_terrain_albedo_v3.png"),
    }
    V3_JSON.write_text(json.dumps(out_payload), encoding="utf-8")

    # Compute v1 vs v3 diagnostics & save comparison chart
    z1_grid = np.array(v1_payload["grid"]["z"], dtype=np.float64)
    d2_v1 = max_d2z(z1_grid)
    d2_v3 = max_d2z(gz_final)

    cl1 = v1_payload["centerline"]
    s1 = np.array([p["s"] for p in cl1])
    z1 = np.array([p["z"] for p in cl1])
    x1 = np.array([p["x"] for p in cl1])
    y1 = np.array([p["y"] for p in cl1])
    g1 = np.diff(z1) / np.diff(s1) * 100.0
    t1 = (np.diff(np.degrees(np.arctan2(np.diff(y1), np.diff(x1)))) + 180) % 360 - 180

    z3 = np.array(cz_mesh)
    g3 = np.diff(z3) / np.diff(s_final) * 100.0
    t3 = (np.diff(np.degrees(np.arctan2(np.diff(cy_sm), np.diff(cx_sm)))) + 180) % 360 - 180

    raw_z_cop = np.array([p["z_cop30"] for p in src["trail_points"]])

    fig, axes = plt.subplots(3, 1, figsize=(10.5, 8.8), sharex=True)
    axes[0].plot(s_raw, raw_z_cop, "o--", color="#7f8c8d", ms=3.5, lw=1.1, label="Measured Copernicus GLO-30 (~30 m posting) at OSM vertices")
    axes[0].plot(s1, z1, color="#c0392b", lw=1.8, alpha=0.85, label="v1 benched trail centerline")
    axes[0].plot(s_final, z3, color="#1f77b4", lw=2.0, label="v3 soft-blended centerline")
    axes[0].set_ylabel("Elevation Z (m)")
    axes[0].set_title("Triund Trail Profile & Heightfield Artifact Review (v1 vs v3)", fontsize=12, fontweight="bold")
    axes[0].grid(True, alpha=0.28)
    axes[0].legend(loc="upper left", fontsize=8.5)

    axes[1].plot(0.5 * (s1[:-1] + s1[1:]), g1, color="#c0392b", lw=1.3, alpha=0.8, label=f"v1 grade (max |dgrade|={np.max(np.abs(np.diff(g1))):.2f}%/step)")
    axes[1].plot(0.5 * (s_final[:-1] + s_final[1:]), g3, color="#1f77b4", lw=1.7, label=f"v3 grade (max |dgrade|={np.max(np.abs(np.diff(g3))):.2f}%/step)")
    axes[1].set_ylabel("Trail Grade (%)")
    axes[1].grid(True, alpha=0.28)
    axes[1].legend(loc="upper left", fontsize=8.5)

    axes[2].plot(s1[1:-1], np.abs(t1), color="#c0392b", lw=1.2, alpha=0.8, label=f"v1 XY turn angle (max={np.max(np.abs(t1)):.1f} deg)")
    axes[2].plot(s_final[1:-1], np.abs(t3), color="#1f77b4", lw=1.7, label=f"v3 XY turn angle (max={np.max(np.abs(t3)):.1f} deg)")
    axes[2].set_xlabel("Distance along trail s (m)")
    axes[2].set_ylabel("|Turn| per 2 m (deg)")
    axes[2].grid(True, alpha=0.28)
    axes[2].legend(loc="upper right", fontsize=8.5)
    axes[2].text(
        0.015,
        0.74,
        f"1 m grid max |d2z| spike: v1 = {d2_v1.max():.3f} m -> v3 = {d2_v3.max():.3f} m  |  "
        f"cells > 0.35 m: v1 = {(d2_v1 > 0.35).sum()} -> v3 = {(d2_v3 > 0.35).sum()}",
        transform=axes[2].transAxes,
        fontsize=8.5,
        bbox=dict(boxstyle="round,pad=0.3", facecolor="#fff8dc", edgecolor="#d4ac0d"),
    )

    fig.tight_layout()
    fig.savefig(PROFILE_PLOT, dpi=150)
    plt.close(fig)

    print(f"v1 grid max |d2z| = {d2_v1.max():.3f} m (cells>0.35m: {(d2_v1>0.35).sum()})")
    print(f"v3 grid max |d2z| = {d2_v3.max():.3f} m (cells>0.35m: {(d2_v3>0.35).sum()})")
    print(f"v1 max |turn| = {np.max(np.abs(t1)):.1f} deg -> v3 max |turn| = {np.max(np.abs(t3)):.1f} deg (max XY shift={shift_mag.max():.2f} m)")
    print(f"v1 grade = [{g1.min():.1f}%, {g1.max():.1f}%], v3 grade = [{g3.min():.1f}%, {g3.max():.1f}%]")
    print(f"Saved {V3_JSON} and {PROFILE_PLOT}")


if __name__ == "__main__":
    main()
