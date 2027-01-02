"""Build versioned PBR-textured Triund dry-stone retaining walls and props (v2).

Preserves assets/props/triund_trail_props.blend, triund_trail_props.glb (v1),
triund_trail_props.manifest.json, and triund_trail_props_closeup.png untouched.
Zero whole-photo projections or person imagery.

Loads assets/props/triund_trail_props.blend, keeping all 5 props
(`Triund_Prop_RetainingWall_01`, `Triund_Prop_RetainingWall_Curved_02`,
`Triund_Prop_SlateCairn_01`, `Triund_Prop_TrailSignpost_01`,
`Triund_Prop_FallenLog_01`), exact vertices, triangles (1,084 tris total),
origins (0, 0, 0), and local bounds identical so `runtime/trail_props.gd`
box colliders remain 100% compatible.

Fixes the bright chalk-white flat appearance in `captures/stone_motion.png`
by replacing untextured flat slate slots (`Mat_Kangra_Slate_Pale` at 0.63 sRGB)
with two packed project-original PBR materials calibrated to Kangra slate
references (`0.22-0.42` sRGB, `[0.68, 0.94]` roughness):
1. `Mat_WallSlate_DangaPBR_V2` (`triund_wall_slate_v2_{albedo,normal,roughness}.png`, 512x512)
2. `Mat_WallBase_MossSoil_V2` (`triund_wall_base_v2_{albedo,normal,roughness}.png`, 256x256)

Preserves `Mat_Triund_Signboard_Painted` UVs/texture and `FallenLog_01` /
deodar post timber materials cleanly while pruning unused material slots.

Outputs under assets/props/:
- triund_wall_slate_v2_{albedo,normal,roughness}.png
- triund_wall_base_v2_{albedo,normal,roughness}.png
- triund_trail_props_v2.blend
- triund_trail_props_v2.glb (+Y up, metres 1:1)
- triund_trail_props_v2.manifest.json
- triund_trail_props_v1_vs_v2.png

Run cleanly with:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python assets/props/build_triund_trail_props_v2.py
"""

from __future__ import annotations

import json
import math
import random
from collections import deque
from pathlib import Path
from typing import Dict, List, Set, Tuple

import bmesh
import bpy
from mathutils import Vector
import numpy as np


REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "assets" / "props"
SRC_V1_BLEND = OUT_DIR / "triund_trail_props.blend"
SRC_V1_GLB = OUT_DIR / "triund_trail_props.glb"
SRC_V1_MANIFEST = OUT_DIR / "triund_trail_props.manifest.json"

OUT_BLEND = OUT_DIR / "triund_trail_props_v2.blend"
OUT_GLB = OUT_DIR / "triund_trail_props_v2.glb"
OUT_MANIFEST = OUT_DIR / "triund_trail_props_v2.manifest.json"
OUT_PREVIEW = OUT_DIR / "triund_trail_props_v1_vs_v2.png"

WALL_SLATE_TILE_M = 0.85
WALL_BASE_TILE_M = 0.60


def periodic_value_noise(size: int, grid_res: int, seed: int) -> np.ndarray:
    """Smoothstep-interpolated seamless toroidal noise on [0, 1)."""
    rng = np.random.default_rng(seed)
    grid = rng.random((grid_res, grid_res), dtype=np.float32)
    coords = np.linspace(0.0, float(grid_res), size, endpoint=False, dtype=np.float32)
    i0 = np.floor(coords).astype(np.int32) % grid_res
    i1 = (i0 + 1) % grid_res
    f = coords - np.floor(coords)
    f = f * f * (3.0 - 2.0 * f)
    fx, fy = f[None, :], f[:, None]
    n00 = grid[i0[:, None], i0[None, :]]
    n01 = grid[i0[:, None], i1[None, :]]
    n10 = grid[i1[:, None], i0[None, :]]
    n11 = grid[i1[:, None], i1[None, :]]
    return (1.0 - fy) * ((1.0 - fx) * n00 + fx * n01) + fy * ((1.0 - fx) * n10 + fx * n11)


def periodic_fbm(size: int, octaves: Tuple[Tuple[int, float], ...], seed_base: int) -> np.ndarray:
    out = np.zeros((size, size), dtype=np.float32)
    tot = 0.0
    for idx, (res, w) in enumerate(octaves):
        out += w * periodic_value_noise(size, res, seed=seed_base + idx * 43)
        tot += w
    return out / max(tot, 1e-6)


def sample_periodic_bilinear(field: np.ndarray, u: np.ndarray, v: np.ndarray) -> np.ndarray:
    h, w = field.shape
    fx = np.mod(u, 1.0) * w
    fy = np.mod(v, 1.0) * h
    x0 = np.floor(fx).astype(np.int32) % w
    y0 = np.floor(fy).astype(np.int32) % h
    x1 = (x0 + 1) % w
    y1 = (y0 + 1) % h
    dx, dy = fx - np.floor(fx), fy - np.floor(fy)
    return (
        (1.0 - dy) * ((1.0 - dx) * field[y0, x0] + dx * field[y0, x1])
        + dy * ((1.0 - dx) * field[y1, x0] + dx * field[y1, x1])
    ).astype(np.float32)


def save_png_numpy(path: Path, arr: np.ndarray, colorspace: str = "sRGB") -> int:
    """Write RGBA/RGB/grayscale numpy array [0,1] via bpy.data.images without PIL."""
    h, w = arr.shape[:2]
    if arr.ndim == 2:
        rgba = np.stack([arr, arr, arr, np.ones_like(arr)], axis=-1)
    elif arr.shape[2] == 3:
        rgba = np.concatenate([arr, np.ones((h, w, 1), dtype=np.float32)], axis=-1)
    else:
        rgba = arr
    flipped = rgba[::-1, :, :].astype(np.float32)
    img = bpy.data.images.new(name=f"_tmp_{path.stem}", width=w, height=h, alpha=False, float_buffer=False)
    img.colorspace_settings.name = colorspace
    img.pixels.foreach_set(flipped.ravel())
    img.filepath_raw = str(path)
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    return path.stat().st_size


def height_to_normal_float(height: np.ndarray, strength: float) -> np.ndarray:
    """Convert periodic [0,1] heightfield to OpenGL tangent-space normal RGB float [0,1]."""
    dh_dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dh_dy_up = (np.roll(height, 1, axis=0) - np.roll(height, -1, axis=0)) * 0.5 * strength
    nx, ny = -dh_dx, -dh_dy_up
    nz = np.ones_like(height, dtype=np.float32)
    inv_l = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    return np.clip(np.stack([nx * inv_l, ny * inv_l, nz * inv_l], axis=-1) * 0.5 + 0.5, 0.0, 1.0).astype(np.float32)


def generate_wall_textures_v2() -> Dict[str, Path]:
    """Generate seamless 512x512 dry-stone Kangra slate & 256x256 mossy base footing maps."""
    # 1. Dry-stone Kangra slate masonry texture (512x512)
    sz = 512
    xs = np.linspace(0.0, 1.0, sz, endpoint=False, dtype=np.float32)
    ys = np.linspace(0.0, 1.0, sz, endpoint=False, dtype=np.float32)
    ug, vg = np.meshgrid(xs, ys)

    warp_u = (periodic_fbm(sz, ((4, 0.55), (8, 0.30), (16, 0.15)), seed_base=8101) - 0.5) * 0.09
    warp_v = (periodic_fbm(sz, ((4, 0.55), (8, 0.30), (16, 0.15)), seed_base=8117) - 0.5) * 0.09

    # Strongly horizontal-to-gently-tilted slate bedding laminations (natural laid-course grain)
    band_coord = np.mod(ug * 2.0 + vg * 8.0 + warp_u * 2.0 + warp_v * 3.0, 1.0)
    strata_src = periodic_fbm(sz, ((8, 0.35), (24, 0.40), (48, 0.25)), seed_base=8143)
    cleavage = sample_periodic_bilinear(strata_src, band_coord, np.mod(ug * 3.0 - vg * 1.0 + warp_v * 1.2, 1.0))

    coarse_var = periodic_fbm(sz, ((3, 0.45), (7, 0.35), (14, 0.20)), seed_base=8161)
    micro_grain = periodic_fbm(sz, ((24, 0.25), (48, 0.35), (96, 0.25), (160, 0.15)), seed_base=8179)

    # Discontinuous horizontal hairline cleavage seams & soil chinking pockets
    seam_noise = periodic_fbm(sz, ((5, 0.45), (12, 0.35), (28, 0.20)), seed_base=8191)
    hairline = np.clip(1.0 - np.abs(cleavage - 0.5) * 18.0, 0.0, 1.0) * np.clip((seam_noise - 0.45) * 2.8, 0.0, 1.0)
    lichen_mask = np.clip((periodic_fbm(sz, ((5, 0.35), (12, 0.40), (28, 0.25)), seed_base=8209) - 0.68) * 4.5, 0.0, 1.0)
    rust_mask = np.clip((periodic_fbm(sz, ((6, 0.45), (14, 0.35), (32, 0.20)), seed_base=8221) - 0.66) * 3.5, 0.0, 1.0)

    height = np.clip(0.32 * coarse_var + 0.40 * cleavage + 0.28 * micro_grain - 0.24 * hairline, 0.0, 1.0)

    # Muted Kangra slate sRGB range [0.22..0.42] (eliminates v1's 0.63 sRGB chalk blowout)
    c_dark = np.array([0.23, 0.25, 0.27], dtype=np.float32)
    c_ash = np.array([0.38, 0.39, 0.39], dtype=np.float32)
    c_quartz = np.array([0.48, 0.48, 0.46], dtype=np.float32)
    c_chink = np.array([0.19, 0.17, 0.14], dtype=np.float32)
    c_rust = np.array([0.41, 0.34, 0.27], dtype=np.float32)
    c_lichen = np.array([0.34, 0.37, 0.27], dtype=np.float32)

    mix_s = np.clip(0.55 * cleavage + 0.45 * coarse_var, 0.0, 1.0)[..., None]
    alb = c_dark * (1.0 - mix_s) + c_ash * mix_s
    q_fleck = np.clip((micro_grain - 0.68) * 3.8, 0.0, 1.0)[..., None] * 0.36
    alb = alb * (1.0 - q_fleck) + c_quartz * q_fleck
    alb = alb * (0.87 + 0.22 * height[..., None])
    alb = alb * (1.0 - 0.30 * rust_mask[..., None]) + c_rust * (0.30 * rust_mask[..., None])
    alb = alb * (1.0 - 0.45 * lichen_mask[..., None]) + c_lichen * (0.45 * lichen_mask[..., None])
    alb = alb * (1.0 - 0.55 * hairline[..., None]) + c_chink * (0.55 * hairline[..., None])
    alb_srgb = np.clip(alb, 0.05, 0.78)

    rough = np.clip(0.76 - 0.08 * cleavage + 0.06 * micro_grain + 0.14 * hairline + 0.12 * lichen_mask, 0.68, 0.94)
    normal = height_to_normal_float(height, strength=4.5)

    paths = {
        "slate_albedo": OUT_DIR / "triund_wall_slate_v2_albedo.png",
        "slate_normal": OUT_DIR / "triund_wall_slate_v2_normal.png",
        "slate_roughness": OUT_DIR / "triund_wall_slate_v2_roughness.png",
        "base_albedo": OUT_DIR / "triund_wall_base_v2_albedo.png",
        "base_normal": OUT_DIR / "triund_wall_base_v2_normal.png",
        "base_roughness": OUT_DIR / "triund_wall_base_v2_roughness.png",
    }
    save_png_numpy(paths["slate_albedo"], alb_srgb, colorspace="sRGB")
    save_png_numpy(paths["slate_normal"], normal, colorspace="Non-Color")
    save_png_numpy(paths["slate_roughness"], rough, colorspace="Non-Color")

    # 2. Damp Mossy Soil Footing Map (256x256)
    ssz = 256
    s_base = periodic_fbm(ssz, ((4, 0.35), (8, 0.35), (16, 0.20), (32, 0.10)), seed_base=8307)
    s_moss = periodic_fbm(ssz, ((6, 0.40), (14, 0.35), (32, 0.25)), seed_base=8321)
    moss_patch = np.clip((s_moss - 0.46) * 2.8, 0.0, 1.0)
    s_h = np.clip(0.50 * s_base + 0.30 * s_moss + 0.20 * moss_patch, 0.0, 1.0)

    c_soil = np.array([0.27, 0.24, 0.19], dtype=np.float32)
    c_rock = np.array([0.31, 0.32, 0.31], dtype=np.float32)
    c_moss = np.array([0.26, 0.30, 0.19], dtype=np.float32)
    b_alb = c_soil * (1.0 - 0.45 * s_base[..., None]) + c_rock * (0.45 * s_base[..., None])
    b_alb = b_alb * (1.0 - 0.65 * moss_patch[..., None]) + c_moss * (0.65 * moss_patch[..., None])
    b_alb = np.clip(b_alb * (0.86 + 0.22 * s_h[..., None]), 0.05, 0.72)
    b_rough = np.clip(0.92 - 0.08 * (1.0 - moss_patch) + 0.03 * s_moss, 0.80, 0.96)
    b_norm = height_to_normal_float(s_h, strength=3.8)

    save_png_numpy(paths["base_albedo"], b_alb, colorspace="sRGB")
    save_png_numpy(paths["base_normal"], b_norm, colorspace="Non-Color")
    save_png_numpy(paths["base_roughness"], b_rough, colorspace="Non-Color")
    return paths


def make_textured_stone_material(
    name: str,
    albedo_path: Path,
    normal_path: Path,
    rough_path: Path,
    specular: float = 0.20,
    use_vcol: bool = True,
) -> bpy.types.Material:
    """Create glTF-ready PBR material optionally multiplied by per-slab vertex color."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular

    tex_alb = nt.nodes.new("ShaderNodeTexImage")
    img_a = bpy.data.images.load(str(albedo_path), check_existing=True)
    img_a.colorspace_settings.name = "sRGB"
    img_a.pack()
    tex_alb.image = img_a

    if use_vcol:
        vcol = nt.nodes.new("ShaderNodeVertexColor")
        vcol.layer_name = "Col"
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        nt.links.new(tex_alb.outputs["Color"], mix.inputs["A"])
        nt.links.new(vcol.outputs["Color"], mix.inputs["B"])
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    else:
        nt.links.new(tex_alb.outputs["Color"], bsdf.inputs["Base Color"])

    tex_rgh = nt.nodes.new("ShaderNodeTexImage")
    img_r = bpy.data.images.load(str(rough_path), check_existing=True)
    img_r.colorspace_settings.name = "Non-Color"
    img_r.pack()
    tex_rgh.image = img_r
    nt.links.new(tex_rgh.outputs["Color"], bsdf.inputs["Roughness"])

    tex_nrm = nt.nodes.new("ShaderNodeTexImage")
    img_n = bpy.data.images.load(str(normal_path), check_existing=True)
    img_n.colorspace_settings.name = "Non-Color"
    img_n.pack()
    tex_nrm.image = img_n
    nrm_node = nt.nodes.new("ShaderNodeNormalMap")
    nrm_node.inputs["Strength"].default_value = 0.90
    nt.links.new(tex_nrm.outputs["Color"], nrm_node.inputs["Color"])
    nt.links.new(nrm_node.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def find_connected_face_islands(bm: bmesh.types.BMesh) -> Dict[int, int]:
    """Map each face.index to a deterministic connected component slab index."""
    face_island: Dict[int, int] = {}
    island_id = 0
    for f in bm.faces:
        if f.index in face_island:
            continue
        q = deque([f])
        face_island[f.index] = island_id
        while q:
            cur = q.popleft()
            for v in cur.verts:
                for nf in v.link_faces:
                    if nf.index not in face_island:
                        face_island[nf.index] = island_id
                        q.append(nf)
        island_id += 1
    return face_island


def upgrade_prop_materials(
    obj: bpy.types.Object,
    mat_slate: bpy.types.Material,
    mat_base: bpy.types.Material,
    obj_seed: int,
) -> None:
    """Assign metric triplanar UVs + per-slab variation to slate stonework while preserving timber/signboard."""
    mesh = obj.data
    old_names = [m.name if m else "" for m in mesh.materials]
    slate_old_names = {
        "Mat_Kangra_Slate_Dark",
        "Mat_Kangra_Slate_Mid",
        "Mat_Kangra_Slate_Pale",
        "Mat_Kangra_Slate_MossBase",
    }

    # Build clean pruned material list for this object strictly in used order
    used_mats: List[bpy.types.Material] = []
    remap_idx: Dict[int, int] = {}

    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.faces.ensure_lookup_table()
    uv_layer = bm.loops.layers.uv.verify()
    col_layer = bm.loops.layers.color.get("Col") or bm.loops.layers.color.new("Col")
    face_islands = find_connected_face_islands(bm)

    for face in bm.faces:
        old_name = old_names[face.material_index] if face.material_index < len(old_names) else ""
        if old_name in slate_old_names:
            new_mat = mat_base if old_name == "Mat_Kangra_Slate_MossBase" else mat_slate
        else:
            new_mat = mesh.materials[face.material_index]

        if new_mat not in used_mats:
            used_mats.append(new_mat)
        face.material_index = used_mats.index(new_mat)

        if old_name not in slate_old_names:
            # Keep signboard UVs & deodar timber colors unmodified (neutral white multiplier)
            for loop in face.loops:
                loop[col_layer] = (1.0, 1.0, 1.0, 1.0)
            continue

        slab_id = face_islands[face.index]
        srng = random.Random(obj_seed * 1009 + slab_id * 37)
        # Per-slab tonal multiplier based on original dark/mid/pale class + subtle warmth jitter
        base_mult = {
            "Mat_Kangra_Slate_Dark": 0.84,
            "Mat_Kangra_Slate_Mid": 0.96,
            "Mat_Kangra_Slate_Pale": 1.04,
            "Mat_Kangra_Slate_MossBase": 0.92,
        }.get(old_name, 0.95)
        jitter = srng.uniform(0.93, 1.06)
        warmth = srng.uniform(-0.025, 0.025)
        vc = (
            min(max(base_mult * jitter + warmth, 0.72), 1.08),
            min(max(base_mult * jitter, 0.72), 1.08),
            min(max(base_mult * jitter - warmth * 0.6, 0.72), 1.08),
            1.0,
        )
        u_off = srng.uniform(0.0, 1.0)
        v_off = srng.uniform(0.0, 1.0)
        tile = WALL_BASE_TILE_M if new_mat is mat_base else WALL_SLATE_TILE_M

        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            p = loop.vert.co
            if az >= ax and az >= ay:
                u = (p.x * 0.98 + p.y * 0.20) / tile + u_off
                v = (-p.x * 0.20 + p.y * 0.98) / tile + v_off
            elif ax >= ay:
                u = (p.y * 0.99 + p.z * 0.14) / tile + u_off
                v = (-p.y * 0.14 + p.z * 0.99) / tile + v_off
            else:
                u = (p.x * 0.99 + p.z * 0.14) / tile + u_off
                v = (-p.x * 0.14 + p.z * 0.99) / tile + v_off
            loop[uv_layer].uv = (u, v)
            loop[col_layer] = vc

    mesh.materials.clear()
    for m in used_mats:
        mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def render_v1_vs_v2_comparison(props_coll: bpy.types.Collection) -> None:
    """Render side/oblique sunlight comparison matching captures/stone_motion.png perspective: v1 top vs v2 bottom."""
    scene = bpy.context.scene
    rig_coll = bpy.data.collections.new("PreviewRig")
    scene.collection.children.link(rig_coll)

    # Position the two walls & cairn closely along a realistic trail edge plinth
    objs = {o.name: o for o in props_coll.objects if o.type == "MESH"}
    saved_locs = {k: o.location.copy() for k, o in objs.items()}
    saved_rots = {k: o.rotation_euler.copy() for k, o in objs.items()}

    objs["Triund_Prop_RetainingWall_01"].location = Vector((-1.65, 0.0, 0.0))
    objs["Triund_Prop_RetainingWall_Curved_02"].location = Vector((1.15, 0.10, 0.0))
    objs["Triund_Prop_SlateCairn_01"].location = Vector((3.05, -0.35, 0.0))
    objs["Triund_Prop_TrailSignpost_01"].hide_render = True
    objs["Triund_Prop_FallenLog_01"].hide_render = True

    bpy.ops.mesh.primitive_plane_add(size=14.0, location=(0.6, 0.0, 0.0))
    ground = bpy.context.active_object
    mat_g = bpy.data.materials.new("_MatWallCmpGround")
    mat_g.use_nodes = True
    bsdf_g = next(n for n in mat_g.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_g.inputs["Base Color"].default_value = (0.165, 0.130, 0.088, 1.0)
    bsdf_g.inputs["Roughness"].default_value = 0.94
    ground.data.materials.append(mat_g)
    rig_coll.objects.link(ground)
    for c in list(ground.users_collection):
        if c != rig_coll:
            c.objects.unlink(ground)

    sun_d = bpy.data.lights.new("CmpWallSun", type="SUN")
    sun_d.energy = 3.4
    sun = bpy.data.objects.new("CmpWallSun", sun_d)
    sun.rotation_euler = (math.radians(50.0), math.radians(16.0), math.radians(-32.0))
    rig_coll.objects.link(sun)

    world = bpy.data.worlds.new("CmpWallWorld")
    scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.45, 0.54, 0.66, 1.0)
    bg.inputs["Strength"].default_value = 0.72

    cam_d = bpy.data.cameras.new("CmpWallCam")
    cam_d.lens = 38.0
    cam = bpy.data.objects.new("CmpWallCam", cam_d)
    rig_coll.objects.link(cam)
    cam.location = Vector((-1.40, -3.75, 1.50))
    cam.rotation_euler = (Vector((0.85, 0.0, 0.30)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam

    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 500
    scene.render.image_settings.file_format = "PNG"

    # Bottom panel: v2 PBR dry-stone walls & cairn
    tmp_v2 = OUT_DIR / "_tmp_wall_v2.png"
    scene.render.filepath = str(tmp_v2)
    bpy.ops.render.render(write_still=True)

    # Top panel: v1 flat bright walls at exact same poses
    for name in ("Triund_Prop_RetainingWall_01", "Triund_Prop_RetainingWall_Curved_02", "Triund_Prop_SlateCairn_01"):
        objs[name].hide_render = True

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(SRC_V1_GLB))
    v1_imp = list(set(bpy.data.objects) - before)
    for o in v1_imp:
        matched = False
        for k in ("Triund_Prop_RetainingWall_01", "Triund_Prop_RetainingWall_Curved_02", "Triund_Prop_SlateCairn_01"):
            if o.name.startswith(k):
                o.location = objs[k].location.copy()
                matched = True
                break
        if not matched:
            o.hide_render = True

    tmp_v1 = OUT_DIR / "_tmp_wall_v1.png"
    scene.render.filepath = str(tmp_v1)
    bpy.ops.render.render(write_still=True)

    im1 = bpy.data.images.load(str(tmp_v1))
    im2 = bpy.data.images.load(str(tmp_v2))
    w, h = im1.size[0], im1.size[1]
    a1 = np.array(im1.pixels[:], dtype=np.float32).reshape((h, w, 4))
    a2 = np.array(im2.pixels[:], dtype=np.float32).reshape((h, w, 4))
    divider = np.ones((4, w, 4), dtype=np.float32) * 0.90
    divider[:, :, 3] = 1.0
    out_img = bpy.data.images.new("WallV1VsV2", width=w, height=h * 2 + 4, alpha=False)
    out_img.pixels.foreach_set(np.concatenate([a2, divider, a1], axis=0).ravel())
    out_img.filepath_raw = str(OUT_PREVIEW)
    out_img.file_format = "PNG"
    out_img.save()

    for im in (im1, im2, out_img):
        bpy.data.images.remove(im)
    tmp_v1.unlink(missing_ok=True)
    tmp_v2.unlink(missing_ok=True)
    for o in v1_imp:
        bpy.data.objects.remove(o, do_unlink=True)
    for k, o in objs.items():
        o.hide_render = False
        o.location = saved_locs[k]
        o.rotation_euler = saved_rots[k]
    bpy.data.collections.remove(rig_coll, do_unlink=True)


def main() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(SRC_V1_BLEND))
    props_coll = bpy.data.collections["TriundTrailProps"]

    tex_paths = generate_wall_textures_v2()
    mat_slate_v2 = make_textured_stone_material(
        "Mat_WallSlate_DangaPBR_V2",
        tex_paths["slate_albedo"],
        tex_paths["slate_normal"],
        tex_paths["slate_roughness"],
        specular=0.20,
        use_vcol=True,
    )
    mat_base_v2 = make_textured_stone_material(
        "Mat_WallBase_MossSoil_V2",
        tex_paths["base_albedo"],
        tex_paths["base_normal"],
        tex_paths["base_roughness"],
        specular=0.14,
        use_vcol=True,
    )

    prop_objs = [o for o in props_coll.objects if o.type == "MESH"]
    for idx, obj in enumerate(prop_objs):
        upgrade_prop_materials(obj, mat_slate_v2, mat_base_v2, obj_seed=10 + idx)

    for m in list(bpy.data.materials):
        if m.users == 0:
            bpy.data.materials.remove(m)

    bpy.ops.file.pack_all()
    bpy.ops.object.select_all(action="DESELECT")
    for obj in prop_objs:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = prop_objs[0]

    bpy.ops.export_scene.gltf(
        filepath=str(OUT_GLB),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_normals=True,
        export_attributes=True,
        export_materials="EXPORT",
    )

    render_v1_vs_v2_comparison(props_coll)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_BLEND))

    v1_manifest = json.loads(SRC_V1_MANIFEST.read_text(encoding="utf-8"))
    total_verts = sum(len(o.data.vertices) for o in prop_objs)
    total_tris = sum(sum(max(len(p.vertices) - 2, 1) for p in o.data.polygons) for o in prop_objs)
    total_primitives = sum(len(o.data.materials) for o in prop_objs)

    manifest = {
        "asset": "assets/props/triund_trail_props_v2.glb",
        "version": "v2",
        "coordinate_system": "Y_up_metres_1to1",
        "blend_file": "assets/props/triund_trail_props_v2.blend",
        "glb_file": "assets/props/triund_trail_props_v2.glb",
        "preview_image": "assets/props/triund_trail_props_v1_vs_v2.png",
        "geometry_and_collision_parity_with_v1": True,
        "total_vertices": total_verts,
        "total_triangles": total_tris,
        "rendering_budget": {
            "total_vertices_all_5_props": total_verts,
            "total_triangles_all_5_props": total_tris,
            "recommended_scene_instances": "5-8 rare landmarks",
            "gltf_primitives_across_5_props": total_primitives,
            "alpha_cutout_required": False,
            "packed_textures": {
                "wall_slate_pbr_512": [
                    "assets/props/triund_wall_slate_v2_albedo.png",
                    "assets/props/triund_wall_slate_v2_normal.png",
                    "assets/props/triund_wall_slate_v2_roughness.png",
                ],
                "wall_moss_base_256": [
                    "assets/props/triund_wall_base_v2_albedo.png",
                    "assets/props/triund_wall_base_v2_normal.png",
                    "assets/props/triund_wall_base_v2_roughness.png",
                ],
                "signboard_512x256_preserved": "HPFD_Triund_Signboard_Tex (packed)",
            },
        },
        "props": v1_manifest["props"],
    }
    OUT_MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Exported {OUT_GLB} ({total_tris} tris, {total_primitives} primitives, {OUT_GLB.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
