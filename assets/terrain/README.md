# Triund Ridge Terrain Asset — Regeneration & Integration Notes

## Source Elevation & Alignment Preservation

- Native `1 arc-second` Copernicus DEM GLO-30 subgrid (`21 × 24` pixels): [copernicus_glo30_triund_crop.json](../../research/data/copernicus_glo30_triund_crop.json)
- Extracted `2.0 m` grid + OpenStreetMap centerline (`way/56688112`, `way/537044551`) + ENU origin metadata: [triund_segment_data.json](../../research/data/triund_segment_data.json)
- Export manifest (CRS, origin, units, axis mapping, bounds, export flags): [triund_ridge_terrain.manifest.json](triund_ridge_terrain.manifest.json)

## Steps to Regenerate the Mesh & Exports

From the repository root:

```bash
# 1. Generate the 1.0 m benched heightfield, smoothed centerline, rock anchors, and albedo PNG (v1 baseline)
uv run --with numpy --with pillow python3 assets/terrain/prepare_terrain_data.py

# 2. Build the Blender scene, save .blend, export visual + collision GLBs, and render previews
/Applications/Blender.app/Contents/MacOS/Blender --background --python assets/terrain/build_blender_scene.py

# 3. Latest v3 profile-smoothed visual + collision pair & v2/v3 macro hillside albedo refinement (preserves v1)
python3 assets/terrain/prepare_terrain_data_v3.py
python3 assets/terrain/generate_macro_albedo_v2.py --mesh-in assets/terrain/triund_mesh_data_v3.json --out-albedo assets/terrain/triund_terrain_albedo_v3.png --out-stats assets/terrain/triund_terrain_albedo_v3.stats.json
/Applications/Blender.app/Contents/MacOS/Blender --background --python assets/terrain/build_blender_scene.py -- --variant v3

# 4. Optional full-slice visual verification render combining backdrop v2, terrain v3, trees v2, shrubs, steps & hiker v5
/Applications/Blender.app/Contents/MacOS/Blender --background --python assets/terrain/render_full_slice_check.py
```

## Textures & Licenses

- [triund_terrain_albedo.png](triund_terrain_albedo.png) (`2048 × 2048`, sRGB): Procedurally synthesized in `prepare_terrain_data.py` from trail distance, terrain slope, and deterministic fBm noise. Project-original asset; no third-party textures or paid services were used.
- Trail alignment: OpenStreetMap (`ODbL 1.0`).
- Macro elevation: Copernicus DEM GLO-30 (`Copernicus Data Policy`).

## Engine-Specific Notes (Separate from Asset)

- **Godot 4.6 + Jolt Physics:**
  - `triund_ridge_terrain.glb` and `triund_ridge_collision.glb` are exported in glTF `+Y` up metres (`1.0` unit = `1.0 m`).
  - `triund_ridge_terrain.glb` embeds `triund_terrain_albedo.png` in `Mat_Triund_Terrain` (`Roughness = 0.92`, `Specular = 0.25`). Because Blender's procedural `ShaderNodeTexNoise` bump does not export to glTF, add a subtle engine detail normal/roughness map in a Godot `StandardMaterial3D` override if close-up micro-texture is desired.
  - Hide `ScaleRef_Hiker_175cm` in runtime scenes and toggle `Triund_Trail_Centerline` as a debug/navigation guide.
  - Generate Jolt static trimesh collision from `triund_ridge_collision.glb` (`Triund_Terrain` + `Triund_Rock_01`..`08` only).
- **Unreal Engine:**
  - Import the glTF in Unreal with standard `+Z` up conversion and `100×` scale (`1 m = 100 uu`).
  - Re-author detail micro-normal/roughness in an Unreal Landscape/StaticMesh Material using the embedded `triund_terrain_albedo` texture.
