# Triund Trailside Props, Dry-Stone Retaining Walls & Obstacles (`assets/props/`)

**Scope & Coordinate System:** Companion landmark, erosion-control, and obstacle props for the selected Triund upper switchback segment (`32.26226° N, 76.35317° E` to `32.26264° N, 76.35411° E`; `2,795.52–2,849 m` ASL, `v3` trail benchmark in `assets/terrain/triund_mesh_data_v3.json`).  
**Convention:** `+Y` up in GLB, metres `1:1` real scale, origins set at ground-line center (`Z = 0` in Blender / `Y = 0` in GLB) with `-0.12 m` to `-0.35 m` buried footings/collars so sloped hillside placement never floats.

---

## 1. Grounded Trail Infrastructure References

1. **Dry-Stone Retaining Walls (`Danga`) Along Steep Switchbacks (`assets/props/triund_trail_props.glb`)**
   - *Basis:* The Triund approach and final switchbacks ("22 Curves") rely on dry-stacked, unmortared local Kangra slate retaining courses to prevent downhill bench erosion and terrace small clearings along steep slopes (`himtrails.in`, `travellingslacker.com`, plus `research/trail_erosion.md` & `research/geology.md`).
   - *Geometry design:* Irregular staggered ashlar/rubble slate slabs laid flat in 4–5 interlocking courses without cement mortar, capped by heavier broad coping slabs (`0.50–0.72 m` visible wall height above tread shoulder, `-0.22 m` buried foundation).
2. **Stacked Kangra Slate Route Cairns (`Triund_Prop_SlateCairn_01`)**
   - *Basis:* Trekkers and shepherds stack loose cleaved slate tablets into compact `0.6–0.9 m` cairns along ridge shoulders, grazing boundaries, and open meadows above tree cover (`research/geology.md` cleaved slate proportions).
   - *Geometry design:* 7 diminishing slate tablets with natural rotational asymmetry, moss/lichen tinting near base courses, and `-0.12 m` embedded base stone.
3. **Himachal Forest Department Eco-Trail Signpost (`Triund_Prop_TrailSignpost_01`)**
   - *Basis:* HP Forest Department (Dharamshala Division) manages the Gallu Devi–Triund ridge corridor and maintains painted forest-green/cream directional and ecotourism boards along main junctions (`thenorthnews.in`, `himtrails.in`).
   - *Geometry design:* Single weathered square-chamfered deodar post (`0.11 m × 0.11 m`, `1.65 m` above ground, `-0.35 m` buried base) with a chamfered forest-green timber directional arrow plaque (`"TRIUND RIDGE"` / `"UP ↑"` procedural painted UV card on the board face, zero neon saturation). Intended as a rare landmark (1–2 instances near the upper crest junction), not repeated roadside signage.
4. **Weathered Deadfall Log Obstacle (`Triund_Prop_FallenLog_01`)**
   - *Basis:* Lower/mid *Abies pindrow* and *Quercus semecarpifolia* flanks (`Z < 22 m`, `research/treeline.md`, `Climbing_up_from_Triund.jpg`) drop occasional weathered, bark-stripped trunks onto sloped trail shoulders (`plan.md`: *"Include a slope transition and a few obstacles"*).
   - *Geometry design:* `2.65 m` tapered weathered wood trunk (`0.16–0.21 m` diameter) with short broken branch stubs (`2` short upward/side stubs) and `-0.08 m` settled underside contact so crossing requires a `~0.18 m` step-over or wide step around.

---

## 2. Asset Summary (`triund_trail_props.glb`)

| Mesh Name | Exposed Size (W × D × H, m) | Collar Below Ground | Material Palette | Intended Placement Rule (`triund_mesh_data_v3.json`) |
| :--- | :--- | :--- | :--- | :--- |
| `Triund_Prop_RetainingWall_01` | `2.42 × 0.56 × 0.68` | `-0.22 m` | Dark / Medium / Pale Kangra Slate (`matte`, roughness `0.86–0.92`) | Outer downhill bend of switchback curves (`dist = 1.05–1.35 m` downhill of centerline, tangent-aligned) |
| `Triund_Prop_RetainingWall_Curved_02` | `2.60 × 0.85 × 0.62` | `-0.22 m` | Stacked Kangra Slate | Switchback apex outer arc (`s ≈ 13–17 m`, `28–33 m`), convex outward face facing downhill |
| `Triund_Prop_SlateCairn_01` | `0.58 × 0.54 × 0.78` | `-0.12 m` | Cleaved Slate + Moss-Tint Base | `1–2` ridge-crest / shoulder markers (`Z >= 24 m`, `dist = 1.4–2.5 m`) |
| `Triund_Prop_TrailSignpost_01` | `0.62 × 0.18 × 1.66` | `-0.35 m` | Weathered Deodar + Forest-Green Painted Board | Single junction/arrival landmark (`1.6–2.4 m` off trail near upper bend/crest) |
| `Triund_Prop_FallenLog_01` | `2.65 × 0.52 × 0.34` | `-0.08 m` | Weathered Bleached Timber + Heartwood Ends | `1` wooded flank obstacle (`Z < 20 m`, angled diagonally across lower trail shoulder so central log height ≈ `0.17 m`) |

---

## 3. Runtime Integration & Collision Guidance (For Codex)

- **Wall & Signpost Collision:** `RetainingWall_01`, `RetainingWall_Curved_02`, `SlateCairn_01`, and `TrailSignpost_01` should receive simple static box/convex colliders (`>= 0.6 m` walls prevent stepping off steep switchback dropoffs).
- **Fallen Log Obstacle:** If placed obliquely across a lower trail bench (`Z < 20 m`), keep the walkable portion `<= 0.19 m` above local tread (`runtime/step_climb.gd` allows `0.22 m` step-up) or seat it partially onto the shoulder so the player can either climb over the low midpoint or skirt the tapered tip.
- **Instancing Budget:** Landmark/infrastructure props are **low-frequency (`5–8` total instances across the `346 m` slice)**, not dense scatter like shrubs or grass tufts.

---

## 4. Limitations

- **Regional design synthesis:** Dry-stone course thicknesses, cairn heights, and weathered timber signpost dimensions are inferred from Triund trail reports and geotagged HP mountain path conventions rather than photogrammetric laser scans of a specific post or wall along these `346 m`.
- **Single painted texture board:** `TrailSignpost_01` uses a lightweight `512×256` procedural weather-worn sign graphic (`PIL`/`numpy`-generated painted wood texture packed into the GLB) with simplified text (`TRIUND ↑`) rather than multi-line HP Forest Department regulation boards.
