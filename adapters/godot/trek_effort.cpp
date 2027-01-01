#include "trek_effort.hpp"
#include <godot_cpp/classes/ref_counted.hpp>
#include <godot_cpp/core/class_db.hpp>
#include <godot_cpp/godot.hpp>

using namespace godot;

class TrekEffort : public RefCounted {
    GDCLASS(TrekEffort, RefCounted)
protected:
    static void _bind_methods() {
        ClassDB::bind_method(D_METHOD("speed", "grade", "load_kg", "body_kg", "fatigue"), &TrekEffort::speed);
        ClassDB::bind_method(D_METHOD("pole_fatigue_factor", "grade", "use_poles", "pole_support"), &TrekEffort::pole_fatigue_factor, DEFVAL(1.0));
        ClassDB::bind_method(D_METHOD("next_fatigue", "current", "dt", "moving", "grade", "load_kg", "body_kg", "use_poles", "pole_support"), &TrekEffort::next_fatigue, DEFVAL(75.0), DEFVAL(false), DEFVAL(1.0));
        ClassDB::bind_method(D_METHOD("step_fatigue_pulse", "rise_m", "load_kg", "body_kg", "use_poles", "pole_support"), &TrekEffort::step_fatigue_pulse, DEFVAL(75.0), DEFVAL(false), DEFVAL(1.0));
    }
public:
    double speed(double grade, double load_kg, double body_kg, double fatigue) const {
        return trek::walking_speed(grade, load_kg, body_kg, fatigue);
    }
    double pole_fatigue_factor(double grade, bool use_poles, double pole_support) const {
        return trek::pole_fatigue_factor(grade, use_poles, pole_support);
    }
    double next_fatigue(double current, double dt, bool moving, double grade, double load_kg, double body_kg, bool use_poles, double pole_support) const {
        return trek::next_fatigue(current, dt, moving, grade, load_kg, body_kg, use_poles, pole_support);
    }
    double step_fatigue_pulse(double rise_m, double load_kg, double body_kg, bool use_poles, double pole_support) const {
        return trek::step_fatigue_pulse(rise_m, load_kg, body_kg, use_poles, pole_support);
    }
};

static void initialize(ModuleInitializationLevel level) {
    if (level == MODULE_INITIALIZATION_LEVEL_SCENE) ClassDB::register_class<TrekEffort>();
}
static void terminate(ModuleInitializationLevel) {}

extern "C" GDExtensionBool GDE_EXPORT trek_library_init(
    GDExtensionInterfaceGetProcAddress get_proc_address,
    GDExtensionClassLibraryPtr library, GDExtensionInitialization *initialization) {
    GDExtensionBinding::InitObject init(get_proc_address, library, initialization);
    init.register_initializer(initialize);
    init.register_terminator(terminate);
    init.set_minimum_library_initialization_level(MODULE_INITIALIZATION_LEVEL_SCENE);
    return init.init();
}
