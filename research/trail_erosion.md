# Triund Trail Step, Embedded Stone & Erosion Study

**Target segment:** Upper switchback & ridge approach (`32.26226° N, 76.35317° E` to `32.26264° N, 76.35411° E`; local `200 × 200 m` patch `X ∈ [-40, +160] m`, `Y ∈ [-130, +70] m`; elevation `2,795.52–2,841.26 m` ASL, `346.3 m` length, `4%–28%` smoothed grades).  
**Question evaluated:** Does empirical evidence at the selected Triund segment support natural steps, embedded stones, and erosion/drainage features (excluding built architectural structures)?

---

## 1. Verdict Summary

**Yes — embedded stone steps, downhill bench-edge stabilizing boulders, and shallow rainwater washout / cobble-rib runoff ruts are directly documented along and immediately below the selected trail segment.** By contrast, engineered culverts, concrete stairs, and masonry retaining walls do **not** characterize the open walking trail itself (such masonry stairs appear only at the built Forest Rest House compound off the main footpath).

---

## 2. Attributed References (Site Observations vs. Regional Inference)

### A. Primary Site & Approach Trail Observations (Directly Showing Trail Tread)
1. **`File:Triund trek route (8680899352).jpg`** — Kiran Jonnalagadda (Bangalore, India), **2013-04-22 16:38**, **CC BY-SA 2.0**, GPS **`32.261786° N, 76.353447° E`** (**`local (+26.0, -52.7) m`**, inside our `200 × 200 m` patch near the middle trail saddle).  
   URL: <https://commons.wikimedia.org/wiki/File:Triund_trek_route_(8680899352).jpg>  
   *Trail tread observation:* Unmortared angular grey Kangra slate / quartzitic slabs (`~0.40–0.90 m` wide, `~0.10–0.22 m` step rises) sit deeply embedded into the compacted earth footpath, flanked by slightly protruding tabular rim stones along the downhill edge and washed angular gravel between exposed ribs.
2. **`File:Triund trek route (8679784957).jpg`** & **`File:Triund trek route (8680897302).jpg`** — Kiran Jonnalagadda, **2013-04-22 16:17–16:19**, **CC BY-SA 2.0**, GPS **`32.262091° N, 76.352088° E`** (`local (-102.1, -18.8) m`) & **`32.262286° N, 76.352255° E`** (`local (-86.3, +2.8) m`, immediately downslope from patch start).  
   URLs: <https://commons.wikimedia.org/wiki/File:Triund_trek_route_(8679784957).jpg> | <https://commons.wikimedia.org/wiki/File:Triund_trek_route_(8680897302).jpg>  
   *Trail tread observation:* Shows stacked, irregular natural stone risers (`~12–22 cm` high) worn smooth on upper faces by foot traffic, anchored by larger outer-lip boulders gripping the turf edge of the `~1.0–1.4 m` benched path; no formal piped drains or concrete curbs exist.
3. **`File:Triund trek route (8680895924).jpg`** — Kiran Jonnalagadda, **2013-04-22 16:11**, **CC BY-SA 2.0**, GPS **`32.262486° N, 76.351402° E`** (`local (-166.7, +25.0) m`).  
   URL: <https://commons.wikimedia.org/wiki/File:Triund_trek_route_(8680895924).jpg>  
   *Trail tread observation:* Steep rocky pitch with jagged weathered slate/phyllite ribs protruding `5–18 cm` across the washed dirt chute where monsoon runoff strips fine soil down to coarse cobble and bedrock.
4. **`File:Triund Hill Trek.jpg`** (Tanvi.sharmaaa, **2019-06-09 11:40**, **CC BY 4.0**, `32.261867° N, 76.348397° E`) & **`File:Accident prone areas on Triund trail (22357534708).jpg`** (Ashish Gupta, **2015-10-24 12:36**, **CC BY 2.0**, `32.258622° N, 76.344166° E`).  
   *Trail tread observation:* Narrow `~1.0–1.5 m` compacted dirt and stone-stepped trail punctuated by weathered rock ledges and shallow cross-slope drainage scouring along steeper pitches.
5. **Contrast — Built structure excluded:** `File:Sashazykov, Leave footprints, not garbage, Triund.jpg` (user `sashazykov`, **2015-05-16**, **CC BY-SA 4.0**, `32.262164° N, 76.353865° E`, `local (+65.3, -10.8) m`) shows painted concrete stairs beside the Triund Forest Rest House compound (`~10 m` off our open dirt path). Per task guidelines ("avoid inventing built structures"), concrete Rest House stairs and mortared masonry walls are excluded from trail-tread assets.

### B. Regional Geological & Geomorphic Inference (`research/geology.md`, `research/trail.md`)
- **OpenStreetMap `way/56688112` & `way/537044551`** (`surface=dirt`, `sac_scale=demanding_mountain_hiking`, **ODbL 1.0**) classify the trail surface regionally as unpaved dirt footpath rather than paved steps.
- **Drainage mechanics & Kangra Slate weathering:** On `4%–28%` Dhauladhar monsoon-washed trails (`research/geology.md`, IUGS Himachal Slate), surface water concentrates along depressed center/inner wheel-like dirt ruts, washing away silt and leaving **tabular cleavage slabs and angular `5–12 cm` cobble lag** acting as natural check-dams and informal water-bars across the path.

---

## 3. Prepared Trail Step & Erosion Assets (`assets/rocks/triund_trail_steps.glb`)

All 4 assets sit at local `(0, 0, 0)` ground contact with `-0.14` to `-0.22 m` buried skirts (`+Y up`, metres, `Triund_TrailStep_*` / `Triund_TrailEdge_*` / `Triund_TrailWash_*`) and gently beveled upper treads (`< 24°` top slope) for clean foot/capsule traversal:

| Variant Node Name | Feature Role | Dimensions (`X × Z × Y` in GLB m) | Height Above Ground (`Y_max`) | Buried Skirt (`-Y_min`) | Tris |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `Triund_TrailStep_Slab_01` | Embedded broad slate stepping slab | `0.85 × 0.51 × 0.31 m` | `+0.149 m` | `0.165 m` | `62` |
| `Triund_TrailStep_SteppedOutcrop_02` | Natural two-tier fractured bedrock riser | `1.08 × 0.72 × 0.40 m` | `+0.224 m` | `0.180 m` | `124` |
| `Triund_TrailEdge_Curb_03` | Downhill bench-edge stabilizing slab | `1.01 × 0.52 × 0.43 m` | `+0.214 m` | `0.215 m` | `62` |
| `Triund_TrailWash_Cobble_04` | Exposed cobble rib in shallow runoff furrow | `0.95 × 0.41 × 0.23 m` | `+0.095 m` | `0.135 m` | `230` |

---

## 4. Placement Guidance for Codex

1. **`Triund_TrailStep_Slab_01` & `SteppedOutcrop_02` (Trail-center / tread step zones):**
   - Place **only on steeper trail pitches (`grade >= 10%` or `normal.y < 0.992` along trail tangent)**, `dist <= 0.35 m` off centerline, oriented with long axis **roughly perpendicular (`±25°`) to trail tangent** (`Y` aligned closer to world up / subtle pitch match so the step top remains gentle, `sink = 0.02–0.04 m`). Minimum spacing along trail: `>= 4.5 m` (sparse natural clusters of 1–3 steps rather than a uniform staircase).
   - Enable convex collision so the hiker's `CharacterBody3D` (`floor_snap_length = 0.3`) steps onto them smoothly.
2. **`Triund_TrailEdge_Curb_03` (Downhill shoulder edge):**
   - Place **only on the downhill side of the benched trail** (`0.55–0.95 m` lateral offset toward the lower-elevation normal side), aligned within `±20°` **parallel to trail tangent**, embedded `~0.04 m` into soil (`>= 3.0 m` spacing along steeper switchbacks/outer curves).
3. **`Triund_TrailWash_Cobble_04` (Natural runoff wash ribs):**
   - Place diagonally (`~35°–55°` skew across trail tread) on moderate-to-steep dirty segments (`grade = 7%–18%`, `dist <= 0.25 m`, `>= 7.5 m` spacing) to read as shallow water-scoured cobble bars crossing the path.

---

## 5. Limitations & Uncertainty

- **Exact positions & spacing are inferred:** No centimetre-resolution trail condition log exists along these exact `346.3 m`; `ref_8680899352_70m.jpg` sits inside the patch (`d = 70 m`) confirming stone-stepped tread character nearby, while slab counts and spacing are illustrative averages from `2013–2019` geotagged photos.
- **No built structures:** Concrete stairs, timber water-bars, or metal handrails were intentionally omitted per evidence and task guidelines.
