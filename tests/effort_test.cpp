#include "trek_effort.hpp"
#include <cassert>
#include <cmath>

static void near(double actual, double expected) {
    assert(std::abs(actual - expected) < 1e-8);
}

int main() {
    const double grades[] = {-0.2, 0.0, 0.2};
    const double speeds[] = {0.7700717759, 1.0927838673, 0.5426604085};
    const double fatigue_no_poles[] = {0.3116834987, 0.3097362489, 0.3175252480};
    const double fatigue_with_poles[] = {0.3087626240, 0.3082758116, 0.3140201984};
    for (int i = 0; i < 3; ++i) {
        near(trek::walking_speed(grades[i], 8, 75, 0.3), speeds[i]);
        near(trek::next_fatigue(0.3, 10, true, grades[i], 8, 75, false), fatigue_no_poles[i]);
        near(trek::next_fatigue(0.3, 10, true, grades[i], 8, 75, true), fatigue_with_poles[i]);
    }
    // Heavier carried pack increases fatigue super-linearly; lighter packs build less fatigue.
    const double f0 = trek::next_fatigue(0.0, 60.0, true, 0.15, 0.0, 75.0, false);
    const double f8 = trek::next_fatigue(0.0, 60.0, true, 0.15, 8.0, 75.0, false);
    const double f16 = trek::next_fatigue(0.0, 60.0, true, 0.15, 16.0, 75.0, false);
    assert(f8 > f0 && f16 > f8);
    assert((f16 - f8) > (f8 - f0));

    // Pole reduction percentages: 15% flat, 20% uphill, 25% downhill, and 0% when unplanted.
    near(trek::pole_fatigue_factor(0.0, true), 0.85);
    near(trek::pole_fatigue_factor(0.2, true), 0.80);
    near(trek::pole_fatigue_factor(-0.2, true), 0.75);
    near(trek::pole_fatigue_factor(0.2, true, 0.0), 1.0);
    near(trek::pole_fatigue_factor(0.2, true, 0.5), 0.90);

    // Step fatigue impulse increases with pack weight and decreases 20% with poles.
    assert(trek::step_fatigue_pulse(0.2, 16.0, 75.0, false) > trek::step_fatigue_pulse(0.2, 8.0, 75.0, false));
    near(trek::step_fatigue_pulse(0.2, 8.0, 75.0, true), 0.80 * trek::step_fatigue_pulse(0.2, 8.0, 75.0, false));

    near(trek::next_fatigue(0.3, -10, true, 0, 8), 0.3);
    near(trek::next_fatigue(0, 10, false, 0, 8), 0);
    near(trek::next_fatigue(0.99, 100, true, 0.2, 16), 1);
    const double fresh = trek::walking_speed(0, 8, 75, 0);
    const double tired = trek::walking_speed(0, 8, 75, 1);
    assert(tired < fresh && tired / fresh > 0.75 && tired / fresh < 0.80);
    assert(trek::walking_speed(0, 8, 75, 0.5) < fresh);
    assert(trek::walking_speed(0, 16, 75, 0) < trek::walking_speed(0, 8, 75, 0));
    assert(trek::next_fatigue(0, 10, true, 0, 8, 60) >
           trek::next_fatigue(0, 10, true, 0, 8, 90));
}
