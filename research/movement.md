# Movement & Load-Carriage Research Notes

This document summarizes empirical models and limitations for walking speed, metabolic energy expenditure, and fatigue approximations on sloped mountain terrain with a backpack. Per [PLAN.md](../PLAN.md), these are tunable approximations for gameplay pacing and posture feedback — **not** medical or safety predictions.

---

## 1. Walking Speed vs. Slope

### 1.1 Tobler's Hiking Function (1993)
- **Reference:** Tobler, W. (1993), *Three Presentations on Geographical Analysis and Modeling: Non-isotropic Geographic Modeling* (NCGIA Technical Report 93-1, derived from empirical alpine data compiled by Swiss cartographer Eduard Imhof). Overview: <https://en.wikipedia.org/wiki/Tobler%27s_hiking_function>
- **Equation:**
  $$W = 6 \, e^{-3.5 |S + 0.05|}$$
  where $W$ is walking speed ($\text{km/h}$) and $S = \frac{\Delta z}{\Delta d} = \tan(\theta)$ is dimensionless slope (rise over run).
  - Flat ground ($S = 0$): $W \approx 5.04\text{ km/h}$ ($1.40\text{ m/s}$).
  - Peak speed ($S = -0.05$, slight $-5\%$ descent): $W = 6.0\text{ km/h}$ ($1.67\text{ m/s}$).
  - Off-path / rough terrain multiplier noted by Tobler: $0.6 \times W$.
- **Population studied:** Fit European alpine hikers (mid-20th-century observational tables compiled by Imhof).
- **Limitations:**
  - Models instantaneous speed with **zero fatigue**, **zero backpack load**, and no rest breaks.
  - Under-represents scrambling/hand-use transitions on very steep ascents ($S > 0.5$) and produces near-zero velocity on cliff-like descents without modeling braking/stepping caution.
  - Ignores surface type beyond a single $0.6$ off-path scalar (cannot distinguish smooth dirt from stone steps or loose scree).
  - Sensitive to horizontal planar vs. 3D surface slope computation on coarse DEMs.

### 1.2 Naismith's Rule & Distance–Climb Equivalence — Scarf (2007)
- **Reference:** Scarf, P. (2007), *"Route choice in mountain navigation, Naismith's rule, and the equivalence of distance and climb"*, *Journal of Sports Sciences*, 25(6), 719–726.
  - DOI: <https://doi.org/10.1080/02640410600874906>
  - PubMed: <https://pubmed.ncbi.nlm.nih.gov/17454539/>
- **Key findings:**
  - Naismith's rule (~$5\text{ km/h}$ horizontal + $1\text{ h}$ per $600\text{ m}$ climb) embeds a horizontal-to-vertical equivalence of **$1:7.92$** ($\approx 1:8$; $1\text{ m}$ vertical ascent $\approx 8\text{ m}$ flat distance).
  - Statistical regression on outdoor mountain records supported **$1:8$ for males** and **$1:10$ for females**, contrasting sharply with laboratory treadmill equivalents ($\approx 1:3.3$) and mountain road relays ($\approx 1:4.4$).
- **Population studied:** Outdoor mountain walkers and fell runners (male and female competitive/field records).
- **Limitations:**
  - Route-level pacing heuristic; does not yield instantaneous speed on steep negative slopes, backpack mass effects, or acute recovery dynamics.
  - Calibrated on athletic fell runners/experienced hillwalkers rather than loaded recreational trekkers.

---

## 2. Metabolic Energy Cost & Load Carriage

### 2.1 Pandolf Equation (1977)
- **Reference:** Pandolf, K. B., Givoni, B., & Goldman, R. F. (1977), *"Predicting energy expenditure with loads while standing or walking very slowly"*, *Journal of Applied Physiology: Respiratory, Environmental and Exercise Physiology*, 43(4), 577–581.
  - DOI: <https://doi.org/10.1152/jappl.1977.43.4.577>
  - PubMed: <https://pubmed.ncbi.nlm.nih.gov/908672/>
- **Equation:**
  $$M = 1.5 W + 2.0 (W + L)\left(\frac{L}{W}\right)^2 + \eta (W + L)\left(1.5 V^2 + 0.35 V G\right)$$
  where $M$ is gross metabolic rate ($\text{W}$), $W$ is body mass ($\text{kg}$), $L$ is external load/backpack mass ($\text{kg}$), $V$ is walking speed ($\text{m/s}$), $G$ is grade ($\%$), and $\eta$ is a terrain factor ($1.0$ treadmill/blacktop, $\sim 1.1$ dirt road, up to $2.1$ loose sand).
- **Population studied:** Predominantly young, fit male U.S. military personnel carrying 1970s-era equipment.
- **Limitations:**
  - **Fails on downhill slopes ($G < 0$):** linear grade term underestimates the eccentric braking cost of steep descents.
  - **Underpredicts heavy modern loads:** subsequent validation studies report $12\%$–$33\%$ underprediction at heavier loads ($\sim 40\%$–$66\%$ of body mass).
  - **Speed range:** best calibrated near $1.25$–$1.5\text{ m/s}$ ($4.5$–$5.5\text{ km/h}$); accuracy degrades at very slow paces ($< 2.5\text{ km/h}$) or running ($> 6\text{ km/h}$).
  - **Static terrain & environment:** single scalar $\eta$ does not represent micro-obstacles, altitude hypoxia, or thermal stress; population bias toward fit young males.

### 2.2 Santee et al. Downhill Extension (2001)
- **Reference:** Santee, W. R., Allison, W. F., Blanchard, L. A., & Small, M. G. (2001), *"A proposed model for load carriage on sloped terrain"*, *Aviation, Space, and Environmental Medicine*, 72(6), 562–566.
  - PubMed: <https://pubmed.ncbi.nlm.nih.gov/11396562/>
- **Key findings:**
  - Extends Pandolf-style load carriage to negative slopes.
  - Demonstrates that downhill metabolic cost is **non-linear (U-shaped)**: oxygen uptake ($\dot{V}\text{O}_2$) reaches a minimum around **$-8\%$ grade**, then **rises again** on steeper descents ($-10\%$, $-12\%$, etc.) due to eccentric muscle braking and postural stabilization.
- **Population studied:** Military / healthy adult load-carriage test subjects (USARIEM).
- **Limitations:**
  - Military/healthy adult cohort; predicts steady-state metabolic rate rather than self-selected pace slowdown or local muscular fatigue accumulation.

### 2.3 Minetti et al. Extreme Slope Energy Cost (2002)
- **Reference:** Minetti, A. E., Moia, C., Roi, G. S., Susta, D., & Ferretti, G. (2002), *"Energy cost of walking and running at extreme uphill and downhill slopes"*, *Journal of Applied Physiology*, 93(3), 1039–1046.
  - DOI: <https://doi.org/10.1152/japplphysiol.01177.2001>
  - PubMed: <https://pubmed.ncbi.nlm.nih.gov/12183501/>
- **Key findings (net walking cost $C_w$ in $\text{J}\cdot\text{kg}^{-1}\cdot\text{m}^{-1}$ across $-45\%$ to $+45\%$):**
  - Level ($0\%$): $1.64 \pm 0.50$ at optimal walking speed $\sim 1.0\text{ m/s}$.
  - Uphill ($+45\%$): $17.33 \pm 1.11$.
  - Downhill minimum ($-10\%$): $0.81 \pm 0.37$; steeper downhill ($-45\%$): rises to $3.46 \pm 0.95$ due to eccentric contraction braking.
  - Economical mountain trail gradient for vertical ascent: roughly **$+20\%$ to $+30\%$**.
- **Population studied:** $n = 10$ trained-to-highly-trained runners on an extreme-incline treadmill.
- **Limitations:**
  - Small sample of trained athletes (authors note downhill energy cost in trained subjects was $\sim 40\%$ lower than in older studies of sedentary cohorts).
  - Unloaded treadmill walking (no backpack load, no uneven trail footing, no altitude effects).

### 2.4 Looney et al. / USARIEM LCDA Graded Walking Model (2019)
- **References:**
  - Looney, D. P., Santee, W. R., Hansen, E. O., Bonventre, P. J., Chalmers, C. R., & Potter, A. W. (2019), *"Estimating Energy Expenditure during Level, Uphill, and Downhill Walking"*, *Medicine & Science in Sports & Exercise*, 51(9), 1954–1960. DOI: <https://doi.org/10.1249/MSS.0000000000002002> | PubMed: <https://pubmed.ncbi.nlm.nih.gov/30921027/>
  - Companion meta-regression: Looney et al. (Feb 2019), *"Metabolic Costs of Standing and Walking in Healthy Military-Age Adults: A Meta-regression"*, DOI: <https://doi.org/10.1249/MSS.0000000000001779>
- **Equation (valid roughly $-40\%$ to $+45\%$ grade):**
  $$\dot{M} = 1.44 + 1.94\,S^{0.43} + 0.24\,S^4 + \text{Grade Term} \quad (\text{W}\cdot\text{kg}^{-1})$$
  with the J-shaped asymmetric slope term:
  $$\text{Grade Term} \approx 0.34 \cdot S \cdot G \cdot \left(1 - 1.05^{1 - 1.1^{(G + 32)}}\right)$$
  where $S$ is walking speed ($\text{m/s}$) and $G$ is grade ($\%$).
- **Population studied:** Healthy military-age adults (meta-regression of controlled treadmill trials).
- **Limitations:**
  - Calibrated on treadmill walking in healthy military-age adults; backpack load scaling, uneven dirt/rock terrain penalty ($\eta$), and altitude/fatigue limits must be layered explicitly for mountain trekking.

---

## 3. Biomechanical & Self-Selected Pace Observations with Backpacks

Across load-carriage biomechanics studies (typically $15\%$–$30\%+$ of body mass), consistent adaptations occur when hikers walk on trails with a pack:
1. **Self-selected pace reduction:** Hikers reduce walking speed and shorten stride length (often slightly increasing cadence) to cap metabolic strain near aerobic threshold and preserve dynamic stability on uneven footing.
2. **Postural shift:** Posterior backpack load shifts the combined center of mass backward, driving increased forward trunk flexion from the hips—a direct visual cue we can expose in character posture once animation is added.
3. **Descent shock absorption:** Vertical and horizontal ground reaction forces rise with load mass, increasing eccentric ankle/knee load on steep descents.

---

## 4. Recommendations for Codex Runtime Implementation

For the first playable prototype (a $200$–$400\text{ m}$ segment at $\sim 2{,}770$–$2{,}840\text{ m}$ elevation):
1. **Target base speed from slope:** Use Tobler's hiking function (with a trail-surface factor $\in [0.65, 0.90]$ depending on dirt vs. rocky steps) or a capped downhill curve so steep descents ($S < -0.15$) slow down for footing rather than speeding up indefinitely.
2. **Metabolic effort & load:** Compute instantaneous effort $\dot{E}(V, L, W, G, \eta)$ using **Looney (2019)** (scaled by total mass $W+L$ plus a Pandolf-style load penalty $(L/W)^2$, or **Pandolf (1977)** uphill + **Santee (2001)** / **Minetti (2002)** J-curve downhill) so both **steep uphill** and **steep eccentric downhill** cost more than gentle grades.
3. **Fatigue & recovery loop:** Track a normalized fatigue/stamina state driven by excess effort above a sustainable aerobic threshold; let fatigue reduce max sustainable speed and trigger posture/pace changes, while standing still (`V = 0`) recovers stamina toward baseline.
4. **Explicitly document tuning:** Because none of these lab/military models were calibrated for recreational trekkers at $\sim 2{,}800\text{ m}$ on Himalayan dirt/rock paths, expose all coefficients ($W$, $L$, $\eta$, aerobic threshold, recovery rate, slope speed limit) as inspectable constants and log `(distance, elevation_change, speed, load, elapsed_time, fatigue)` as specified in [PLAN.md](../PLAN.md).
