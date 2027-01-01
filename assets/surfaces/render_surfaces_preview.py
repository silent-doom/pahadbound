"""Render a side-by-side Blender comparison preview of Soil, Alpine Turf, and Kangra Slate.

Each ground panel is 3.0 m x 3.0 m with UV scale = 1.5 (showing 1.5 x 1.5 tiles = true 2.0 m tile scale
and crossing both interior U/V wrap seams) next to a 1.0 m scale bar.

Run with:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python assets/surfaces/render_surfaces_preview.py
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Tuple

import bpy
from mathutils import Vector


REPO_ROOT = Path(__file__).resolve().parents[2]
SURF_DIR = REPO_ROOT / "assets" / "surfaces"
PREVIEW_PATH = SURF_DIR / "surfaces_comparison_preview.png"


def clear_scene() -> None:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for col in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights, bpy.data.images):
        for b in list(col):
            if b.users == 0:
                col.remove(b)


def create_surface_material(prefix: str) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=f"Mat_Preview_{prefix}")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.25

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    # Panel is 3.0 m wide; 1 tile = 2.0 m -> UV * 1.5 crosses the wrap seam cleanly!
    mapping.inputs["Scale"].default_value = (1.5, 1.5, 1.0)
    nt.links.new(tex_coord.outputs["UV"], mapping.inputs["Vector"])

    # Albedo (sRGB)
    img_alb = bpy.data.images.load(str(SURF_DIR / f"{prefix}_albedo.png"))
    img_alb.colorspace_settings.name = "sRGB"
    n_alb = nt.nodes.new("ShaderNodeTexImage")
    n_alb.image = img_alb
    nt.links.new(mapping.outputs["Vector"], n_alb.inputs["Vector"])
    nt.links.new(n_alb.outputs["Color"], bsdf.inputs["Base Color"])

    # Roughness (Non-Color / Linear)
    img_rgh = bpy.data.images.load(str(SURF_DIR / f"{prefix}_roughness.png"))
    img_rgh.colorspace_settings.name = "Non-Color"
    n_rgh = nt.nodes.new("ShaderNodeTexImage")
    n_rgh.image = img_rgh
    nt.links.new(mapping.outputs["Vector"], n_rgh.inputs["Vector"])
    nt.links.new(n_rgh.outputs["Color"], bsdf.inputs["Roughness"])

    # Normal (Non-Color / Linear OpenGL)
    img_nrm = bpy.data.images.load(str(SURF_DIR / f"{prefix}_normal.png"))
    img_nrm.colorspace_settings.name = "Non-Color"
    n_nrm = nt.nodes.new("ShaderNodeTexImage")
    n_nrm.image = img_nrm
    nrm_map = nt.nodes.new("ShaderNodeNormalMap")
    nrm_map.inputs["Strength"].default_value = 0.85
    nt.links.new(mapping.outputs["Vector"], n_nrm.inputs["Vector"])
    nt.links.new(n_nrm.outputs["Color"], nrm_map.inputs["Color"])
    nt.links.new(nrm_map.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def add_slab(name: str, x_pos: float, mat: bpy.types.Material) -> None:
    bpy.ops.mesh.primitive_plane_add(size=3.0, location=(x_pos, 0.0, 0.0))
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)


def main() -> None:
    clear_scene()

    # Three 3.0 m x 3.0 m panels spaced slightly apart: Soil (left), Turf (center), Slate (right)
    add_slab("Preview_Soil", -3.25, create_surface_material("soil"))
    add_slab("Preview_Turf", 0.00, create_surface_material("turf"))
    add_slab("Preview_Slate", 3.25, create_surface_material("slate"))

    # 1.0 m scale bar in foreground
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -1.78, 0.02))
    bar = bpy.context.active_object
    bar.name = "Preview_ScaleBar_1m"
    bar.scale = (1.0, 0.06, 0.04)
    bar_mat = bpy.data.materials.new("Mat_Preview_ScaleBar")
    bar_mat.use_nodes = True
    bsdf = next(n for n in bar_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.82, 0.80, 0.75, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.55
    bar.data.materials.append(bar_mat)

    # Low raking Himalayan sun to clearly showcase normal-map micro-relief & roughness contrast
    sun_data = bpy.data.lights.new("Preview_Sun", type="SUN")
    sun_data.energy = 3.4
    sun_data.angle = math.radians(2.5)
    sun = bpy.data.objects.new("Preview_Sun", sun_data)
    sun.rotation_euler = (math.radians(58.0), math.radians(18.0), math.radians(-38.0))
    bpy.context.scene.collection.objects.link(sun)

    fill_data = bpy.data.lights.new("Preview_Fill", type="AREA")
    fill_data.energy = 120.0
    fill_data.size = 6.0
    fill_data.color = (0.78, 0.86, 1.0)
    fill = bpy.data.objects.new("Preview_Fill", fill_data)
    fill.location = (2.5, -4.5, 4.0)
    fill.rotation_euler = (math.radians(48.0), 0.0, math.radians(28.0))
    bpy.context.scene.collection.objects.link(fill)

    world = bpy.data.worlds.new("Preview_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.35, 0.42, 0.52, 1.0)
    bg.inputs["Strength"].default_value = 0.65

    cam_data = bpy.data.cameras.new("Preview_Cam")
    cam_data.lens = 30.0
    cam = bpy.data.objects.new("Preview_Cam", cam_data)
    cam.location = (0.0, -6.10, 5.45)
    direction = Vector((0.0, -0.15, 0.0)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    scene = bpy.context.scene
    valid_engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    for candidate in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        if candidate in valid_engines:
            scene.render.engine = candidate
            break

    scene.render.resolution_x = 1440
    scene.render.resolution_y = 640
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(PREVIEW_PATH)
    if scene.render.engine == "CYCLES":
        scene.cycles.samples = 32
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
