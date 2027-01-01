"""Render a non-mutating visual verification frame combining the latest Antigravity assets.

Imports (read-only) for Blender inspection ONLY:
- assets/backdrop/triund_dhauladhar_backdrop_v2.glb
- assets/terrain/triund_ridge_terrain_v3.glb
- assets/vegetation/triund_ridge_trees_v2.glb (4 variants placed sparsely on lower/mid flanks)
- assets/vegetation/triund_shrub.glb (representative trailside tufts)
- assets/rocks/triund_trail_steps.glb (representative embedded step + curb on steep bend)
- assets/characters/hiker_character_v5_fatigued_gait.glb (placed at trail start standing upright)

Outputs ONLY:
- assets/terrain/triund_full_slice_v3_preview.png (split chase view + elevated switchback overview)
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path

import bpy
from mathutils import Vector
import numpy as np


ROOT = Path(__file__).resolve().parents[2]
TERRAIN_JSON = ROOT / "assets" / "terrain" / "triund_mesh_data_v3.json"
OUT_PNG = ROOT / "assets" / "terrain" / "triund_full_slice_v3_preview.png"


def clear_scene() -> None:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)


def import_glb(path: Path) -> list[bpy.types.Object]:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    return [o for o in bpy.data.objects if o not in before]


def sample_grid_z(grid: dict, x: float, y: float) -> float:
    nx, ny = int(grid["nx"]), int(grid["ny"])
    xmin, ymin, sp = float(grid["x_min"]), float(grid["y_min"]), float(grid["spacing_m"])
    z = grid["z"]
    fx = min(max((x - xmin) / sp, 0.0), nx - 1.0001)
    fy = min(max((y - ymin) / sp, 0.0), ny - 1.0001)
    ix, iy = int(math.floor(fx)), int(math.floor(fy))
    dx, dy = fx - ix, fy - iy
    return (
        (1.0 - dy) * (1.0 - dx) * z[iy][ix]
        + (1.0 - dy) * dx * z[iy][ix + 1]
        + dy * (1.0 - dx) * z[iy + 1][ix]
        + dy * dx * z[iy + 1][ix + 1]
    )


def min_dist_to_trail(centerline: list, x: float, y: float) -> float:
    best = 1e9
    for a, b in zip(centerline, centerline[1:]):
        vx, vy = b["x"] - a["x"], b["y"] - a["y"]
        l2 = vx * vx + vy * vy + 1e-9
        t = min(max(((x - a["x"]) * vx + (y - a["y"]) * vy) / l2, 0.0), 1.0)
        d = math.hypot(x - (a["x"] + t * vx), y - (a["y"] + t * vy))
        if d < best:
            best = d
    return best


def instance_mesh_at(mesh_obj: bpy.types.Object, loc: tuple[float, float, float], rot_z: float, scale: float, coll) -> None:
    inst = bpy.data.objects.new(f"Inst_{mesh_obj.name}", mesh_obj.data)
    inst.location = loc
    inst.rotation_euler = (0.0, 0.0, rot_z)
    inst.scale = (scale, scale, scale)
    coll.objects.link(inst)


def main() -> None:
    clear_scene()
    data = json.loads(TERRAIN_JSON.read_text(encoding="utf-8"))
    grid = data["grid"]
    centerline = data["centerline"]

    inst_coll = bpy.data.collections.new("VerificationInstances")
    bpy.context.scene.collection.children.link(inst_coll)

    # 1. Import backdrop v2 & terrain v3 cleanly at world origin
    import_glb(ROOT / "assets" / "backdrop" / "triund_dhauladhar_backdrop_v2.glb")
    terr_objs = import_glb(ROOT / "assets" / "terrain" / "triund_ridge_terrain_v3.glb")
    for o in terr_objs:
        if o.name.startswith("ScaleRef_Hiker") or o.name.startswith("Triund_Trail_Centerline"):
            o.hide_render = True
            o.hide_viewport = True

    # 2. Import prop libraries and hide originals underground
    tree_protos = [o for o in import_glb(ROOT / "assets" / "vegetation" / "triund_ridge_trees_v2.glb") if o.type == "MESH"]
    shrub_protos = [o for o in import_glb(ROOT / "assets" / "vegetation" / "triund_shrub.glb") if o.type == "MESH"]
    step_protos = [o for o in import_glb(ROOT / "assets" / "rocks" / "triund_trail_steps.glb") if o.type == "MESH"]
    prop_protos = [o for o in import_glb(ROOT / "assets" / "props" / "triund_trail_props.glb") if o.type == "MESH"]
    for o in tree_protos + shrub_protos + step_protos + prop_protos:
        o.location = (0.0, 0.0, -500.0)
        o.hide_render = True

    # Scatter 12 sparse trees strictly respecting research/treeline.md placement rules (Z < 22 m, dist >= 6 m)
    rng = random.Random(2027)
    placed_trees = []
    for _ in range(250):
        if len(placed_trees) >= 12:
            break
        px = rng.uniform(-32.0, 125.0)
        py = rng.uniform(-115.0, 45.0)
        pz = sample_grid_z(grid, px, py)
        if pz >= 22.0:
            continue
        dist = min_dist_to_trail(centerline, px, py)
        if dist < 6.0 or dist > 38.0:
            continue
        if any(math.hypot(px - qx, py - qy) < 10.0 for qx, qy in placed_trees):
            continue
        proto = tree_protos[0] if (dist >= 10.5 and rng.random() < 0.35) else rng.choice(tree_protos[1:])
        instance_mesh_at(proto, (px, py, pz - 0.15), rng.uniform(0.0, math.tau), rng.uniform(0.90, 1.12), inst_coll)
        placed_trees.append((px, py))

    # Add a few representative trailside shrubs & trail steps ahead of start
    for sx, sy in [(-3.0, 4.5), (3.5, 2.0), (-6.0, 10.0), (7.5, -2.5), (-8.5, -14.0), (11.0, -18.0)]:
        sz = sample_grid_z(grid, sx, sy)
        instance_mesh_at(rng.choice(shrub_protos), (sx, sy, sz - 0.02), rng.uniform(0.0, math.tau), rng.uniform(0.85, 1.15), inst_coll)

    slab = next(o for o in step_protos if "Slab_01" in o.name)
    curb = next(o for o in step_protos if "Curb_03" in o.name)
    for pt in (centerline[3], centerline[5], centerline[9], centerline[11]):
        tz = sample_grid_z(grid, pt["x"], pt["y"])
        instance_mesh_at(slab, (pt["x"], pt["y"], tz - 0.03), rng.uniform(-0.3, 0.3), 1.0, inst_coll)
    for pt in (centerline[4], centerline[8], centerline[12]):
        tz = sample_grid_z(grid, pt["x"] - 0.7, pt["y"])
        instance_mesh_at(curb, (pt["x"] - 0.7, pt["y"], tz - 0.03), 1.5, 1.0, inst_coll)

    wall_curved = next(o for o in prop_protos if "RetainingWall_Curved_02" in o.name)
    signpost = next(o for o in prop_protos if "TrailSignpost_01" in o.name)
    cairn = next(o for o in prop_protos if "SlateCairn_01" in o.name)
    fallen_log = next(o for o in prop_protos if "FallenLog_01" in o.name)
    instance_mesh_at(signpost, (-2.8, 9.2, sample_grid_z(grid, -2.8, 9.2) - 0.02), -0.35, 1.0, inst_coll)
    instance_mesh_at(wall_curved, (-1.2, 13.4, sample_grid_z(grid, -1.2, 13.4) - 0.05), math.pi, 1.0, inst_coll)
    instance_mesh_at(cairn, (1.4, 13.2, sample_grid_z(grid, 1.4, 13.2) - 0.03), 0.4, 1.0, inst_coll)
    instance_mesh_at(fallen_log, (0.7, 5.9, sample_grid_z(grid, 0.7, 5.9) - 0.05), 0.45, 1.0, inst_coll)

    # 3. Import hiker v5 upright at (0, 0, 0) in Idle_Loop facing +Y uphill
    hiker_objs = import_glb(ROOT / "assets" / "characters" / "hiker_character_v5_fatigued_gait.glb")
    for o in hiker_objs:
        if o.type == "ARMATURE" and o.animation_data and "Idle_Loop" in bpy.data.actions:
            o.animation_data.action = bpy.data.actions["Idle_Loop"]
        if o.parent is None:
            o.rotation_mode = "XYZ"
            o.rotation_euler = (0.0, 0.0, math.pi)

    # 4. Match Godot sky + directional sun & render 2-panel verification PNG
    sun_data = bpy.data.lights.new("Verify_Sun", type="SUN")
    sun_data.energy = 3.2
    sun = bpy.data.objects.new("Verify_Sun", sun_data)
    sun.rotation_euler = (math.radians(55.0), math.radians(15.0), math.radians(-35.0))
    inst_coll.objects.link(sun)

    world = bpy.data.worlds.new("Verify_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.29, 0.48, 0.75, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    cam_data = bpy.data.cameras.new("Verify_Cam")
    cam_data.lens = 26.0
    cam_data.clip_end = 45000.0
    cam = bpy.data.objects.new("Verify_Cam", cam_data)
    inst_coll.objects.link(cam)
    scene = bpy.context.scene
    scene.camera = cam

    valid_engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    for candidate in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        if candidate in valid_engines:
            scene.render.engine = candidate
            break
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 440
    scene.render.image_settings.file_format = "PNG"

    # Shot 1 (Top): Third-person trail chase view behind (0,0,0) matching captures/latest.png
    cam.location = Vector((0.0, -5.0, 2.25))
    cam.rotation_euler = (Vector((0.0, 12.0, 0.9)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    t1 = ROOT / "assets" / "terrain" / "_tmp_full_1.png"
    scene.render.filepath = str(t1)
    bpy.ops.render.render(write_still=True)

    # Shot 2 (Bottom): Mid-ridge overview showing smooth v3 switchback, trees v2, and sealed backdrop v2
    cam.location = Vector((-18.0, -58.0, 38.0))
    cam.rotation_euler = (Vector((55.0, -15.0, 22.0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    t2 = ROOT / "assets" / "terrain" / "_tmp_full_2.png"
    scene.render.filepath = str(t2)
    bpy.ops.render.render(write_still=True)

    im1 = bpy.data.images.load(str(t1))
    im2 = bpy.data.images.load(str(t2))
    w, h = im1.size[0], im1.size[1]
    arr1 = np.array(im1.pixels[:], dtype=np.float32).reshape(h, w, 4)
    arr2 = np.array(im2.pixels[:], dtype=np.float32).reshape(h, w, 4)
    div = np.ones((4, w, 4), dtype=np.float32) * 0.90
    div[:, :, 3] = 1.0
    combined = np.concatenate([arr2, div, arr1], axis=0)

    out_im = bpy.data.images.new("FullSliceVerify", width=w, height=h * 2 + 4, alpha=True)
    out_im.pixels[:] = combined.ravel().tolist()
    out_im.filepath_raw = str(OUT_PNG)
    out_im.file_format = "PNG"
    out_im.save()

    bpy.data.images.remove(im1)
    bpy.data.images.remove(im2)
    bpy.data.images.remove(out_im)
    t1.unlink(missing_ok=True)
    t2.unlink(missing_ok=True)
    print(f"Rendered full-slice verification preview ({len(placed_trees)} trees) -> {OUT_PNG}")


if __name__ == "__main__":
    main()
