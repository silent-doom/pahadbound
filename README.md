# Pahadbound

A small, realism-focused trekking game prototype set on the Triund ridge in Himachal Pradesh, India.

The playable slice explores a roughly 346 m trail segment with a third-person hiker, terrain collision, slope- and load-dependent pacing, fatigue, and procedurally placed vegetation. The environment and body model are approximations that still need field validation and visual review.

![Current Godot prototype](captures/latest.png)

## Run locally

1. Install Godot 4.6 or later with 3D support.
2. Open `runtime/project.godot` in Godot and run the project. Godot imports the included GLB assets on first open.
3. Use WASD to walk, hold the right mouse button to orbit, and use the wheel to zoom. Press R to reset.
4. Use 1, 2 and 3 to select a 0, 8 or 16 kg load. G toggles the trail guide, T terrain detail, V shrubs and B grass.

## Project layout

- `runtime/` — Godot project, gameplay and asset import copies
- `core/` — portable C++ effort calculations
- `adapters/` — Godot and Unreal integration examples
- `assets/` — editable Blender sources, generation scripts and exports
- `research/` — trail, movement and vegetation research and source data
- `captures/` — game-view previews
- `context.md` — timestamped feature log
- `ANTIGRAVITY_HANDOFF.md` and `HANDOFF_STATUS.md` — current handoff and archive

## Rebuild assets

Blender source files and scripts are included. After exporting updated terrain or character assets, run `python3 runtime/sync_terrain.py` or `python3 runtime/sync_character.py`, then reimport in Godot. See the README files under `assets/` for regeneration details. See [PORTING.md](PORTING.md) for the portable effort core and adapter build notes.

## Data and credits

Trail alignment uses OpenStreetMap data, © OpenStreetMap contributors, under the [ODbL](https://www.openstreetmap.org/copyright). Elevation uses Copernicus DEM GLO-30 under the [Copernicus data policy](https://dataspace.copernicus.eu/). Source details and limitations are recorded in [research/trail.md](research/trail.md) and [assets/terrain/README.md](assets/terrain/README.md).

Character source credits and license files are in [assets/characters/README.md](assets/characters/README.md). Third-party materials retain their respective licenses. No project-wide license has been selected yet.

The separately cloned Blender MCP tool is not included in this repository. Obtain it from [Blender MCP](https://github.com/ahujasid/blender-mcp) if needed for your workflow.
