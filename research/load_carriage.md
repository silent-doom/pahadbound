# Trekking Pack Load Carriage & Distribution Gait Study

**Target character & load context:** `hiker_character_v5` (`1.7606 m`, `75.0 kg` modeled body mass in `runtime/course.gd`, carrying a contoured `~28 L` daypack / light rucksack modeled at `8.0 kg` = `10.7%` BW default, scalable toward `15%–20%` BW self-supported trekking loads).

---

## 1. Biomechanical Literature Findings

1. **Threshold Effects (`~10%` vs `15%–20%` Body Weight):**
   - **Light daypack loads (`~10%` BW, e.g. `8 kg` / `75 kg`):** Fit adults carrying a well-balanced `~10%` BW pack exhibit **minimal acute postural deviation** (`~1°–2°` forward trunk lean) when fitted tightly against the torso with a hip belt and sternum strap. Over-exaggerating a forward crouch for `8 kg` alone would look artificial.
   - **Moderate-to-heavy posterior loads (`15%–20%+` BW, e.g. `11–15+ kg`):** Provoke statistically consistent sagittal compensations: **forward trunk flexion (`~+3°–5°`)** to move the combined human+pack center of mass (COM) forward over the feet, **reduced stride length**, slightly **stiffer/flexed early-stance knees** for vertical GRF cushioning, and **restricted transverse spinal counter-rotation** (dampening pelvic/thoracic yaw and arm swing).
2. **Effects of Load Distribution (High vs. Low vs. Mid-Thoracic Fit):**
   - **High posterior placement (`~T7` upper back):** Reduces forward trunk inclination moment arm, but increases neck/shoulder muscle strain and **forward head posture** (cervical flexion).
   - **Low lumbar placement (`~L3` sagging pack):** Increases backward-pulling torque around the lumbosacral junction, provoking greater compensatory forward trunk lean and lower-back discomfort.
   - **Mid-thoracic anchored with iliac hip belt (`~T12`, matching `Hiker_Backpack` in `v5`):** Best compromise—transfers load through the pelvis (`~70–80%` ergonomic target) while keeping forward trunk lean moderate and predictable.
3. **Spatiotemporal & Arm-Swing Adjustments:**
   - Restricted thoracic rotation shortens stride length while double-support time and step frequency adapt to preserve dynamic balance; posterior pack bulk also dampens posterior upper-arm swing amplitude compared to unloaded walking.

### Source Links
1. **PubMed (`27705050`) — Systematic review of backpack load carriage effects on posture & gait (`10%–20%` BW trunk lean, stride shortening, cadence):**  
   https://pubmed.ncbi.nlm.nih.gov/27705050/
2. **NIH PMC (`PMC5862447`) — Load placement (`T7` high vs `L3` low vs `T12` mid-thoracic) and spinal kinematics/discomfort:**  
   https://pmc.ncbi.nlm.nih.gov/articles/PMC5862447/
3. **NIH PMC (`PMC9180465`) — Hip/knee flexion and braking adaptations under loaded walking:**  
   https://pmc.ncbi.nlm.nih.gov/articles/PMC9180465/
4. **NIH PMC (`PMC9931482`) — Spatiotemporal stride and double-support adaptations under load:**  
   https://pmc.ncbi.nlm.nih.gov/articles/PMC9931482/
5. **NIH PMC (`PMC12567753`) — Acute postural alignment thresholds at `10%–20%` BW:**  
   https://pmc.ncbi.nlm.nih.gov/articles/PMC12567753/

---

## 2. Design Decision for `Walk_Loaded_Loop`

- Because biomechanical literature confirms measurable sagittal lean (`~+3.5°–4.5°`), damped spinal/arm twist, slight knee cushioning (`+5°`), and shortened stride (`~-10%`) around **`15%–20%` BW** (while light `~10%` BW packs induce only mild `~1°–2°` shifts), `Walk_Loaded_Loop` targets a **clean `~18%` BW (`~13.5 kg`) reference endpoint** phase-locked (`32` frames @ `24 fps`) to `Walk_Loop`.
- In Godot, Codex can blend `Walk_Loop` -> `Walk_Loaded_Loop` proportionally by `load_kg` (e.g., `~0.35–0.45` subtle posture weight at default `8 kg` `10.7%` BW, scaling up toward `1.0` if heavier loads are tested or as fatigue builds late in a climb).

---

## 3. Explicit Uncertainties & Limitations

- **Mixed study cohorts & controlled flat treadmills:** Several cited load-carriage reviews combine adult, military, and younger school-cohort studies on flat laboratory walkways rather than high-altitude mountain trails; exact angular magnitudes (`±1°–2°`) carry substantial inter-individual variation.
- **No dynamic pack jounce / strap elasticity:** `Hiker_Backpack` is skinned rigidly to `DEF-spine.001..003` without secondary spring/bob physics (`jiggle`), and the `Walk_Loaded_Loop` study keeps `foot_terrain_modifier.gd` intact via the shared horizontal `Z ≈ 0` phase contract.
