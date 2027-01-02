# Triund Hiker Clothing & Equipment Review (`v4` -> `v5`)

**Target trail context:** Upper Triund Ridge segment (`2,795–2,841 m` ASL, Kangra District, Himachal Pradesh, India) — sustained steep switchbacks (`~17–28%` grades) with brisk ridge winds and exposed slate/scree footing.

---

## 1. Practical Himalayan Day-to-Overnight Trekking Gear Reference

1. **Layered Apparel System:**
   - Recommended Himalayan trekking apparel avoids cotton and uses a **moisture-wicking base + breathable mid/outer windproof shell layer** (`3–4` layer principle for rapid elevation/temperature changes on exposed ridges like Triund).
   - **Trousers & boots:** Durable synthetic trekking trousers with **articulated/reinforced knees and ankle scuff panels**, paired with **high-ankle waterproof hiking boots** featuring protective toe rands and deep rubber sole lugs for slate/scree grip.
2. **Backpack Capacity & Ergonomic Fit (`~25–35 L` Daypack / Light Rucksack):**
   - For day or light overnight treks like Triund (`20–30 L` typical daypack load modeled near `8 kg` in `course.gd`), proper load transfer relies on:
     - **Padded hip belt** resting snugly on the **iliac crest** (`~70–80%` load transfer to hips, zero floating gap around the waist).
     - **Contoured shoulder straps** hugging the upper shoulder/chest cleanly without pinching neck skin or floating above the deltoid.
     - **45° load-lifter straps** pulling the upper pack body close to the upper thoracic spine.
     - **Mid-chest sternum strap** keeping shoulder straps centered during climbs and arm swing.

### Reference Links
- **Decathlon India — Trekking Backpacks & Rucksacks Fit Guide** (pack volume sizing `20–30 L` vs multi-day, hip-belt weight transfer `70–80%`, sternum strap stabilization):  
  https://www.decathlon.in/c/trekking-backpacks-rucksacks-26135
- **Reccy — *The Himalayan Trek Packing Guide*** (layering shell jacket, fleece, high-ankle lugged boots):  
  https://www.reccy.in/blogs/get-out-with-reccy/the-himalayan-trek-packing-guide
- **TrekList — Backpacks Fit & Load Lifter Reference**:  
  https://treklist.in/backpacks/

---

## 2. Visual Audit of `v4` & Targeted `v5` Fixes

Inspecting [hiker_review_views_v4.png](../assets/characters/hiker_review_views_v4.png) and [hiker_preview_angles_v4.png](../assets/characters/hiker_preview_angles_v4.png) identified the following artificially blocky or floating features:
1. **Boxy Deltoid Shelves (`Hiker_Jacket`):** Sleeve root cylinders started too high (`Z = 1.380 m`, radius `0.082 m` protruding up to `1.462 m` above the torso shoulder line), forming square shoulder-pad corners.
2. **Floating Waist Belt & Shoulder-Top Strap Artifacts (`Hiker_Backpack`):** The `v4` belt (`Z = 1.00 m`) sat too high and floated `~2–3 cm` forward of the jacket torso in side view; shoulder straps cleared awkwardly near the collarbone and lacked load-lifters.
3. **Rigid Boxy Pack Hull:** Main compartment and pockets used flat rectangular blocks (`add_rounded_box`) rather than a tapered, spine-hugging rucksack contour with angled lid, side pocket bottle, and compression details.
4. **Smooth Seamless Garments:** Jacket, trousers, and boots lacked storm zipper plackets, collar/hood folds, reinforced knee/cuff patches, thigh pocket, rubber toe rands, and clear boot sole welts.

---

## 3. Uncertainties & Scope Limits

- **Representative trekking outfit, not a specific brand scan:** Materials remain procedural solid PBR zones (`Mat_Hiker_Jacket`, `Mat_Hiker_Trousers`, `Mat_Backpack_Fabric`, etc.) without scanned cloth weave textures, fold-simulation wrinkles, or brand logos so vertex counts stay lightweight (`~5–7k` tris) for Godot `gl_compatibility`.
- **Rig & physics contract strictly preserved:** Original `53` Quaternius `Rig` bones, `24 fps` `Idle_Loop` / `Walk_Loop` / `A_TPose`, `1.75 m` nominal frame (`1.76 m` with MakeHuman `hm08` hair), and boot sole clearance (`sole_min_z = 0.0004 m` in `A_TPose`) remain unchanged so [hiker_gait_contacts.json](../assets/characters/hiker_gait_contacts.json) works identically for `v5`.


---

## 4. Hiking Boot Sole Contact, Lug Geometry & Traction Biomechanics Study (`boot_sole_study_v1`)

### A. Audit of Existing `v5` Boot Mesh (`Hiker_Boots`)
Direct vertex inspection of `Hiker_Boots_Mesh` in `assets/characters/hiker_character_v5_fatigued_gait.blend` (`A_TPose`):
- **Mesh footprint:** `228` verts, `440` tris total (`Left` & `Right` mirrored around `X = ±0.0852 m`), `L` bounds `X ∈ [0.035, 0.135 m]` (`100 mm` width), `Y ∈ [-0.184, +0.082 m]` (`266 mm` length, `~EU 42`), `Z_min = 0.0004 m` (`sole_below_foot_bone = 0.0988 m` per `hiker_gait_contacts_v5.json`).
- **Geometric shortcoming:** Only `32` bottom vertices define a uniformly flat sole plate (`0.0 mm` lug cavity depth, `0.0 mm` heel-breast undercut, flat arch waist, and minimal `2.6 mm` toe-tip rise). While well calibrated for vertical collision clearance, visually and structurally it lacks mechanical bite features needed on Triund's alternating mud, loose gravel, and wet slate.

### B. Measured Footwear Engineering References & Sources
- **References reviewed (public technical footwear / biomechanics articles, informational citation only):**
  - Lug depth (`3–4 mm` hardpack vs `5–6 mm` hybrid mud/dirt vs `7+ mm` bog) & wide mud-shedding channel spacing: [gearandhome.com](https://www.gearandhome.com), [hikingfeet.com](https://www.hikingfeet.com), [inov8.com](https://www.inov8.com)
  - Wet-rock vs mud rubber hysteresis tradeoff (`Vibram Megagrip` vs rigid alpine compounds, `SATRA TM144` DCOF wet-stone contact area paradox, side-lug surface area): [vibram.com](https://www.vibram.com), [runrepeat.com](https://www.runrepeat.com), [trailhiking.com.au](https://www.trailhiking.com.au), [speck-sports.com](https://www.speck-sports.com)
  - Downhill `90°` undercut heel brake & forefoot toe rocker gait rollover: [outdoorgearlab.com](https://www.outdoorgearlab.com), [outdoorvoyage.com](https://www.outdoorvoyage.com)
  - Ankle stiffness vs joint stabilization on uneven terrain: [panoramaortho.com](https://www.panoramaortho.com)
- **Synthesized Hybrid Triund Outsole Targets (Mixed Dirt + Wet Slate):**
  - **Lug Depth (`5.0 mm`):** Hybrid sweet spot (`4–6 mm`) penetrating soft damp trail earth without overly reducing contact patch area on exposed wet Kangra slate.
  - **Void / Channel Spacing (`12–16 mm`):** Wide oblique chevron channels shed trail mud during toe-off rather than packing smooth.
  - **Toe Climbing Zone (`Y ∈ [-0.155, -0.125 m]`):** Broad micro-grooved rubber forefoot pad maximizing rubber-to-rock adhesion for wet slate slabs.
  - **Undercut Heel Brake (`Y = +0.004 m`):** Cleanly recessed midfoot arch shank (`6.0 mm` bridge clearance) paired with a crisp downhill heel-breast lip (`90°` anchor face facing downhill).
  - **Forefoot Toe Rocker (`+11.5 mm` rise from `Y = -0.135 -> -0.184 m`):** ~`11°` smooth upward toe spring matching `Walk` / `Walk_Uphill` push-off without snagging rock edges.

### C. Contact Contract Preservation & Limitations
- **Preserved Contract:** `boot_sole_study_v1.glb` maintains **`Z_min = 0.0004 m`** across all primary weight-bearing forefoot (`Y ∈ [-0.135, -0.055 m]`) and heel (`Y ∈ [+0.015, +0.070 m]`) lug crowns, matching `hiker_gait_contacts_v5.json` (`sole_below_foot_bone = 0.0988 m`) within `0.0 mm`.
- **Mesh Boundaries / Assumptions:** Exported as a standalone paired high-detail outsole study (`assets/characters/boot_sole_study_v1.glb`, `+Y` up, metres) leaving `hiker_character_v5_fatigued_gait.*` (`53`-bone rig, animations) untouched; fine rubber micro-siping (`< 2 mm`) and outsole elastomer deformation under body load are represented visually via faceted geometry rather than dynamic soft-body rubber contact in Jolt.


---

## 5. Near-Trail Character Visual Scale & Silhouette Refinement (`v5` -> `v6`)

Visual audit of `captures/latest.png` (commit `399730e`, rear-3/4 trail camera), `/private/tmp/pahadbound-route-review/waypoint_040.png`..`170.png`, `assets/characters/hiker_review_views_v5.png`, and `assets/characters/hiker_preview_angles_v5.png` against licensed Triund trekker references (`assets/references/triund/trail_8679784957.jpg` at `151.3 m` W and `trail_8680894554.jpg` at `211.2 m` W, *Kiran Jonnalagadda*, `2013-04-22`, **CC BY-SA 2.0**) plus our verified `boot_sole_study_v1.glb` outsole spec:

### A. Reference Observations vs. `v5` Hiker Mismatches
1. **Sawtooth Occipital Hairline & Wide Collar Tube (Primary Rear-View Defect):** In `captures/latest.png` and `hiker_preview_angles_v5.png`, `Hiker_Hair` stops abruptly across the mid-occiput with a jagged triangular sawtooth boundary cut from MakeHuman's diagonal scalp mesh (`hm08`), exposing a bare tan plastic nape while `Hiker_Jacket`'s wide neck pipe (`Ø 16–22 cm`) creates a dark hollow gap around the `~10 cm` neck.
2. **Flat Un-Treaded Blocky Boots (`v5` `Hiker_Boots` vs `boot_sole_study_v1`):** `v5` still carried flat `0 mm` brown sole plates and bulky triangular black heel caps (`captures/latest.png`, `waypoint_090.png`) rather than the `5.0 mm` Vibram-benchmarked chevron lugs, `+11.5 mm` toe rocker, recessed arch shank, and `90°` heel brake verified in Section 4.
3. **Protruding Hip-Belt Wings, Blocky Pack Pocket & Oversized Hands (`v5` `Hiker_Backpack`, `Mannequin`):** In `hiker_review_views_v5.png` and `hiker_preview_angles_v5.png`, the iliac hip belt flares `~3–4 cm` laterally past the hips like rigid handlebars, the dark front pocket forms a flat vertical slab, and Quaternius mannequin fists (`DEF-hand.*`) read bulky relative to realistic mountain hikers in `8679784957.jpg`.

### B. `v6` Improvements & Explicit Uncertainty
- **Targeted `v6` Changes (`assets/characters/build_hiker_v6.py` -> `hiker_character_v6.glb`):**
  1. Integrates **`boot_sole_study_v1` lugged outsoles + EVA midsole welt + laced tongue/ankle cuff** directly into skinned `Hiker_Boots` (`DEF-foot`, `DEF-toe`, `DEF-shin`), preserving exact **`Z_min = 0.0004 m`** (`sole_below_foot_bone = 0.0988 m`).
  2. Rebuilds **`Hiker_Hair`** with a smoothed boundary loop (`bmesh.ops.smooth_vert` on occipital margin + lower nape taper) eliminating the sawtooth rear edge, and narrows **`Hiker_Jacket`** stand collar (`Ø 13.6–17.8 cm`) + muted alpine slate-blue shell (`0.095, 0.162, 0.205`).
  3. Snugs **`Hiker_Backpack`** iliac belt flush around pelvis (`±0.146 m`, zero floating horns), refines the front stash pocket & criss-cross shock-cord retaining loops, and keeps **`Mannequin`** hands (`DEF-hand.L/R`) intact for trekking-pole sockets.
- **Preserved Contract:** Keeps the exact `53`-bone Quaternius `Rig`, all `8` clips (`A_TPose`, `Idle_Loop`, `Idle_Fatigued_Loop`, `Walk_Loop`, `Walk_Uphill_Loop`, `Walk_Downhill_Loop`, `Walk_Loaded_Loop`, `Walk_Fatigued_Loop`), and `hiker_gait_contacts_v5.json` untouched.
- **Explicit Uncertainty:** Body height (`1.75 m`), garment cut, muted palette, and tread geometry are representative Himalayan trekking approximations informed by `8679784957.jpg`, `8680894554.jpg`, and `Decathlon / Reccy` gear guides rather than a photometric scan of an individual hiker.


---

## 6. Relaxed Human Hands & Pole-Grip Compatibility (`v6` -> `v7`)

Audit of `hiker_character_v6.blend`, `captures/latest.png` (`8bc5f68`), and `runtime/pole_modifier.gd` against existing licensed assets and Triund trail references (`assets/characters/source/LICENSE_CC0.txt` — Quaternius Universal Animation Library **CC0 1.0**; `trail_8679784957.jpg` & `trail_8680894554.jpg`, **CC BY-SA 2.0**, *Kiran Jonnalagadda*, `2013-04-22`):

### A. Observed Mismatch & Rig Cause
1. **Clenched Boxing-Fist Pose Across All Clips (`232.2°` total finger curl):** Inspecting `hiker_character_v6.blend` revealed that across `Idle_Loop`, `Walk_Loop`, `Walk_Uphill_Loop`, `Walk_Downhill_Loop`, `Walk_Loaded_Loop`, `Walk_Fatigued_Loop`, and `Idle_Fatigued_Loop`, every finger phalanx (`01/02/03`) rotates `~78° + 77° + 77° = 232°`, locking hands into tight clenched fists visible in `captures/latest.png` and `hiker_comparison_v5_vs_v6.png`—unlike the relaxed swinging hands and open strap-cradled grips seen on hikers in `trail_8679784957.jpg` / `trail_8680894554.jpg`.
2. **Bulky Robotic `Mannequin` Hand Geometry (`9,870` tris / `42%` of total character budget):** `Mannequin` retains Quaternius's `14.2 cm`-wide segmented robot hands and joint spheres (`6,050` verts, `M_Main` + `M_Joints`), costing nearly half the character's triangle budget for two hands while looking blocky beside the sculpted `v6` outfit and `hm08` head.

### B. `v7` Solution & Pole-Grip Compatibility (`hiker_character_v7.glb`)
1. **Sculpted Anatomical Hands (`Hiker_Hands`, ~`1,300` tris total vs `9,870` tris `Mannequin`):** Replaces `Mannequin` with smooth, organically tapered wrist-to-metacarpal palm blocks (`~8.4 cm` breadth, `~2.6 cm` thickness matched to `1.75 m` height) and continuous tapered digits skinned cleanly to all `30` finger/thumb `DEF-*` bones plus `DEF-hand.L/R` and `DEF-forearm.L/R` (`Mat_Hiker_Skin` + subtle `Mat_Hiker_Nails`).
2. **Cascading Relaxed Finger Curves Across All `7` Animated Clips (`A_TPose` preserved untouched):** Sets gentle anatomical curl (`index: 18°/24°/16° -> middle: 22°/28°/18° -> ring: 26°/32°/20° -> pinky: 30°/34°/22°`; `thumb: 16°/18°/12°` soft palmar opposition), creating an open natural C-cradle (`~17–22 mm` inner palm aperture) that wraps around `trekking_pole_v3.glb`'s `33.4 mm` (`r = 16.7 mm`) cork palm swell anchored at `DEF-hand.L/R`.
3. **Strict Socket, Bone & Export Preservation:** Preserves all `53` bone names/rest matrices, `DEF-hand.L/R` pole attachment sockets (`pole_modifier.gd`), all `8` clip names, `sole_min_z_rest_m = 0.0004 m`, and `v1–v6` exports untouched.
- **Explicit Uncertainty:** Without dynamic per-frame finger bone IK in `pole_modifier.gd`, a single static cascading C-cradle curl balances natural empty-handed swing (`Walk_Loop`) with `Ø 33.4 mm` trekking-pole grip wrap (`trekking_pole_v3.glb`) rather than switching between two separate hand poses at runtime.
