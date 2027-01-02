# Triund Segment Regional Vegetation Research

**Target segment:** Triund Ridge segment, Kangra District, Himachal Pradesh, India  
**Segment coordinates & elevation (from `research/trail.md`):** ~`32.262° N, 76.353° E`, elevation `2,795.52 m – 2,841.26 m` ASL, length `346.10 m`, open ridge/edge-of-forest rocky & grassy corridor (`> 42%` steep slate exposures beside `15%–42%` grassy hillside and `~1.9 m` benched dirt tread).

---

## 1. Selected Species

- **Scientific name:** *Cotoneaster microphyllus* Wall. ex Lindl. (Rosaceae)
- **Common / regional names:** Rockspray Cotoneaster, Small-leaved Cotoneaster; local Himalayan name **Khilgu** (reported across western Himalayan hills).
- **Selection rationale for this vertical slice:**
  1. Fits the **`2,795–2,841 m`** Dhauladhar ridge ecotone (upper moist temperate oak–rhododendron margin transitioning to rocky grassy ridge slopes).
  2. Prostrate, low mat-forming habit (`0.10–0.60 m` tall) hugs exposed slate outcrops and trail shoulders without blocking sightlines on the `1.9 m` benched dirt tread or requiring heavy tree-canopy alpha cards.
  3. Evergreen, wind-tolerant woody structure provides year-round grounded visual scale and slope-hugging ground cover compatible with low-draw-call `gl_compatibility` rendering.

---

## 2. Botanical Evidence, Habitat & Distribution

### Ecological context of Triund / Dhauladhar (~2,800 m ASL)
- Studies of the Dharamshala–Triund altitudinal gradient in the Dhauladhar range (Kangra District, Himachal Pradesh) place **1,500–3,300 m** in the **moist temperate zone**, transitioning near **2,800–2,850 m** from closed oak–rhododendron forest (*Quercus semecarpifolia*, *Rhododendron arboreum*, with coniferous associates *Abies pindrow*, *Pinus wallichiana*) into open rocky ridge grasslands and subalpine shrub margins.
- On wind-exposed ridge shoulders and rocky slate clearings around ~2,800 m, tall trees give way to low cushion/prostrate shrubs alongside herbaceous flora (*Primula*, *Potentilla*, *Anemone*, tussock grasses).

### *Cotoneaster microphyllus* traits & habitat
- **Elevation range:** Recorded across the Himalayas from **~2,000 m to 5,400 m** ASL, including western Himalayan / Himachal Pradesh localities (Flowers of India cites `2,000–3,000 m` in Himachal Pradesh and up to `5,400 m` in broader Himalayan/alpine distribution; Flora of China notes thickets and mountain slopes `2,000–4,200 m`).
- **Native range:** Himalayas (northern India including Himachal Pradesh and Uttarakhand, Pakistan, Nepal, Bhutan, Tibet), southwestern China, and Myanmar.
- **Substrate & micro-habitat:** Trailing and creeping directly over rocks, exposed cliff ledges, gravelly/rocky mountain slopes, and dry or well-drained grassy hillsides in open sun.
- **Morphology & scale:**
  - **Height:** Typically **`0.10–0.60 m`** (low, prostrate mounding habit), spreading horizontally wider than tall (`~0.5–1.5+ m` across mature mats).
  - **Branches & stems:** Stiff, tortuous, divaricately spreading dark grey-brown woody branches that layer and anchor closely over uneven stone/soil surfaces.
  - **Foliage:** Evergreen or semi-evergreen, very small (`4–13 mm`), leathery, glossy dark olive-green elliptic-ovate leaves packed densely into layered leafy sprays; dull greyish-green/woolly underneath.
  - **Flowers & fruit:** Small solitary white to pinkish-white blooms (`8–10 mm`, May–June) followed by persistent globose dull-to-bright scarlet berries (`5–10 mm`) into autumn/winter.

---

## 3. Source Links

1. **Plants For A Future (PFAF)** — *Cotoneaster microphyllus* profile (elevation `2,000–5,400 m`, prostrate rocky slope habit, dimensions `~0.5 m` tall × `1.5 m` spread):  
   https://pfaf.org/user/Plant.aspx?LatinName=Cotoneaster%20microphyllus
2. **Flowers of India** — *Rockspray Cotoneaster / Cotoneaster microphyllus* (Himachal Pradesh distribution, `2,000–3,000 m`, prostrate evergreen habit, leaf/flower/berry morphology):  
   http://www.flowersofindia.net/catalog/slides/Rockspray%20Cotoneaster.html
3. **Flora of China (eFloras)** — *Cotoneaster microphyllus* taxonomic description (mountain slopes, rocks, thickets, leaf size `4–10(–13) mm`, persistent red pomes):  
   http://www.efloras.org/florataxon.aspx?flora_id=2&taxon_id=200010752
4. **Missouri Botanical Garden Plant Finder** — *Cotoneaster microphyllus* horticultural & structural habit reference (stiff spreading branches creeping over rocks, dense small glossy foliage):  
   https://plantfinder.mobot.org/PlantFinderDetails.aspx?taxonid=286566&isprofile=0&pt=2
5. **Wikipedia** — *Cotoneaster microphyllus* overview & Himalayan native range:  
   https://en.wikipedia.org/wiki/Cotoneaster_microphyllus
6. **Dhauladhar / Dharamshala–Triund vegetation zonation study (IJISRT PDF)** — altitudinal bands around Triund (`1,500–3,300 m` moist temperate oak–rhododendron transition at `~2,800–2,850 m`):  
   https://www.ijisrt.com/assets/upload/files/IJISRT24DEC990.pdf

---

## 4. Explicit Uncertainty & Evidence Scope

- **No field botanical survey at exact segment coordinates:** The presence of *Cotoneaster microphyllus* on this specific `346.10 m` OSM trail segment (`triund_segment_data.json`) is a **plausible regional inference** based on Himachal Pradesh / Dhauladhar altitudinal zone records (`2,000–3,000 m`), not a ground-truthed quadrat survey or geotagged specimen record from those exact metres of ridge.
- **No quantitative spacing/cover data:** Exact shrub density, patch clump frequency, and species dominance vs. *Berberis*, *Juniperus squamata*, or pasture-grazed turf on this heavily visited tourist ridge are not measured here. Heavily trampled sections near Triund camp/ridge crest likely show reduced woody cover compared to steeper rocky shoulders.
- **Geometric abstraction for real-time rendering:** Individual `4–13 mm` leaves are represented as lightweight faceted evergreen foliage pads (`~400–650` triangles per shrub variation) rather than micro-leaf alpha cards so the vertical slice stays fast under Godot `gl_compatibility` without alpha-clip overdraw.


---

## 5. Photo-Guided *Rhododendron arboreum* Understory Study (`triund_shrub_v2.glb`)

Follow-up review of geotagged Wikimedia Commons photographs documented in `research/visual_audit.md` (`Section 5`) and `assets/references/triund/` (`ATTRIBUTION.md`) against `captures/latest.png`:

### A. Photographic Evidence & Local Corridor Boundaries

| Geotagged View (`GPS`) | Distance | License & Source | Understory Evidence Observed |
| :--- | :---: | :--- | :--- |
| `Triund_trek_route_(8680899352).jpg` (`32.26179° N, 76.35345° E`, 2013-04-22) | `76.0 m` | **CC BY-SA 2.0**, Kiran Jonnalagadda — [Commons](https://commons.wikimedia.org/wiki/File:Triund_trek_route_(8680899352).jpg) | Foreground rocky approach displays broad **`1.0–1.5 m` multi-stemmed *Rhododendron* bushes** with leathery olive-yellow/dark-green leaves and scattered April crimson trusses beside *Quercus* trunks. |
| `Triund_trek_route_(8680897302).jpg` (`32.26229° N, 76.35226° E`, 2013-04-22) | `131.5 m` | **CC BY-SA 2.0**, Kiran Jonnalagadda — [Commons](https://commons.wikimedia.org/wiki/File:Triund_trek_route_(8680897302).jpg) | Dense **`1.2–2.2 m` tall trailing *Rhododendron arboreum* thickets** clothe `35°–45°` embankments immediately above the narrow trail cutbank (`~0.8–4.0 m` lateral range). |
| `Triund_trek_route_(8679784957).jpg` (`32.26209° N, 76.35209° E`, 2013-04-22; `assets/references/triund/`) | `151.3 m` | **CC BY-SA 2.0**, Kiran Jonnalagadda — [Commons](https://commons.wikimedia.org/wiki/File:Triund_trek_route_(8679784957).jpg) | Shows multi-tier **1–2 m dark-olive *Rhododendron* cushions** cascading down the upper slope (`left`) and framing the outer curve (`right`, blooming April red-crimson clusters) above tussock banks. |
| `Triund_trek_route_(8680894554).jpg` (`32.26248° N, 76.35139° E`, 2013-04-22; `assets/references/triund/`) | `211.2 m` | **CC BY-SA 2.0**, Kiran Jonnalagadda — [Commons](https://commons.wikimedia.org/wiki/File:Triund_trek_route_(8680894554).jpg) | Dense understory *Rhododendron* wall bordering mossy oak trunks right off the footpath (`~1.0–3.5 m` uphill). |
| `Triund_(22356802630).jpg` (`32.26153° N, 76.35451° E`, 2015-10-24) & `Triund_(22357041548).jpg` | `130–179 m` | **CC BY 2.0**, Ashish Gupta — [Commons](https://commons.wikimedia.org/wiki/File:Triund_(22356802630).jpg) | **Contrast boundary:** Once emerging onto **Triund Top (`~2,825–2,850 m` ASL)**, tall understory scrub disappears in favor of open grazed meadow grass and boulders. |

### B. Specific Understory Gap in `captures/latest.png` & Design Constraints

- **Scale gap:** Current `triund_shrub.glb` (`v1`) models `0.19–0.33 m` ankle-high *Cotoneaster* cushions, whereas `triund_ridge_trees_v2.glb` jumps directly to `4.06–10.74 m` canopy trees (`>= 6 m` trail clearance). Nothing bridges the **`0.8–1.8 m` eye-to-waist *Rhododendron* hillside understory** seen in all four `2013` approach photos (`76–211 m`).
- **Asset design (`assets/vegetation/triund_shrub_v2.glb`):**
  - Preserves `triund_shrub.glb` (`v1`) untouched.
  - Builds 3 distinct low-poly `+Y` up shrub variants (`~460–610` tris each, `< 1,700` tris total):
    1. `Triund_Rhodo_Understory_01` (`~1.25 m` tall × `1.55 m` wide, banked multi-stem clump, `-0.18 m` buried root collar).
    2. `Triund_Rhodo_Understory_02` (`~1.65 m` tall × `2.05 m` wide, broad cascading hillside thicket cluster, `-0.22 m` root collar).
    3. `Triund_Rhodo_Understory_03` (`~0.88 m` tall × `1.20 m` wide, compact wind-pruned upper-flank bush, `-0.16 m` root collar).
  - Muted spring/pre-monsoon leaf rosettes (deep evergreen + lighter sage-olive upper rosettes) with restrained deep crimson truss accents (`<= 5%` surface triangles, no neon pink).

### C. Recommended Placement Zones, Density & Uncertainty (For Codex)

- **Primary wooded approach zone (`Z_world < +20 m`, matching lower/mid switchbacks ascending out of tree cover):**
  - *Trail clearance:* **`1.5–10.0 m`** off trail centerline (`>= 1.5 m` guarantees walkable `1.9 m` tread stays clear; place on steep `18°–42°` flank embankments, `normal.y ∈ [0.74, 0.95]`).
  - *Recommended density:* **`~35–55` clumps** clustered naturally in loose pockets (minimum spacing `2.2–3.0 m` between bushes; avoid obstructing line-of-sight on tight inner hairpin corners).
- **Upper transition / meadow clearing (`Z_world ∈ [20 m, 28 m]`):** Taper steeply (`0–8` dwarf `Understory_03` only along rock margins); keep **`Z_world > 28 m` open** per `22356802630.jpg`.
- **Geographic uncertainty:** The four `2013` approach photos document **`76–211 m` west** of our `346 m` segment; exact clump stem density inside the final `346 m` upper corridor (`Z ∈ [0, 45.7 m]`) and year-round bloom intensity (April spring peak vs sparse post-monsoon greenery) remain **photographically anchored inferences**, not a direct meter-by-meter stem census.


---

## 6. Close-Up Leaf, Whorl, Bark & Bloom Audit (`triund_shrub_v3`)

Triggered by visual inspection of `captures/latest.png` (foreground bottom-left `v2` shrub) against macro crops from geotagged Commons photos (`assets/references/triund/trail_8679784957.jpg`, *151.3 m*, and `Triund_trek_route_(8680899352).jpg`, *76.0 m*, both *Kiran Jonnalagadda*, `2013-04-22`, **CC BY-SA 2.0**):

### A. Specific Photographic Features Observed
1. **Individual Leaf Silhouette & Whorl Habit:**
   - Real *Rhododendron arboreum* foliage grows in **terminal umbrella-like whorls (`6–8` blades per twig apex)** rather than lumpy cushions.
   - Each leaf blade is **leathery, narrow oblong-lanceolate (`~12–18 cm` long × `3.5–5.5 cm` wide, ~`3.3 : 1` aspect)**, emerging radially outward (`30°–50°`) before **drooping steeply downward (`35°–65°`)** with a central V-midrib fold.
2. **Tonal Separation & Undertone:**
   - Upper waxy adaxial faces catch cool-warm olive speculars (`Mat_Rhodo_Leaf_Upper`, muted olive), shaded interior whorls fall into deep forest green (`Mat_Rhodo_Leaf_Inner`), and curling margins reveal a paler grey-olive cast (`doubleSided: true` `glTF` export without alpha-cutout overdraw).
3. **Bark & Stem Structure:**
   - Multi-stemmed gnarled dark charcoal-brown woody trunks (`30–60 mm` diameter) fork cleanly underneath the drooping foliage canopy without protruding stiffly above leaves.
4. **Bloom Density:**
   - In `8680899352.jpg` (`76 m`), many foreground bushes have **zero or only `1–3` tight crimson flower trusses**, while `8679784957.jpg` (`151 m`, April peak) shows scattered crimson-rose clusters nestled subtly between upper leaf whorls (`<= 4` small trusses per bush in `v3`, zero bright neon blossoms).

### B. Rendering Budget & Scale Contract (`triund_shrub_v3.glb`)
- **Opaque Double-Sided Leaf Geometry:** Each leaf is modeled as a folded `4`-triangle lanceolate blade (`5` vertices, `35°–65°` drooping pitch, varied azimuthal yaw & blade curvature), zero alpha-mask texture cards (no transparency sorting cost under Godot `gl_compatibility`).
- **Per-Instance Budget:**
  - `Triund_Rhodo_Leafy_01` (`1.36 m` tall, `24` whorls / `144` individual leaves): `~860–960` tris.
  - `Triund_Rhodo_Leafy_02` (`1.72 m` tall, `32` whorls / `192` leaves): `~1,120–1,220` tris.
  - `Triund_Rhodo_Leafy_03` (`0.98 m` tall, `16` whorls / `96` leaves): `~640–720` tris.
  - Across `35–55` trailside instances (`MultiMeshInstance3D`), total draw load stays **`~35k–55k` opaque triangles**, safely within MacBook Air M4 `gl_compatibility` frame budgets.
- **Preserved Contract:** Keeps `v2` metre scale (`0.98–1.76 m`), `Y=0` ground plane origin, and `-0.16..-0.22 m` buried multi-stem root collars unchanged (`triund_shrub.glb` and `triund_shrub_v2.glb` untouched).
