"""Render a 5-second (120 frames @ 24 fps) non-mutating animated walkthrough of the latest Triund slice.

Showcases all current Antigravity deliverables together:
- backdrop v2 (sealed horizon + Dhauladhar snow peaks)
- terrain v3 (soft switchback bank, v3 macro albedo, boulders)
- ridge trees v2 (Abies pindrow fir, Kharsu oak, blooming Rhododendron)
- ground cover (Cotoneaster shrubs, Poa alpina grass tufts, embedded trail steps & edge curbs)
- hiker v5 (walking uphill along the v3 trail centerline in phase-matched Walk_Uphill_Loop)

Outputs:
- assets/terrain/triund_v3_demo.mp4 (H264 MP4, 1024x576, 24 fps)
- assets/terrain/triund_v3_demo_storyboard.png (2x2 keyframe grid from frames 0, 40, 80, 119)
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
OUT_MP4 = ROOT / "assets" / "terrain" / "triund_v3_demo.mp4"
OUT_STORYBOARD = ROOT / "assets" / "terrain" / "triund_v3_demo_storyboard.png"

FPS = 24
N_FRAMES = 120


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


def sample_centerline_at_s(centerline: list, s_query: float) -> tuple[float, float, float, float]:
    """Return interpolated (x, y, z, yaw_rad) along trail centerline at arc length s_query."""
    s_clamped = min(max(s_query, centerline[0]["s"]), centerline[-1]["s"])
    for a, b in zip(centerline, centerline[1:]):
        if a["s"] <= s_clamped <= b["s"]:
            ds = max(b["s"] - a["s"], 1e-6)
            u = (s_clamped - a["s"]) / ds
            x = a["x"] + u * (b["x"] - a["x"])
            y = a["y"] + u * (b["y"] - a["y"])
            z = a["z"] + u * (b["z"] - a["z"])
            yaw = math.atan2(b["y"] - a["y"], b["x"] - a["x"])
            return x, y, z, yaw
    last = centerline[-1]
    return last["x"], last["y"], last["z"], 0.0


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

    inst_coll = bpy.data.collections.new("DemoScene")
    bpy.context.scene.collection.children.link(inst_coll)

    # 1. Backdrop v2 + Terrain v3
    import_glb(ROOT / "assets" / "backdrop" / "triund_dhauladhar_backdrop_v2.glb")
    terr_objs = import_glb(ROOT / "assets" / "terrain" / "triund_ridge_terrain_v3.glb")
    for o in terr_objs:
        if o.name.startswith("ScaleRef_Hiker") or o.name.startswith("Triund_Trail_Centerline"):
            o.hide_render = True
            o.hide_viewport = True

    # 2. Prop libraries
    tree_protos = [o for o in import_glb(ROOT / "assets" / "vegetation" / "triund_ridge_trees_v2.glb") if o.type == "MESH"]
    shrub_protos = [o for o in import_glb(ROOT / "assets" / "vegetation" / "triund_shrub.glb") if o.type == "MESH"]
    grass_protos = [o for o in import_glb(ROOT / "assets" / "vegetation" / "triund_grass_tuft.glb") if o.type == "MESH"]
    step_protos = [o for o in import_glb(ROOT / "assets" / "rocks" / "triund_trail_steps.glb") if o.type == "MESH"]
    prop_protos = [o for o in import_glb(ROOT / "assets" / "props" / "triund_trail_props.glb") if o.type == "MESH"]
    for o in tree_protos + shrub_protos + grass_protos + step_protos + prop_protos:
        o.location = (0.0, 0.0, -500.0)
        o.hide_render = True

    # 14 sparse trees on lower/mid flanks (Z < 22 m, dist >= 6 m) + a Fir framing left foreground flank
    rng = random.Random(2027)
    fir_loc_z = sample_grid_z(grid, -14.5, 9.0)
    instance_mesh_at(tree_protos[0], (-14.5, 9.0, fir_loc_z - 0.15), 0.8, 1.02, inst_coll)
    oak_loc_z = sample_grid_z(grid, 14.0, 6.5)
    instance_mesh_at(tree_protos[1], (14.0, 6.5, oak_loc_z - 0.15), 1.9, 0.96, inst_coll)
    rhodo_loc_z = sample_grid_z(grid, -11.0, -6.0)
    instance_mesh_at(tree_protos[3], (-11.0, -6.0, rhodo_loc_z - 0.15), 2.4, 1.0, inst_coll)

    placed = [(-14.5, 9.0), (14.0, 6.5), (-11.0, -6.0)]
    for _ in range(300):
        if len(placed) >= 14:
            break
        px, py = rng.uniform(-32.0, 125.0), rng.uniform(-115.0, 45.0)
        pz = sample_grid_z(grid, px, py)
        if pz >= 22.0:
            continue
        dist = min_dist_to_trail(centerline, px, py)
        if dist < 6.0 or dist > 38.0 or any(math.hypot(px - qx, py - qy) < 10.0 for qx, qy in placed):
            continue
        proto = tree_protos[0] if (dist >= 10.5 and rng.random() < 0.35) else rng.choice(tree_protos[1:])
        instance_mesh_at(proto, (px, py, pz - 0.15), rng.uniform(0.0, math.tau), rng.uniform(0.90, 1.12), inst_coll)
        placed.append((px, py))

    # Grass tufts & Cotoneaster shrubs flanking the trail bench and slopes
    for _ in range(180):
        s_q = rng.uniform(0.0, 65.0)
        tx, ty, _, tyaw = sample_centerline_at_s(centerline, s_q)
        side = rng.choice([-1.0, 1.0]) * rng.uniform(1.3, 14.0)
        gx = tx - math.sin(tyaw) * side
        gy = ty + math.cos(tyaw) * side
        if min_dist_to_trail(centerline, gx, gy) < 1.25:
            continue
        gz = sample_grid_z(grid, gx, gy)
        if rng.random() < 0.78:
            instance_mesh_at(rng.choice(grass_protos), (gx, gy, gz - 0.02), rng.uniform(0.0, math.tau), rng.uniform(0.85, 1.25), inst_coll)
        else:
            instance_mesh_at(rng.choice(shrub_protos), (gx, gy, gz - 0.02), rng.uniform(0.0, math.tau), rng.uniform(0.85, 1.20), inst_coll)

    # Embedded trail steps & edge curbs along lower/mid bench
    slab = next(o for o in step_protos if "Slab_01" in o.name)
    outcrop = next(o for o in step_protos if "SteppedOutcrop_02" in o.name)
    curb = next(o for o in step_protos if "Curb_03" in o.name)
    for s_step, st_mesh in [(2.8, slab), (6.5, slab), (10.5, outcrop), (18.0, slab), (24.0, outcrop)]:
        sx, sy, _, syaw = sample_centerline_at_s(centerline, s_step)
        sz = sample_grid_z(grid, sx, sy)
        instance_mesh_at(st_mesh, (sx, sy, sz - 0.03), syaw + math.pi * 0.5, 1.0, inst_coll)
    for s_curb in (1.8, 4.8, 8.2, 16.0, 21.0, 26.5):
        cx, cy, _, cyaw = sample_centerline_at_s(centerline, s_curb)
        ox = cx - math.sin(cyaw) * 0.75
        oy = cy + math.cos(cyaw) * 0.75
        cz = sample_grid_z(grid, ox, oy)
        instance_mesh_at(curb, (ox, oy, cz - 0.03), cyaw, 1.0, inst_coll)

    # Authentic Triund trail landmarks, dry-stone retaining walls, cairn, signpost & fallen log
    wall_straight = next(o for o in prop_protos if "RetainingWall_01" in o.name)
    wall_curved = next(o for o in prop_protos if "RetainingWall_Curved_02" in o.name)
    cairn = next(o for o in prop_protos if "SlateCairn_01" in o.name)
    signpost = next(o for o in prop_protos if "TrailSignpost_01" in o.name)
    fallen_log = next(o for o in prop_protos if "FallenLog_01" in o.name)

    # Curved dry-stone danga wall stabilizing the switchback apex at s ~ 12.8 m
    wx, wy, _, wyaw = sample_centerline_at_s(centerline, 12.8)
    wx_out, wy_out = wx - math.sin(wyaw) * 1.15, wy + math.cos(wyaw) * 1.15
    instance_mesh_at(wall_curved, (wx_out, wy_out, sample_grid_z(grid, wx_out, wy_out) - 0.05), wyaw + math.pi, 1.0, inst_coll)

    # Straight dry-stone retaining wall along upper traverse outer bank (s ~ 18.2 m)
    w2x, w2y, _, w2yaw = sample_centerline_at_s(centerline, 18.2)
    w2x_out, w2y_out = w2x - math.sin(w2yaw) * 1.25, w2y + math.cos(w2yaw) * 1.25
    instance_mesh_at(wall_straight, (w2x_out, w2y_out, sample_grid_z(grid, w2x_out, w2y_out) - 0.06), w2yaw, 1.0, inst_coll)

    # HPFD directional signpost at switchback bend entry (s ~ 9.5 m) pointing right along turn
    sx, sy, _, syaw = sample_centerline_at_s(centerline, 9.5)
    sx_l, sy_l = sx - math.sin(syaw) * 1.45, sy + math.cos(syaw) * 1.45
    instance_mesh_at(signpost, (sx_l, sy_l, sample_grid_z(grid, sx_l, sy_l) - 0.02), -0.35, 1.0, inst_coll)

    # Slate route cairn perched on the hairpin crest shoulder (s ~ 14.5 m)
    kx, ky, _, kyaw = sample_centerline_at_s(centerline, 14.5)
    kx_s, ky_s = kx - math.sin(kyaw) * 1.55, ky + math.cos(kyaw) * 1.55
    instance_mesh_at(cairn, (kx_s, ky_s, sample_grid_z(grid, kx_s, ky_s) - 0.03), 0.4, 1.0, inst_coll)

    # Weathered fallen deadfall log settled obliquely onto right trail shoulder at s ~ 6.2 m
    lx, ly, _, lyaw = sample_centerline_at_s(centerline, 6.2)
    lx_r, ly_r = lx + math.sin(lyaw) * 1.10, ly - math.cos(lyaw) * 1.10
    instance_mesh_at(fallen_log, (lx_r, ly_r, sample_grid_z(grid, lx_r, ly_r) - 0.05), 0.45, 1.0, inst_coll)

    # 3. Hiker walking along v3 trail centerline in repeating Walk_Uphill_Loop
    hiker_objs = import_glb(ROOT / "assets" / "characters" / "hiker_character_v5_fatigued_gait.glb")
    rig = next(o for o in hiker_objs if o.type == "ARMATURE")
    hiker_root = rig
    while hiker_root.parent is not None:
        hiker_root = hiker_root.parent

    walk_act = bpy.data.actions["Walk_Uphill_Loop"]
    rig.animation_data_clear()
    rig.animation_data_create()
    track = rig.animation_data.nla_tracks.new()
    strip = track.strips.new("WalkUphill", 0, walk_act)
    strip.repeat = 4.0

    # glTF imports Armature with QUATERNION rotation_mode; switch to XYZ so Euler Z keyframes evaluate!
    hiker_root.rotation_mode = "XYZ"

    # Keyframe hiker root walking at nominal 0.8021 m/s along centerline (s = 0 -> 4.0 m)
    for f in range(N_FRAMES + 1):
        s_pos = (f / float(FPS)) * 0.8021
        hx, hy, _, hyaw = sample_centerline_at_s(centerline, s_pos)
        hz = sample_grid_z(grid, hx, hy)
        hiker_root.location = (hx, hy, hz)
        # At identity rotation (0,0,0), Rig faces -Y; rotating by (hyaw + pi/2) around Z aligns -Y to trail heading
        hiker_root.rotation_euler = (0.0, 0.0, hyaw + math.pi * 0.5)
        hiker_root.keyframe_insert(data_path="location", frame=f)
        hiker_root.keyframe_insert(data_path="rotation_euler", frame=f)

    # 4. Lighting, sky & dynamic 5s camera trajectory
    sun_data = bpy.data.lights.new("Demo_Sun", type="SUN")
    sun_data.energy = 3.2
    sun = bpy.data.objects.new("Demo_Sun", sun_data)
    sun.rotation_euler = (math.radians(52.0), math.radians(16.0), math.radians(-36.0))
    inst_coll.objects.link(sun)

    world = bpy.data.worlds.new("Demo_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.29, 0.48, 0.75, 1.0)
    bg.inputs["Strength"].default_value = 0.88

    cam_data = bpy.data.cameras.new("Demo_Cam")
    cam_data.lens = 25.0
    cam_data.clip_end = 45000.0
    cam = bpy.data.objects.new("Demo_Cam", cam_data)
    inst_coll.objects.link(cam)
    scene = bpy.context.scene
    scene.camera = cam

    for f in range(N_FRAMES + 1):
        u = f / float(N_FRAMES)
        # Smooth cubic ease for crane & skyline reveal in second half
        u_crane = max(0.0, (u - 0.35) / 0.65)
        u_s = u_crane * u_crane * (3.0 - 2.0 * u_crane)

        s_pos = (f / float(FPS)) * 0.8021
        hx, hy, _, _ = sample_centerline_at_s(centerline, s_pos)
        hz = sample_grid_z(grid, hx, hy)

        eye = Vector((
            hx - 0.8 + 4.2 * u_s,
            hy - 4.0 - 1.4 * u_s,
            hz + 2.0 + 2.2 * u_s,
        ))
        tgt = Vector((
            hx + 0.1 - 0.6 * u_s,
            hy + 3.2 + 1.8 * u_s,
            hz + 1.05 + 0.25 * u_s,
        ))
        cam.location = eye
        cam.rotation_euler = (tgt - eye).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert(data_path="location", frame=f)
        cam.keyframe_insert(data_path="rotation_euler", frame=f)

    valid_engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    for candidate in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        if candidate in valid_engines:
            scene.render.engine = candidate
            break
    scene.render.fps = FPS
    scene.frame_start = 0
    scene.frame_end = N_FRAMES - 1
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 576
    scene.render.resolution_percentage = 100

    # Render MP4 walkthrough (Blender 5.2+ uses media_type="VIDEO" -> FFMPEG)
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "VIDEO"
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "MEDIUM"
    scene.render.filepath = str(OUT_MP4)
    bpy.ops.render.render(animation=True)

    # Also render 4 crisp keyframe stills into a 2x2 storyboard PNG
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"
    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    key_frames = (0, 40, 80, 119)
    grid_arr = np.zeros((540 * 2, 960 * 2, 4), dtype=np.float32)
    for idx, kf in enumerate(key_frames):
        scene.frame_set(kf)
        tp = ROOT / "assets" / "terrain" / f"_tmp_demo_{kf}.png"
        scene.render.filepath = str(tp)
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(str(tp))
        arr = np.array(im.pixels[:], dtype=np.float32).reshape(540, 960, 4)
        row = 1 - (idx // 2)
        col = idx % 2
        grid_arr[row * 540 : (row + 1) * 540, col * 960 : (col + 1) * 960, :] = arr
        bpy.data.images.remove(im)
        tp.unlink(missing_ok=True)

    out_sb = bpy.data.images.new("DemoStoryboard", width=960 * 2, height=540 * 2, alpha=False)
    out_sb.pixels.foreach_set(grid_arr.ravel())
    out_sb.filepath_raw = str(OUT_STORYBOARD)
    out_sb.file_format = "PNG"
    out_sb.save()
    bpy.data.images.remove(out_sb)
    print(f"Rendered 5s MP4 demo ({OUT_MP4}) + storyboard ({OUT_STORYBOARD})")


if __name__ == "__main__":
    main()
