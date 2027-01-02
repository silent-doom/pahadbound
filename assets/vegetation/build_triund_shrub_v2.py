"""Build lightweight, photo-guided Rhododendron arboreum understory shrub variations (v2).

Preserves assets/vegetation/triund_shrub.glb (v1, Cotoneaster cushions) untouched.

Builds 3 multi-stemmed understory bushes (~0.88-1.65 m tall, 1.20-2.05 m wide) bridging
between ground cushions and canopy trees on the wooded lower/mid approach:
- Triund_Rhodo_Understory_01: ~1.25 m banked multi-stem shrub (-0.18 m buried root skirt)
- Triund_Rhodo_Understory_02: ~1.65 m broad layered thicket clump (-0.22 m buried root skirt)
- Triund_Rhodo_Understory_03: ~0.88 m compact upper-flank bush (-0.16 m buried root skirt)

Outputs under assets/vegetation/:
- triund_shrub_v2.blend
- triund_shrub_v2.glb (+Y up, metres 1:1)
- triund_shrub_v2.manifest.json
- triund_shrub_v1_vs_v2.png
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
import numpy as np


ROOT = Path(__file__).resolve().parents[2]
VEG_DIR = ROOT / "assets" / "vegetation"
V1_GLB = VEG_DIR / "triund_shrub.glb"
SCALE_REF_GLB = ROOT / "assets" / "terrain" / "triund_ridge_terrain_v4.glb"

OUT_BLEND = VEG_DIR / "triund_shrub_v2.blend"
OUT_GLB = VEG_DIR / "triund_shrub_v2.glb"
OUT_MANIFEST = VEG_DIR / "triund_shrub_v2.manifest.json"
OUT_PREVIEW = VEG_DIR / "triund_shrub_v1_vs_v2.png"


def clear_scene() -> None:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)


def make_mat(name: str, rgba: tuple[float, float, float, float], roughness: float) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    if "Base Color" in bsdf.inputs:
        bsdf.inputs["Base Color"].default_value = rgba
    if "Roughness" in bsdf.inputs:
        bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.22
    return mat


def add_branch_segment(
    bm: bmesh.types.BMesh,
    p0: Vector,
    p1: Vector,
    r0: float,
    r1: float,
    mat_idx: int,
    sides: int = 5,
) -> None:
    axis = p1 - p0
    length = axis.length
    if length < 1e-4:
        return
    q = axis.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    xform = Matrix.Translation(0.5 * (p0 + p1)) @ q
    res = bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=True,
        segments=sides,
        radius1=r0,
        radius2=r1,
        depth=length,
    )
    vset = set(res["verts"])
    for v in res["verts"]:
        v.co = xform @ v.co
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx


def add_foliage_rosette(
    bm: bmesh.types.BMesh,
    center: Vector,
    radius_xy: float,
    height_z: float,
    rot_euler: Euler,
    mat_idx: int,
    rng: random.Random,
    subdiv: int = 1,
) -> None:
    """Create flattened, asymmetric Rhododendron rosette cluster (icosphere subdiv=1 -> ~80 tris / lightweight)."""
    res = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    xform = Matrix.Translation(center) @ rot_euler.to_matrix().to_4x4()
    vset = set(res["verts"])
    for v in res["verts"]:
        p = v.co.copy()
        # Slightly domed top, flat drooping rim like leathery Rhododendron leaf whorls
        if p.z < 0.0:
            p.z *= 0.45
        jit = 1.0 + rng.uniform(-0.14, 0.14)
        p.x *= radius_xy * jit
        p.y *= radius_xy * rng.uniform(0.84, 1.12)
        p.z *= height_z * rng.uniform(0.85, 1.10)
        v.co = xform @ p
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx


def build_rhodo_understory(
    name: str,
    target_height: float,
    spread_xy: float,
    skirt_depth: float,
    n_stems: int,
    rosettes_per_stem: int,
    n_blossoms: int,
    seed: int,
    mats: list[bpy.types.Material],
    coll,
) -> tuple[bpy.types.Object, dict]:
    """Build multi-stemmed spreading Rhododendron understory clump with buried root collar."""
    rng = random.Random(seed)
    bm = bmesh.new()

    # 1. Buried central gnarled root collar & flared buttresses (-skirt_depth .. +0.06 m)
    add_branch_segment(
        bm,
        Vector((0.0, 0.0, -skirt_depth)),
        Vector((0.0, 0.0, 0.08)),
        spread_xy * 0.085,
        spread_xy * 0.055,
        mat_idx=0,
        sides=6,
    )

    rosette_anchors = []
    for s_idx in range(n_stems):
        base_az = (s_idx / float(n_stems)) * math.tau + rng.uniform(-0.32, 0.32)
        reach = spread_xy * rng.uniform(0.32, 0.48)
        top_z = target_height * rng.uniform(0.66, 0.94)

        p_root = Vector((math.cos(base_az) * 0.04, math.sin(base_az) * 0.04, -skirt_depth * 0.85))
        p_mid = Vector((
            math.cos(base_az) * reach * 0.46 + rng.uniform(-0.06, 0.06),
            math.sin(base_az) * reach * 0.46 + rng.uniform(-0.06, 0.06),
            top_z * rng.uniform(0.38, 0.55),
        ))
        p_tip = Vector((
            math.cos(base_az) * reach,
            math.sin(base_az) * reach,
            top_z,
        ))
        stem_r = 0.032 + 0.012 * (target_height / 1.5)
        add_branch_segment(bm, p_root, p_mid, stem_r * 1.15, stem_r * 0.78, mat_idx=0, sides=5)
        add_branch_segment(bm, p_mid, p_tip, stem_r * 0.78, stem_r * 0.44, mat_idx=0, sides=5)

        rosette_anchors.append((p_tip, base_az, top_z))
        # Lower/mid skirt rosette hugging the hillside so stems don't look bare near ground
        if s_idx % 2 == 0 or n_stems <= 4:
            rosette_anchors.append((p_mid + Vector((math.cos(base_az) * 0.08, math.sin(base_az) * 0.08, -0.04)), base_az, p_mid.z))
        # Fork secondary lateral twig off mid-stem
        for sub_i in range(max(1, rosettes_per_stem - 1)):
            sub_az = base_az + rng.choice([-1.0, 1.0]) * rng.uniform(0.45, 0.95)
            sub_reach = reach * rng.uniform(0.55, 0.95)
            p_sub = p_mid + Vector((
                math.cos(sub_az) * sub_reach * 0.55,
                math.sin(sub_az) * sub_reach * 0.55,
                top_z * rng.uniform(0.18, 0.36),
            ))
            add_branch_segment(bm, p_mid, p_sub, stem_r * 0.62, stem_r * 0.32, mat_idx=0, sides=4)
            rosette_anchors.append((p_sub, sub_az, p_sub.z))

    # Add central crown stem tip to fill core canopy naturally
    crown_tip = Vector((rng.uniform(-0.08, 0.08), rng.uniform(-0.08, 0.08), target_height * 0.92))
    add_branch_segment(bm, Vector((0.0, 0.0, 0.04)), crown_tip, 0.034, 0.018, mat_idx=0, sides=5)
    rosette_anchors.append((crown_tip, rng.uniform(0.0, math.tau), crown_tip.z))

    # 2. Layered Rhododendron rosette clusters (subdiv=1 icospheres keep ~300-450 tris per bush!)
    blossom_candidates = []
    for idx, (anchor, az, z_h) in enumerate(rosette_anchors):
        # Lower/inner tier -> darker evergreen leaf core (mat 1); outer/upper -> warm olive leaf tip (mat 2)
        r_xy = spread_xy * rng.uniform(0.20, 0.27)
        r_z = target_height * rng.uniform(0.14, 0.20)
        mat_leaf = 2 if (z_h > target_height * 0.58 or rng.random() > 0.45) else 1
        tilt = Euler((rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18), az), "XYZ")
        add_foliage_rosette(bm, anchor, r_xy, r_z, tilt, mat_leaf, rng, subdiv=1)
        if z_h > target_height * 0.48:
            blossom_candidates.append(anchor + Vector((math.cos(az) * r_xy * 0.48, math.sin(az) * r_xy * 0.48, r_z * 0.88)))

    # 3. Sparse April crimson truss accents (small low-poly Octahedral clusters <= 5% tri budget)
    rng.shuffle(blossom_candidates)
    for b_pos in blossom_candidates[:n_blossoms]:
        b_res = bmesh.ops.create_icosphere(bm, subdivisions=0, radius=1.0)
        b_mat = Matrix.Translation(b_pos)
        b_set = set(b_res["verts"])
        for v in b_res["verts"]:
            v.co = b_mat @ Vector((v.co.x * 0.068, v.co.y * 0.068, v.co.z * 0.056))
        for f in bm.faces:
            if all(v in b_set for v in f.verts):
                f.material_index = 3

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    coll.objects.link(obj)

    xs = [v.co.x for v in mesh.vertices]
    ys = [v.co.y for v in mesh.vertices]
    zs = [v.co.z for v in mesh.vertices]
    tris = sum(max(len(p.vertices) - 2, 1) for p in mesh.polygons)
    info = {
        "name": name,
        "mesh_name": mesh.name,
        "vertex_count": len(mesh.vertices),
        "triangle_count": tris,
        "glb_bounds_min_m": [round(min(xs), 3), round(min(zs), 3), round(-max(ys), 3)],
        "glb_bounds_max_m": [round(max(xs), 3), round(max(zs), 3), round(-min(ys), 3)],
        "dimensions_m": [round(max(xs) - min(xs), 3), round(max(zs) - min(zs), 3), round(max(ys) - min(ys), 3)],
        "height_above_ground_m": round(max(zs), 3),
        "root_skirt_depth_m": round(abs(min(zs)), 3),
    }
    return obj, info


def main() -> None:
    clear_scene()
    VEG_DIR.mkdir(parents=True, exist_ok=True)
    coll = bpy.data.collections.new("TriundRhodoUnderstoryV2")
    bpy.context.scene.collection.children.link(coll)

    # Calibrated against geotagged 8679784957/8680899352 swatches (restrained olive + deep evergreen + spring crimson trusses)
    mat_bark = make_mat("Mat_Rhodo_Bark_Mossy", (0.125, 0.098, 0.072, 1.0), 0.92)
    mat_leaf_dark = make_mat("Mat_Rhodo_Foliage_Deep", (0.055, 0.092, 0.044, 1.0), 0.80)
    mat_leaf_olive = make_mat("Mat_Rhodo_Foliage_Olive", (0.105, 0.145, 0.068, 1.0), 0.74)
    mat_blossom = make_mat("Mat_Rhodo_Crimson_Truss", (0.480, 0.075, 0.105, 1.0), 0.56)
    mats = [mat_bark, mat_leaf_dark, mat_leaf_olive, mat_blossom]

    specs = [
        ("Triund_Rhodo_Understory_01", 1.25, 1.55, 0.18, 5, 2, 4, 801),
        ("Triund_Rhodo_Understory_02", 1.65, 2.05, 0.22, 6, 2, 5, 802),
        ("Triund_Rhodo_Understory_03", 0.88, 1.20, 0.16, 4, 2, 2, 803),
    ]
    objs = []
    infos = []
    for name, h, sp, sk, ns, rps, nb, sd in specs:
        obj, info = build_rhodo_understory(name, h, sp, sk, ns, rps, nb, sd, mats, coll)
        objs.append(obj)
        infos.append(info)

    # Space cleanly side by side for blend viewport + GLB origins zeroed?
    # Note: keep each mesh exported centered around its own origin (location=(0,0,0)) for MultiMeshInstance3D scattering!
    manifest = {
        "species": "Rhododendron arboreum (understory thicket growth form)",
        "version": "v2",
        "unit": "metres",
        "up_axis": "+Y (glTF export_yup=True)",
        "blend_file": "assets/vegetation/triund_shrub_v2.blend",
        "glb_file": "assets/vegetation/triund_shrub_v2.glb",
        "preview_image": "assets/vegetation/triund_shrub_v1_vs_v2.png",
        "total_vertices": sum(i["vertex_count"] for i in infos),
        "total_triangles": sum(i["triangle_count"] for i in infos),
        "variations": infos,
        "placement_recommendation": {
            "primary_zone": "Lower/mid wooded approach flanks (Z_world < 20 m, trail distance 1.5-10.0 m, slope 18-42 deg / normal.y in [0.74, 0.95])",
            "transition_zone": "Z_world in [20, 28 m]: Understory_03 only, sparse along rock shelves; Z_world > 28 m open meadow clearing.",
            "recommended_count": "35-55 instances clustered in loose pockets (min spacing 2.2-3.0 m), complementing v1 Cotoneaster cushions.",
            "uncertainty_note": "Photographically supported by 2013-04-22 geotagged refs 76-211 m west of corridor (CC BY-SA 2.0); exact stem count inside upper 346 m and non-April bloom coverage remain inferred.",
        },
    }

    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=str(OUT_GLB),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
    )
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_BLEND))

    # Build 2-panel comparison render:
    # Panel 1: Scale lineup (ScaleRef 1.75m, v1 Cotoneaster shrubs, v2 Rhodo_Understory_01/02/03) on Z=0 ground
    # Panel 2: Tight 3/4 closeup of v2 multi-stem gnarled bark, buried skirts, olive rosettes & crimson blossoms
    bpy.ops.mesh.primitive_plane_add(size=18.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.data.materials.append(make_mat("Mat_ShrubFloor", (0.24, 0.25, 0.19, 1.0), 0.94))

    # Import ScaleRef_Hiker and v1 shrubs solely for studio comparison image
    if SCALE_REF_GLB.is_file():
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(SCALE_REF_GLB))
        for o in set(bpy.data.objects) - before:
            if o.name.startswith("ScaleRef_Hiker"):
                o.location = (-3.2, 0.0, 0.0)
                o.rotation_euler = (0.0, 0.0, 0.0)
            else:
                bpy.data.objects.remove(o, do_unlink=True)

    if V1_GLB.is_file():
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(V1_GLB))
        v1_meshes = [o for o in (set(bpy.data.objects) - before) if o.type == "MESH"]
        for i, vo in enumerate(v1_meshes[:3]):
            vo.location = (-2.1 + i * 0.55, 0.0, 0.0)

    # Space v2 shrubs cleanly beside v1 in Panel 1 (X = -0.2, 1.5, 3.0)
    objs[2].location = (-0.25, 0.0, 0.0)  # 0.88m bush next to 0.33m v1 cushion -> clear scale progression
    objs[0].location = (1.25, 0.0, 0.0)   # 1.25m
    objs[1].location = (3.10, 0.0, 0.0)   # 1.65m

    sun_data = bpy.data.lights.new("ShrubV2_Sun", type="SUN")
    sun_data.energy = 3.2
    sun = bpy.data.objects.new("ShrubV2_Sun", sun_data)
    sun.rotation_euler = (math.radians(52.0), math.radians(16.0), math.radians(-32.0))
    coll.objects.link(sun)

    world = bpy.data.worlds.new("ShrubV2_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.34, 0.45, 0.62, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    cam_data = bpy.data.cameras.new("ShrubV2_Cam")
    cam_data.lens = 38.0
    cam = bpy.data.objects.new("ShrubV2_Cam", cam_data)
    coll.objects.link(cam)
    scene = bpy.context.scene
    scene.camera = cam
    valid_engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    for candidate in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        if candidate in valid_engines:
            scene.render.engine = candidate
            break
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 480
    scene.render.image_settings.file_format = "PNG"

    shots = [
        (Vector((0.0, -7.8, 1.65)), Vector((0.0, 0.0, 0.72)), "_tmp_s1.png"),
        (Vector((1.85, -3.9, 1.15)), Vector((1.70, 0.0, 0.70)), "_tmp_s2.png"),
    ]
    arrays = []
    for eye, tgt, fn in shots:
        cam.location = eye
        cam.rotation_euler = (tgt - eye).to_track_quat("-Z", "Y").to_euler()
        tp = VEG_DIR / fn
        scene.render.filepath = str(tp)
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(str(tp))
        arrays.append(np.array(im.pixels[:], dtype=np.float32).reshape(480, 1440, 4))
        bpy.data.images.remove(im)
        tp.unlink(missing_ok=True)

    div = np.ones((4, 1440, 4), dtype=np.float32) * 0.92
    div[:, :, 3] = 1.0
    combined = np.concatenate([arrays[1], div, arrays[0]], axis=0)
    out_im = bpy.data.images.new("ShrubV1VsV2", width=1440, height=480 * 2 + 4, alpha=True)
    out_im.pixels.foreach_set(combined.ravel())
    out_im.filepath_raw = str(OUT_PREVIEW)
    out_im.file_format = "PNG"
    out_im.save()
    bpy.data.images.remove(out_im)

    OUT_MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Exported {OUT_GLB} ({manifest['total_triangles']} tris across 3 Rhododendron understory variants)")


if __name__ == "__main__":
    main()
