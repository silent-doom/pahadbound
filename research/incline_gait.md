# Triund Incline Walking Gait Biomechanics Study

**Target rig & segment:** `hiker_character_v5` (`53` Quaternius `Rig` bones, `1.7606 m`), calibrated for Triund Ridge segment grades (`~17%–28%` climbs and descents, `research/trail.md`).

---

## 1. Biomechanical Literature Findings

1. **Trunk & Pelvis Posture:**
   - **Uphill:** Walkers adopt **increased forward trunk lean and anterior pelvic tilt** (Leroux et al., 2002; McIntosh et al., 2006), shifting the center of mass (COM) forward to align ground reaction forces (GRFs) for uphill propulsion and prevent backward tipping.
   - **Downhill:** Walkers lean **more upright / slightly backward relative to the slope**, keeping the COM behind/centered over the stance limb to resist gravity-assisted forward acceleration.
2. **Knee & Hip Kinematics:**
   - **Uphill:** Increased **hip and knee flexion during swing and early stance** elevates the swing foot cleanly up the rising incline and powers concentric knee/hip extension lift.
   - **Downhill:** Markedly **increased knee flexion at initial contact and early stance** absorbs descent impact through eccentric quadriceps braking (Lay et al., 2006; McIntosh et al., 2006).
3. **Ankle & Foot Contact Strategy:**
   - **Uphill:** Stronger **ankle dorsiflexion** during swing and early stance clears the toe above the rising slope and shifts strike toward a flatter midfoot/forefoot contact (`heel-toe` pitch reduced vs. level).
   - **Downhill:** Strong **dorsiflexion at heel strike** bridges to the descending slope, followed by controlled eccentric plantarflexor lowering (`foot-flat` braking) and delayed heel rise.
4. **Stride Length & Cadence:**
   - Both uphill and downhill slopes consistently **shorten stride and step lengths** compared to level walking to keep the COM tightly over the support base and prevent slipping on loose trail dirt/slate.
   - **Phase alignment for runtime blending:** Keeping the same `32`-frame (`1.3333 s` at `24 fps`) phase index (`f=0` Left Strike, `f=16` Right Strike) while shortening stride sweep inside the loops allows smooth Godot `AnimationTree` crossfades between `Walk_Loop`, `Walk_Uphill_Loop`, and `Walk_Downhill_Loop`; overall walking cadence/speed can still be driven cleanly by `effort_model.gd` via animation `speed_scale`.

### Source Links
1. **NIH PMC (`PMC3246037`) — Biomechanical adjustments during sloped walking / load carriage:**  
   https://pmc.ncbi.nlm.nih.gov/articles/PMC3246037/
2. **PubMed (`28757238`) — Uphill/downhill joint kinematics, trunk lean, and braking demands:**  
   https://pubmed.ncbi.nlm.nih.gov/28757238/
3. **Journal of Experimental Biology (`212/1/32`) — *Mechanics and energetics of incline walking with loads*:**  
   https://journals.biologists.com/jeb/article/212/1/32/18209/Mechanics-and-energetics-of-incline-walking-with
4. **Foundational literature cited across summaries:** Leroux et al. (2002), *Gait & Posture* ("Postural adaptation to walking on inclined surfaces"); Lay et al. (2006) & McIntosh et al. (2006), *Journal of Biomechanics*.

---

## 2. Contact-Phase & Kinematics Comparison (`v5` Incline Experiment)

| Clip | Target Grade Bias | Trunk Pitch Bias | Hip Height Bias | Nominal Stride Sweep | Primary Ankle / Knee Adjustment |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **`Walk_Loop` (baseline)** | `0%` level | `0°` | Neutral (`0.83–0.88 m`) | `~1.30 m` | Baseline Quaternius level walk |
| **`Walk_Uphill_Loop`** | `~+20%` uphill | `+10°` forward lean (`-10°` head counter-tilt) | `-0.032 m` crouched drive | `~1.05 m` (`-19%`) | `+12°–16°` swing knee/hip lift, `-10°` dorsiflexion for toe clearance |
| **`Walk_Downhill_Loop`** | `~-20%` downhill | `-6°` rearward/upright (`+5°` downward gaze) | `-0.044 m` lower COM | `~0.96 m` (`-26%`) | `+18°` early-stance knee flexion braking, `-12°` heel-strike dorsiflexion |

---

## 3. Explicit Uncertainty & Model Limits

- **Synthetic postural kinematic offsets over a base loop:** Rather than optical motion capture on steep Himalayan gravel trails, `Walk_Uphill_Loop` and `Walk_Downhill_Loop` apply biomechanically informed harmonic/phase-locked rotational and pelvis-height offsets over `Walk_Loop`.
- **In-place cycles on a horizontal reference plane:** Loops remain `in_place` at `Z ≈ 0` so Godot's `CharacterBody3D` + `foot_terrain_modifier.gd` can raycast and tilt feet onto arbitrary sloped terrain without conflicting root motion. Because stance foot lowering and knee bend occur in-place at `Z ≈ 0`, minor toe/heel clearance tweaks relative to sloped terrain still rely on `foot_terrain_modifier.gd` (or disabling/scaling modifier bias when blending incline clips).
