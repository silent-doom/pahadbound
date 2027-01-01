"""Generate lightweight Triund subalpine grass tuft variations (Poa alpina form).

Produces:
- assets/vegetation/triund_grass_tuft.blend
- assets/vegetation/triund_grass_tuft.glb (metres, +Y up, 3 clean local-origin variations)
- assets/vegetation/triund_grass_tuft.manifest.json
- assets/vegetation/triund_grass_tuft_closeup.png (preview render of all 3 variations + 0.5 m scale bar)

Run cleanly with:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python assets/vegetation/build_triund_grass_tuft.py
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import bmesh
import bpy
from mathutils import Vector


REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "assets" / "vegetation"
BLEND_PATH = OUT_DIR / "triund_grass_tuft.blend"
GLB_PATH = OUT_DIR / "triund_grass_tuft.glb"
MANIFEST_PATH = OUT_DIR / "triund_grass_tuft.manifest.json"
PREVIEW_PATH = OUT_DIR / "triund_grass_tuft_closeup.png"


def clear_scene() -> None:
    """Remove all objects and orphan datablocks for deterministic generation."""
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
    specular: float = 0.22,
    double_sided: bool = False,
) -> bpy.types.Material:
    """Create a glTF-friendly muted Principled BSDF material."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = not double_sided
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    return mat


def add_curved_blade(
    bm: bmesh.types.BMesh,
    base_pos: Vector,
    yaw: float,
    length: float,
    base_width: float,
    lean_rad: float,
    droop_rad: float,
    mat_idx: int,
    segments: int = 3,
) -> Vector:
    """Create a tapered arching grass blade ribbon (returns tip position)."""
    dir_xy = Vector((math.cos(yaw), math.sin(yaw), 0.0))
    side_xy = Vector((-math.sin(yaw), math.cos(yaw), 0.0))

    rows: List[Tuple[bmesh.types.BMVert, bmesh.types.BMVert]] = []
    cur = base_pos.copy()
    seg_len = length / segments

    for i in range(segments + 1):
        t = i / segments
        width = base_width * (1.0 - 0.85 * (t ** 1.25))
        half_w = max(0.002, width * 0.5)
        if i == segments:
            # Pointed single-vertex tip avoids blunt tips and saves 1 tri per blade
            tip_v = bm.verts.new(cur)
            v_left, v_right = rows[-1]
            face = bm.faces.new((v_left, v_right, tip_v))
            face.material_index = mat_idx
            face.smooth = False
            return cur

        v_l = bm.verts.new(cur - side_xy * half_w)
        v_r = bm.verts.new(cur + side_xy * half_w)
        rows.append((v_l, v_r))
        if i > 0:
            p_l, p_r = rows[i - 1]
            f = bm.faces.new((p_l, p_r, v_r, v_l))
            f.material_index = mat_idx
            f.smooth = False

        # Step forward/up along parabolic arch
        tilt = lean_rad + droop_rad * (t + 0.5 / segments)
        step_dir = (dir_xy * math.sin(tilt) + Vector((0.0, 0.0, math.cos(tilt)))).normalized()
        cur = cur + step_dir * seg_len

    return cur


def add_seed_culm(
    bm: bmesh.types.BMesh,
    base_pos: Vector,
    yaw: float,
    height: float,
    lean_rad: float,
    stem_mat_idx: int,
    head_mat_idx: int,
) -> None:
    """Create a slender fruiting stem and compact tapered seed panicle tip."""
    dir_xy = Vector((math.cos(yaw), math.sin(yaw), 0.0))
    side_xy = Vector((-math.sin(yaw), math.cos(yaw), 0.0))

    # Slender 2-segment stem ribbon
    p0 = base_pos
    p1 = p0 + (dir_xy * math.sin(lean_rad * 0.7) + Vector((0.0, 0.0, math.cos(lean_rad * 0.7)))) * (height * 0.55)
    p2 = p1 + (dir_xy * math.sin(lean_rad * 1.25) + Vector((0.0, 0.0, math.cos(lean_rad * 1.25)))) * (height * 0.45)

    pts = [p0, p1, p2]
    widths = [0.0045, 0.0035, 0.0025]
    rings = []
    for pt, hw in zip(pts, widths):
        rings.append((bm.verts.new(pt - side_xy * hw), bm.verts.new(pt + side_xy * hw)))
    for i in range(len(rings) - 1):
        f = bm.faces.new((rings[i][0], rings[i][1], rings[i + 1][1], rings[i + 1][0]))
        f.material_index = stem_mat_idx
        f.smooth = False

    # Compact diamond/spindle seed panicle head at tip (4 tris)
    panicle_len = height * 0.16
    panicle_hw = 0.011
    head_dir = (p2 - p1).normalized()
    h_mid = p2 + head_dir * (panicle_len * 0.42)
    h_tip = p2 + head_dir * panicle_len
    base_l, base_r = rings[-1]
    mid_l = bm.verts.new(h_mid - side_xy * panicle_hw)
    mid_r = bm.verts.new(h_mid + side_xy * panicle_hw)
    mid_f = bm.verts.new(h_mid + dir_xy * panicle_hw * 0.75)
    tip_v = bm.verts.new(h_tip)

    for tri in (
        (base_l, base_r, mid_r),
        (base_l, mid_r, mid_l),
        (mid_l, mid_r, tip_v),
        (mid_l, mid_f, tip_v),
        (mid_f, mid_r, tip_v),
    ):
        face = bm.faces.new(tri)
        face.material_index = head_mat_idx
        face.smooth = False


def add_thatch_collar(
    bm: bmesh.types.BMesh,
    radius_x: float,
    radius_y: float,
    top_z: float,
    skirt_z: float,
    sides: int,
    mat_idx: int,
    rng: random.Random,
) -> None:
    """Create a recessed dried basal leaf-sheath collar grounding the tuft on slopes."""
    bottom_ring: List[bmesh.types.BMVert] = []
    top_ring: List[bmesh.types.BMVert] = []
    for s in range(sides):
        ang = (2.0 * math.pi * s) / sides
        wobble = rng.uniform(0.86, 1.14)
        bx = math.cos(ang) * radius_x * wobble
        by = math.sin(ang) * radius_y * wobble
        bottom_ring.append(bm.verts.new(Vector((bx, by, skirt_z))))
        top_ring.append(bm.verts.new(Vector((bx * 0.72, by * 0.72, top_z))))

    center_top = bm.verts.new(Vector((0.0, 0.0, top_z + 0.012)))
    for s in range(sides):
        sn = (s + 1) % sides
        side_face = bm.faces.new((bottom_ring[s], bottom_ring[sn], top_ring[sn], top_ring[s]))
        side_face.material_index = mat_idx
        side_face.smooth = False

        cap_face = bm.faces.new((top_ring[s], top_ring[sn], center_top))
        cap_face.material_index = mat_idx
        cap_face.smooth = False


def build_tuft_variation(
    name: str,
    seed: int,
    location: Tuple[float, float, float],
    materials: Sequence[bpy.types.Material],
    collar_radius: Tuple[float, float],
    inner_blades: int,
    outer_blades: int,
    dry_blades: int,
    blade_len_range: Tuple[float, float],
    blade_width: float,
    culm_count: int,
    culm_height_range: Tuple[float, float],
    collection: bpy.types.Collection,
) -> Dict[str, object]:
    """Construct one Poa alpina tuft variation centered at local (0,0,0)."""
    rng = random.Random(seed)
    bm = bmesh.new()

    # Materials:
    # 0 -> Mat_Poa_Thatch (dried fibrous basal collar & dry outer blades)
    # 1 -> Mat_Poa_Blade_Core (deep alpine meadow green inner blades)
    # 2 -> Mat_Poa_Blade_Tip (sun-warmed olive-green outer arching blades)
    # 3 -> Mat_Poa_SeedHead (warm tan-straw panicles)
    thatch_idx, core_idx, tip_idx, head_idx = 0, 1, 2, 3

    add_thatch_collar(
        bm,
        radius_x=collar_radius[0] * 0.88,
        radius_y=collar_radius[1] * 0.88,
        top_z=0.011,
        skirt_z=-0.040,
        sides=9,
        mat_idx=thatch_idx,
        rng=rng,
    )

    # Outer dry/straw thatch blades hugging the base
    for i in range(dry_blades):
        yaw = (math.tau * i / max(1, dry_blades)) + rng.uniform(-0.28, 0.28)
        r = rng.uniform(0.45, 0.85)
        base = Vector((math.cos(yaw) * collar_radius[0] * r, math.sin(yaw) * collar_radius[1] * r, -0.005))
        length = rng.uniform(blade_len_range[0] * 0.65, blade_len_range[0] * 0.92)
        add_curved_blade(
            bm,
            base_pos=base,
            yaw=yaw,
            length=length,
            base_width=blade_width * 0.95,
            lean_rad=rng.uniform(0.55, 0.88),
            droop_rad=rng.uniform(0.35, 0.65),
            mat_idx=thatch_idx,
            segments=2,
        )

    # Outer arching sunlit blades
    for i in range(outer_blades):
        yaw = (math.tau * i / max(1, outer_blades)) + rng.uniform(-0.22, 0.22)
        r = rng.uniform(0.35, 0.78)
        base = Vector((math.cos(yaw) * collar_radius[0] * r, math.sin(yaw) * collar_radius[1] * r, 0.002))
        length = rng.uniform(*blade_len_range)
        add_curved_blade(
            bm,
            base_pos=base,
            yaw=yaw,
            length=length,
            base_width=blade_width * rng.uniform(0.90, 1.15),
            lean_rad=rng.uniform(0.35, 0.62),
            droop_rad=rng.uniform(0.38, 0.68),
            mat_idx=tip_idx,
            segments=3,
        )

    # Inner upright meadow-green blades
    for i in range(inner_blades):
        yaw = (math.tau * i / max(1, inner_blades)) + rng.uniform(-0.30, 0.30)
        r = rng.uniform(0.05, 0.42)
        base = Vector((math.cos(yaw) * collar_radius[0] * r, math.sin(yaw) * collar_radius[1] * r, 0.010))
        length = rng.uniform(blade_len_range[0] * 0.95, blade_len_range[1] * 1.08)
        add_curved_blade(
            bm,
            base_pos=base,
            yaw=yaw,
            length=length,
            base_width=blade_width * rng.uniform(0.82, 1.05),
            lean_rad=rng.uniform(0.12, 0.36),
            droop_rad=rng.uniform(0.22, 0.45),
            mat_idx=core_idx,
            segments=3,
        )

    # Optional taller seed culms
    for i in range(culm_count):
        yaw = (math.tau * i / max(1, culm_count)) + rng.uniform(-0.45, 0.45)
        r = rng.uniform(0.06, 0.32)
        base = Vector((math.cos(yaw) * collar_radius[0] * r, math.sin(yaw) * collar_radius[1] * r, 0.014))
        add_seed_culm(
            bm,
            base_pos=base,
            yaw=yaw,
            height=rng.uniform(*culm_height_range),
            lean_rad=rng.uniform(0.10, 0.28),
            stem_mat_idx=tip_idx,
            head_mat_idx=head_idx,
        )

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
    return {
        "name": name,
        "mesh_name": mesh.name,
        "scene_location_m": [round(v, 3) for v in location],
        "vertex_count": len(mesh.vertices),
        "triangle_count": len(mesh.polygons),
        "local_bounds_min_m": [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)],
        "local_bounds_max_m": [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)],
        "dimensions_m": [round(d, 3) for d in dims],
        "height_above_ground_m": round(max(zs), 3),
        "root_skirt_depth_m": round(-min(zs), 3),
        "materials_used": [m.name for m in materials],
    }


def setup_preview_rig(preview_coll: bpy.types.Collection) -> None:
    """Create slate-earth ground plane, 0.5 m scale bar, lighting, and closeup macro camera."""
    bpy.ops.mesh.primitive_plane_add(size=4.0, location=(0.0, 0.0, 0.0))
    ground = bpy.context.active_object
    ground.name = "Preview_Ground"
    ground_mat = create_principled_material("Mat_Preview_Soil", (0.21, 0.20, 0.18), roughness=0.92, specular=0.16)
    ground.data.materials.append(ground_mat)
    for c in list(ground.users_collection):
        c.objects.unlink(ground)
    preview_coll.objects.link(ground)

    # 0.50 m scale bar in front of the 3 tufts (appropriate for 14-29 cm tall grass)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -0.34, 0.008))
    bar = bpy.context.active_object
    bar.name = "Preview_ScaleBar_50cm"
    bar.scale = (0.50, 0.018, 0.016)
    bar_mat = create_principled_material("Mat_Preview_ScaleBar", (0.80, 0.78, 0.72), roughness=0.55, specular=0.30)
    bar.data.materials.append(bar_mat)
    for c in list(bar.users_collection):
        c.objects.unlink(bar)
    preview_coll.objects.link(bar)

    sun_data = bpy.data.lights.new(name="Preview_Sun", type="SUN")
    sun_data.energy = 3.1
    sun_data.angle = math.radians(3.5)
    sun_obj = bpy.data.objects.new(name="Preview_Sun", object_data=sun_data)
    sun_obj.rotation_euler = (math.radians(48.0), math.radians(12.0), math.radians(-30.0))
    preview_coll.objects.link(sun_obj)

    fill_data = bpy.data.lights.new(name="Preview_SkyFill", type="AREA")
    fill_data.energy = 35.0
    fill_data.size = 2.5
    fill_data.color = (0.78, 0.87, 1.0)
    fill_obj = bpy.data.objects.new(name="Preview_SkyFill", object_data=fill_data)
    fill_obj.location = (1.1, -1.5, 1.3)
    fill_obj.rotation_euler = (math.radians(52.0), 0.0, math.radians(34.0))
    preview_coll.objects.link(fill_obj)

    world = bpy.data.worlds.new(name="Preview_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.44, 0.52, 0.64, 1.0)
    bg.inputs["Strength"].default_value = 0.75

    cam_data = bpy.data.cameras.new(name="Preview_Camera")
    cam_data.lens = 44.0
    cam_obj = bpy.data.objects.new(name="Preview_Camera", object_data=cam_data)
    cam_obj.location = (0.0, -1.82, 0.64)
    direction = Vector((0.0, 0.0, 0.09)) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    preview_coll.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    clear_scene()

    veg_coll = bpy.data.collections.new("GroundCover_Assets")
    bpy.context.scene.collection.children.link(veg_coll)
    preview_coll = bpy.data.collections.new("PreviewRig")
    bpy.context.scene.collection.children.link(preview_coll)

    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0

    # Double-sided matte alpine pasture grass materials (exports glTF doubleSided=true)
    mat_thatch = create_principled_material(
        "Mat_Poa_Thatch",
        base_color=(0.205, 0.162, 0.090),
        roughness=0.90,
        specular=0.14,
        double_sided=True,
    )
    mat_core = create_principled_material(
        "Mat_Poa_Blade_Core",
        base_color=(0.105, 0.185, 0.068),
        roughness=0.76,
        specular=0.22,
        double_sided=True,
    )
    mat_tip = create_principled_material(
        "Mat_Poa_Blade_Tip",
        base_color=(0.195, 0.265, 0.092),
        roughness=0.70,
        specular=0.25,
        double_sided=True,
    )
    mat_head = create_principled_material(
        "Mat_Poa_SeedHead",
        base_color=(0.440, 0.365, 0.195),
        roughness=0.82,
        specular=0.20,
        double_sided=True,
    )
    materials = [mat_thatch, mat_core, mat_tip, mat_head]

    variations: List[Dict[str, object]] = []

    # Variation 01: Low Compact Grazed/Wind-Clipped Turf Tuft
    variations.append(
        build_tuft_variation(
            name="Triund_Grass_01",
            seed=401,
            location=(-0.48, 0.0, 0.0),
            materials=materials,
            collar_radius=(0.065, 0.058),
            inner_blades=10,
            outer_blades=12,
            dry_blades=7,
            blade_len_range=(0.10, 0.15),
            blade_width=0.017,
            culm_count=0,
            culm_height_range=(0.0, 0.0),
            collection=veg_coll,
        )
    )

    # Variation 02: Dense Arching Subalpine Tussock
    variations.append(
        build_tuft_variation(
            name="Triund_Grass_02",
            seed=402,
            location=(0.0, 0.0, 0.0),
            materials=materials,
            collar_radius=(0.082, 0.072),
            inner_blades=12,
            outer_blades=14,
            dry_blades=9,
            blade_len_range=(0.14, 0.22),
            blade_width=0.019,
            culm_count=1,
            culm_height_range=(0.22, 0.25),
            collection=veg_coll,
        )
    )

    # Variation 03: Ungrazed Rocky-Shoulder Clump with Seed Culms
    variations.append(
        build_tuft_variation(
            name="Triund_Grass_03",
            seed=403,
            location=(0.48, 0.0, 0.0),
            materials=materials,
            collar_radius=(0.075, 0.070),
            inner_blades=11,
            outer_blades=13,
            dry_blades=8,
            blade_len_range=(0.15, 0.23),
            blade_width=0.018,
            culm_count=3,
            culm_height_range=(0.24, 0.29),
            collection=veg_coll,
        )
    )

    setup_preview_rig(preview_coll)

    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))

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

    total_verts = sum(int(v["vertex_count"]) for v in variations)
    total_tris = sum(int(v["triangle_count"]) for v in variations)
    manifest = {
        "species": "Poa alpina (subalpine tussock grass form)",
        "common_name": "Alpine Meadow-Grass / Triund Tussock Turf",
        "unit": "metres",
        "up_axis": "+Y (glTF export_yup=True)",
        "blend_file": str(BLEND_PATH.relative_to(REPO_ROOT)),
        "glb_file": str(GLB_PATH.relative_to(REPO_ROOT)),
        "preview_image": str(PREVIEW_PATH.relative_to(REPO_ROOT)),
        "scale_bar_in_preview_m": 0.50,
        "total_vertices": total_verts,
        "total_triangles": total_tris,
        "materials": [
            {
                "name": "Mat_Poa_Thatch",
                "base_color_linear": [0.205, 0.162, 0.090],
                "roughness": 0.90,
                "double_sided": True,
            },
            {
                "name": "Mat_Poa_Blade_Core",
                "base_color_linear": [0.105, 0.185, 0.068],
                "roughness": 0.76,
                "double_sided": True,
            },
            {
                "name": "Mat_Poa_Blade_Tip",
                "base_color_linear": [0.195, 0.265, 0.092],
                "roughness": 0.70,
                "double_sided": True,
            },
            {
                "name": "Mat_Poa_SeedHead",
                "base_color_linear": [0.440, 0.365, 0.195],
                "roughness": 0.82,
                "double_sided": True,
            },
        ],
        "variations": variations,
        "placement_notes": {
            "target_surface": "Grassy ridge slopes (15%-42% grade), trailside earth verge outside active worn tread (>1.05 m lateral clearance from centerline), and rocky slate crevices around Cotoneaster shrubs.",
            "avoid": "Worn dirt centerline (within ~1.0 m of trail axis) and bare steep cliff faces (>55% slope).",
            "grounding": "Local origin Z=0.0 aligns to ground contact; -0.040 m basal thatch collar prevents floating edges on uneven slopes.",
        },
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
