# Prolonged Trekking Fatigue & Exhaustion Gait Study

**Target character & context:** `hiker_character_v5` (`1.7606 m`, `75.0 kg` modeled body mass, `~28 L` pack) climbing `2,795–2,841 m` ASL on the Triund approach (`4%–28%` grades).  
**Design objective (`plan.md` First Playable Slice):** Represent exhaustion through pace and posture where supported by animation (`Walk_Fatigued_Loop` + `Idle_Fatigued_Loop`), phase-locked for runtime blending in `runtime/hiker_visual.gd` from `effort.fatigue`.

---

## 1. Biomechanical Literature Findings

1. **Increased Forward Trunk Flexion Under Fatigue:**
   - Prolonged walking and exertion under load provoke measurable core and paraspinal extensor fatigue, increasing peak **forward trunk flexion (`~+5°–8°` relative to rested gait)** while shifting the combined center of mass forward over the support leg (`Sci Rep 2026 / PMC13490393`; `Gait Posture 2021 / PubMed 33197861`).
2. **Stride Shortening, Stance Cushioning & Rhythm Shifts:**
   - Whole-body and local lower-leg fatigue reduce **stride length**, slightly increase **double-support duration**, lower swing clearance, and raise stride-to-stride mechanical caution (`Appl Ergon 2025 / PubMed 41135191`; `J Biomech 2004 / PubMed 15331201`).
3. **Reduced Arm-Trunk Coordination & Arm Swing Amplitude:**
   - Fatigued walking and heavier perceived effort damp **arm swing range of motion (`~25%–35%` reduction)** and transverse thoracic counter-twist (`J Biomech 2020 / PubMed 31839359`; `Appl Ergon 2025 / PubMed 41135191`).
4. **Post-Effort Standing Recovery (`Idle_Fatigued`):**
   - Stopping mid-climb at elevated fatigue (`fatigue > 0.5`) exhibits mild upper-torso forward slump, relaxed/depressed shoulder girdle at end-expiration, and visible **elevated-cadence thoracic breathing cycles (`~45–50 breaths/min` hyperpnea)**.

### Peer-Reviewed Source Links
1. **Appl Ergon. (2025) — Systematic review of kinematic indicators of physical fatigue during walking (`PubMed 41135191`, `doi:10.1016/j.apergo.2025.104640`):**  
   https://pubmed.ncbi.nlm.nih.gov/41135191/
2. **Sci Rep (2026) — Effect of exertion on biomechanics of walking with load carriage (`PMC13490393`, `doi:10.1038/s41598-026-55814-w`):**  
   https://www.ncbi.nlm.nih.gov/pmc/articles/PMC13490393/
3. **J Biomech. (2004) — Effect of prolonged free-walking fatigue on gait and physiological rhythm (`PubMed 15331201`, `doi:10.1016/j.jbiomech.2003.11.031`):**  
   https://pubmed.ncbi.nlm.nih.gov/15331201/
4. **Gait Posture (2021) — Effect of increasing trunk flexion during normal walking (`PubMed 33197861`, `doi:10.1016/j.gaitpost.2020.10.021`):**  
   https://pubmed.ncbi.nlm.nih.gov/33197861/
5. **J Biomech. (2020) — Arm swing and variability in trunk kinematics (`PubMed 31839359`, `doi:10.1016/j.jbiomech.2019.109529`):**  
   https://pubmed.ncbi.nlm.nih.gov/31839359/

---

## 2. Animation Design (`assets/characters/hiker_character_v5_fatigued_gait.glb`)

Built on top of `hiker_character_v5_loaded_gait.blend` so all existing clips (`Idle_Loop`, `Walk_Loop`, `Walk_Uphill_Loop`, `Walk_Downhill_Loop`, `Walk_Loaded_Loop`, `A_TPose`) remain completely intact alongside two new clips:

- **`Walk_Fatigued_Loop` (`32` frames @ `24 fps`, `1.3333 s`, phase-locked):**
  - **Trunk & Head:** Additive `+2.2°` (`spine.001`), `+2.0°` (`spine.002`), `+1.6°` (`spine.003`) forward slump + `+2.2°` pelvic tilt + damped pelvic/spinal twist (`0.72×`) + downward-gaze rest head tilt (`neck -2.0°`, `head -1.4°`).
  - **Legs & Feet:** `0.80×` thigh swing sweep (shorter stride), `+5.5°` knee stance cushioning, `-1.4 cm` pelvis COM drop, preserving flat sole ground contact (`sole_min_z >= -0.005 m`) and shared `Z ≈ 0` phase contract with `foot_terrain_modifier.gd`.
  - **Shoulders & Arms:** Subtle shoulder drop + `0.65×` damped upper-arm swing + relaxed forearm hang.
- **`Idle_Fatigued_Loop` (`60` frames @ `24 fps`, `2.5000 s`):**
  - Subtle tired forward slump (`~+6°` combined spine/pelvis) with two smooth thoracic chest-heave & shoulder-rise breathing cycles per `2.5 s` clip (`48 breaths/min`).

---

## 3. Integration Notes & Explicit Limitations

- **Godot `BlendTree` recommendation:** Cross-blend `Walk_Fatigued` smoothly after `LoadMix` (or mix with weight `smoothstep(0.35, 0.90, fatigue)`) and cross-fade `Idle` -> `Idle_Fatigued` when stopped with high fatigue (`fatigue > 0.35`), keeping `Pace` scaled down proportionally with `effort_model.gd` speed reduction.
- **Limitations:** Lab fatigue literature measures diverse treadmill/outdoor protocols on mostly flat ground rather than `2,800 m` Himalayan switchbacks; kinematic offsets represent restrained, plausible perceptual exhaustion rather than clinical injury/hypoxia modeling.
