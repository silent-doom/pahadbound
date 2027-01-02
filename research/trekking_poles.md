# Trekking Poles, Pack-Load Fatigue & Mountain Footing Physics Research

**Purpose:** Establishes empirical bounds for (1) trekking-pole fatigue/joint-load reduction (`X%`), (2) nonlinear pack-weight fatigue escalation, and (3) slope traction, pack inertia, and downhill braking physics across `core/trek_effort.hpp`, `runtime/effort_model.gd`, `runtime/course.gd`, and `assets/props/trekking_pole.glb`.

---

## 1. Biomechanical Basis for Trekking Pole Fatigue Reduction (`X%`)

### Primary Peer-Reviewed Findings
1. **Schwameder et al. (1999)** (*European Journal of Applied Physiology*, downhill walking on `25°` ramp):
   - Trekking poles reduced ground reaction forces, knee extension moments, and tibiofemoral compressive/shear forces by **`12%–25%`** per stride.
2. **Knight & Caldwell (2000)** (*Medicine & Science in Sports & Exercise*, graded hiking at `~1.0–1.5 m/s` on `20°` incline):
   - Poles significantly lowered **Rating of Perceived Exertion (RPE)** in the lower limbs while shifting partial propulsive/stabilizing work to shoulder/triceps muscles; total metabolic cost rose slightly or stayed near baseline due to arm muscle mass recruitment.
3. **Bohne & Abendroth-Smith (2007)** (*Medicine & Science in Sports & Exercise*, `PubMed`: downhill hiking with `0%`, `15%`, and `30%` BW backpacks):
   - Poles produced statistically significant reductions in sagittal-plane ankle, knee, and hip net joint moments and knee/ankle eccentric power absorption **across every backpack load condition** (from unloaded through `30%` BW expedition packs).
4. **Howatson et al. (2011)** (*Medicine & Science in Sports & Exercise*, Mount Snowdon ascent + descent with `5.6 kg` packs, `n = 37`):
   - **Ascent RPE** was significantly lower with trekking poles despite nearly identical heart rates.
   - **Post-descent muscle damage & fatigue:** Creatine kinase (CK) elevation at `24 h` and self-reported leg soreness (DOMS) at `24 h` and `48 h` dropped sharply, while maximal voluntary isometric leg strength loss immediately post-trek (`~16–20%` drop without poles vs preserved near baseline with poles) was strongly attenuated.

### Synthesized Gameplay Equation (`X% = 15%–25%`, ~`20%` Uphill / `25%` Downhill)
Because in-game `fatigue ∈ [0, 1]` drives **locomotor pace loss and postural slump** (localized leg muscular fatigue & eccentric wear rather than whole-body calorie burn), poles apply a grade-dependent multiplier `pole_factor(grade)` to active movement fatigue rate:

| Grade Regime | Mechanistic Driver | Fatigue Multiplier | Effective `X%` Reduction |
| :--- | :--- | :---: | :---: |
| **Level (`grade = 0%`)** | Moderate arm-assisted balance (`~7 kg`/stride offloaded) | `0.85` | **`15.0%`** |
| **Uphill (`grade >= +15%`)** | Lower-limb RPE offloading (`Howatson 2011`, `Knight 2000`) | `0.80` (linear ramp `0% -> +15%`) | **`20.0%`** |
| **Downhill (`grade <= -15%`)** | Eccentric quad shock & knee moment absorption (`Schwameder 1999`, `Bohne 2007`) | `0.75` (linear ramp `0% -> -15%`) | **`25.0%`** |

When stationary (`moving == false`), resting recovery (`-0.002 / s`) is unaffected by poles.

---

## 2. Nonlinear Heavier-Bag Fatigue Escalation

Previously, `next_fatigue` scaled linearly with `(1.0 + 1.5 * ratio)` (`ratio = load_kg / body_kg`), which added only `+16%` fatigue for an `8 kg` pack (`10.7%` BW) and `+32%` for `16 kg` (`21.3%` BW) on top of grade. Empirical Pandolf/Epstein/Legg load-carriage literature demonstrates nonlinear metabolic and localized postural/quadriceps strain once packs exceed `15–20%` BW (torso lean, lumbar extensor tension, and higher stance impulse).

Updated mass-normalized load multiplier:
```
load_fatigue_factor = 1.0 + 1.8 * ratio + 2.2 * ratio^2
```
For `body_kg = 75 kg`:
- `0 kg` (`0.0%` BW): **`1.000×`** baseline
- `8 kg` (`10.7%` BW): **`1.217×`** (`+21.7%` fatigue rate)
- `16 kg` (`21.3%` BW): **`1.484×`** (`+48.4%` fatigue rate; `+21.9%` faster buildup than `8 kg`)
- `24 kg` (`32.0%` BW): **`1.801×`** (`+80.1%` fatigue rate)

---

## 3. Trekking Physics Extensions (`runtime/course.gd`, `runtime/hiker_visual.gd`)

1. **Pack Mass Inertia & Acceleration/Braking Response:**
   - Total carried mass `M_ratio = (body_kg + load_kg) / body_kg` (`1.00`, `1.11`, `1.21` at `0/8/16 kg`) reduces loose horizontal change-of-direction agility (`accel_rate = 3.2 / M_ratio`), while **trekking poles** (`+35%` braking/push-off control) counter pack sluggishness when decelerating on downhill grades.
2. **Loose-Slope Traction & Gravitational Slip Drift:**
   - Above `~26°` slope angle (`cos(slope) < 0.898`), gravity projects tangentially down the slope normal onto the horizontal plane (`slope_steepness`). Without poles, heavier packs amplify mild downward footing slip on steep faces (`> 26°–45°`) before reaching the `45°` hard climb cap; **active trekking poles** expand stable footing angle (`floor_max_angle` `44° -> 48°`) and cut downhill slope-slip drift by **`55%`** via bilateral carbide tip anchor points.
3. **Physical Step-Climb Effort Pulse:**
   - Each bounded vertical rock/log step lift (`StepClimb.try_step`, `rise > 0.03 m`) transfers a discrete vertical work micro-impulse `(body_kg + load_kg) * g * rise` into fatigue (`~0.0025 * (rise / 0.20) * (1 + 2*ratio)`), reduced by **`20%`** when trekking poles are deployed.
4. **Visible Paired Poles & Upper-Body Posture (`hiker_visual.gd`):**
   - `P` toggles `triund_trekking_pole.glb` attachments in both hands (`DEF-hand.L` / `DEF-hand.R`) plus subtle forward elbow/shoulder pole-plant posture bias (`SkeletonModifier3D` or arm bone blend) synced with gait phase.

---

## 4. Limitations

- All numerical reductions (`15%–25%`) and nonlinear quadratic coefficients (`1.8r + 2.2r^2`) are **calibrated gameplay parameters** grounded in lab/field sports biomechanics rather than individualized clinical oxygen consumption (`VO2`) or injury prediction.
- Hand-held pole tip contact uses a unified arm-posture + shaft angle tuned to `Walk` / `Walk_Uphill` / `Walk_Downhill` rather than a full inverse-kinematic wrist/clavicle pole-plant solver.


---

## 5. Adjustable Telescoping Trekking Pole Specifications (`assets/props/trekking_pole_v2.glb`)

### A. Measured Manufacturer Specs vs. Design Assumptions
- **Measured hardware benchmarks** (`LEKI Makalu` / Komperdell / alpine 3-section `7075`-grade aluminum standards via `packstack.io`, `leki.com`, `silvasweden.com`):
  - **Outer shaft diameters (`3` nested sections):** **`18 mm` (upper) / `16 mm` (mid) / `14 mm` (lower)** (`1 mm` wall radial clearance between sections).
  - **Collapsed overall length:** **`~0.65–0.68 m`** (`0.670 m` implemented).
  - **Usable extended overall range:** **`1.00–1.35 m`** overall (`0.91–1.26 m` grip-to-tip below `0.090 m` pommel).
  - **Hiker-height & terrain length rules (`silvasweden.com`, `restwildgear.com`):**
    - Flat baseline ≈ `0.68 × height_m` (`1.75 m × 0.68 = 1.19 m` overall -> **`1.10 m` grip-to-tip**, `90°` elbow at planted foot).
    - **Uphill:** shorten **`-0.05` to `-0.10 m`** (`1.00–1.05 m` grip-to-tip, or grip lower EVA choker).
    - **Downhill:** lengthen **`+0.05` to `+0.10 m`** (`1.15–1.20 m` grip-to-tip).
    - **Sidehill traverse:** shorten uphill-side pole `-0.05` to `-0.10 m` relative to downhill-side pole.
- **Model / CAD Design Assumptions:**
  - Hierarchy preserves real telescopic kinematics: `Pole_Upper_Grip` (origin at grip center `(0, 0, 0)`, pommel `+0.090 m`, upper collar `-0.540 m`) -> child `Pole_Mid_Section` (`local Y` shifts `0.0` collapsed down to `-0.360 m` max) -> child `Pole_Lower_Tip` (`local Y` shifts `0.0` collapsed down to `-0.320 m` max) -> child `Pole_Tip_Marker` (exact carbide tip node).
  - Default GLB export sits at nominal `1.75 m` hiker flat length (`mid_ext = 0.260 m`, `lower_ext = 0.260 m`, `grip_to_tip = 1.100 m`, `overall = 1.190 m`), and **stops cleanly with `0.200 m` (`20 cm`) minimum internal tube overlap** inside both joints at `1.350 m` max extension (`STOP` safety bands marked at `12 cm` below top insertion edge).
  - **Uncertainty:** Real poles add `1–2°` collar flex under peak axial thrust (`~150–250 N`) and vary in collapsed length (`63–68 cm`) across locking clip designs; shaft sections in `trekking_pole_v2.glb` are rigid concentric cylinders without elastic deflection.
