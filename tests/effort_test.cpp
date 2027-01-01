#include "trek_effort.hpp"
#include <cassert>
#include <cmath>

static void near(double actual, double expected) {
    assert(std::abs(actual - expected) < 1e-8);
}

int main() {
    const double grades[] = {-0.2, 0.0, 0.2};
    const double speeds[] = {0.672404136, 0.954186889, 0.473835186};
    const double fatigue[] = {0.311136, 0.309280, 0.316704};
    for (int i = 0; i < 3; ++i) {
        near(trek::walking_speed(grades[i], 8, 75, 0.3), speeds[i]);
        near(trek::next_fatigue(0.3, 10, true, grades[i], 8, 75), fatigue[i]);
    }
    near(trek::next_fatigue(0.3, -10, true, 0, 8), 0.3);
    near(trek::next_fatigue(0, 10, false, 0, 8), 0);
    near(trek::next_fatigue(0.99, 100, true, 0.2, 16), 1);
    assert(trek::walking_speed(0, 16, 75, 0) < trek::walking_speed(0, 8, 75, 0));
    assert(trek::next_fatigue(0, 10, true, 0, 8, 60) >
           trek::next_fatigue(0, 10, true, 0, 8, 90));
}
