"""Copy the latest canonical hiker and trekking pole exports into the Godot project."""
from pathlib import Path
import shutil

runtime = Path(__file__).resolve().parent
chars = runtime / "characters"
chars.mkdir(parents=True, exist_ok=True)

for src_rel, dst_name in [
    ("assets/characters/hiker_character_v5_fatigued_gait.glb", "hiker_character.glb"),
    ("assets/props/trekking_pole.glb", "trekking_pole.glb"),
]:
    src = runtime.parent / src_rel
    dst = chars / dst_name
    shutil.copy2(src, dst)
    print(f"Copied {src.name} -> {dst}")
