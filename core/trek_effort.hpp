#pragma once
#include <algorithm>
#include <cmath>

// Engine independent. Distances in metres, time in seconds, mass in kg.
namespace trek {
inline double walking_speed(double grade, double load_kg, double body_kg, double fatigue) {
    const double baseline = 6.0 * std::exp(-3.5 * std::abs(grade + 0.05)) / 3.6;
    const double ratio = std::max(load_kg, 0.0) / std::max(body_kg, 1.0);
    const double load_factor = 1.0 / (1.0 + 0.35 * ratio + 1.1 * ratio * ratio);
    constexpr double trail_factor = 0.80; // Provisional rough dirt and rock tuning.
    // A modest fresh pace and a bounded 23% slowdown at full fatigue.
    const double pace_factor = 1.10 - 0.25 * std::clamp(fatigue, 0.0, 1.0);
    return baseline * trail_factor * load_factor * pace_factor;
}

// Biomechanical lower-limb unloading multiplier from bilateral trekking poles:
// 15% reduction flat, 20% uphill (grade >= +15%), 25% downhill eccentric braking (grade <= -15%).
// pole_support in [0, 1] scales relief by physical ground contact (0 = unplanted / mid-air).
inline double pole_fatigue_factor(double grade, bool use_poles, double pole_support = 1.0) {
    if (!use_poles) {
        return 1.0;
    }
    double full_factor = 0.85;
    if (grade >= 0.0) {
        const double t = std::clamp(grade / 0.15, 0.0, 1.0);
        full_factor = 0.85 - 0.05 * t;
    } else {
        const double t = std::clamp(-grade / 0.15, 0.0, 1.0);
        full_factor = 0.85 - 0.10 * t;
    }
    const double s = std::clamp(pole_support, 0.0, 1.0);
    return 1.0 + (full_factor - 1.0) * s;
}

inline double load_fatigue_multiplier(double load_kg, double body_kg) {
    const double ratio = std::max(load_kg, 0.0) / std::max(body_kg, 1.0);
    return 1.0 + 1.8 * ratio + 2.2 * ratio * ratio;
}

// Gameplay approximation, not a physiological prediction.
inline double next_fatigue(double current, double dt, bool moving, double grade, double load_kg, double body_kg = 75.0, bool use_poles = false, double pole_support = 1.0) {
    const double slope_mult = 1.0 + std::max(grade, 0.0) * 4.0 + std::max(-grade - 0.10, 0.0) * 2.0;
    const double rate = moving
        ? 0.0008 * slope_mult * load_fatigue_multiplier(load_kg, body_kg) * pole_fatigue_factor(grade, use_poles, pole_support)
        : -0.002;
    return std::clamp(current + rate * std::max(dt, 0.0), 0.0, 1.0);
}

// Discrete fatigue increment for a physical rock/log step-up (metres).
inline double step_fatigue_pulse(double rise_m, double load_kg, double body_kg = 75.0, bool use_poles = false, double pole_support = 1.0) {
    if (rise_m <= 0.0) {
        return 0.0;
    }
    const double pole_mult = use_poles ? (1.0 - 0.20 * std::clamp(pole_support, 0.0, 1.0)) : 1.0;
    return 0.0025 * (rise_m / 0.20) * load_fatigue_multiplier(load_kg, body_kg) * pole_mult;
}
}
