#pragma once
#include "trek_effort.hpp"

// Call from an Unreal character component after converting engine units.
// Grade is signed rise divided by horizontal run in the travel direction.
struct FTrekEffortAdapter {
    static double SpeedCmPerSecond(double grade, double loadKg, double bodyKg, double fatigue) {
        return trek::walking_speed(grade, loadKg, bodyKg, fatigue) * 100.0;
    }
    static double NextFatigue(double current, double dtSeconds, bool moving, double grade, double loadKg, double bodyKg = 75.0, bool usePoles = false, double poleSupport = 1.0) {
        return trek::next_fatigue(current, dtSeconds, moving, grade, loadKg, bodyKg, usePoles, poleSupport);
    }
    static double StepFatiguePulse(double riseCm, double loadKg, double bodyKg = 75.0, bool usePoles = false, double poleSupport = 1.0) {
        return trek::step_fatigue_pulse(riseCm / 100.0, loadKg, bodyKg, usePoles, poleSupport);
    }
};
