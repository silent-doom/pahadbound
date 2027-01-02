# Triund Segment Regional Ground Cover Research

**Target segment:** Triund Ridge segment, Kangra District, Himachal Pradesh, India  
**Segment coordinates & elevation (from `research/trail.md`):** ~`32.262° N, 76.353° E`, elevation `2,795.52 m – 2,841.26 m` ASL, open ridge and oak–rhododendron margin with `15%–42%` grassy slope flanking a `1.9 m` benched dirt tread and `> 42%` exposed slate outcrops.

---

## 1. Selected Species / Vegetation Form

- **Representative species:** *Poa alpina* L. (Alpine Meadow-Grass / Alpine Bluegrass, family Poaceae) representing a **Himalayan subalpine tussock grass tuft** form.
- **Co-occurring Dhauladhar / Himachal turf context (`~2,500–3,000+ m`):** *Themeda anathera* (`700–3,000 m`), *Carex* sedges (e.g., *Carex nubigena*, `2,600–3,800 m` grasslands), *Festuca* spp., and *Kobresia* turf patches.
- **Selection rationale for this vertical slice:**
  1. Densely tufted (`caespitose`) habit without aggressive runners matches patchy grass clumps growing along rocky Triund ridge shoulders, beside *Cotoneaster microphyllus* shrubs, and along dirt trail margins.
  2. Low stature (`10–40 cm` tall tufts/culms) provides realistic micro-scale terrain breakup without obstructing camera sightlines or hiker leg animations.
  3. Solid, tapered low-poly grass blades and dried basal thatch collars render cleanly in Godot `gl_compatibility` without alpha-clip sorting overhead.

---

## 2. Botanical Evidence, Habitat & Morphology

### Ecological context of Triund / Himachal grasslands (~2,800 m ASL)
- Western Himalayan and Dhauladhar grassland zonation surveys place open pastures and high-elevation grassy slopes around **`2,600–3,800 m`** in cold-hardy *Poa*–*Festuca*–*Carex*–*Kobresia* assemblages, bordered slightly lower/warmer by seral *Themeda anathera* (`700–3,000 m`) slopes.
- Grazing by seasonal pastoralists (Gaddis) and heavy trekker foot traffic around Triund tend to keep grass tufts relatively low and compacted near the ridge trail, with taller culms persisting inside rock crevices or un-trampled tussock margins.

### *Poa alpina* traits & realistic scale
- **Elevation range in Himachal Pradesh:** Recorded across high-altitude meadows and passes in Himachal Pradesh (`2,700–5,500 m` noted by Flowers of India).
- **Growth habit:** Densely tufted perennial grass (`caespitose`) arising from fibrous roots, thickened at the base by **persistent, dried fibrous remains of old leaf sheaths** (warm tan/straw thatch collar).
- **Dimensions:**
  - **Culms (seed stems):** Erect or rising `10–40 cm` high (commonly `15–30 cm` in regional Asian floras).
  - **Leaf blades:** Flat, arching `3–12 cm` long and `2–5 mm` wide (wider visually when grouped into low-poly clumps for real-time rendering), tapering abruptly to hooded tips.

---

## 3. Source Links

1. **Flowers of India** — *Alpine Meadow-Grass / Poa alpina* (Himachal Pradesh distribution `2,700–5,500 m`, densely tufted `15–30 cm` perennial habit, persistent fibrous basal leaf-sheaths):  
   https://www.flowersofindia.net/catalog/slides/Alpine%20Meadow-Grass.html
2. **Flora of North America / eFloras** — *Poa alpina* taxonomic description (caespitose habit, persistent basal sheath cluster, `10–40 cm` culms, `3–12 cm` blades):  
   https://www.efloras.org/florataxon.aspx?flora_id=5&taxon_id=200025982
3. **Wikipedia** — *Poa alpina* distribution & tufted alpine meadow ecology:  
   https://en.wikipedia.org/wiki/Poa_alpina
4. **Flowers of India** — *Loonder Grass / Themeda anathera* (co-occurring Western Himalayan mountain slope grass, `700–3,000 m` in Himachal Pradesh):  
   https://www.flowersofindia.net/catalog/slides/Loonder%20Grass.html
5. **CEE India Himalayan Grasslands Resource (`5-parks.pdf`)** — Western Himalayan Zone III alpine/subalpine *Carex*–*Poa*–*Themeda* grassland zonation (`2,600–3,800 m`):  
   https://www.ceeindia.org/CEE-Academy-resouce/PDF/5-parks.pdf
6. **NCBI PMC Study (`PMC12484762`)** — Western Himalayan high-altitude grassland vegetation noting *Carex nubigena* and *Kobresia* turf co-occurrence:  
   https://pmc.ncbi.nlm.nih.gov/articles/PMC12484762/

---

## 4. Explicit Uncertainty & Evidence Scope

- **No species-level grass survey at the exact segment coordinates:** Using *Poa alpina* as the anchor species (`2,700+ m` in Himachal Pradesh) and modeling a subalpine tussock tuft is a **plausible regional ecological inference**, not an identification verified from geotagged Triund ridge specimens. Actual turf along the `346.10 m` trail segment likely mixes multiple local *Poa*, *Festuca*, *Carex*, *Themeda*, and trampled lawn/pasture species depending on aspect and grazing intensity.
- **Stylized low-poly blade geometry:** Individual `2–5 mm` grass blades are broadened (`~1.2–2.2 cm` cluster ribbons) and grouped into `~180–280` triangle tussock variations so each clump reads cleanly from third-person camera distance while staying lightweight in Godot `gl_compatibility`.

---

## 5. Open Meadow Audit (`waypoint_090.png` / `waypoint_135.png` vs. Licensed Triund References)

Route-review audit triggered after commit `14dab5e`, comparing `/private/tmp/pahadbound-route-review/waypoint_090.png` (`[104.07, 91.75]` m, upper ridge meadow) and `waypoint_135.png` (`[109.12, 25.81]` m, open slope transition) against cropped regions of the existing licensed Triund photographs (`assets/references/triund/ATTRIBUTION.md`, `research/visual_audit.md` Section 5).

### A. Verified Reference Crops & Observed Ground-Cover Traits

| Source Photo / Location | License & Link | Audited Crop Observation | Observed vs. Inferred Distinction |
| :--- | :--- | :--- | :--- |
| **`trail_8679784957.jpg`** (`32.262091° N, 76.352088° E`, `151.3 m` W of midpoint; Kiran Jonnalagadda, `2013-04-22`) | **CC BY-SA 2.0** — [Commons File](https://commons.wikimedia.org/wiki/File:Triund_trek_route_(8679784957).jpg) | **Slope & bank turf (`meadow_crop_8679784957_slope.jpg`, `_bank.jpg`):** Grass cover forms **stepped contour terracettes and coalesced tussock mats** (`18–38 cm` blades) blending **muted olive-green bases with dominant golden-straw / tan winter-cured blades (`sRGB ~0.51–0.58`)**; exposed **dark gravelly earth & loose slate pebbles (`~15–25%`)** cut diagonally between tussock pads rather than forming an unbroken green carpet. | **Observed:** Colour mix (straw-tan + muted olive + exposed dark soil/gravel seams), stepped contour clustering, and dense mat coalescence.<br>**Inferred:** Applying similar seasonal/grazed patch ratios onto the gentler upper meadow dome (`waypoints 90 & 135`) east of the 2013 camera. |
| **`trail_8680894554.jpg`** (`32.262480° N, 76.351394° E`, `211.2 m` W of midpoint; Kiran Jonnalagadda, `2013-04-22`) | **CC BY-SA 2.0** — [Commons File](https://commons.wikimedia.org/wiki/File:Triund_trek_route_(8680894554).jpg) | **Turf edge & litter (`meadow_crop_8680894554_turf.jpg`):** Low grazing-cropped turf patches sit interwoven with **exposed dark humus soil, dried brown oak leaf/thatch litter, pale straw crowns, and flush slate chips** bordering the footpath. | **Observed:** Mottled turf-to-earth transition and bleached pale straw sheen on exposed mounds.<br>**Inferred:** Relative density of grazing lanes on the upper open crest. |
| **`Triund (22356802630).jpg`** & **`Triund Hill Trek.jpg`** (Ashish Gupta `2015-10-24`, `130.4 m` from midpoint; Tanvi.sharmaaa `2019-06-09`, `~450 m` W) | **CC BY 2.0** & **CC BY 4.0** — [File 1](https://commons.wikimedia.org/wiki/File:Triund_(22356802630).jpg), [File 2](https://commons.wikimedia.org/wiki/File:Triund_Hill_Trek.jpg) | **Open ridge meadow dome context:** Confirms broad open gentle meadow domes at Triund Top remain tree-free and patchy—interrupted by **exposed pale slate cobble knuckles, dry grazing tracks, and uneven tussock hummocks** rather than uniform smooth lawn. | **Observed:** Broad open dome geometry with rocky earth breakups.<br>**Inferred:** Micro-patch noise scale (`2–7 m` swaths) used in procedural texture/mesh synthesis (no whole-photo projection or person copying). |

### B. Root Causes Identified in `waypoint_090.png` & `waypoint_135.png`

1. **Flat green low-slope macro albedo (`triund_terrain_albedo_v4.png`):** `generate_macro_albedo_v2.py` drove `rock_frac` mostly from `0.58 * slope_hi`, dropping near `0` across gentler open meadow ridges (`slope < 0.35` at `Z > 20 m`, waypoints `90` & `135`). Beyond `25–55 m` where `terrain_detail.gdshader` fades `detail -> 0`, only uniform saturated green turf remained.
2. **Low macro patch contrast in near PBR turf (`turf_albedo.png`):** Uniformly spaced green/brown criss-cross blades around `reference_luma = 0.068` flatten to smooth green noise past `~8 m` instead of showing darker earth pockets and pale straw tussock crowns.
3. **Isolated single-tuft 3D geometry (`triund_grass_tuft.glb`):** Single `0.28–0.44 m` tufts spaced metres apart across `±12 m` leave wide bare terrain stretches between tufts in open meadow camera views.

### C. `v5` Meadow Refinements & Uncertainty

- **Macro Albedo `v5` (`assets/terrain/triund_terrain_albedo_v5.png` + `triund_ridge_terrain_v5.glb`):** Preserves `v4`'s steep-slope/cutbank slate calibration and `1:1` collision-matched mesh geometry, while adding **gentle-slope meadow mosaic (`2–7 m` straw/olive swaths, contour grazing wear lanes, dark humus patches, and subtle emergent slate knuckles)** compatible with `terrain_detail.gdshader` (`off_trail_warm_soil_leak = 0.0`).
- **Close-Range PBR Turf `v2` (`assets/surfaces/turf_v2_{albedo,normal,roughness}.png`):** Adds tussock-clump clusters, dry straw mats, dark humus/pebble pockets, and stronger `turf_v2_normal.png` relief on the `2.0 m` tile.
- **Multi-Tuft Meadow Mats (`assets/vegetation/triund_meadow_tufts_v2.glb`):** `3` spreading `0.88–1.42 m` tussock cluster patches (`236–306` tris/instance) giving `4×–6×` higher ground coverage per MultiMesh instance without exceeding triangle budgets (`triund_grass_tuft.glb` preserved untouched).
- **Explicit Uncertainty:** Seasonal balance varies sharply between dry pre-monsoon straw (`April`, `8679784957.jpg`) and greener post-monsoon turf; exact patch positions and grazing lane layouts on the upper meadow dome are constructed procedural approximations calibrated to `2013` / `2015` swatches rather than an orthophoto survey.

---

## 6. Waypoint 90 / 135 Broad-Slope Turf Review & `v6` / `v3` Contour-Terracette Upgrade

Follow-up review of broad grassland flanks visible in the waypoint 90 and 135 route captures and `captures/latest.png` against `runtime/terrain_detail.gdshader`, `triund_terrain_albedo_v5.png`, `turf_v2_albedo.png`, and licensed Triund photography:

### A. Reference Licenses & Observed Grassland Patterns vs. Inferred Detail
- **Attributed References:** `trail_8679784957.jpg` (`~151.3 m` W, **CC BY-SA 2.0**), `trail_8680894554.jpg` (`~211.2 m` W, **CC BY-SA 2.0**, *Kiran Jonnalagadda*, `2013-04-22`), `Triund (22356802630).jpg` (`~130.4 m` from midpoint, **CC BY 2.0**, *Ashish Gupta*, `2015-10-24`), and `Triund Hill Trek.jpg` (**CC BY 4.0**, *Tanvi.sharmaaa*, `2019-06-09`).
- **Observed Patterns:**
  1. **Contour-stepped tussock terracettes (`8679784957.jpg`):** Open grazing-worked slopes form nearly horizontal **contour terracettes (`~1–2.5 m` across slope)** with sun-dried straw-olive tussock crowns sitting over dark shaded soil-and-litter riser seams—never smooth isotropic green clouds (`v5`'s soft `0.36–0.72` `smoothstep` waves in `triund_terrain_albedo_v4_vs_v5.png`).
  2. **Exposed gravel/slate knuckles & grazing tracks (`8680894554.jpg`, `22356802630.jpg`):** Pale grey-brown slate pebbles, dry root-humus hollows, and narrow compacted grazing paths (`~12–18%` area) break up `10°–26°` grass flanks cleanly.
  3. **Shader luminance coupling (`runtime/terrain_detail.gdshader`):** Close-up `turf_color` drives `grain = clamp(surface_luma / 0.068, 0.65, 1.35)` while macro hue comes from `base_color` (`G_lin - R_lin >= 0.004` for turf; `R_lin - G_lin <= 0.012` off-trail to maintain `off_trail_warm_soil_leak = 0.0`).
- **Inferred Surface Detail (`Uncertainty`):**
  - Exact terracette contour wavelength (`~1.8–2.8 m`), grazing-scar placement, dark humus shadow fraction, and `turf_v3` micro-luma amplitude (`[0.044, 0.095]` around `0.068`) are inferred procedural calibrations matching April/October visual character (`no photo projection`).

### B. Preserved Geometry & Zero-Overhead Budget
- **Preserved `1:1` Geometry & Trail Boundaries:** `triund_ridge_terrain_v6.glb` (`assets/terrain/triund_terrain_albedo_v6.png`, `2048 × 2048`) preserves `v5`/`v3` terrain vertex coordinates, collision (`triund_ridge_collision_v3.glb`), `off_trail_warm_soil_leak = 0.0`, and steep-slope rock mapping cleanly.
- **Close-Up Turf `v3` (`assets/surfaces/turf_v3_{albedo,normal,roughness}.png`, `512 × 512`):** Identical memory/texel budget to `turf_v2` (`0` extra draw calls or triangles).
