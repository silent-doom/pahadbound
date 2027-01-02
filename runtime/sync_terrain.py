"""Copy the latest canonical Blender exports into the Godot project."""
from pathlib import Path
import shutil
import json
from build_trail_distance import build

runtime = Path(__file__).resolve().parent
source = runtime.parent / "assets" / "terrain"
destination = runtime / "terrain"
mapping = {
    "triund_ridge_terrain_v7.glb": "triund_ridge_terrain.glb",
    "triund_ridge_collision_v3.glb": "triund_ridge_collision.glb",
    "detail_soil_rock_normal.png": "detail_soil_rock_normal.png",
    "detail_soil_rock_roughness.png": "detail_soil_rock_roughness.png",
}
for src_name in mapping:
    if not (source / src_name).is_file():
        raise FileNotFoundError(source / src_name)
destination.mkdir(parents=True, exist_ok=True)
for src_name, dst_name in mapping.items():
    shutil.copy2(source / src_name, destination / dst_name)
    print(f"Copied {src_name} -> {dst_name}")

for src_rel, dst_name in [
    ("assets/vegetation/triund_shrub.glb", "triund_shrub.glb"),
    ("assets/vegetation/triund_shrub_v2.glb", "triund_shrub_v2.glb"),
    ("assets/vegetation/triund_shrub_v3.glb", "triund_shrub_v3.glb"),
    ("assets/vegetation/triund_grass_tuft.glb", "triund_grass_tuft.glb"),
    ("assets/vegetation/triund_meadow_tufts_v2.glb", "triund_meadow_tufts_v2.glb"),
    ("assets/vegetation/triund_ridge_trees_v3.glb", "triund_ridge_trees_v3.glb"),
    ("assets/rocks/triund_slate_rocks_v2.glb", "triund_slate_rocks_v2.glb"),
    ("assets/rocks/triund_slate_outcrops_v3.glb", "triund_slate_outcrops_v3.glb"),
    ("assets/rocks/triund_trail_steps_v2.glb", "triund_trail_steps_v2.glb"),
    ("assets/props/triund_trail_props_v2.glb", "triund_trail_props_v2.glb"),
    ("assets/backdrop/triund_dhauladhar_backdrop_v4.glb", "triund_dhauladhar_backdrop_v4.glb"),
]:
    src = runtime.parent / src_rel
    if src.is_file():
        shutil.copy2(src, destination / dst_name)
        print(f"Copied {src.name} -> {dst_name}")

surface_dir = runtime.parent / "assets" / "surfaces"
if surface_dir.is_dir():
    (destination / "surfaces").mkdir(exist_ok=True)
    for surface in ("soil", "turf", "slate"):
        for channel in ("albedo", "normal", "roughness"):
            name = f"{surface}_{channel}.png"
            shutil.copy2(surface_dir / name, destination / "surfaces" / name)

for channel in ("albedo", "normal", "roughness"):
    name = f"turf_v3_{channel}.png"
    shutil.copy2(surface_dir / name, destination / "surfaces" / name)

for channel in ("albedo", "normal", "roughness"):
    name = f"soil_v2_{channel}.png"
    shutil.copy2(surface_dir / name, destination / "surfaces" / name)

mesh_data_path = source / "triund_mesh_data_v3.json"
data = json.loads(mesh_data_path.read_text())
points = [[p["x"], -p["y"]] for p in data["centerline"]]
(destination / "trail_points.json").write_text(json.dumps(points))

build(mesh_data_path, destination / "trail_distance.png")
