"""Generate lightweight regional Cotoneaster microphyllus shrub variations for Triund Ridge.

Produces:
- assets/vegetation/triund_shrub.blend
- assets/vegetation/triund_shrub.glb (metres, +Y up, 3 clean local-origin variations)
- assets/vegetation/triund_shrub.manifest.json
- assets/vegetation/triund_shrub_closeup.png (preview render of all 3 variations + 1.0 m scale bar)

Run cleanly with:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python assets/vegetation/build_triund_shrub.py
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector


REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "assets" / "vegetation"
BLEND_PATH = OUT_DIR / "triund_shrub.blend"
GLB_PATH = OUT_DIR / "triund_shrub.glb"
MANIFEST_PATH = OUT_DIR / "triund_shrub.manifest.json"
PREVIEW_PATH = OUT_DIR / "triund_shrub_closeup.png"


def clear_scene() -> None:
    """Remove all objects, meshes, materials, cameras, and lights for a deterministic build."""
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)

    for block_collection in (
        bpy.data.meshes,
        bpy.data.materials,
        bpy.data.cameras,
        bpy.data.lights,
        bpy.data.images,
    ):
        for block in list(block_collection):
            if block.users == 0:
                block_collection.remove(block)

    for coll in list(bpy.data.collections):
        if coll.users == 0:
            bpy.data.collections.remove(coll)


def create_principled_material(
    name: str,
    base_color: Tuple[float, float, float],
    roughness: float,
    specular: float = 0.25,
) -> bpy.types.Material:
    """Create a glTF-friendly muted Principled BSDF material."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    return mat


def add_tapered_branch_tube(
    bm: bmesh.types.BMesh,
    points: Sequence[Vector],
    radii: Sequence[float],
    sides: int,
    mat_idx: int,
) -> None:
    """Sweep a low-poly tapered woody stem along control points."""
    rings: List[List[bmesh.types.BMVert]] = []
    for idx, pt in enumerate(points):
        if idx < len(points) - 1:
            tangent = (points[idx + 1] - pt).normalized()
        else:
            tangent = (pt - points[idx - 1]).normalized()

        ref = Vector((0.0, 0.0, 1.0)) if abs(tangent.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        binormal = tangent.cross(ref).normalized()
        normal = binormal.cross(tangent).normalized()

        ring_verts: List[bmesh.types.BMVert] = []
        r = radii[idx]
        for s in range(sides):
            ang = (2.0 * math.pi * s) / sides
            offset = (binormal * math.cos(ang) + normal * math.sin(ang)) * r
            ring_verts.append(bm.verts.new(pt + offset))
        rings.append(ring_verts)

    for r_i in range(len(rings) - 1):
        ring_a = rings[r_i]
        ring_b = rings[r_i + 1]
        for s in range(sides):
            s_next = (s + 1) % sides
            face = bm.faces.new((ring_a[s], ring_a[s_next], ring_b[s_next], ring_b[s]))
            face.material_index = mat_idx

    # Cap tip (root collar stays open/embedded below ground skirt)
    tip_face = bm.faces.new(rings[-1])
    tip_face.material_index = mat_idx


def add_foliage_cushion(
    bm: bmesh.types.BMesh,
    center: Vector,
    radii: Tuple[float, float, float],
    euler_xyz: Tuple[float, float, float],
    rng: random.Random,
    mat_idx: int,
    subdivisions: int = 1,
    jitter: float = 0.14,
) -> None:
    """Create a flattened, organically irregular low-poly foliage pad from a subdiv-1 icosphere."""
    ret = bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=1.0)
    verts: List[bmesh.types.BMVert] = ret["verts"]
    rot_mat = Euler(euler_xyz, "XYZ").to_matrix().to_4x4()
    rx, ry, rz = radii

    for v in verts:
        p = v.co.copy()
        # Slightly flatten the bottom of each pad so it sits snugly against rocks/stems
        if p.z < 0.0:
            p.z *= 0.62
        nudge = 1.0 + rng.uniform(-jitter, jitter)
        p.x *= rx * nudge
        p.y *= ry * nudge
        p.z *= rz * (1.0 + rng.uniform(-jitter * 0.7, jitter * 0.7))
        v.co = center + (rot_mat @ p)

    vert_set = set(verts)
    for f in bm.faces:
        if all(v in vert_set for v in f.verts):
            f.material_index = mat_idx
            f.smooth = False  # crisp faceted botanical stylisation on low-poly pads


def add_berry_pip(
    bm: bmesh.types.BMesh,
    center: Vector,
    radius: float,
    mat_idx: int,
) -> None:
    """Add a tiny low-poly red berry bud (octahedral-like subdiv-0 icosphere -> 12 or 20 tris)."""
    # Use a 6-vertex octahedron (8 tris) for ultra-low triangle overhead
    rx = radius
    verts = [
        bm.verts.new(center + Vector((rx, 0.0, 0.0))),
        bm.verts.new(center + Vector((-rx, 0.0, 0.0))),
        bm.verts.new(center + Vector((0.0, rx, 0.0))),
        bm.verts.new(center + Vector((0.0, -rx, 0.0))),
        bm.verts.new(center + Vector((0.0, 0.0, rx))),
        bm.verts.new(center + Vector((0.0, 0.0, -rx))),
    ]
    xp, xm, yp, ym, zp, zm = verts
    tris = [
        (xp, yp, zp),
        (yp, xm, zp),
        (xm, ym, zp),
        (ym, xp, zp),
        (yp, xp, zm),
        (xm, yp, zm),
        (ym, xm, zm),
        (xp, ym, zm),
    ]
    for tri in tris:
        face = bm.faces.new(tri)
        face.material_index = mat_idx
        face.smooth = False


def build_shrub_variation(
    name: str,
    seed: int,
    location: Tuple[float, float, float],
    materials: Sequence[bpy.types.Material],
    arm_specs: Sequence[Dict[str, object]],
    crown_pads: Sequence[Dict[str, object]],
    berry_count: int,
    collection: bpy.types.Collection,
) -> Dict[str, object]:
    """Construct one procedural Cotoneaster microphyllus shrub variation centered at local (0,0,0)."""
    rng = random.Random(seed)
    bm = bmesh.new()

    # Material slot indices:
    # 0 -> Mat_Cotoneaster_Bark
    # 1 -> Mat_Cotoneaster_Foliage_Core (darker interior / lower sprays)
    # 2 -> Mat_Cotoneaster_Foliage_Tip  (weathered olive sun-facing sprays)
    # 3 -> Mat_Cotoneaster_Berry        (sparse scarlet-red winter berries)
    bark_idx, core_idx, tip_idx, berry_idx = 0, 1, 2, 3

    # Root collar anchored at Z = -0.045 m so sloped placements (15%–45%) stay grounded
    root_center = Vector((0.0, 0.0, -0.045))
    crown_base = Vector((rng.uniform(-0.02, 0.02), rng.uniform(-0.02, 0.02), 0.035))
    add_tapered_branch_tube(
        bm,
        points=[root_center, Vector((0.0, 0.0, 0.0)), crown_base],
        radii=[0.042, 0.034, 0.026],
        sides=5,
        mat_idx=bark_idx,
    )

    berry_anchors: List[Vector] = []

    for arm in arm_specs:
        yaw = math.radians(float(arm["yaw_deg"]))
        reach = float(arm["reach"])
        mid_z = float(arm["mid_z"])
        tip_z = float(arm["tip_z"])
        bend = math.radians(float(arm.get("bend_deg", 12.0)))

        dir_mid = Vector((math.cos(yaw), math.sin(yaw), 0.0))
        dir_tip = Vector((math.cos(yaw + bend), math.sin(yaw + bend), 0.0))

        p0 = crown_base + dir_mid * 0.02
        p1 = Vector((dir_mid.x * reach * 0.48, dir_mid.y * reach * 0.48, mid_z))
        p2 = Vector((dir_tip.x * reach, dir_tip.y * reach, tip_z))

        add_tapered_branch_tube(
            bm,
            points=[p0, p1, p2],
            radii=[0.023, 0.016, 0.007],
            sides=5,
            mat_idx=bark_idx,
        )

        # Forked secondary woody twig so branch architecture shows through foliage gaps
        fork_yaw = yaw + bend + math.radians(rng.choice((-28.0, 28.0)))
        fork_dir = Vector((math.cos(fork_yaw), math.sin(fork_yaw), 0.0))
        fork_tip = p1 + fork_dir * (reach * 0.42) + Vector((0.0, 0.0, tip_z - mid_z + rng.uniform(-0.01, 0.02)))
        add_tapered_branch_tube(
            bm,
            points=[p1, (p1 + fork_tip) * 0.5 + Vector((0.0, 0.0, 0.01)), fork_tip],
            radii=[0.013, 0.009, 0.005],
            sides=4,
            mat_idx=bark_idx,
        )

        # Layered overlapping smaller foliage spray pads along primary & forked arms
        pad_count = int(arm.get("pads", 3))
        for k in range(pad_count):
            frac = 0.35 + (0.62 * k / max(1, pad_count - 1)) if pad_count > 1 else 0.72
            center = p0.lerp(p1, frac * 1.4) if frac < 0.6 else p1.lerp(p2, (frac - 0.5) * 1.7)
            center.z += rng.uniform(0.014, 0.036)
            base_r = float(arm.get("pad_radius", 0.115)) * (0.95 - 0.16 * (k / max(1, pad_count)))
            rx = base_r * rng.uniform(0.88, 1.12)
            ry = rx * rng.uniform(0.72, 0.90)
            rz = rx * rng.uniform(0.32, 0.44)
            use_tip_mat = tip_idx if (k >= pad_count - 1 or center.z > 0.13) else core_idx
            add_foliage_cushion(
                bm,
                center=center,
                radii=(rx, ry, rz),
                euler_xyz=(
                    rng.uniform(-0.18, 0.18),
                    rng.uniform(-0.18, 0.18),
                    yaw + rng.uniform(-0.45, 0.45),
                ),
                rng=rng,
                mat_idx=use_tip_mat,
                subdivisions=1,
            )
            if center.z >= 0.06:
                berry_anchors.append(center + Vector((0.0, 0.0, rz * 0.70)))

        # Smaller tip spray pad on forked lateral twig
        fork_center = p1.lerp(fork_tip, 0.78) + Vector((0.0, 0.0, 0.016))
        frx = float(arm.get("pad_radius", 0.115)) * 0.80
        add_foliage_cushion(
            bm,
            center=fork_center,
            radii=(frx, frx * 0.82, frx * 0.36),
            euler_xyz=(rng.uniform(-0.16, 0.16), rng.uniform(-0.16, 0.16), fork_yaw),
            rng=rng,
            mat_idx=tip_idx,
            subdivisions=1,
        )
        berry_anchors.append(fork_center + Vector((0.0, 0.0, frx * 0.25)))

    # Central / upper tiered foliage pads
    for pad in crown_pads:
        c = Vector(pad["pos"])
        rx, ry, rz = pad["radii"]
        use_mat = tip_idx if pad.get("tip", True) else core_idx
        add_foliage_cushion(
            bm,
            center=c,
            radii=(rx, ry, rz),
            euler_xyz=(
                rng.uniform(-0.16, 0.16),
                rng.uniform(-0.16, 0.16),
                rng.uniform(0.0, math.tau),
            ),
            rng=rng,
            mat_idx=use_mat,
            subdivisions=1,
        )
        berry_anchors.append(c + Vector((0.0, 0.0, rz * 0.68)))

    # Subtle sparse winter/autumn berries in small 1-2 pip clusters along upper leaf pads
    rng.shuffle(berry_anchors)
    for anchor in berry_anchors[:berry_count]:
        offset = Vector((rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04), rng.uniform(0.002, 0.014)))
        add_berry_pip(bm, anchor + offset, radius=rng.uniform(0.009, 0.012), mat_idx=berry_idx)
        if rng.random() < 0.65:
            twin = offset + Vector((rng.uniform(-0.022, 0.022), rng.uniform(-0.022, 0.022), rng.uniform(-0.004, 0.006)))
            add_berry_pip(bm, anchor + twin, radius=rng.uniform(0.008, 0.011), mat_idx=berry_idx)

    # Triangulate for exact triangle counting and deterministic glTF export
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

    mesh = bpy.data.meshes.new(name=f"{name}_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    for mat in materials:
        mesh.materials.append(mat)

    obj = bpy.data.objects.new(name=name, object_data=mesh)
    obj.location = location
    collection.objects.link(obj)

    xs = [v.co.x for v in mesh.vertices]
    ys = [v.co.y for v in mesh.vertices]
    zs = [v.co.z for v in mesh.vertices]

    dims = (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))
    above_ground_height = max(zs)

    return {
        "name": name,
        "mesh_name": mesh.name,
        "scene_location_m": [round(v, 3) for v in location],
        "vertex_count": len(mesh.vertices),
        "triangle_count": len(mesh.polygons),
        "local_bounds_min_m": [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)],
        "local_bounds_max_m": [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)],
        "dimensions_m": [round(d, 3) for d in dims],
        "height_above_ground_m": round(above_ground_height, 3),
        "root_skirt_depth_m": round(-min(zs), 3),
        "materials_used": [m.name for m in materials],
    }


def setup_preview_rig(preview_coll: bpy.types.Collection, bark_mat: bpy.types.Material) -> None:
    """Add slate ground plinth, 1.0 m scale bar, lighting, and macro camera for preview render."""
    # Ground slate-turf plinth
    bpy.ops.mesh.primitive_plane_add(size=6.0, location=(0.0, 0.0, 0.0))
    ground = bpy.context.active_object
    ground.name = "Preview_SlateGround"
    ground_mat = create_principled_material("Mat_Preview_Slate", (0.20, 0.21, 0.20), roughness=0.92, specular=0.18)
    ground.data.materials.append(ground_mat)
    for c in list(ground.users_collection):
        c.objects.unlink(ground)
    preview_coll.objects.link(ground)

    # 1.0 m scale bar in front of shrubs
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -0.78, 0.01))
    bar = bpy.context.active_object
    bar.name = "Preview_ScaleBar_1m"
    bar.scale = (1.0, 0.025, 0.02)
    bar_mat = create_principled_material("Mat_Preview_ScaleBar", (0.76, 0.74, 0.68), roughness=0.55, specular=0.30)
    bar.data.materials.append(bar_mat)
    for c in list(bar.users_collection):
        c.objects.unlink(bar)
    preview_coll.objects.link(bar)

    # Sun light (crisp alpine sunlight from upper left)
    sun_data = bpy.data.lights.new(name="Preview_Sun", type="SUN")
    sun_data.energy = 3.2
    sun_data.angle = math.radians(3.5)
    sun_obj = bpy.data.objects.new(name="Preview_Sun", object_data=sun_data)
    sun_obj.rotation_euler = (math.radians(52.0), math.radians(14.0), math.radians(-32.0))
    preview_coll.objects.link(sun_obj)

    # Cool sky fill light
    fill_data = bpy.data.lights.new(name="Preview_SkyFill", type="AREA")
    fill_data.energy = 65.0
    fill_data.size = 4.0
    fill_data.color = (0.78, 0.87, 1.0)
    fill_obj = bpy.data.objects.new(name="Preview_SkyFill", object_data=fill_data)
    fill_obj.location = (1.8, -2.2, 2.2)
    fill_obj.rotation_euler = (math.radians(52.0), 0.0, math.radians(38.0))
    preview_coll.objects.link(fill_obj)

    # World ambient lighting
    world = bpy.data.worlds.new(name="Preview_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.42, 0.50, 0.62, 1.0)
    bg.inputs["Strength"].default_value = 0.75

    # Camera framed around all 3 shrubs + 1 m scale bar with generous margin
    cam_data = bpy.data.cameras.new(name="Preview_Camera")
    cam_data.lens = 42.0
    cam_obj = bpy.data.objects.new(name="Preview_Camera", object_data=cam_data)
    cam_obj.location = (0.01, -3.55, 1.32)
    direction = Vector((0.01, 0.0, 0.12)) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    preview_coll.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    clear_scene()

    veg_coll = bpy.data.collections.new("Vegetation_Assets")
    bpy.context.scene.collection.children.link(veg_coll)
    preview_coll = bpy.data.collections.new("PreviewRig")
    bpy.context.scene.collection.children.link(preview_coll)

    # Unit setup: metres, 1.0 unit = 1 m
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0

    # Materials (realistic weathered alpine evergreen tones, matte roughness)
    mat_bark = create_principled_material(
        "Mat_Cotoneaster_Bark",
        base_color=(0.145, 0.112, 0.090),
        roughness=0.90,
        specular=0.18,
    )
    mat_foliage_core = create_principled_material(
        "Mat_Cotoneaster_Foliage_Core",
        base_color=(0.068, 0.125, 0.056),
        roughness=0.80,
        specular=0.22,
    )
    mat_foliage_tip = create_principled_material(
        "Mat_Cotoneaster_Foliage_Tip",
        base_color=(0.118, 0.195, 0.082),
        roughness=0.72,
        specular=0.26,
    )
    mat_berry = create_principled_material(
        "Mat_Cotoneaster_Berry",
        base_color=(0.460, 0.052, 0.042),
        roughness=0.45,
        specular=0.35,
    )
    materials = [mat_bark, mat_foliage_core, mat_foliage_tip, mat_berry]

    variations: List[Dict[str, object]] = []

    # Variation 01: Compact Cushion (tight mound ~0.68 m wide, ~0.29 m tall)
    variations.append(
        build_shrub_variation(
            name="Triund_Shrub_01",
            seed=101,
            location=(-1.08, 0.0, 0.0),
            materials=materials,
            arm_specs=[
                {"yaw_deg": 18, "reach": 0.28, "mid_z": 0.08, "tip_z": 0.045, "bend_deg": 14, "pads": 3, "pad_radius": 0.105},
                {"yaw_deg": 112, "reach": 0.25, "mid_z": 0.09, "tip_z": 0.065, "bend_deg": -10, "pads": 3, "pad_radius": 0.102},
                {"yaw_deg": 206, "reach": 0.27, "mid_z": 0.07, "tip_z": 0.040, "bend_deg": 12, "pads": 3, "pad_radius": 0.108},
                {"yaw_deg": 298, "reach": 0.23, "mid_z": 0.08, "tip_z": 0.050, "bend_deg": -16, "pads": 3, "pad_radius": 0.100},
            ],
            crown_pads=[
                {"pos": (0.00, 0.00, 0.15), "radii": (0.14, 0.12, 0.062), "tip": False},
                {"pos": (-0.05, 0.03, 0.20), "radii": (0.115, 0.10, 0.055), "tip": True},
                {"pos": (0.07, -0.02, 0.18), "radii": (0.11, 0.095, 0.052), "tip": True},
            ],
            berry_count=5,
            collection=veg_coll,
        )
    )

    # Variation 02: Creeping Rock-Hugging Mat (low wide asymmetrical spread ~0.92 m wide, ~0.23 m tall)
    variations.append(
        build_shrub_variation(
            name="Triund_Shrub_02",
            seed=202,
            location=(0.0, 0.0, 0.0),
            materials=materials,
            arm_specs=[
                {"yaw_deg": 8, "reach": 0.42, "mid_z": 0.05, "tip_z": 0.020, "bend_deg": 18, "pads": 3, "pad_radius": 0.112},
                {"yaw_deg": 84, "reach": 0.27, "mid_z": 0.06, "tip_z": 0.030, "bend_deg": -12, "pads": 3, "pad_radius": 0.105},
                {"yaw_deg": 168, "reach": 0.36, "mid_z": 0.05, "tip_z": 0.025, "bend_deg": -15, "pads": 3, "pad_radius": 0.110},
                {"yaw_deg": 244, "reach": 0.30, "mid_z": 0.06, "tip_z": 0.030, "bend_deg": 10, "pads": 3, "pad_radius": 0.102},
                {"yaw_deg": 322, "reach": 0.35, "mid_z": 0.045, "tip_z": 0.020, "bend_deg": -8, "pads": 3, "pad_radius": 0.108},
            ],
            crown_pads=[
                {"pos": (0.02, 0.01, 0.11), "radii": (0.15, 0.125, 0.052), "tip": False},
                {"pos": (-0.06, 0.04, 0.14), "radii": (0.115, 0.10, 0.048), "tip": True},
                {"pos": (0.11, -0.04, 0.12), "radii": (0.105, 0.088, 0.045), "tip": True},
            ],
            berry_count=6,
            collection=veg_coll,
        )
    )

    # Variation 03: Windswept Two-Tiered Ridge Shrub (~0.80 m wide, ~0.38 m tall)
    variations.append(
        build_shrub_variation(
            name="Triund_Shrub_03",
            seed=303,
            location=(1.10, 0.0, 0.0),
            materials=materials,
            arm_specs=[
                {"yaw_deg": 35, "reach": 0.35, "mid_z": 0.12, "tip_z": 0.095, "bend_deg": 12, "pads": 3, "pad_radius": 0.110},
                {"yaw_deg": 135, "reach": 0.26, "mid_z": 0.11, "tip_z": 0.075, "bend_deg": -14, "pads": 3, "pad_radius": 0.100},
                {"yaw_deg": 225, "reach": 0.33, "mid_z": 0.09, "tip_z": 0.045, "bend_deg": 16, "pads": 3, "pad_radius": 0.108},
                {"yaw_deg": 310, "reach": 0.31, "mid_z": 0.13, "tip_z": 0.105, "bend_deg": -9, "pads": 3, "pad_radius": 0.105},
            ],
            crown_pads=[
                {"pos": (-0.02, -0.02, 0.18), "radii": (0.155, 0.13, 0.065), "tip": False},
                {"pos": (0.05, 0.04, 0.25), "radii": (0.125, 0.105, 0.062), "tip": True},
                {"pos": (-0.07, 0.03, 0.27), "radii": (0.110, 0.095, 0.058), "tip": True},
                {"pos": (0.02, -0.06, 0.22), "radii": (0.105, 0.095, 0.055), "tip": False},
            ],
            berry_count=6,
            collection=veg_coll,
        )
    )

    setup_preview_rig(preview_coll, mat_bark)

    # Save editable .blend source
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))

    # Select ONLY the 3 vegetation variations for clean GLB export (+Y up, metres)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in veg_coll.objects:
        obj.select_set(True)

    bpy.ops.export_scene.gltf(
        filepath=str(GLB_PATH),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
    )

    # Render closeup preview image
    scene = bpy.context.scene
    valid_engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    for candidate in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        if candidate in valid_engines:
            scene.render.engine = candidate
            break

    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(PREVIEW_PATH)
    if scene.render.engine == "CYCLES":
        scene.cycles.samples = 32
    bpy.ops.render.render(write_still=True)

    # Write manifest documenting counts, bounds, and materials
    total_verts = sum(int(v["vertex_count"]) for v in variations)
    total_tris = sum(int(v["triangle_count"]) for v in variations)
    manifest = {
        "species": "Cotoneaster microphyllus",
        "common_name": "Rockspray Cotoneaster (local: Khilgu)",
        "unit": "metres",
        "up_axis": "+Y (glTF export_yup=True)",
        "blend_file": str(BLEND_PATH.relative_to(REPO_ROOT)),
        "glb_file": str(GLB_PATH.relative_to(REPO_ROOT)),
        "preview_image": str(PREVIEW_PATH.relative_to(REPO_ROOT)),
        "total_vertices": total_verts,
        "total_triangles": total_tris,
        "materials": [
            {
                "name": "Mat_Cotoneaster_Bark",
                "base_color_linear": [0.145, 0.112, 0.090],
                "roughness": 0.90,
            },
            {
                "name": "Mat_Cotoneaster_Foliage_Core",
                "base_color_linear": [0.068, 0.125, 0.056],
                "roughness": 0.80,
            },
            {
                "name": "Mat_Cotoneaster_Foliage_Tip",
                "base_color_linear": [0.118, 0.195, 0.082],
                "roughness": 0.72,
            },
            {
                "name": "Mat_Cotoneaster_Berry",
                "base_color_linear": [0.460, 0.052, 0.042],
                "roughness": 0.45,
            },
        ],
        "variations": variations,
        "placement_notes": {
            "target_surface": "Off-tread steep rock/slate shoulders and rocky turf margins (>1.5 m clear of trail centerline).",
            "avoid": "Benched dirt tread (1.9 m corridor) and cliff vertical drops where roots protrude.",
            "grounding": "Local origin Z=0.0 aligns to ground contact; -0.045 m root collar skirt prevents floating edges on 15%-45% slopes.",
        },
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
