#!/usr/bin/env python3
"""Generate small, seamlessly tileable soil & rock normal and roughness detail textures.

Designed to stay lightweight on MacBook Air M4 (512x512) and kept separate from the
existing terrain GLBs so Codex can evaluate detail mapping in Godot/Unreal independently.

Run from repo root:
  uv run --with numpy --with pillow python3 assets/terrain/generate_detail_textures.py
"""

import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

OUT_DIR = Path("/Users/faizanchoudhary/Documents/the_trekking_game/assets/terrain")
OUT_NORMAL = OUT_DIR / "detail_soil_rock_normal.png"
OUT_ROUGH = OUT_DIR / "detail_soil_rock_roughness.png"
OUT_MANIFEST = OUT_DIR / "detail_textures.manifest.json"

TEX_SIZE = 512
TILE_WORLD_M = 2.0  # 1 UV tile covers 2.0 m x 2.0 m (uv1_scale = 100 on 200 m terrain)


def periodic_value_noise(size: int, grid_res: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    grid = rng.random((grid_res, grid_res), dtype=np.float32)
    coords = np.linspace(0.0, float(grid_res), size, endpoint=False, dtype=np.float32)
    i0 = np.floor(coords).astype(int) % grid_res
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


def periodic_pebbles(size: int, count: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    xs = np.linspace(0.0, 1.0, size, endpoint=False, dtype=np.float32)[None, :]
    ys = np.linspace(0.0, 1.0, size, endpoint=False, dtype=np.float32)[:, None]
    h = np.zeros((size, size), dtype=np.float32)
    for _ in range(count):
        cx = float(rng.random())
        cy = float(rng.random())
        r = float(rng.uniform(0.015, 0.045))
        amp = float(rng.uniform(0.25, 0.70))
        dx = np.abs(xs - cx)
        dx = np.minimum(dx, 1.0 - dx)
        dy = np.abs(ys - cy)
        dy = np.minimum(dy, 1.0 - dy)
        d2 = (dx * dx + dy * dy) / (r * r)
        bump = np.clip(1.0 - d2, 0.0, 1.0)
        h = np.maximum(h, amp * bump * bump)
    return h


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Periodic multi-octave soil + grit heightfield
    height = np.zeros((TEX_SIZE, TEX_SIZE), dtype=np.float32)
    amp = 0.45
    norm = 0.0
    for idx, grid_res in enumerate((4, 8, 16, 32, 64, 128)):
        height += amp * periodic_value_noise(TEX_SIZE, grid_res, seed=700 + idx * 19)
        norm += amp
        amp *= 0.52
    height /= norm

    # Add small embedded gravel / pebble facets
    pebbles = periodic_pebbles(TEX_SIZE, count=90, seed=911)
    combined_h = 0.72 * height + 0.28 * pebbles

    # Convert heightfield to OpenGL tangent-space normal map (+X right, +Y up, +Z out)
    # Periodic finite differences via np.roll so tile borders have zero normal seam
    strength = 4.2
    dh_dx = (np.roll(combined_h, -1, axis=1) - np.roll(combined_h, 1, axis=1)) * 0.5 * strength
    # Note: image row index increases downward, so +Y tangent (upward) uses (row-1) - (row+1)
    dh_dy_up = (np.roll(combined_h, 1, axis=0) - np.roll(combined_h, -1, axis=0)) * 0.5 * strength

    nx = -dh_dx
    ny = -dh_dy_up
    nz = np.ones_like(combined_h)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    nx *= inv_len
    ny *= inv_len
    nz *= inv_len

    normal_rgb = np.stack(
        [
            np.clip((nx * 0.5 + 0.5) * 255.0, 0, 255),
            np.clip((ny * 0.5 + 0.5) * 255.0, 0, 255),
            np.clip((nz * 0.5 + 0.5) * 255.0, 0, 255),
        ],
        axis=-1,
    ).astype(np.uint8)
    Image.fromarray(normal_rgb, mode="RGB").save(OUT_NORMAL)

    # Roughness: matte dry soil (0.94) to slightly smoother compacted rock pebbles (0.76)
    rough = 0.94 - 0.16 * pebbles - 0.06 * (height - 0.5)
    rough_u8 = np.clip(rough * 255.0, 180, 250).astype(np.uint8)
    Image.fromarray(rough_u8, mode="L").save(OUT_ROUGH)

    manifest = {
        "name": "Soil and Rock Detail Textures (Tileable)",
        "license": "Project-original procedural asset (CC0-compatible, no third-party textures)",
        "generator_script": "assets/terrain/generate_detail_textures.py",
        "resolution_px": [TEX_SIZE, TEX_SIZE],
        "tile_world_scale_m": TILE_WORLD_M,
        "recommended_godot_uv1_scale_on_200m_terrain": [100.0, 100.0, 1.0],
        "normal_convention": "OpenGL tangent-space (+X right, +Y up, +Z out; compatible with Godot StandardMaterial3D)",
        "roughness_range": [round(float(rough_u8.min()) / 255.0, 3), round(float(rough_u8.max()) / 255.0, 3)],
        "files": {
            "normal_map": "assets/terrain/detail_soil_rock_normal.png",
            "roughness_map": "assets/terrain/detail_soil_rock_roughness.png",
        },
    }
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    print(
        f"Saved {OUT_NORMAL.name} ({OUT_NORMAL.stat().st_size // 1024} KB) and "
        f"{OUT_ROUGH.name} ({OUT_ROUGH.stat().st_size // 1024} KB)"
    )


if __name__ == "__main__":
    main()
