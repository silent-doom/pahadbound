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
    return baseline * trail_factor * load_factor * (1.0 - 0.35 * std::clamp(fatigue, 0.0, 1.0));
}

// Gameplay approximation, not a physiological prediction.
inline double next_fatigue(double current, double dt, bool moving, double grade, double load_kg, double body_kg = 75.0) {
    const double ratio = std::max(load_kg, 0.0) / std::max(body_kg, 1.0);
    const double rate = moving
        ? 0.0008 * (1.0 + std::max(grade, 0.0) * 4.0
            + std::max(-grade - 0.10, 0.0) * 2.0) * (1.0 + 1.5 * ratio)
        : -0.002;
    return std::clamp(current + rate * std::max(dt, 0.0), 0.0, 1.0);
}
}
