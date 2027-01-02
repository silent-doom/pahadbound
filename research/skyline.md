# Triund Viewpoint Skyline & Distant Dhauladhar Backdrop Research

**Target segment:** Triund Ridge segment, Kangra District, Himachal Pradesh, India  
**Origin (`(0, 0, 0)` local):** `32.2622609° N, 76.3531713° E`, `2,795.52 m` ASL (`+X = East`, `+Y_blender = North`, `+Z_blender = Up`; glTF `+Y_up = +Z_blender`, `+Z_south = -Y_blender`).

---

## 1. Visible Directions & Regional Skyline from Triund

Triund sits along a prominent ridge spur (`~2,795–2,850 m` ASL) dividing the steep Kangra Valley escarpment on the south from the main **Dhauladhar granite-and-slate crest** on the north:

- **North to East–Northeast (`0°–90°` azimuth — The Dhauladhar Wall):**
  - Immediately behind the Triund ridge crest (`~7–12 km` horizontal distance), the Dhauladhar divide rises steeply from the Laka Got / Lahesh saddle corridor up into a continuous jagged alpine crest reaching **`4,543 m` ASL at `7.3 km` (`~359°` N)**, **`4,643 m` ASL at `7.8 km` (`~18°` NNE)**, and **`4,727 m` ASL at `11.7 km` (`~86°` ENE)** in the Copernicus DEM GLO-30 extract.
  - Prominent regional landmarks along this North–Northeast sector include the **Indrahar Pass** trail notch (`~4,342 m`) and **Moon Peak / Mun Peak** (`~4,610 m`) along the rocky snow-streaked crest behind Triund.
- **South to Southwest (`170°–240°` azimuth — Kangra Valley Vista):**
  - Looking backward/downhill off the ridge toward McLeod Ganj, Dharamshala, and the Kangra plain, elevation drops dramatically across forested spurs and tea-slope valleys down to **`~499 m` ASL at `25 km` (`210°–230°` SSW)**, giving `~2,300 m` of vertical relief below the playable trail patch.

---

## 2. Elevation Data Sources, Licenses & Coverage

- **Primary Elevation Dataset:** **Copernicus DEM GLO-30 Public (`Copernicus_DSM_COG_10_N32_00_E076_00_DEM.tif`)**
  - **AWS Open Data Registry:** <https://registry.opendata.aws/copernicus-dem/>
  - **Direct GeoTIFF Tile:** <https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM> (`copernicus-dem-30m` public bucket)
  - **License:** Free, full, and open access under the **Copernicus Data Policy** (DLR / Airbus Defence and Space / ESA) with attribution required.
  - **Extracted resolutions used for the distant backdrop (`50 km × 50 km` around `(60, -30) m`):**
    - **Page 1 (`2 arc-sec`, `~52 m E–W × 62 m N–S`):** Southwest quadrant tile covering the near-field collar out to `~6.4 km`.
    - **Page 2 (`4 arc-sec`, `~105 m E–W × 123 m N–S`):** Regional overview tile covering the full `25 km` radial vista (`±25 km`) saved in [research/data/copernicus_glo30_dhauladhar_backdrop.json](data/copernicus_glo30_dhauladhar_backdrop.json).
- **Skyline & Geographic References:**
  - **Wikipedia — Triund:** <https://en.wikipedia.org/wiki/Triund>
  - **Wikipedia — Dhauladhar:** <https://en.wikipedia.org/wiki/Dhauladhar>
  - **Indrahar Pass / Moon Peak elevation references:** <https://treksandtrails.org> / regional Himachal trekking topographic summaries (~`4,342 m` Indrahar Pass, ~`4,610 m` Moon Peak).

---

## 3. Measured Terrain vs. Illustrative Elements & Uncertainty

| Layer / Feature | Source Basis | Explicit Uncertainty / Illustrative Note |
| :--- | :--- | :--- |
| **3D Macro Relief (`r = 104 m` to `25,000 m`)** | **Measured (Copernicus DEM GLO-30)** | Derived directly from `N32_00_E076_00` COG overviews (`~60 m` inner / `~123 m` outer). Radial mesh resampling smooths micro-pinnacles (`< 100 m` sharp arêtes appear slightly rounded to keep triangle count at `15,840` tris). |
| **Inner Seam Skirt (`104 m`–`260 m` box margin)** | **Illustrative Transition** | Recessed `-3.8 m` along the `X ∈ [-44, +164], Y ∈ [-134, +74] m` cutout rim so the distant backdrop stays strictly outside the `200 × 200 m` playable terrain without z-fighting. |
| **Surface Albedo, Snowline & Haze** | **Illustrative / Procedural** | `dhauladhar_backdrop_albedo.png` is procedurally generated from local elevation, slope steepness, aspect, and distance-to-horizon aerial haze (`> 3,920 m` snowline heuristic on slopes `< 42°`) rather than satellite photography or seasonal snow cover surveys. |
| **Horizons Beyond `25 km`** | **Clipped Horizon Rim** | Beyond `25 km` radius (far side of the Ravi valley or distant Kangra plains), the mesh terminates at `R = 25,000 m`; Godot `Camera3D.far` must be raised above `4,000 m` (recommended `45,000 m`) so the `7–25 km` Dhauladhar peaks are not clipped. |

---

## 4. Route-Review Backdrop Audit & `v3` Visual Refinement

Visual inspection of `/private/tmp/pahadbound-route-review/waypoint_040.png` (east-southeast spur looking `~0.4–5 km` across flanking slopes), `waypoint_090.png` (NNE Dhauladhar wall `7–12 km` behind open meadow), and `waypoint_170.png` (upper flanking spur) against licensed Triund reference views:

### A. Reference Views, Viewing Directions & Measured vs. Inferred Separation

| Reference Source | Coordinates & Viewing Direction | License & Source Link | Observed Distant Scenery Support |
| :--- | :--- | :--- | :--- |
| **`Copernicus_DSM_COG_10_N32_00_E076_00_DEM.tif`** (Page 1 `~52–62 m` + Page 2 `~105–123 m`) | Centered at `32.2623° N, 76.3532° E` (`r = 0.1–25 km` all azimuths) | **Copernicus Data Policy** — [AWS Registry](https://registry.opendata.aws/copernicus-dem/) | **Measured:** True ridge elevations (`4,543–4,727 m` at `7.3–11.7 km` N–ENE; Kangra foothills down to `~499 m` SSW), macro spur outlines, and drainage/couloir concavities. **Inferred/Smoothed:** Sub-`60 m` crag facets between DEM grid postings. |
| **`File:Cloud toching THe Mountains.jpg`** (User:Harminderkurala, `2015-05-26`) | `32.262218° N, 76.354468° E` (`~40 m` from end junction), looking **NNE (`~10°–55°` az)** across near spur toward Dhauladhar crest | **CC BY-SA 4.0** — [Commons File](https://commons.wikimedia.org/wiki/File:Cloud_toching_THe_Mountains.jpg) | **Observed:** Flanking `~0.5–4 km` ridge spurs show dark conifer/oak canopy texture broken by crisp pale-grey scree/rock chutes; high Dhauladhar wall holds **linear snow-filled couloirs/gullies** beside exposed dark rocky arêtes.<br>**Inferred:** Applying multi-scale procedural forest stippling, scree chutes, and concavity-driven snow gullies across azimuths outside this single frame (`no photo projection`). |
| **`trail_8679784957.jpg` & `trail_8680894554.jpg`** (Kiran Jonnalagadda, `2013-04-22`) | `32.262091° N, 76.352088° E` (`151.3 m` W) & `32.262480° N, 76.351394° E` (`211.2 m` W), looking west along forested spurs | **CC BY-SA 2.0** — [8679784957](https://commons.wikimedia.org/wiki/File:Triund_trek_route_(8679784957).jpg), [8680894554](https://commons.wikimedia.org/wiki/File:Triund_trek_route_(8680894554).jpg) | **Observed:** Muted dark evergreen/kharsu-oak canopy density (`~1,800–2,850 m`), grey weathered slate pockets, and olive-straw alpine openings—contrasting sharply with `v2`'s smooth mint-green flanks. |
| **`After the overnight snowfall (22356836830).jpg`** & **`Triund (22356802630).jpg`** (Ashish Gupta, `2015-10-24/25`) | `32.2808° N, 76.3635° E` (`~2.3 km` NNE) & `32.2615° N, 76.3545° E` (`~130 m`), **N–ENE** & **NE** | **CC BY 2.0** — [22356836830](https://commons.wikimedia.org/wiki/File:After_the_overnight_snowfall_(22356836830).jpg), [22356802630](https://commons.wikimedia.org/wiki/File:Triund_(22356802630).jpg) | Confirms stark high-contrast rock striations vs. trapped gully snow bands on Dhauladhar faces above `~3,300–4,600 m` (seasonal post-storm / May variation). |

### B. Root Mismatches in `v2` & `v3` Texture Refinement (`triund_dhauladhar_backdrop_v3.glb`)

1. **Primary Mismatch Identified:** `dhauladhar_backdrop_albedo.png` (`v1`/`v2`) rendered **`1024 × 1024` across `51,000 m`** (`49.8 m/texel`) using low-frequency smooth sine waves (`tex_var`), turning `0.4–5 km` nearby spurs (`waypoint_040.png`, `waypoint_090.png`, `waypoint_170.png`) into blurred pastel mint-green rubber slopes and high `4,500 m` snow couloirs into soft white blobs.
2. **`v3` Fix (Preserving `v2` `15,840`-tri Vertex Positions & Under-Rim Collar):**
   - Applies radial-power UV allocation (`r^0.55` in `dhauladhar_backdrop_mesh_data_v3.json`, `~6.5×` higher texel density on `0.2–3 km` flanking spurs while keeping exact `v2` vertex positions & `15,840`-tri seam collar) paired with `2048 × 2048` `dhauladhar_backdrop_albedo_v3.png` in `triund_dhauladhar_backdrop_v3.glb`.
   - Replaces smooth `1 km` sine waves with multi-scale `fBm` ridge strata, **DEM concavity-guided couloir snow streaks** (channelizing snow inside high rocky gullies instead of smooth white caps), **dark conifer/oak canopy stippling** + **pale rock chute streaks** matching `Cloud toching THe Mountains.jpg`, and cleaner aerial haze starting past `4.2 km` so near/mid spurs read crisply without fading to pastel putty.
   - **Explicit Uncertainty:** Seasonal snowline (`> 3,980 m` modulated by couloir concavity), exact forest stipple patterns, and high-frequency scree streaks are procedural landscape calibrations rather than sub-metre orthophotography or seasonal field mapping.

---

## 5. `captures/latest.png` Surface Review & `v4` Rock/Snow Transition Upgrade (`triund_dhauladhar_backdrop_v4`)

Follow-up review of `captures/latest.png` (active trail camera view looking across the steep left-hand flanking gorge at `0.15–3 km` and the distant Dhauladhar wall) against our attributed mountain reference archive (`Copernicus DEM GLO-30`, **Copernicus Data Policy**; `Cloud toching THe Mountains.jpg`, **CC BY-SA 4.0**; `After the overnight snowfall (22356836830).jpg` & `Triund (22356802630).jpg`, **CC BY 2.0**; `trail_8679784957.jpg` & `8680894554.jpg`, **CC BY-SA 2.0**):

### A. Observed Mountain Forms vs. Inferred Surface Detail
- **Observed (`captures/latest.png` mismatches vs. references):**
  1. **Near/mid gorge slopes (`0.15–3 km`) over-exposed as pale scree:** In `v3`, `w_steep` started exposing bare light rock at `slope = 0.34`, turning steep forested flanks (`2,000–2,850 m` ASL) in `captures/latest.png` into bright pale-grey slopes (`c_rock_mid`/`c_scree_pale` + additive sky haze) whereas `Cloud toching THe Mountains.jpg` and `8679784957.jpg` show dark evergreen oak/conifer cover clinging steeply (`up to ~35°–40°`) up to `~3,050 m` cut only by narrow scree chutes.
  2. **Smooth radial UV blobs & blurred rock-to-snow bands:** `v3`'s UV-space coarse value noise (`grid = 48`) stretched near the inner cutout (`r < 2 km`), and its `150 m` smooth elevation snow blend produced soft grey-to-white smeared caps instead of crisp **rock-ribbed arêtes (`> 4,200 m`) beside sharply bounded couloir snow ribbons** (`22356836830.jpg`).
  3. **Lack of tangent-space micro-relief (`normal_texture: null`):** Smooth shading across `~120 m` radial mesh quads softened ridge facets under sunlight.
- **Inferred Procedural Parameters (`Uncertainty`):**
  - World-metric Cartesian multi-octave ridge/foliage noise (`55 m–1.5 km`), forest slope-retention cutoff (`slope > 0.62`), crisp couloir snow transition (`45 m` band modulated by DEM concavity & slope aspect), subtle rocky scree/frost rim, delayed horizon haze (`> 4.8 km`, max `0.56`), and `1024 × 1024` tangent-space normal relief (`dhauladhar_backdrop_normal_v4.png`) are landscape-scale procedural calibrations rather than seasonal aerial orthophotos (`no photo projection`).

### B. `v4` Preserved Placement & MacBook Air Rendering Budget (`triund_dhauladhar_backdrop_v4.glb`)
- **Geometry & Placement Preserved `1:1`:** Exact `v3` `8,064` vertices / `15,840` single-sided upward triangles (`r^0.55` radial UVs, `±25 km` bounds, `(0, 0, 0)` origin, `0` collision shapes).
- **Textures (`0` alpha cutout):** `2048 × 2048` `dhauladhar_backdrop_albedo_v4.png` + `1024 × 1024` `dhauladhar_backdrop_normal_v4.png` packed into `1` matte `Mat_Dhauladhar_Backdrop_V4` material (`roughness = 0.94`).
