"""Copy the canonical hiker export into the Godot project."""
from pathlib import Path
import shutil

runtime = Path(__file__).resolve().parent
source = runtime.parent / "assets" / "characters" / "hiker_character_v5_incline_gait.glb"
destination = runtime / "characters" / "hiker_character.glb"
destination.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(source, destination)
print(f"Copied {destination}")
