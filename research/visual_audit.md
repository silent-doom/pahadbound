# Triund Visual Reference Audit (`captures/latest.png` vs. Verified Trail Sources)

**Audited scene capture:** `captures/latest.png` alongside `runtime/terrain_detail.gdshader`, `runtime/shrub_scatter.gd`, `runtime/grass_scatter.gd`, `runtime/rock_scatter.gd`, and `assets/terrain/prepare_terrain_data.py` (all runtime/gameplay files left unchanged).  
**Selected segment bounds (`research/trail.md`):** `32.26226° N, 76.35317° E` to `32.26264° N, 76.35411° E` (`2,795.52–2,841.26 m` ASL, `346.3 m` length).

---

## 1. Attributed Reference Sources (Location, Date & Rights)

### A. Observations Directly On / Adjacent to the Selected Segment (`32.262° N, 76.353° E`)
1. **OSM Ways `way/56688112` & `way/537044551`** (`research/trail.md`, extracted 2026/2027) — `highway=path`, `surface=dirt`, `sac_scale=demanding_mountain_hiking`, **ODbL 1.0**. Confirms unpaved footpath alignment and steep switchback grades (`4%–28%`), not paved road.
2. **Copernicus DEM GLO-30 `Copernicus_DSM_COG_10_N32_00_E076_00_DEM.tif`** (`2011–2015` TanDEM-X radar, `1 arc-sec`), **Copernicus Data Policy (ESA/DLR/Airbus)**. Confirms `~30 m` macro topography (`2,717–2,849 m` ASL patch; `4,543–4,727 m` Dhauladhar wall `7–12 km` N–ENE).
3. **`File:Cloud toching THe Mountains.jpg`** — User:Harminderkurala, **2015-05-26 13:10**, **CC BY-SA 4.0**, **exact GPS: `32.26221772° N, 76.35446831° E`** (within `~40 m` of our segment's end junction!).  
   URL: https://commons.wikimedia.org/wiki/File:Cloud_toching_THe_Mountains.jpg  
   *Visual observations:* Steep near ridge shoulder covered in dark conifer/oak trees broken by light-grey rock cliff patches; behind it, the Dhauladhar wall (`4,000+ m`) displays persistent late-May snow couloirs/gullies and high cloud haze.

### B. Nearby Triund & Galu Devi–Snowline Trail Observations (`450 m – 2 km` away)
4. **`File:Triund Hill Trek.jpg`** — User:Tanvi.sharmaaa, **2019-06-09 11:40**, **CC BY 4.0**, **GPS: `32.261867° N, 76.348397° E`** (`~450 m` west along the same ridge trail).  
   URL: https://commons.wikimedia.org/wiki/File:Triund_Hill_Trek.jpg  
   *Visual observations:* Narrow **`~1.0–1.5 m` wide rocky stone-stepped dirt footpath** lined immediately (`0.5–1.5 m`) by weathered pale/warm-grey angular boulders; surrounding non-cliff slopes up to `~35°–40°` carry dense olive-green turf/tussocks right up to rock bases; clustered evergreen trees line the upper crest.
5. **`File:Accident prone areas on Triund trail (22357534708).jpg`** — Ashish Gupta, **2015-10-24 12:36**, **CC BY 2.0**, **GPS: `32.258622° N, 76.344166° E`** (`~950 m` SW along the steep approach).  
   URL: https://commons.wikimedia.org/wiki/File:Accident_prone_areas_on_Triund_trail_(22357534708).jpg  
   *Visual observations:* Narrow **`~1.0–1.3 m`** compacted dirt/pebble path flanked closely by large lichen-dappled grey rock faces, tangled evergreen bushes/shrubs, and grass tussocks clinging to `~35°–45°` rock pockets.
6. **`File:Climbing up from Triund (8680905196).jpg`** — Kiran Jonnalagadda, **2013-04-23 09:43**, **CC BY-SA 2.0**, **GPS: `32.266166° N, 76.353438° E`** (`~430 m` north ascending from Triund top).  
   URL: https://commons.wikimedia.org/wiki/File:Climbing_up_from_Triund_(8680905196).jpg  
   *Visual observations:* Open oak forest (*Quercus semecarpifolia*) with mossy trunks and dry brown leaf-litter / spring turf (`April`) above `2,840 m`.
7. **`File:After the overnight snowfall (22356836830).jpg`** (`2015-10-25`, **CC BY 2.0**, `32.280822° N, 76.363527° E`, Ashish Gupta) & **`File:A green carpet on the top of triund.jpg`** (`2017-06-10`, **CC BY-SA 4.0**, User:Babbu29).  
   URLs: https://commons.wikimedia.org/wiki/File:After_the_overnight_snowfall_(22356836830).jpg | https://commons.wikimedia.org/wiki/File:A_green_carpet_on_the_top_of_triund.jpg

### C. Regional Inference Only (Not Directly Measured on Segment)
- Exact shrub species (*Cotoneaster microphyllus*), grass species (*Poa alpina*), and Kangra slate fracture frequency along these specific `346 m` remain **regional Dhauladhar inferences** (`research/vegetation.md`, `research/ground_cover.md`, `research/geology.md`).

---

## 2. Scene Mismatches Observed in `captures/latest.png`

1. **Terrain looks smooth light-grey plastic with a narrow painted green/orange ribbon (`P0` mismatch):**
   - *Cause:* `prepare_terrain_data.py` switches to flat light-grey `slate` at `slope > 0.42`, which covers ~85% of the hillside; then `terrain_detail.gdshader` multiplies `grain` by `(0.5 - 0.3 * slate)` (= `0.20` on slate!) and `NORMAL_MAP_DEPTH` by `(1.0 - 0.75 * slate)` (= `0.25 × 0.3 = 0.075` on slate!). Consequently, `captures/latest.png` shows almost zero rock micro-relief and an unnaturally smooth bright-green halo along the trail edge.
   - *Reference reality (`Triund_Hill_Trek.jpg`, `Accident_prone_areas...jpg`):* Slopes are rugged, mottled dark rock/olive turf/earth with crisp normal variation, and grass extends well up `30°–40°` slopes rather than halting at a crisp painted border.
2. **Blue sky gap along the left downhill mountainside edge (`P0` geometric defect):**
   - *Cause:* In `captures/latest.png` (far-left edge), the sky background `Color(0.57, 0.72, 0.88)` is visible as a diagonal sliver beneath the mountain slope because `triund_dhauladhar_backdrop.glb`'s inner rim sits at `±104 m` (`4 m` outside the `±100 m` playable terrain border) with a `-3.8 m` vertical dip.
3. **Vegetation & rock scatter avoids steep turf and trail borders too aggressively (`P1` mismatch):**
   - *Scene behavior:* `grass_scatter.gd` rejects any slope with `normal.y < 0.876` (`> 28.8°`), leaving the entire visible right and left slopes barren of grass tufts (`captures/latest.png` shows only `~6` tufts near the tread and empty grey hillside everywhere else). Meanwhile `rock_scatter.gd` enforces `nearest >= 2.1 m` clearance, making the dirt track look swept and wide (`~2.4 m+` visual width) compared to the `~1.0–1.5 m` boulder-edged footpath in `Triund_Hill_Trek.jpg`.
4. **Distant Dhauladhar ridge invisible in starting view & missing upper-ridge tree framing (`P2` contextual mismatch):**
   - `Cloud_toching_THe_Mountains.jpg` (`32.2622° N, 76.3545° E`, right at our segment end) shows dark conifer/oak ridge trees framing the left flank and snow-streaked Dhauladhar ridges behind; `captures/latest.png` currently looks uphill into bare grey hillside with no ridge trees.

---

## 3. Prioritized Visual Change Recommendations (With Measurable Targets)

| Priority | File(s) Involved (for Codex / Future Asset Pass) | Concrete Change | Measurable Target |
| :---: | :--- | :--- | :--- |
| **P0** | `assets/backdrop/prepare_backdrop_data.py` (Antigravity next pass) &/or `runtime/` | Pull backdrop inner cutout inside `99.0 m` (`X ∈ [-39, +159], Y ∈ [-129, +69]`) with a slight `-0.6 m` seam tuck (or add a `-15 m` vertical terrain skirt on playable boundary) | **0 sky-colored pixels** visible beneath hillside horizon edges in `captures/latest.png` |
| **P0** | `runtime/terrain_detail.gdshader` & macro terrain palette | Increase slate detail albedo modulation `(0.5 - 0.3 * slate)` -> **`0.45` uniform** and `NORMAL_MAP_DEPTH` `(1.0 - 0.75 * slate)` -> **`0.55–0.75 * normal_strength`**; expand macro turf mask upper slope bound (`0.42..0.78` -> **`0.58..0.92`**) so grass turf isn't squeezed into a 1 m neon stripe | Visible craggy rock normal relief and mottled olive-slate slopes across `0–45 m` view; no uniform grey putty look |
| **P1** | `runtime/grass_scatter.gd` | Relax slope filter `normal.y < 0.876` (`28.8°`) -> **`0.78` (`38.7°`)** and raise attempts `2200 -> 3800` within `1.0–18.0 m` lateral range | Visible tufted grass cover extending up flanking slopes up to `~38°`, matching `Triund_Hill_Trek.jpg` |
| **P1** | `runtime/rock_scatter.gd` & macro soil width | Narrow visual dirt trail feather (`1.1–2.0 m` -> **`0.75–1.35 m`**) to match `~1.0–1.5 m` observed path width; allow `Triund_Slate_01` low stepping slabs down to **`0.85–1.60 m`** off centerline (`normal.y >= 0.70`) | Trail tread reads `~1.2–1.5 m` wide bordered naturally by low slate stones |
| **P2** | Future Blender tree asset (`assets/vegetation/`) | Author 2–3 lightweight Dhauladhar *Quercus semecarpifolia* / *Rhododendron* ridge-flank tree meshes (`~500–900` tris each) for sparse placement (`12–30 m` off-trail) | Ridge horizon silhouettes break bare slopes symmetrically with `Cloud_toching_THe_Mountains.jpg` |

---

## 4. Limitations

- **Snapshot timing & viewpoint dependence:** `Cloud_toching_THe_Mountains.jpg` (May) shows more spring snow gullies and clouds than `Climbing_up_from_Triund.jpg` (April leaf-litter) or post-monsoon `Triund_Hill_Trek.jpg` (June green meadow); exact seasonal ground greenness varies strongly across pre-monsoon vs. monsoon months.
- **No direct LiDAR / orthophoto ground truth at exact metre resolution:** Only geotagged crowd photos and `30 m` DEM confirm macro alignment; exact boulder positions remain illustrative.
