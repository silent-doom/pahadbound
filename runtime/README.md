# Triund runtime

Open `project.godot` in Godot and run the project. The scene uses Jolt for static terrain and character collision. The GLB assets are imported on first open.

## Controls

- WASD walks relative to the camera.
- Hold the right mouse button and drag to orbit. Use the wheel to zoom.
- R resets the player and course statistics.
- 1, 2 and 3 select 0, 8 and 16 kg loads.
- P toggles bilateral trekking poles (`15%–25%` fatigue reduction depending on grade, improved steep-slope traction and downhill braking).
- G toggles the trail guide. T toggles the terrain detail material.
- V, B, N, J, K and L toggle shrubs, grass, rocks, trees, trail stones and trailside props (dry-stone walls, cairn, signpost, log) respectively. Rocks, tree trunks, trail stones and trailside props also disable their collision when hidden.

The hiker blends phase-aligned level, uphill, downhill, loaded and fatigued animations with bilateral trekking pole posture and terrain foot raycasts. Grade, pack-load fatigue, pole unloading and slope slip remain gameplay approximations.

## Refresh assets

From the project root, run `python3 runtime/sync_character.py` or `python3 runtime/sync_terrain.py` after updating the canonical exports. Reimport the project in Godot.

## Headless checks

From the project root, run

```bash
python3 runtime/run_acceptance.py
```

Set `GODOT` or pass `--godot /path/to/Godot` if the executable is not on PATH. Use `--quick` to skip the full-route traversal. Each check has a 90-second timeout.

For contact comparisons, run `godot --headless --fixed-fps 60 --path runtime --script res://tests/live_sole_contact_test.gd` and repeat with `-- --no-lock`. The reported drift uses the horizontal movement of the sampled boot-sole centroid during mid-stance. Boot rotation can also move this centroid.

The course checks do not replace a visual traversal review.
