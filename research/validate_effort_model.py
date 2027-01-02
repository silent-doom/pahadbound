"""Validation snapshot comparing the pre-calibration model to published literature.

Does NOT modify gameplay code (core/, runtime/, adapters/).
Generates:
- research/effort_validation_plots.png
- Prints structured comparison metrics + Triund 346 m simulation summary.

Run from repo root:
  python3 research/validate_effort_model.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


REPO_ROOT = Path(__file__).resolve().parents[1]
TERRAIN_MESH_JSON = REPO_ROOT / "assets" / "terrain" / "triund_mesh_data.json"
PLOT_OUT = REPO_ROOT / "research" / "effort_validation_plots.png"


# --- Pre-calibration equations from commit 362ae0c, retained for comparison ---
def trek_walking_speed(grade: np.ndarray | float, load_kg: float, body_kg: float = 75.0, fatigue: float = 0.0):
    baseline = 6.0 * np.exp(-3.5 * np.abs(grade + 0.05)) / 3.6
    ratio = max(load_kg, 0.0) / max(body_kg, 1.0)
    load_factor = 1.0 / (1.0 + ratio + 2.0 * ratio * ratio)
    trail_factor = 0.80
    return baseline * trail_factor * load_factor * (1.10 - 0.25 * np.clip(fatigue, 0.0, 1.0))


def trek_fatigue_rate(grade: np.ndarray | float, load_kg: float) -> np.ndarray | float:
    return 0.0008 * (
        1.0
        + np.maximum(grade, 0.0) * 4.0
        + np.maximum(-grade - 0.10, 0.0) * 2.0
        + max(load_kg, 0.0) / 20.0
    )


# --- Published Empirical Reference Models ---
def tobler_speed_mps(grade: np.ndarray, off_path: bool = False) -> np.ndarray:
    mult = 0.60 if off_path else 1.0
    return mult * 6.0 * np.exp(-3.5 * np.abs(grade + 0.05)) / 3.6


def pandolf_watts(body_kg: float, load_kg: float, speed_mps: float, grade_frac: np.ndarray, eta: float = 1.1) -> np.ndarray:
    """Pandolf et al. (1977) metabolic rate in Watts (valid primarily uphill G >= 0, V ~ 0.8-1.6 m/s)."""
    g_pct = grade_frac * 100.0
    ratio = load_kg / body_kg
    return (
        1.5 * body_kg
        + 2.0 * (body_kg + load_kg) * (ratio ** 2)
        + eta * (body_kg + load_kg) * (1.5 * speed_mps ** 2 + 0.35 * speed_mps * g_pct)
    )


def looney_w_per_kg(speed_mps: float, grade_frac: np.ndarray) -> np.ndarray:
    """Looney et al. (2019) USARIEM LCDA graded walking equation (W/kg), valid -40% to +45%."""
    g_pct = grade_frac * 100.0
    base = 1.44 + 1.94 * (speed_mps ** 0.43) + 0.24 * (speed_mps ** 4)
    grade_term = 0.34 * speed_mps * g_pct * (1.0 - np.power(1.05, 1.0 - np.power(1.1, g_pct + 32.0)))
    return base + grade_term


def minetti_net_cost_j_per_kg_m(grade_frac: np.ndarray) -> np.ndarray:
    """Minetti et al. (2002) polynomial fit to net cost of walking C_w (J/kg/m) across -0.45..+0.45."""
    i = grade_frac
    return (
        280.5 * i**5
        - 58.7 * i**4
        - 76.8 * i**3
        + 51.9 * i**2
        + 19.6 * i
        + 2.5
    )


def proposed_load_factor(ratio: np.ndarray | float):
    """Calibrated candidate matching <5% at 10-15% BW, 10-15% at 20-30% BW, 20-30% at 35-45% BW."""
    return 1.0 / (1.0 + 0.35 * ratio + 1.1 * ratio * ratio)


def simulate_triund_climb() -> dict:
    """Simulate walking the actual 341.7 m smoothed Triund centerline under pre-calibration vs proposed load."""
    data = json.loads(TERRAIN_MESH_JSON.read_text(encoding="utf-8"))
    pts = data["centerline"]

    def run_sim(use_proposed: bool) -> dict:
        fatigue = 0.0
        t_s = 0.0
        dt = 0.5
        s_idx = 0
        # Build cumulative arc-length segments
        segs = []
        for k in range(len(pts) - 1):
            p0, p1 = pts[k], pts[k + 1]
            dx = p1["x"] - p0["x"]
            dy = p1["y"] - p0["y"]
            dz = p1["z"] - p0["z"]
            horiz = math.hypot(dx, dy)
            if horiz > 1e-4:
                segs.append((horiz, dz / horiz))

        seg_i = 0
        rem = segs[0][0]
        speeds = []
        while seg_i < len(segs) and t_s < 3600.0:
            grade = segs[seg_i][1]
            v = float(trek_walking_speed(grade, 8.0, 75.0, fatigue))
            if use_proposed:
                r = 8.0 / 75.0
                v *= float(proposed_load_factor(r) / (1.0 / (1.0 + r + 2.0 * r * r)))
            speeds.append(v)
            step_d = v * dt
            fatigue = min(1.0, max(0.0, fatigue + float(trek_fatigue_rate(grade, 8.0)) * dt))
            t_s += dt
            while step_d > rem and seg_i < len(segs):
                step_d -= rem
                seg_i += 1
                if seg_i < len(segs):
                    rem = segs[seg_i][0]
            rem -= step_d
        return {
            "total_time_s": round(t_s, 1),
            "mean_speed_mps": round(float(np.mean(speeds)), 3),
            "final_fatigue": round(fatigue, 3),
        }

    return {
        "current_trek_effort": run_sim(use_proposed=False),
        "with_calibrated_load_factor_only": run_sim(use_proposed=True),
    }


def main() -> None:
    grades = np.linspace(-0.40, 0.40, 161)
    ratios = np.linspace(0.0, 0.50, 101)

    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.5), dpi=120)
    fig.suptitle(
        "Validation of core/trek_effort.hpp vs Published Trekking & Biomechanics Literature (body=75 kg)",
        fontsize=13,
        fontweight="bold",
    )

    # Panel 1: Speed vs Grade
    ax = axes[0, 0]
    ax.axvspan(-40.0, -20.0, color="#f4d8d8", alpha=0.45, label="Steep downhill extrapolation (<-20%)")
    ax.axvspan(25.0, 40.0, color="#f7ebd2", alpha=0.45, label="Steep climb (>+25%, scramble edge)")
    ax.plot(grades * 100, tobler_speed_mps(grades, off_path=False), "--", color="#555555", label="Tobler (1993) Smooth Path")
    ax.plot(grades * 100, tobler_speed_mps(grades, off_path=True), ":", color="#888888", label="Tobler Off-Path (0.60x)")
    ax.plot(grades * 100, trek_walking_speed(grades, 0.0), linewidth=2.2, color="#1f77b4", label="trek::walking_speed (0 kg, 0.80x)")
    ax.plot(grades * 100, trek_walking_speed(grades, 8.0), linewidth=2.2, color="#d62728", label="trek::walking_speed (8 kg = 10.7% BW)")
    ax.plot(grades * 100, trek_walking_speed(grades, 8.0, 75.0, 1.0), "-.", color="#8c564b", label="trek (8 kg, max fatigue=1.0)")
    ax.set_title("1. Walking Speed vs Trail Grade")
    ax.set_xlabel("Grade (%)")
    ax.set_ylabel("Horizontal Speed (m/s)")
    ax.set_ylim(0.15, 1.85)
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=7.5, loc="upper right")

    # Panel 2: Load Factor Penalty vs Literature Self-Selected Speed Bounds
    ax = axes[0, 1]
    trek_lf = 1.0 / (1.0 + ratios + 2.0 * ratios**2)
    prop_lf = proposed_load_factor(ratios)
    ax.plot(ratios * 100, trek_lf, linewidth=2.2, color="#d62728", label="Pre-calibration: 1 / (1 + r + 2r^2)")
    ax.plot(ratios * 100, prop_lf, linewidth=2.2, color="#2ca02c", linestyle="--", label="Suggested: 1 / (1 + 0.35r + 1.1r^2)")
    # Published SSWS error bars/bands:
    # 10-15% BW: <5% drop (Abaraogu et al.); 20-30% BW: 10-15% drop; 30-45% BW: 20-30% drop (Potter et al.)
    lit_x = np.array([12.5, 25.0, 38.0])
    lit_y = np.array([0.97, 0.875, 0.75])
    lit_err = np.array([0.025, 0.025, 0.05])
    ax.errorbar(lit_x, lit_y, yerr=lit_err, fmt="o", color="#111111", capsize=5, label="Literature SSWS Range (10-45% BW)")
    ax.axvspan(35.0, 50.0, color="#f4d8d8", alpha=0.35, label="Heavy military load extrapolation (>35% BW)")
    ax.axvline(10.67, color="#888888", linestyle=":", linewidth=1.0)
    ax.text(11.5, 0.80, "Default 8 kg\n(10.7% BW)", fontsize=8, color="#333333")
    ax.set_title("2. Backpack Load Speed Multiplier vs Body Weight %")
    ax.set_xlabel("Pack Load (% of Body Weight)")
    ax.set_ylabel("Speed Multiplier (vs Unloaded)")
    ax.set_ylim(0.55, 1.03)
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=7.5, loc="lower left")

    # Panel 3: Normalized Metabolic Power / Effort vs Grade
    ax = axes[1, 0]
    v_ref = 1.12
    v_paced = trek_walking_speed(grades, 0.0)
    looney_const_rel = looney_w_per_kg(v_ref, grades) / looney_w_per_kg(v_ref, np.array([0.0]))[0]
    looney_paced_rel = looney_w_per_kg(v_paced, grades) / looney_w_per_kg(v_ref, np.array([0.0]))[0]
    minetti_rel = (1.2 + minetti_net_cost_j_per_kg_m(grades) * v_ref) / (1.2 + minetti_net_cost_j_per_kg_m(np.array([0.0]))[0] * v_ref)
    trek_rel_0 = trek_fatigue_rate(grades, 0.0) / trek_fatigue_rate(np.array([0.0]), 0.0)
    trek_rel_8 = trek_fatigue_rate(grades, 8.0) / trek_fatigue_rate(np.array([0.0]), 0.0)

    ax.axvspan(-40.0, -20.0, color="#f4d8d8", alpha=0.35, label="Downhill eccentric braking (<-20%)")
    ax.plot(grades * 100, looney_const_rel, "--", color="#555555", label="Looney (2019) Const Speed (1.12 m/s)")
    ax.plot(grades * 100, looney_paced_rel, "-.", color="#2ca02c", linewidth=1.8, label="Looney (2019) at Self-Paced Tobler Speed")
    ax.plot(grades * 100, minetti_rel, ":", color="#7f7f7f", label="Minetti (2002) Const Speed")
    ax.plot(grades * 100, trek_rel_0, linewidth=2.2, color="#1f77b4", label="trek::fatigue_rate (0 kg, rel to level)")
    ax.plot(grades * 100, trek_rel_8, linewidth=2.2, color="#ff7f0e", label="trek::fatigue_rate (8 kg, rel to 0 kg level)")
    ax.set_title("3. Relative Effort / Fatigue Multiplier vs Grade")
    ax.set_xlabel("Grade (%)")
    ax.set_ylabel("Effort Ratio (vs Unloaded Level = 1.0)")
    ax.set_ylim(0.4, 4.6)
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=7.5, loc="upper left")

    # Panel 4: Pandolf (Uphill + Load) vs trek additive load multiplier
    ax = axes[1, 1]
    g_up = np.linspace(0.0, 0.30, 61)
    p_0 = pandolf_watts(75.0, 0.0, 1.0, g_up)
    p_8 = pandolf_watts(75.0, 8.0, 1.0, g_up)
    p_15 = pandolf_watts(75.0, 15.0, 1.0, g_up)
    ax.plot(g_up * 100, p_8 / p_0, "--", color="#2ca02c", label="Pandolf (1977) Ratio: 8 kg / 0 kg (~1.12x)")
    ax.plot(g_up * 100, p_15 / p_0, "--", color="#9467bd", label="Pandolf (1977) Ratio: 15 kg / 0 kg (~1.25x)")
    t_0 = trek_fatigue_rate(g_up, 0.0)
    t_8 = trek_fatigue_rate(g_up, 8.0)
    t_15 = trek_fatigue_rate(g_up, 15.0)
    ax.plot(g_up * 100, t_8 / t_0, linewidth=2.2, color="#2ca02c", label="trek::fatigue Ratio: 8 kg / 0 kg (additive)")
    ax.plot(g_up * 100, t_15 / t_0, linewidth=2.2, color="#9467bd", label="trek::fatigue Ratio: 15 kg / 0 kg (additive)")
    ax.set_title("4. Load Cost Multiplier Across Uphill Grades (Additive vs Multiplicative)")
    ax.set_xlabel("Uphill Grade (%)")
    ax.set_ylabel("Loaded / Unloaded Effort Ratio")
    ax.set_ylim(1.0, 1.85)
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=7.5, loc="upper right")

    plt.tight_layout(rect=[0, 0.02, 1, 0.95])
    PLOT_OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(PLOT_OUT)

    triund_sim = simulate_triund_climb()
    summary = {
        "speed_at_0pct_0kg_mps": round(float(trek_walking_speed(0.0, 0.0)), 4),
        "speed_at_0pct_8kg_mps": round(float(trek_walking_speed(0.0, 8.0)), 4),
        "load_penalty_at_8kg_pct": round((1.0 - float(trek_walking_speed(0.0, 8.0) / trek_walking_speed(0.0, 0.0))) * 100.0, 2),
        "load_penalty_at_15kg_pct": round((1.0 - float(trek_walking_speed(0.0, 15.0) / trek_walking_speed(0.0, 0.0))) * 100.0, 2),
        "proposed_penalty_at_8kg_pct": round((1.0 - float(proposed_load_factor(8.0 / 75.0))) * 100.0, 2),
        "proposed_penalty_at_15kg_pct": round((1.0 - float(proposed_load_factor(15.0 / 75.0))) * 100.0, 2),
        "trek_fatigue_mult_up_20pct_0kg": round(float(trek_fatigue_rate(0.20, 0.0) / trek_fatigue_rate(0.0, 0.0)), 3),
        "looney_rel_at_up_20pct_1p12mps": round(float(looney_w_per_kg(1.12, np.array([0.20]))[0] / looney_w_per_kg(1.12, np.array([0.0]))[0]), 3),
        "pandolf_8kg_ratio_at_0pct": round(float(pandolf_watts(75.0, 8.0, 1.0, np.array([0.0]))[0] / pandolf_watts(75.0, 0.0, 1.0, np.array([0.0]))[0]), 3),
        "pandolf_8kg_ratio_at_20pct": round(float(pandolf_watts(75.0, 8.0, 1.0, np.array([0.20]))[0] / pandolf_watts(75.0, 0.0, 1.0, np.array([0.20]))[0]), 3),
        "trek_8kg_ratio_at_0pct": round(float(trek_fatigue_rate(0.0, 8.0) / trek_fatigue_rate(0.0, 0.0)), 3),
        "trek_8kg_ratio_at_20pct": round(float(trek_fatigue_rate(0.20, 8.0) / trek_fatigue_rate(0.20, 0.0)), 3),
        "triund_342m_simulation": triund_sim,
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
