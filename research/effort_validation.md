> Historical validation of the pre-calibration model at commit 362ae0c. The recommendations below have since been partially incorporated into the runtime. The plots retain the original comparison.

# Validation of `core/trek_effort.hpp` Against Trekking & Biomechanics Literature

**Scope:** Evaluates `trek::walking_speed` and `trek::next_fatigue` in `core/trek_effort.hpp` (identical logic in `runtime/effort_model.gd`) against published graded walking speed, load-carriage ergonomics, and metabolic cost equations for the Triund vertical-slice context (`~2,800 m` ASL, `341.7 m` smoothed centerline, default `8 kg` pack on `75 kg` hiker = `10.67%` BW).  
**Gameplay code status:** Read-only analysis (`core/`, `runtime/`, and `adapters/` left completely unchanged).  
**Reproducible analysis & plots:** [validate_effort_model.py](validate_effort_model.py) | [effort_validation_plots.png](effort_validation_plots.png)

---

## 1. Primary Sources, Units, Sample Conditions & Uncertainty

| Study | Response & Units | Sample Conditions & Bounds | Key Uncertainties / Limits |
| :--- | :--- | :--- | :--- |
| **Tobler (1993)** (`NCGIA TR 93-1`) | Horizontal speed `km/h` (`÷ 3.6 -> m/s`) vs slope `S = dz/dx` | Swiss alpine hikers (Imhof tables); `W = 6 exp(-3.5 \|S + 0.05\|)`, `0.6×` off-path | Unloaded fit hikers; assumes symmetry around `-5%`; misses steep rough downhill braking below `-20%` (`PubMed` N/A; classic cartographic fit). |
| **Pandolf et al. (1977)** (`PubMed 908672`) | Gross metabolic rate (`W`), body mass `W` & pack `L` (`kg`), speed `V` (`m/s`), grade `G` (`%`), terrain factor `η` (`~1.1` dirt) | Young fit male military subjects; `V ~ 1.25–1.5 m/s`, `G >= 0%` | Fails on downhill slopes (`G < 0%`); underpredicts heavy modern loads (`40–66%` BW) by `12–33%`. |
| **Santee et al. (2001)** (`PubMed 11396562`) | Sloped loaded metabolic cost (`W`) extension | Military/healthy adult test subjects across negative grades | Steady-state VO2 J-curve minimum near `-8%`; does not isolate muscle soreness/DOMS fatigue. |
| **Minetti et al. (2002)** (`PubMed 12183501`) | Net cost `C_w` (`J / (kg·m)`) from `-45%` to `+45%` | `n = 10` trained runners on motorized treadmill (`0 kg` pack) | Trained athletes showed `~40%` lower downhill cost than sedentary cohorts; no backpacks or loose rocks. |
| **Looney et al. (2019)** (`PubMed 30921027`) | Gross metabolic power (`W/kg`) across `-40%` to `+45%` | Healthy military-age adults meta-regression (treadmill) | Treadmill unloaded subjects; terrain factor (`η`), altitude hypoxia, and pack mass must be layered externally. |
| **Abaraogu (2016) & Potter (2021)** (`PubMed 27780769`, `PubMed 33652153`) | Self-selected walking speed (SSWS) `%` drop under `10%–66%` BW packs | Healthy young adults & US Army soldiers; packs up to `66%` BW | Lab/field protocols show `< 5%` SSWS reduction at `10–15%` BW, `10–15%` at `20–30%` BW, and `20–30%+` past `30–45%` BW. |

---

## 2. Quantitative Comparison Against `core/trek_effort.hpp`

### 2.1 Walking Speed (`trek::walking_speed`)
- **Level & trail speed (`0%` grade, `0 kg`):** `6.0 * exp(-0.175) / 3.6 * 0.80 = 1.119 m/s` (`4.03 km/h`). Wait: `0.80×` sits plausibly between Tobler smooth path (`1.40 m/s`) and Tobler off-path (`0.84 m/s`) for a worn `1.9 m` mountain dirt trail (`trail_factor = 0.80` is well supported).
- **Load penalty (`1 / (1 + ratio + 2 * ratio^2)`):**
  - At `8 kg / 75 kg` (`10.67%` BW), current `trek` drops speed by **`-11.46%`** (`1.119 -> 0.991 m/s`), and at `15 kg` (`20%` BW) by **`-21.88%`**.
  - Published SSWS trials find **`< 5%`** drop at `10–15%` BW and **`~10–15%`** at `20–30%` BW (hikers absorb light packs via slightly higher effort first rather than slowing `11.5%` immediately).
- **Extrapolation zones flagged in `effort_validation_plots.png`:**
  - **Downhill `< -20%` (`S < -0.20`):** Tobler predicts `0.79 m/s` at `-20%` and `0.51 m/s` at `-30%` identically to `+10%`/`+20%` climbs; on loose Triund slate/gravel (`> 25%`), real stepping braking is slower than smooth exponential symmetry predicts.
  - **Heavy packs `> 35%` BW (`> 26 kg`):** Extrapolates into military overload territory (`PubMed 33652153`), where `fatigue` coupling dominates pacing.
  - **Altitude (~`2,800 m` ASL):** Not modeled (`~2–5%` mild VO2max ceiling reduction vs sea level in unacclimatized trekkers).

### 2.2 Fatigue Rate (`trek::next_fatigue`)
- **Uphill grade slope (`+4.0 * max(grade, 0)`):** Gives `1.40×` at `+10%`, `1.80×` at `+20%`, and `2.12×` at `+28%` relative to unloaded level walking. Remarkably, when **Looney (2019)** is evaluated at Tobler's **self-paced** uphill speed (`0.556 m/s` at `+20%` vs `1.119 m/s` at `0%`), Looney relative gross `W/kg` equals **`1.50×` (`+10%`), `1.75×` (`+20%`), and `1.76×` (`+28%`)** — matching `trek`'s uphill grade curve closely!
- **Downhill curve (`max(-grade - 0.10, 0) * 2.0`):** Remains flat (`1.00×`) across `0%..-10%` and rises gently to `1.20×` at `-20%`. While pure oxygen uptake (Santee/Minetti/Looney) dips to a minimum (`~0.71×`) near `-10%`, rising eccentric quad tension past `-10%` justifies avoiding a fatigue "recovery while walking downhill" dip for gameplay muscular fatigue.
- **Additive load term (`+ load_kg / 20.0`) & Triund saturation:**
  - `8 kg / 20.0` adds a fixed **`+0.40`** (`+40%` rate at `0%`, shrinking to `+22.2%` relative penalty at `+20%`), whereas **Pandolf (1977)** scales loaded/unloaded rate near **`1.064×` (`0%`) to `1.094×` (`+20%`)** at `8 kg` (`+6%..+9%`, rising slightly with grade because lifting `W + L` costs `(W + L)/W`).
  - Simulating the full `341.7 m` Triund centerline (`8 kg`, `75 kg`) reaches **`final_fatigue = 1.0`** before completing the `702.5 s` (`11.7 min`) ascent (`mean_speed = 0.487 m/s`).

---

## 3. Supported Parameter Recommendations (No Code Edits Applied)

1. **Calibrate `load_factor` in `trek::walking_speed` (Strongly Supported):**
   - Replace `1.0 / (1.0 + ratio + 2.0 * ratio * ratio)` (`-11.46%` at `8 kg`) with **`1.0 / (1.0 + 0.35 * ratio + 1.1 * ratio * ratio)`**, yielding **`-4.75%`** at `8 kg` (`10.7%` BW) and **`-10.23%`** at `15 kg` (`20%` BW), closely matching published SSWS studies while leaving fatigue to slow the hiker gradually over a long climb.
2. **Make `next_fatigue` load scaling mass-normalized & slightly gentler (Supported):**
   - Replace `+ load_kg / 20.0` (`+40%` flat, independent of `body_kg`) with a **multiplicative `body_kg`-relative factor** such as `(1.0 + 1.5 * ratio)` (giving `1.16×` at `8 kg` `10.7%` BW and `1.30×` at `15 kg` `20%` BW across ALL grades rather than shrinking on climbs).
   - *(Optional vertical-slice pacing check):* Reducing base rate `0.0008 -> 0.00055` keeps players from hitting the `fatigue = 1.0` hard cap (`~0.68–0.78` peak) by the end of a continuous `342 m` climb unless carrying heavier `15+ kg` packs, though tuning `0.0008` remains a gameplay feel choice.
3. **Keep `trail_factor = 0.80` and uphill `+4.0 * max(grade, 0)` unchanged:** Both align well with trail dirt pacing and self-paced uphill Looney (`2019`) effort.
