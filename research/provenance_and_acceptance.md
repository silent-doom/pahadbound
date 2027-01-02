# Triund First-Playable-Slice Asset Provenance, Licenses & Acceptance Matrix

Consolidated audit of all Antigravity-produced research, data, Blender sources, and exports against `plan.md` acceptance requirements (*"Keep data provenance and licenses alongside assets. Label approximations explicitly."*).

---

## 1. Asset Provenance & License Registry

| Deliverable Family | Latest Recommended Export | Preserved Baseline(s) | Source Data & Rights | Epistemic Classification |
| :--- | :--- | :--- | :--- | :--- |
| **Playable Terrain + Collision** | `assets/terrain/triund_ridge_terrain_v5.glb` (`v5` visual) + `triund_ridge_collision_v3.glb` + `triund_mesh_data_v3.json` | `triund_ridge_terrain.glb`..`_v4.glb`, `triund_ridge_collision.glb`, `triund_mesh_data.json` | **Copernicus DEM GLO-30** (`N32_E076`, Copernicus Data Policy); **OpenStreetMap `way/56688112` + `way/537044551`** (ODbL 1.0); macro albedo procedural project-original calibrated from geotagged Commons swatches (`research/visual_audit.md`, `ground_cover.md`) | Macro relief & route **Measured** (`30 m` DSM / GPS); `1.0 m` benched path, soft switchback bank & `2048 px` `v5` meadow-mosaic procedural albedo **Constructed / Photo-calibrated** |
| **Distant Dhauladhar Backdrop** | `assets/backdrop/triund_dhauladhar_backdrop_v3.glb` | `triund_dhauladhar_backdrop.glb` (`v1`), `_v2.glb` (`v2`) | **Copernicus DEM GLO-30** (`±25 km`, Copernicus Data Policy); radial-power `r^0.55` UV + `2048 px` `v3` couloir/forest albedo (project-original) | Elevation & couloir curvature **Measured (`30 m` / `60 m` DEM)**; snowline, forest stippling, scree chutes & haze **Constructed approximation** |
| **Close-Up Ground PBR** | `assets/surfaces/{soil,turf,slate}_{albedo,normal,roughness}.png`, `turf_v2_{albedo,normal,roughness}.png` | `turf_*.png` (`v1`) | Project-original procedural `512 × 512` textures (`research/surfaces.md`, `research/ground_cover.md`, `research/geology.md` IUGS Himachal Slate) | Surface patina, tussock relief & gravel sizing **Constructed / Regional** |
| **Geology & Trail Steps** | `assets/rocks/triund_slate_rocks.glb`, `triund_slate_outcrops_v3.glb`, `triund_trail_steps.glb` | `triund_slate_rocks.glb` (`v1`), `triund_slate_outcrops_v2.glb` (`v2`) | Geotagged site photos (`CC BY-SA 2.0` / `CC BY 2.0` / `CC BY 4.0` per `research/trail_erosion.md`, `research/geology.md`); Kangra Slate lithology (`research/geology.md`); meshes & packed `512 px` PBR slate maps project-original | Presence of dipping layered slate cutbank ribs, cleavage grain, lichen/rust weathering, embedded steps & wash cobbles **Site-observed (`76–211 m`)**; exact placement & foliation dip **Constructed / Inferred** |
| **Trailside Landmarks & Poles** | `assets/props/triund_trail_props.glb` (`research/trail_props.md`), `assets/props/trekking_pole_v3.glb` (`research/trekking_poles.md`) | `trekking_pole.glb` (`v1`), `trekking_pole_v2.glb` (`v2`) | Regional Triund trail infrastructure refs (`himtrails.in`, `thenorthnews.in`, `travellingslacker.com`), `research/geology.md`, and alpine 3-section pole/grip specs (`leki.com`, `packstack.io`, `rei.com`, `trekology.com`); meshes & `512×256` signboard texture project-original | Existence of `danga` walls, HPFD boards, cairns, deadfall & `18/16/14 mm` pole/grip specs (`1.00–1.35 m`, `135 mm` cork grip) **Regional / Hardware-benchmarked**; exact positions & strap shape **Constructed / Inferred** |
| **Flora & Treeline** | `assets/vegetation/triund_shrub_v3.glb`, `triund_grass_tuft.glb`, `triund_meadow_tufts_v2.glb`, `triund_ridge_trees_v2.glb` | `triund_shrub.glb`, `triund_shrub_v2.glb`, `triund_ridge_trees.glb` | Geotagged site photos (`CC BY-SA 2.0` / `CC BY 4.0` per `research/treeline.md`, `research/vegetation.md`); botanical zone refs (`ground_cover.md`); meshes project-original | Presence of sparse *Q. semecarpifolia*, *R. arboreum* understory/canopy, *Abies pindrow* & meadow crest **Site/photo-observed (`76–211 m`)**; stem counts & micro-species **Regional inference / Geometric abstraction** |
| **Hiker Character & Locomotion** | `assets/characters/hiker_character_v6.glb`, `hiker_gait_contacts_v5.json`, `boot_sole_study_v1.glb` | `hiker_character.glb` .. `_v5.glb`, `_v5_fatigued_gait.glb`, `hiker_gait_contacts.json` | Quaternius Universal Animation Library (`CC0 1.0`, `source/LICENSE_CC0.txt`); MakeHuman/MPFB2 head & eyes (`CC0 1.0`, `source/LICENSE_ASSETS_MPFB2_CC0.md`); outfit/pack/gait & `5 mm` Vibram-benchmarked sole study project-original (`character_gear.md`, `fatigue_gait.md`) | Base rig & head **CC0 Public Domain**; incline/load/fatigue postures, hairline/collar tailoring & `5 mm` lugged outsole **Biomechanics-informed perceptual approximations** |
| **Effort Model Check** | `research/validate_effort_model.py` + `research/effort_validation_plots.png` | — | Pandolf (1977), Minetti et al. (2002), Tobler (1993), `core/src/effort_model.cpp` (`research/effort_validation.md`) | Cross-checked against published empirical metabolic/walking laws |

---

## 2. Reproducibility & Hygiene Verification

- Every binary GLB and PNG texture has an adjacent deterministic generator script (`prepare_*.py`, `build_*.py`, `generate_*.py`), editable `.blend` source (where geometry/rigs exist), `.manifest.json` / `.stats.json`, and visual verification render (`*_preview.png`, `*_closeup.png`, `*_comparison.png`, `triund_trail_profile_v1_vs_v3.png`).
- Zero third-party paid or restrictive-license assets are used in the repository.
- All Antigravity work strictly preserves `runtime/`, `core/`, `adapters/`, and prior baseline `v1`/`v2` exports untouched.

---

## 3. Handoff Queue Ready for Codex Integration (When Resumed)

1. **`v3` Terrain Profile & Collision Pair:** Switch `runtime/sync_terrain.py` / `runtime/course.gd` to pair `triund_ridge_terrain_v3.glb` + `triund_ridge_collision_v3.glb` + `triund_mesh_data_v3.json` (eliminates `3.195 m` lower-switchback Voronoi cliff and smooths OSM corner kinks; re-run vegetation/step placement against `v3` surface).
2. **`v2` Ridge Trees (`Abies pindrow` addition):** Sync `assets/vegetation/triund_ridge_trees_v2.glb` (`4` variants including `Triund_Tree_Fir_01` at `10.74 m`) placing conifer spires `>= 10 m` off-trail on lower/mid flank shoulders (`Z_world < +22 m`).
3. **`v5` Fatigued Gait & Exhaustion Idle Clips:** Sync `assets/characters/hiker_character_v5_fatigued_gait.glb` and blend `Walk_Fatigued` / `Idle_Fatigued` in `runtime/hiker_visual.gd` driven by `effort.fatigue` (`smoothstep(0.35, 0.90, fatigue)`).
4. **Trailside Landmarks & Obstacles (`triund_trail_props.glb`):** Place rare (`5–8` instances) dry-stone `danga` retaining walls (`RetainingWall_01`, `RetainingWall_Curved_02`) along outer switchback bends, `TrailSignpost_01` at an upper bend/crest, `SlateCairn_01` on upper shoulders (`Z >= 24 m`), and `FallenLog_01` (`~0.17 m` midspan obstacle) obliquely across a lower wooded shoulder (`Z < 20 m`) with static box/convex colliders.
5. **Full Course Acceptance Run (`plan.md`):** After integrating (1)–(4), run graphical + traversal capture (`captures/latest.png`) covering start, switchbacks, loaded/unloaded fatigue buildup, step climbing, and rest pause.
