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
