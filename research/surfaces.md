# Triund Trail Ground Surface Material Research

**Target segment:** Triund Ridge segment, Kangra District, Himachal Pradesh, India (`2,795.52–2,841.26 m` ASL)  
**Purpose:** Replace smooth/repetitive close-up ground appearance with lightweight, seamlessly tileable `512 × 512` PBR texture sets (`albedo`, `normal`, `roughness`) for **soil**, **alpine turf**, and **slate**, calibrated to match `assets/terrain/triund_terrain_albedo.png` and our existing standalone rocks/flora.

---

## 1. Regional Surface Palette & Physical Sources

1. **Compacted Trail Soil & Scree Grit (`soil`):**
   - **Pedology & color:** Mid-to-high Dhauladhar ridges (`~2,800 m`) sit in the moist temperate-to-meadow **Brown Hill / mountain meadow soil** zone enriched with surface humus alongside frost-shattered slate grit.
   - **Visual traits:** Matte dusty brown loam (`sRGB ~ (0.35–0.49, 0.28–0.40, 0.20–0.30)`) compacted by heavy foot traffic along the `~1.9 m` benched tread, punctuated by angular grey/tan slate-quartzite gravel chips (`2–7 cm`) pressed flush into the dirt.
   - **Sources:**
     - Wikipedia — Triund (ridge meadow soil & rocky track): <https://en.wikipedia.org/wiki/Triund>
     - `research/trail.md` (`surface=dirt`, `1.9 m` benched corridor) and `assets/terrain/prepare_terrain_data.py` (`triund_terrain_albedo.png` soil baseline).

2. **Subalpine Meadow Turf & Thatch (`turf`):**
   - **Botanical ground cover:** Grazed pasture (*bugyal* margin) around Triund mixes dense *Poa* / *Carex* / *Festuca* tussock blades with dry golden-straw basal thatch and dark organic humus pockets (`15%–42%` hillside slopes).
   - **Visual traits:** Muted olive-green to weathered sage blades (`sRGB ~ (0.24–0.36, 0.30–0.42, 0.16–0.23)`) interlaced with dry straw strands (`~ (0.38, 0.35, 0.22)`), giving crisp directional grass-blade micro-normals without bright artificial turf greens.
   - **Sources:**
     - `research/ground_cover.md` (*Poa alpina*, *Carex*, *Themeda anathera* Western Himalayan pastures)
     - Wikipedia — Triund (Gaddi grazing pasture / oak–rhododendron ecotone): <https://en.wikipedia.org/wiki/Triund>

3. **Foliated Kangra Slate Outcrops & Scree (`slate`):**
   - **Lithology:** Low-grade metasedimentary slates and phyllites of the southern Dhauladhar escarpment (Chamba / Katarigali / Chail series; Kangra / Himachal Slate).
   - **Visual traits:** Fine-grained (`< 0.25 mm`) planar cleavage terraces, angular intersecting fracture seams, charcoal-grey to subtle greenish-grey chlorite surfaces (`sRGB ~ (0.33–0.45, 0.35–0.47, 0.35–0.47)`), faint sericite/chlorite cleavage sheen (`roughness ~0.66–0.74`), and warmer dusty fracture crevices (`roughness ~0.85–0.90`).
   - **Sources:**
     - IUGS Global Heritage Stone Resource — Himachal Slate: <https://iugs-geoheritage.org/geoheritage_stones/himachal-slate/>
     - `research/geology.md` & `assets/rocks/triund_slate_rocks.manifest.json`.

---

## 2. Scale, Color-Space & Tiling Conventions

| Parameter | Specification |
| :--- | :--- |
| **Resolution** | `512 × 512 px` per map (`~3.9 mm/texel` at `2.0 m` tile scale) |
| **Physical Tile Size** | `2.0 m × 2.0 m` (`uv1_scale = 100.0` across the `200 m × 200 m` Triund terrain) |
| **Albedo Color Space** | **sRGB** (Godot `source_color`, `repeat_enable`, `filter_linear_mipmap_anisotropic`) |
| **Normal Color Space & Axis** | **Linear** RGB (`hint_normal`), **OpenGL tangent space (`+X` right, `+Y` up, `+Z` out)** |
| **Roughness Color Space** | **Linear** grayscale (`R` channel directly sampled, no `source_color`) |
| **Existing Exports** | `assets/terrain/*`, `assets/characters/*`, `assets/vegetation/*`, `assets/rocks/*`, `assets/backdrop/*` preserved completely unchanged. |

---

## 3. Uncertainties & Limitations

- **Representative procedural textures, not field photogrammetry:** Without site-calibrated albedo/macro photographs or field reflectometry at `32.262° N, 76.353° E`, exact hue saturation, gravel size distributions, and slate moisture patina are tuned artistically to harmonize with `triund_terrain_albedo.png` and our regional geological/botanical references.
- **Periodic repetition control:** Low-frequency amplitude (`grid_res <= 4`) is intentionally damped around each material's mean so repeating the `2.0 m` tile `100×` avoids glaring patchwork blocks; macroscopic variation still depends on blending against `triund_terrain_albedo.png` or dual-octave rotated UV sampling in `terrain_detail.gdshader`.

---

## 4. Trail Tread & Verge Transition Audit (`soil_v2` & `triund_ridge_terrain_v7`)

Follow-up inspection of waypoint 90 & 135 route captures and `captures/latest.png` alongside `soil_albedo.png`, `triund_terrain_albedo_v6.png`, `runtime/terrain_detail.gdshader`, and licensed Triund footpath photographs:

### A. Reference Sources & Licenses
- **`trail_8679784957.jpg`** (`~151.3 m` W), **`trail_8680894554.jpg`** (`~211.2 m` W), **`Triund_trek_route_(8680899352).jpg`** (`~76.0 m` W) — *Kiran Jonnalagadda*, `2013-04-22`, **CC BY-SA 2.0** (`assets/references/triund/ATTRIBUTION.md`).
- **`Triund_Hill_Trek.jpg`** (`~450 m` W, *Tanvi.sharmaaa*, `2019-06-09`, **CC BY 4.0**) and **`Accident_prone_areas_on_Triund_trail_(22357534708).jpg`** (`~950 m` SW, *Ashish Gupta*, `2015-10-24`, **CC BY 2.0**).
- **OSM Way `way/56688112` & `way/537044551`** (`surface=dirt`, `highway=path`, **ODbL 1.0**).

### B. Observed Trail Wear vs. Inferred Detail
- **Directly Observed in Footpath Photos:**
  1. **Gravel-studded compacted tread:** Active center footpath (`~0.7–1.2 m` wide) mixes matte compacted brown-taupe dust (`sRGB ~0.35–0.47`) with frequent angular grey-slate and quartz gravel chips (`2–8 cm`) pressed flush into boot-scuffed ruts — rather than `soil_albedo.png` (`v1`)'s uniform cloudy brown noise or `v6`'s smooth airbrushed cream path center.
  2. **Ragged, interlocked tread-to-grass verges:** Path edges never follow a uniform smooth feather band (`smoothstep(0.82, 1.32)`): coarse spilled slate scree tongues, scuffed dirt pockets, and encroaching tussock grass/roots interlock irregularly across a `0.6–1.9 m` verge strip.
- **Inferred Surface Calibrations (`Uncertainty`):**
  - Exact clast count (`220` angular chips on `512 × 512` `soil_v2`), normal strength (`6.6`), roughness bounds (`[0.68, 0.96]`), `terrain_detail.gdshader` `reference_luma = 0.11` luminance contrast spread, ragged edge perturbation amplitude (`±0.42 m`), and strict `off_trail_warm_soil_leak = 0.0` shader boundary compliance are inferred procedural calibrations rather than field photogrammetry (`no photo projections`).

### C. Versioned Exports & Geometry Parity
- **Close-Up Dirt & Gravel `soil_v2` (`assets/surfaces/soil_v2_{albedo,normal,roughness}.png`, `512 × 512`):** Same memory/texel budget as `soil` (`v1` preserved untouched).
- **Macro Terrain `v7` (`assets/terrain/triund_terrain_albedo_v7.png` + `triund_ridge_terrain_v7.glb`):** Preserves `v6` (`v3`–`v5`) `40,401`-vertex / `40,000`-quad mesh, `triund_ridge_collision_v3.glb`, `v6` meadow terracette slopes, and `off_trail_warm_soil_leak = 0.0` while sharpening tread gravel and ragged dirt-gravel-grass verges.
