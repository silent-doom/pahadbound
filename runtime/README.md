# Triund runtime

Open this folder as a Godot 4.6 project. The course uses Jolt static triangle collision built from the separate collision export. The player is a capsule placeholder.

Use WASD to move relative to the camera. With the initial camera heading, W moves north along Godot's negative Z axis. Hold the right mouse button and drag to orbit. Use the mouse wheel to zoom and R to reset the course statistics and position. Use 1, 2 and 3 for 0, 8 and 16 kg loads. G toggles the trail guide.

The hiker uses the imported Idle and Walk animations. Playback speed follows actual horizontal movement. To refresh the character after an export, run `python3 runtime/sync_character.py` and reimport in Godot.

Press T to toggle the terrain detail shader. The detail textures repeat every 2 m across the terrain UVs. Use the toggle to compare appearance and performance.

The canonical exports live in `assets/terrain/`. After changing them, run `python3 runtime/sync_terrain.py` from the repository root and reopen or reimport the project in Godot.

The course reports horizontal distance, accumulated vertical movement, time and fatigue. Vertical totals include small changes from collision correction. The starting position is the local terrain origin. The terrain and trail alignment have the limitations documented in the manifest and research notes.

The effort model uses Tobler's slope curve with a provisional 0.80 trail factor and a quadratic load adjustment. The fatigue rule adds a term for descents steeper than 10%. These are gameplay tuning choices. They do not implement the published metabolic equations. The shared C++ core and GDScript fallback use the same coefficients.
