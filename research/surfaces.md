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
