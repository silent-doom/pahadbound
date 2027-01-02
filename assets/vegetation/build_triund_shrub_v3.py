"""Build lightweight photo-guided Rhododendron shrub v3 with individual drooping leaf whorls.

Preserves triund_shrub.glb (v1) and triund_shrub_v2.glb (v2) untouched.
Replaces v2's solid faceted cushions with crisp 4-triangle folded lanceolate leaves in
terminal radiating whorls matching 8679784957.jpg / 8680899352.jpg close trail silhouettes:
- Individual 12-18 cm drooping lanceolate leaves (35-65 deg drop, central V-midrib fold)
- 6 leaves per terminal whorl, multi-level upper & lower skirt rosettes
- Sparse muted crimson truss florets tucked inside upper foliage
- Double-sided opaque materials (glTF doubleSided=True, zero alpha-sort cost)
- Identical v2 metre scale & buried -0.16..-0.22 m root skirts

Outputs under assets/vegetation/:
- triund_shrub_v3.blend
- triund_shrub_v3.glb (+Y up, metres 1:1)
- triund_shrub_v3.manifest.json
- triund_shrub_v2_vs_v3.png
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
V2_GLB = VEG_DIR / "triund_shrub_v2.glb"
SCALE_REF_GLB = ROOT / "assets" / "terrain" / "triund_ridge_terrain_v4.glb"

OUT_BLEND = VEG_DIR / "triund_shrub_v3.blend"
OUT_GLB = VEG_DIR / "triund_shrub_v3.glb"
OUT_MANIFEST = VEG_DIR / "triund_shrub_v3.manifest.json"
OUT_PREVIEW = VEG_DIR / "triund_shrub_v2_vs_v3.png"


def clear_scene() -> None:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)


def make_mat(
    name: str,
    rgba: tuple[float, float, float, float],
    roughness: float,
    double_sided: bool = False,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = not double_sided
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    if "Base Color" in bsdf.inputs:
        bsdf.inputs["Base Color"].default_value = rgba
    if "Roughness" in bsdf.inputs:
        bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.24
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


def add_lanceolate_leaf(
    bm: bmesh.types.BMesh,
    origin: Vector,
    az: float,
    droop_angle: float,
    length: float,
    width: float,
    roll: float,
    mat_idx: int,
) -> None:
    """Append a crisp 4-triangle folded oval-lanceolate leaf blade (natural rounded-taper tip, non-spiky)."""
    # Shape: slightly broader mid-blade (0.45..0.60 L) & gentle curved V-trough midrib
    hw = width * 0.5
    p_base = Vector((0.0, 0.0, 0.0))
    p_mid_c = Vector((0.0, length * 0.48, length * 0.055))
    p_mid_l = Vector((-hw, length * 0.52, length * 0.095))
    p_mid_r = Vector((hw, length * 0.52, length * 0.095))
    p_tip = Vector((0.0, length * 0.98, -length * 0.16))

    rot = Euler((0.0, 0.0, az), "XYZ").to_matrix() @ Euler((-droop_angle, roll, 0.0), "XYZ").to_matrix()
    xform = Matrix.Translation(origin) @ rot.to_4x4()

    vb = bm.verts.new(xform @ p_base)
    vmc = bm.verts.new(xform @ p_mid_c)
    vml = bm.verts.new(xform @ p_mid_l)
    vmr = bm.verts.new(xform @ p_mid_r)
    vt = bm.verts.new(xform @ p_tip)

    for tri in ((vb, vmc, vml), (vb, vmr, vmc), (vmc, vt, vml), (vmc, vmr, vt)):
        f = bm.faces.new(tri)
        f.material_index = mat_idx
        f.smooth = True


def add_leaf_whorl(
    bm: bmesh.types.BMesh,
    center: Vector,
    whorl_az: float,
    n_leaves: int,
    scale: float,
    mat_idx: int,
    rng: random.Random,
) -> None:
    """Create dense two-tier terminal rosette (upper spreading + lower drooping lanceolate blades)."""
    n_upper = max(3, n_leaves // 2)
    n_lower = n_leaves - n_upper
    for i in range(n_upper):
        az = whorl_az + (i / float(n_upper)) * math.tau + rng.uniform(-0.24, 0.24)
        droop = rng.uniform(math.radians(14.0), math.radians(32.0))
        leaf_len = scale * rng.uniform(0.20, 0.26)
        leaf_w = leaf_len * rng.uniform(0.36, 0.44)
        roll = rng.uniform(-0.22, 0.22)
        p_pet = center + Vector((math.cos(az) * 0.012, math.sin(az) * 0.012, rng.uniform(0.010, 0.028)))
        add_lanceolate_leaf(bm, p_pet, az, droop, leaf_len, leaf_w, roll, mat_idx)
    for i in range(n_lower):
        az = whorl_az + ((i + 0.5) / float(n_lower)) * math.tau + rng.uniform(-0.24, 0.24)
        droop = rng.uniform(math.radians(40.0), math.radians(64.0))
        leaf_len = scale * rng.uniform(0.23, 0.30)
        leaf_w = leaf_len * rng.uniform(0.36, 0.44)
        roll = rng.uniform(-0.22, 0.22)
        p_pet = center + Vector((math.cos(az) * 0.016, math.sin(az) * 0.016, rng.uniform(-0.022, 0.005)))
        add_lanceolate_leaf(bm, p_pet, az, droop, leaf_len, leaf_w, roll, mat_idx)


def add_blossom_truss(bm: bmesh.types.BMesh, pos: Vector, mat_idx: int, rng: random.Random) -> None:
    """Create compact sparse Rhododendron crimson floret truss (4 tiny overlapping cupped petals = 16 tris)."""
    for k in range(4):
        ang = (k / 4.0) * math.tau + rng.uniform(-0.3, 0.3)
        sub_pos = pos + Vector((math.cos(ang) * 0.028, math.sin(ang) * 0.028, rng.uniform(-0.008, 0.014)))
        res = bmesh.ops.create_icosphere(bm, subdivisions=0, radius=0.028)
        xform = Matrix.Translation(sub_pos)
        vset = set(res["verts"])
        for v in res["verts"]:
            v.co = xform @ v.co
        for f in bm.faces:
            if all(v in vset for v in f.verts):
                f.material_index = mat_idx


def build_leafy_rhodo(
    name: str,
    target_height: float,
    spread_xy: float,
    skirt_depth: float,
    n_stems: int,
    whorls_per_stem: int,
    leaves_per_whorl: int,
    n_blossoms: int,
    leaf_scale: float,
    seed: int,
    mats: list[bpy.types.Material],
    coll,
) -> tuple[bpy.types.Object, dict]:
    rng = random.Random(seed)
    bm = bmesh.new()

    # Buried central root collar (-skirt_depth .. +0.06 m)
    add_branch_segment(
        bm,
        Vector((0.0, 0.0, -skirt_depth)),
        Vector((0.0, 0.0, 0.06)),
        spread_xy * 0.060,
        spread_xy * 0.038,
        mat_idx=0,
        sides=5,
    )

    whorl_nodes = []
    for s_idx in range(n_stems):
        base_az = (s_idx / float(n_stems)) * math.tau + rng.uniform(-0.30, 0.30)
        reach = spread_xy * rng.uniform(0.30, 0.44)
        top_z = target_height * rng.uniform(0.65, 0.94)

        p_root = Vector((math.cos(base_az) * 0.03, math.sin(base_az) * 0.03, -skirt_depth * 0.85))
        p_mid = Vector((
            math.cos(base_az) * reach * 0.45 + rng.uniform(-0.05, 0.05),
            math.sin(base_az) * reach * 0.45 + rng.uniform(-0.05, 0.05),
            top_z * rng.uniform(0.34, 0.50),
        ))
        p_tip = Vector((math.cos(base_az) * reach, math.sin(base_az) * reach, top_z))
        stem_r = 0.024 + 0.008 * (target_height / 1.5)
        add_branch_segment(bm, p_root, p_mid, stem_r * 1.15, stem_r * 0.72, mat_idx=0, sides=5)
        add_branch_segment(bm, p_mid, p_tip, stem_r * 0.72, stem_r * 0.38, mat_idx=0, sides=5)
        whorl_nodes.append((p_tip, base_az, top_z))

        # Fork lateral twigs across lower, mid, and upper canopy shells so foliage overlaps densely
        for w_i in range(whorls_per_stem):
            is_lower = (w_i == 0)
            twig_az = base_az + rng.choice([-1.0, 1.0]) * rng.uniform(0.35, 1.05)
            twig_reach = reach * (rng.uniform(0.42, 0.72) if is_lower else rng.uniform(0.30, 0.56))
            p_origin = p_mid if is_lower else p_mid.lerp(p_tip, rng.uniform(0.25, 0.78))
            twig_z = (top_z * rng.uniform(0.26, 0.44)) if is_lower else min(target_height * 0.98, p_origin.z + top_z * rng.uniform(0.18, 0.38))
            p_sub = Vector((
                p_origin.x + math.cos(twig_az) * twig_reach,
                p_origin.y + math.sin(twig_az) * twig_reach,
                twig_z,
            ))
            add_branch_segment(bm, p_origin, p_sub, stem_r * 0.46, stem_r * 0.22, mat_idx=0, sides=4)
            whorl_nodes.append((p_sub, twig_az, p_sub.z))

    # Central crown + inner fill forks to knit the shrub canopy together
    for c_i in range(4):
        c_az = (c_i / 4.0) * math.tau + rng.uniform(-0.35, 0.35)
        c_r = spread_xy * rng.uniform(0.10, 0.22)
        c_top = Vector((math.cos(c_az) * c_r, math.sin(c_az) * c_r, target_height * rng.uniform(0.62, 0.96)))
        add_branch_segment(bm, Vector((0.0, 0.0, 0.14)), c_top, 0.020, 0.010, mat_idx=0, sides=4)
        whorl_nodes.append((c_top, c_az, c_top.z))

    blossom_anchors = []
    for pos, az, z_h in whorl_nodes:
        # Sunlit top/outer whorls use bright olive blade (mat 2); shaded lower/inner whorls use deep forest green (mat 1)
        mat_leaf = 2 if (z_h > target_height * 0.52 or rng.random() > 0.45) else 1
        add_leaf_whorl(bm, pos, az, leaves_per_whorl, leaf_scale, mat_leaf, rng)
        if z_h > target_height * 0.58:
            blossom_anchors.append(pos + Vector((0.0, 0.0, 0.032)))

    rng.shuffle(blossom_anchors)
    for b_pos in blossom_anchors[:n_blossoms]:
        add_blossom_truss(bm, b_pos, mat_idx=3, rng=rng)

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
        "whorl_count": len(whorl_nodes),
        "individual_leaf_count": len(whorl_nodes) * leaves_per_whorl,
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
    coll = bpy.data.collections.new("TriundRhodoLeafyV3")
    bpy.context.scene.collection.children.link(coll)

    mat_bark = make_mat("Mat_Rhodo_Bark_Mossy", (0.125, 0.098, 0.072, 1.0), 0.92, double_sided=False)
    mat_leaf_dark = make_mat("Mat_Rhodo_Leaf_Inner", (0.048, 0.084, 0.038, 1.0), 0.78, double_sided=True)
    mat_leaf_olive = make_mat("Mat_Rhodo_Leaf_Sunlit", (0.118, 0.162, 0.072, 1.0), 0.62, double_sided=True)
    mat_blossom = make_mat("Mat_Rhodo_Crimson_Truss", (0.480, 0.075, 0.105, 1.0), 0.56, double_sided=False)
    mats = [mat_bark, mat_leaf_dark, mat_leaf_olive, mat_blossom]

    # (name, height, spread, skirt, stems, whorls/stem, leaves/whorl, blossoms, leaf_scale, seed)
    specs = [
        ("Triund_Rhodo_Leafy_01", 1.32, 1.48, 0.18, 5, 4, 8, 3, 1.15, 901),
        ("Triund_Rhodo_Leafy_02", 1.68, 1.88, 0.22, 6, 4, 8, 4, 1.22, 902),
        ("Triund_Rhodo_Leafy_03", 0.95, 1.15, 0.16, 4, 4, 7, 2, 1.05, 903),
    ]
    objs = []
    infos = []
    for spec in specs:
        obj, info = build_leafy_rhodo(*spec, mats, coll)
        objs.append(obj)
        infos.append(info)

    manifest = {
        "species": "Rhododendron arboreum (individual lanceolate leaf-whorl understory)",
        "version": "v3",
        "unit": "metres",
        "up_axis": "+Y (glTF export_yup=True)",
        "blend_file": "assets/vegetation/triund_shrub_v3.blend",
        "glb_file": "assets/vegetation/triund_shrub_v3.glb",
        "preview_image": "assets/vegetation/triund_shrub_v2_vs_v3.png",
        "total_vertices": sum(i["vertex_count"] for i in infos),
        "total_triangles": sum(i["triangle_count"] for i in infos),
        "rendering_budget": {
            "per_instance_triangles_range": [min(i["triangle_count"] for i in infos), max(i["triangle_count"] for i in infos)],
            "alpha_cutout_required": False,
            "double_sided_leaf_materials": ["Mat_Rhodo_Leaf_Inner", "Mat_Rhodo_Leaf_Sunlit"],
            "estimated_scene_triangles_at_45_instances": round(sum(i["triangle_count"] for i in infos) / 3.0 * 45),
        },
        "variations": infos,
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

    # Build close trailside comparison preview matching captures/latest.png distance (~2.5-3.2 m):
    # Top: v3 Triund_Rhodo_Leafy_01 & 03 close-up showing individual drooping leaf silhouettes
    # Bottom: side-by-side comparison v2 faceted cushion (left) vs v3 leafy whorl bush (right) beside 1.75 m ScaleRef
    bpy.ops.mesh.primitive_plane_add(size=18.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.data.materials.append(make_mat("Mat_ShrubFloor", (0.24, 0.25, 0.19, 1.0), 0.94))

    if SCALE_REF_GLB.is_file():
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(SCALE_REF_GLB))
        for o in set(bpy.data.objects) - before:
            if o.name.startswith("ScaleRef_Hiker"):
                o.location = (-2.6, 0.0, 0.0)
                o.rotation_euler = (0.0, 0.0, 0.0)
            else:
                bpy.data.objects.remove(o, do_unlink=True)

    if V2_GLB.is_file():
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(V2_GLB))
        v2_meshes = [o for o in (set(bpy.data.objects) - before) if o.type == "MESH"]
        for vo in v2_meshes:
            if "01" in vo.name:
                vo.location = (-1.15, 0.0, 0.0)
            else:
                vo.location = (0.0, 0.0, -20.0)

    # Space v3 variants cleanly at Z=0: 01 beside v2, 03 and 02 next right
    objs[0].location = (0.75, 0.0, 0.0)
    objs[1].location = (2.80, 0.0, 0.0)
    objs[2].location = (4.60, 0.0, 0.0)

    sun_data = bpy.data.lights.new("ShrubV3_Sun", type="SUN")
    sun_data.energy = 3.2
    sun = bpy.data.objects.new("ShrubV3_Sun", sun_data)
    sun.rotation_euler = (math.radians(52.0), math.radians(16.0), math.radians(-32.0))
    coll.objects.link(sun)

    world = bpy.data.worlds.new("ShrubV3_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.34, 0.45, 0.62, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    cam_data = bpy.data.cameras.new("ShrubV3_Cam")
    cam_data.lens = 38.0
    cam = bpy.data.objects.new("ShrubV3_Cam", cam_data)
    coll.objects.link(cam)
    scene = bpy.context.scene
    scene.camera = cam
    valid_engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    for candidate in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        if candidate in valid_engines:
            scene.render.engine = candidate
            break
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 520
    scene.render.image_settings.file_format = "PNG"

    shots = [
        # Shot 1 (Bottom): Scale comparison: ScaleRef (-2.6) vs v2 cushion (-1.15) vs v3 leafy (0.75)
        (Vector((-0.90, -5.10, 1.25)), Vector((-0.80, 0.0, 0.68)), "_tmp_v3s1.png"),
        # Shot 2 (Top): Tight trailside closeup (~2.4 m) of v3 Triund_Rhodo_Leafy_01 individual leaf whorls
        (Vector((0.75, -2.35, 1.10)), Vector((0.75, 0.0, 0.72)), "_tmp_v3s2.png"),
    ]
    arrays = []
    for eye, tgt, fn in shots:
        cam.location = eye
        cam.rotation_euler = (tgt - eye).to_track_quat("-Z", "Y").to_euler()
        tp = VEG_DIR / fn
        scene.render.filepath = str(tp)
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(str(tp))
        arrays.append(np.array(im.pixels[:], dtype=np.float32).reshape(520, 1440, 4))
        bpy.data.images.remove(im)
        tp.unlink(missing_ok=True)

    div = np.ones((4, 1440, 4), dtype=np.float32) * 0.92
    div[:, :, 3] = 1.0
    combined = np.concatenate([arrays[1], div, arrays[0]], axis=0)
    out_im = bpy.data.images.new("ShrubV2VsV3", width=1440, height=520 * 2 + 4, alpha=True)
    out_im.pixels.foreach_set(combined.ravel())
    out_im.filepath_raw = str(OUT_PREVIEW)
    out_im.file_format = "PNG"
    out_im.save()
    bpy.data.images.remove(out_im)

    OUT_MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Exported {OUT_GLB} ({manifest['total_triangles']} tris across 3 variants)")


if __name__ == "__main__":
    main()
