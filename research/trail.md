# Trail Segment Research — Triund Ridge Approach (Himachal Pradesh, India)

## 1. Proposed Segment & Rationale

- **Segment:** Upper switchback & ridge approach on the **Triund Hill / Galu Devi–Triund Trail**, overlooking McLeod Ganj / Dharamshala in Kangra District, Himachal Pradesh, India (Dhauladhar Range).
- **Why this segment:**
  1. **Right prototype length:** `346.3 m` 2D horizontal length (`~350.8 m` 3D surface length), squarely inside the `200–400 m` target slice (~5–10 minutes of walking with stops).
  2. **Natural slope transitions & switchbacks:** Starts on a tight switchback (`d = 0–35 m`), climbs a steeper diagonal (`d = 35–75 m`, `~17%` grade), flattens across a gentle ridge bench / saddle (`d = 75–201 m`, `~4%–6%` grade), and finishes with a sustained steep climb onto the Triund ridge crest (`d = 201–346 m`, `~18.5%` average grade). This exercises uphill effort, fatigue accumulation, pace recovery on the gentler bench, and steep climb pacing in a single compact `200 m × 200 m` footprint.
  3. **Open, verifiable alignment & DEM:** Both trail centerline geometry (OpenStreetMap `way/56688112` + `way/537044551`) and elevation raster (Copernicus DEM GLO-30 tile `N32_E076`) are openly licensed and directly verifiable.

---

## 2. Coordinates, Coordinate System & Segment Bounds

- **Geographic CRS (Source Data):**
  - Horizontal datum: **WGS84 / G1150 (`EPSG:4326`)**
  - Vertical datum: **EGM2008 geoid** (Copernicus DEM GLO-30)
- **Projected Reference CRS:** **WGS 84 / UTM Zone 43N (`EPSG:32643`)**
- **Local Blender / Prototype Origin `(0, 0, 0)`:**
  - Located at the segment start point (node index `80` of OSM `way/56688112`):
  - **Latitude / Longitude:** `32.2622609° N, 76.3531713° E`
  - **UTM Zone 43N:** `Easting = 627454.25 m`, `Northing = 3570309.42 m`
  - **Elevation ASL (`Z = 0` reference):** `2795.52 m` (Copernicus DEM GLO-30 bilinear sample)
  - **Local Axes:** `+X` = East, `+Y` = North, `+Z` = Up (1 Blender Unit = `1.0 m`)
  - **Local Tangent Scale Factors at Origin:** `110,891.41 m/deg` latitude, `94,223.18 m/deg` longitude
- **Segment End Point (node `16` of OSM `way/537044551`):**
  - **Latitude / Longitude:** `32.2626434° N, 76.3541111° E`
  - **Local Coordinates:** `X = +88.55 m`, `Y = +42.42 m`, `Z_cop30 = +45.75 m` (`2841.26 m` ASL)
- **Segment Metrics:**
  - **2D Trail Length:** `346.31 m`
  - **Trail Elevation Range:** `2795.52 m` to `2841.26 m` ASL (`+45.75 m` net gain; mean grade `13.2%`)
  - **Terrain Patch Bounds (`200 m × 200 m`):** `X ∈ [-40.0, +160.0] m`, `Y ∈ [-130.0, +70.0] m`
  - **Full Patch Elevation Range (Copernicus GLO-30):** `Z_local ∈ [-78.60 m, +53.22 m]` (`2716.92 m` to `2848.74 m` ASL)

---

## 3. Source Data, Links, Licenses & Resolution

### 3.1 Trail Alignment — OpenStreetMap (Overpass API)
- **Sources:**
  - `way/56688112` (*"Triund Hill Trail"*, nodes `80..103` used): <https://www.openstreetmap.org/way/56688112>
    - OSM tags: `highway=path`, `foot=designated`, `bicycle=no`, `surface=dirt`, `sac_scale=demanding_mountain_hiking`, `trail_visibility=excellent`
  - `way/537044551` (*"Galu Devi - Triund Trail"*, all nodes `0..16` used): <https://www.openstreetmap.org/way/537044551>
    - OSM tags: `highway=path`, `foot=designated`, `bicycle=no`, `surface=dirt`, `sac_scale=demanding_mountain_hiking`, `trail_visibility=excellent`
  - Extracted dataset saved locally at [triund_segment_data.json](data/triund_segment_data.json).
- **License:** Open Database License (**ODbL 1.0**) — © OpenStreetMap contributors (<https://www.openstreetmap.org/copyright>).
- **Resolution & Uncertainty:**
  - Node spacing along the `346.3 m` segment averages `~8.9 m` (`1.1 m` to `44.3 m` between consecutive vertices).
  - Crowdsourced GPS tracks on steep forested/ridge terrain typically carry `±3–10 m` horizontal uncertainty. One `1.1 m` vertex pair (`osm 84→85`) shows GPS jitter.

### 3.2 Elevation Data — Copernicus DEM GLO-30 (Cross-checked with SRTM 30 m)
- **Primary DEM Source:** Copernicus DEM GLO-30 (`Copernicus_DSM_COG_10_N32_00_E076_00_DEM.tif`), distributed as a public Cloud Optimized GeoTIFF via AWS Open Data (<https://registry.opendata.aws/copernicus-dem/>) and ESA Copernicus Space Component (<https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM>).
- **Cross-check Source:** NASA SRTM GL1 (`srtm30m`) queried via OpenTopoData (<https://api.opentopodata.org/v1/srtm30m>), e.g., junction node `(32.261429° N, 76.354495° E)` measures `2813.0 m` (SRTM) vs `2814.27 m` (Copernicus GLO-30).
- **License:** Free and open public access under the Copernicus Data Policy (DLR / Airbus Defence and Space / ESA).
- **Resolution & Uncertainty:**
  - **Posting:** `1 arc-second` (`0.00027778°`), equivalent to **`~26.2 m` (E–W) × `~30.8 m` (N–S)** at `32.26° N`.
  - **Specification accuracy (Copernicus Product Handbook):** Absolute vertical accuracy `< 4 m` (LE90), relative vertical accuracy `< 2 m` for slopes `≤ 20%` and `< 4 m` for slopes `> 20%`, horizontal accuracy `< 6 m` (CE90).
  - **Important DSM limitation:** GLO-30 is a **Digital Surface Model (DSM)** derived from TanDEM-X radar (2011–2015), not a bare-earth LiDAR DTM. Tree canopy along lower forested sections or sharp ridge cliff edges can introduce multi-metre vertical bias and smooth away narrow footpath benches.

---

## 4. Measured Facts vs. Assumptions & Provisional Details

| Aspect | Status | Details & Gap Explanation |
| --- | --- | --- |
| Macro terrain relief (`200 m × 200 m`) | **Measured (GLO-30 DSM)** | Directly sampled from `Copernicus_DSM_COG_10_N32_00_E076_00_DEM.tif`, cross-checked against SRTM 30 m (`~1.3 m` agreement at junction). |
| Macro trail path & switchback layout | **Measured (OSM), GPS-level accuracy** | Directly extracted from `way/56688112` + `way/537044551` (`surface=dirt`, `trail_visibility=excellent`). Exact sub-metre centerline position is unverified against orthophotos/field survey (`±3–10 m` GPS uncertainty). |
| Footpath width & benched cross-slope | **Provisional / Derived** | A `30 m` DEM cannot resolve a `~1.5–2.0 m` dirt footpath cut into a `40%–80%` sidehill. Raw DEM cross-slopes reach `~80%` and a `1.1 m` GPS jitter causes an artificial `79.9%` spike. In the Blender terrain asset, the centerline profile is gently smoothed over `~12 m` and a **`1.8 m` wide benched dirt tread** (`≤ 4%` outslope) is blended onto the DEM hillside so a third-person walker has plausible ground contact. |
| Trailside rocks & surface texture | **Provisional / Representative** | Specific boulder positions and soil/rock PBR appearance are not surveyed in OSM/DEM; grounded rock obstacles are placed near the ridge shoulder and switchbacks as representative Dhauladhar slate/granite obstacles for controller testing. |
| Local weather / photography | **Not sourced** | No third-party trail photographs were embedded to avoid unverified licensing. |
