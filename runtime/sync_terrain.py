"""Copy the canonical Blender exports into the Godot project."""
from pathlib import Path
import shutil
import json
from build_trail_distance import build

runtime = Path(__file__).resolve().parent
source = runtime.parent / "assets" / "terrain"
destination = runtime / "terrain"
names = ("triund_ridge_terrain_v2.glb", "triund_ridge_collision.glb",
         "detail_soil_rock_normal.png", "detail_soil_rock_roughness.png")
for name in names:
    if not (source / name).is_file():
        raise FileNotFoundError(source / name)
destination.mkdir(parents=True, exist_ok=True)
for name in names:
    shutil.copy2(source / name, destination / ("triund_ridge_terrain.glb" if name == "triund_ridge_terrain_v2.glb" else name))
    print(f"Copied {name}")

for name in ("triund_shrub.glb", "triund_grass_tuft.glb", "triund_ridge_trees.glb"):
    vegetation = runtime.parent / "assets" / "vegetation" / name
    if vegetation.is_file():
        shutil.copy2(vegetation, destination / name)
        print(f"Copied {name}")

rock = runtime.parent / "assets" / "rocks" / "triund_slate_rocks.glb"
if rock.is_file():
    shutil.copy2(rock, destination / rock.name)
    print(f"Copied {rock.name}")

steps = runtime.parent / "assets" / "rocks" / "triund_trail_steps.glb"
if steps.is_file():
    shutil.copy2(steps, destination / steps.name)
    print(f"Copied {steps.name}")

backdrop = runtime.parent / "assets" / "backdrop" / "triund_dhauladhar_backdrop_v2.glb"
if backdrop.is_file():
    shutil.copy2(backdrop, destination / backdrop.name)
    print(f"Copied {backdrop.name}")

surface_dir = runtime.parent / "assets" / "surfaces"
if surface_dir.is_dir():
    (destination / "surfaces").mkdir(exist_ok=True)
    for surface in ("soil", "turf", "slate"):
        for channel in ("albedo", "normal", "roughness"):
            name = f"{surface}_{channel}.png"
            shutil.copy2(surface_dir / name, destination / "surfaces" / name)

data = json.loads((source / "triund_mesh_data.json").read_text())
points = [[p["x"], -p["y"]] for p in data["centerline"]]
(destination / "trail_points.json").write_text(json.dumps(points))

build(source / "triund_mesh_data.json", destination / "trail_distance.png")
