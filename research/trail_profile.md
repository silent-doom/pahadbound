# Triund Trail Profile & Bench Heightfield Artifact Review (`v1` vs. `v3`)

**Target segment:** Upper switchback & ridge approach (`32.26226° N, 76.35317° E` to `32.26264° N, 76.35411° E`, `2,795.52–2,841.26 m` ASL, `200 × 200 m` patch).  
**Question evaluated:** Compare the constructed benched trail heightfield (`triund_mesh_data.json` / `v1`) to source elevation resolution and site references, distinguish measured terrain from constructed artifacts, and evaluate whether a small correction is justified.

---

## 1. Measured Values vs. Constructed Detail

| Layer / Feature | Source & Resolution | Measured vs. Constructed Status | Observed Range / Characteristics |
| :--- | :--- | :--- | :--- |
| Macro ridge topography | **Copernicus DEM GLO-30** (`1 arc-sec ≈ 26.2 × 30.8 m`, `< 4 m` LE90 vertical accuracy; `2011–2015`, Copernicus Data Policy) | **Measured (smoothed over `30 m` pixels)** | Monotonic rise from `0.0 m` (`2,795.52 m` ASL) to `+45.75 m` (`2,841.26 m` ASL); `4%–28%` average corridor slope, zero `3 m` vertical cliffs inside `1 m` beside the trail. |
| Centerline alignment (`40` vertices) | **OpenStreetMap `way/56688112` & `way/537044551`** (ODbL 1.0, `±3–10 m` GPS uncertainty) | **Measured polyline (`1.14–44.25 m` chords, median `7.07 m`)** | Contains sparse chord vertices (`44.25 m` leg entering a `+111.0°` corner at `s = 200.8 m`; `+47.8° / -43.4° / +45.4°` zig-zags at `s = 272–288 m`) and a `1.1–1.2 m` GPS cluster with `-86.2°` kink (`s = 13.4 m`). |
| `1.0 m` benched path & cutbanks | Constructed in `assets/terrain/prepare_terrain_data.py` (`v1`) | **Constructed approximation (`0.95–5.2 m` bench feather over `nearest_z_2d`)** | Introduced abrupt artifacts where polyline chords bent sharply or switchback legs passed within `4–5 m` of one another. |

---

## 2. Specific Heightfield Artifacts Identified in `v1`

1. **Voronoi nearest-segment switchback cliff (`|d2z| max = 3.195 m` in `1 m`, Primary Artifact):**
   - At `X = 2..3 m, Y = -1..10 m`, lower leg 1 (`X ≈ 0 m, Z = 0.0–0.82 m`) and upper return leg 2 (`X ≈ 4.0–5.4 m, Z = +2.86–4.24 m`) pass only `4–5 m` apart. Because `v1` projected each `1 m` grid cell onto the **single nearest polyline segment** (`argmin`) across a **`5.2 m` bench blend radius**, `193` cells in this switchback corridor suffered discontinuous elevation jumps (`z` jumping from `0.25 m` at `X=2` to `3.70 m` at `X=3`), appearing as a jagged triangular sawtooth cliff wall right ahead/right of the hiker in `captures/latest.png`.
2. **Polygonal OSM chord kinks & bench-shoulder steps (`|d2z| = 0.50–0.55 m`, Secondary Artifact):**
   - Sharp raw OSM corners (`-90.4°` at `s = 13.4 m`, `+68.4°` at `s = 197.5 m`, `28°–31°` corners along `s = 268–284 m`) plus `v1`'s narrow `sigma_xy = 1.2 m` smoothing left angular kinks on the `2 m` trail centerline and `0.50–0.55 m` stepped bevels along `X = 56–63, Y = -62..-54 m` and `s = 197–284 m`, including an artificial `-1.5%` dip near `s = 76 m`.
   - Geotagged trail photos (`File:Triund trek route (8680899352).jpg`, `local (+26.0, -52.7) m`; `(8679784957).jpg`) show natural stone steps (`~10–22 cm` slabs), **not** continuous `3 m` vertical polygonal cuts or sharp zigzag ramps—so these angular heightfield transitions are **benching/interpolation artifacts**, not true ground features.

---

## 3. Small `v3` Correction & Profile Verification (`prepare_terrain_data_v3.py`)

Preserving `v1`/`v2` untouched, `v3` applies three targeted fixes:
1. **Distance-weighted multi-segment bench elevation (`sigma_k = 1.85 m` Gaussian kernel)** instead of Voronoi `argmin`: smoothly interpolates the earthen bank between nearby switchback legs while holding tread elevation accurate under `dist < 0.85 m`.
2. **Bounded XY arc rounding (`sigma_xy = 3.0 m`, shift clamped `<= 2.2 m` from raw OSM, keeping `max shift = 1.82 m`)** + slightly wider `Z` smoothing (`sigma_z = 11.0 m`, fixed endpoints): keeps alignment well inside OSM's `±3–10 m` GPS accuracy while removing the `-1.5%` dip and rounding sharp polygonal corners.
3. **Bench-shoulder bevel relaxation (`sigma = 1.1 m` applied across `0.90 < dist < 5.4 m` collar only):** Smooths `1 m` diagonal quad staircasing without changing the trail centerline.

| Metric | `v1` (`triund_mesh_data.json`) | `v3` (`triund_mesh_data_v3.json`) |
| :--- | :---: | :---: |
| `1 m` grid max `|d2z|` spike | **`3.195 m`** | **`0.755 m`** (`4.2×` reduction) |
| Cells with `|d2z| > 0.35 m` | `417` | **`195`** (`-53%`) |
| Max `2 m` XY turn angle | `90.4°` | **`62.6°`** (`max XY shift = 1.82 m`) |
| Trail grade range | `-1.5%` to `+27.8%` | **`+0.3%` to `+27.1%`** |
| Max `|dgrade|` per `2 m` step | `4.85%` | **`3.87%`** |

Visual inspection (`assets/terrain/triund_terrain_profile_v1_vs_v3_render.png`) confirms the jagged Voronoi sawtooth cliff wall above leg 1 is completely eliminated while `triund_ridge_terrain_v3.glb` and `triund_ridge_collision_v3.glb` match 1:1 (`40,401` terrain verts, identical bounds).

---

## 4. Limitations & Uncertainty

- **Macro DEM baseline remains `~30 m` (`Copernicus GLO-30`):** Smoothing removes artificial `1 m` benching cliffs and OSM chord kinks, but cannot recover unmeasured metre-scale natural rock gullies (`research/trail.md` `< 4 m` LE90 vertical tolerance).
- **Re-sync note:** `v3` subtly shifts trail center XY (`max 1.82 m`) and bench elevations (`±1–2 m` around tight switchbacks), so Codex should regenerate `runtime/terrain/trail_points.json`, `trail_distance.png`, and vegetation/step scatter from `triund_mesh_data_v3.json` + `triund_ridge_collision_v3.glb` (or keep `v3` paired visual+collision GLBs strictly together).
