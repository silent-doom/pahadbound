# Runtime and portability

## Shared rules

`core/trek_effort.hpp` is the engine independent source for walking speed and fatigue. It requires C++17 and uses metres, seconds and kilograms. Grade is signed elevation change divided by horizontal distance in the direction of travel. Fatigue is an index from 0 to 1.

The speed baseline uses Tobler's hiking function with a 0.80 trail factor and a load penalty of `1 / (1 + 0.35r + 1.1r²)`, where r is load divided by body mass. Fatigue increases on climbs and on descents beyond a 10% grade, scales super-linearly with heavier packs (`1 + 1.8r + 2.2r²`), and decreases by 15% flat, 20% uphill, and 25% downhill when bilateral trekking poles are engaged. These adjustments are provisional gameplay parameters requiring calibration. They do not calculate metabolic energy expenditure.

Godot can run with the GDScript fallback in `runtime/effort_model.gd`. Keep its equations aligned with the C++ header when changing rules. The native Godot adapter uses the shared header when built and loaded.

## Build the Godot adapter

Obtain a godot-cpp checkout matching Godot 4.6. With CMake and a C++17 compiler installed, run the following from the project root, replacing the checkout path.

    cmake -S adapters/godot -B build/godot -DGODOT_CPP_DIR=/path/to/godot-cpp
    cmake --build build/godot --config Release

Configuration copies the extension descriptor into the Godot project. The build writes the library under `runtime/native/bin`. Build for the same architecture as Godot. On Windows with a multi configuration generator, the output may need to be moved from the configuration subfolder to the path named in the descriptor.

## Move to Unreal

Add `core` to the include paths of an Unreal C++ module. `adapters/unreal/TrekEffortAdapter.h` shows the unit conversion for Unreal's usual centimetre units. Call the shared functions from a character component and retain fatigue as component state.

Rebuild the character controller, collision queries, camera and animation in Unreal using its native components. The current Godot course is a provisional visualization with an analytic surface. Its input, terrain and camera code are engine specific. Exported terrain and animation assets should be imported into each engine separately.

## Assets

Keep Blender source files, original elevation data, provenance and export settings. Record metres per unit, coordinate reference system, local origin and axis conversion for each export. Keep collision geometry separate where needed. Use glTF or GLB for exchange where supported and verify scale and orientation in each engine.

## Current limits

Only the effort equations have a shared C++ implementation. The native adapter and Unreal example have not been built in their target engines. The Godot fallback is available until the native adapter is built. Physics contacts and animation will require engine specific integration.

## Effort regression tests

From the project root, run the shared C++ checks and the Godot checks.

```bash
c++ -std=c++17 -I core tests/effort_test.cpp -o /tmp/trek-effort-test
/tmp/trek-effort-test
godot --headless --path runtime --script res://tests/effort_test.gd
```

Both suites check the same reference values for three grades. They also cover rest, time clamping and mass scaling. Update the reference values in both suites when deliberately changing the model.
