#!/usr/bin/env python3
"""Extract reproducible gait contact metadata and foot sole offsets from hiker_character.blend.

Run from repo root:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python assets/characters/extract_gait_contacts.py
"""

import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

CHAR_DIR = Path("/Users/faizanchoudhary/Documents/the_trekking_game/assets/characters")
BLEND_IN = CHAR_DIR / "hiker_character.blend"
OUT_JSON = CHAR_DIR / "hiker_gait_contacts.json"


def get_group_vertex_indices(mesh_obj, group_names: list) -> list:
    idx_map = {vg.name: vg.index for vg in mesh_obj.vertex_groups}
    target_ids = {idx_map[name] for name in group_names if name in idx_map}
    out = []
    for v in mesh_obj.data.vertices:
        for g in v.groups:
            if g.group in target_ids and g.weight > 0.35:
                out.append(v.index)
                break
    return out


def main() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_IN))
    scene = bpy.context.scene
    rig = bpy.data.objects["Rig"]
    mesh = bpy.data.objects["Mannequin"]

    # Measure foot sole offset in bone space and character space in A_TPose (frame 0)
    rig.animation_data.action = bpy.data.actions["A_TPose"]
    scene.frame_set(0)
    deps = bpy.context.evaluated_depsgraph_get()
    me_t = mesh.evaluated_get(deps).data

    foot_specs = {
        "left": {
            "foot_bone": "DEF-foot.L",
            "toe_bone": "DEF-toe.L",
            "shin_bone": "DEF-shin.L",
            "thigh_bone": "DEF-thigh.L",
            "vert_ids": get_group_vertex_indices(mesh, ["DEF-foot.L", "DEF-toe.L"]),
        },
        "right": {
            "foot_bone": "DEF-foot.R",
            "toe_bone": "DEF-toe.R",
            "shin_bone": "DEF-shin.R",
            "thigh_bone": "DEF-thigh.R",
            "vert_ids": get_group_vertex_indices(mesh, ["DEF-foot.R", "DEF-toe.R"]),
        },
    }

    sole_offsets = {}
    for side, spec in foot_specs.items():
        pb_foot = rig.pose.bones[spec["foot_bone"]]
        pb_toe = rig.pose.bones[spec["toe_bone"]]
        foot_world_mat = rig.matrix_world @ pb_foot.matrix
        foot_inv = foot_world_mat.inverted()

        world_pts = [mesh.matrix_world @ me_t.vertices[i].co for i in spec["vert_ids"]]
        min_z = min(p.z for p in world_pts)
        # Heel = most +Y vertices of foot; Toe = most -Y vertices of foot (character faces -Y)
        heel_pts = sorted(world_pts, key=lambda p: p.y, reverse=True)[:12]
        toe_pts = sorted(world_pts, key=lambda p: p.y)[:12]
        sole_pts = [p for p in world_pts if p.z <= min_z + 0.012]
        sole_center = sum(sole_pts, Vector((0, 0, 0))) / max(len(sole_pts), 1)

        # Bone-space offset from DEF-foot.{L,R} head to sole center & lowest sole point
        sole_in_bone = foot_inv @ Vector((sole_center.x, sole_center.y, min_z))
        # Character-space offset from DEF-foot.{L,R} head at rest (A_TPose)
        foot_head_char = rig.matrix_world @ pb_foot.head
        toe_head_char = rig.matrix_world @ pb_toe.head
        sole_from_foot_char = Vector((sole_center.x, sole_center.y, min_z)) - foot_head_char

        sole_offsets[side] = {
            "foot_bone": spec["foot_bone"],
            "toe_bone": spec["toe_bone"],
            "tpose_foot_bone_head_char_space_m": [round(v, 4) for v in foot_head_char],
            "tpose_toe_bone_head_char_space_m": [round(v, 4) for v in toe_head_char],
            "tpose_sole_min_z_char_space_m": round(min_z, 4),
            "sole_below_foot_bone_char_space_m": [round(v, 4) for v in sole_from_foot_char],
            "sole_point_in_foot_bone_space_m": [round(v, 4) for v in sole_in_bone],
            "heel_y_char_space_m": round(sum(p.y for p in heel_pts) / len(heel_pts), 4),
            "toe_y_char_space_m": round(sum(p.y for p in toe_pts) / len(toe_pts), 4),
        }

    # Analyze Walk_Loop (frames 0..32 at 24 fps)
    act_walk = bpy.data.actions["Walk_Loop"]
    rig.animation_data.action = act_walk
    f_start = int(round(act_walk.frame_range[0]))
    f_end = int(round(act_walk.frame_range[1]))
    n_frames = f_end - f_start
    fps = float(scene.render.fps)
    duration_s = n_frames / fps

    samples = []
    for f in range(f_start, f_end + 1):
        scene.frame_set(f)
        deps = bpy.context.evaluated_depsgraph_get()
        me_w = mesh.evaluated_get(deps).data
        phase = (f - f_start) / float(n_frames)
        row = {"frame": f, "phase": round(phase, 4), "time_s": round((f - f_start) / fps, 4)}
        for side, spec in foot_specs.items():
            pts = [mesh.matrix_world @ me_w.vertices[i].co for i in spec["vert_ids"]]
            sole_z = min(p.z for p in pts)
            # Separate heel-end vs toe-end along foot vector (DEF-foot head -> DEF-toe head)
            foot_head = rig.matrix_world @ rig.pose.bones[spec["foot_bone"]].head
            toe_head = rig.matrix_world @ rig.pose.bones[spec["toe_bone"]].head
            foot_dir = (toe_head - foot_head)
            foot_dir.z = 0.0
            if foot_dir.length > 1e-5:
                foot_dir.normalize()
            else:
                foot_dir = Vector((0.0, -1.0, 0.0))
            # Project vertices onto foot forward axis; exclude upper ankle collar (proj < -0.09)
            mid_y = (foot_head.y + toe_head.y) * 0.5
            heel_candidates = [p for p in pts if (p - foot_head).dot(foot_dir) <= 0.03 and p.z <= foot_head.z + 0.01]
            toe_candidates = [p for p in pts if (p - toe_head).dot(foot_dir) >= -0.02]
            heel_z = min(p.z for p in heel_candidates) if heel_candidates else sole_z
            toe_z = min(p.z for p in toe_candidates) if toe_candidates else sole_z
            row[side] = {
                "sole_min_z_m": round(sole_z, 4),
                "heel_min_z_m": round(heel_z, 4),
                "toe_min_z_m": round(toe_z, 4),
                "foot_head_forward_m": round(-foot_head.y, 4),
                "foot_head_z_m": round(foot_head.z, 4),
                "toe_head_forward_m": round(-toe_head.y, 4),
                "toe_head_z_m": round(toe_head.z, 4),
            }
        samples.append(row)

    # Derive contact phases and sliding/penetration metrics per foot
    # Contact threshold: sole_min_z <= 0.015 m (within 1.5 cm of nominal ground Z=0)
    contact_thresh_m = 0.015
    dt = 1.0 / fps
    gait_summary = {}
    nominal_v = 0.9764
    for side in ("left", "right"):
        in_contact = [s[side]["sole_min_z_m"] <= contact_thresh_m for s in samples[:-1]]
        min_z_all = min(s[side]["sole_min_z_m"] for s in samples)
        max_z_all = max(s[side]["sole_min_z_m"] for s in samples)
        # Forward velocities of ankle (foot_head) and toe (toe_head) during cycle
        foot_fwd_vels = [
            (samples[i + 1][side]["foot_head_forward_m"] - samples[i][side]["foot_head_forward_m"]) / dt
            for i in range(n_frames)
        ]
        toe_fwd_vels = [
            (samples[i + 1][side]["toe_head_forward_m"] - samples[i][side]["toe_head_forward_m"]) / dt
            for i in range(n_frames)
        ]

        start_f = next(
            (i for i in range(n_frames) if in_contact[i] and not in_contact[(i - 1) % n_frames]),
            0,
        )
        ordered_contact = [(start_f + k) % n_frames for k in range(n_frames) if in_contact[(start_f + k) % n_frames]]
        end_f = ordered_contact[-1] if ordered_contact else 0
        swing_start_f = (end_f + 1) % n_frames
        swing_end_f = (start_f - 1) % n_frames

        # Flat contact: frames within contact where BOTH heel and toe are <= 0.018 m
        flat_frames = [
            f for f in ordered_contact
            if samples[f][side]["heel_min_z_m"] <= 0.018 and samples[f][side]["toe_min_z_m"] <= 0.018
        ]
        flat_speeds = [-foot_fwd_vels[f] for f in flat_frames[:-1]] if len(flat_frames) > 1 else []
        mean_flat_v = sum(flat_speeds) / len(flat_speeds) if flat_speeds else 0.0
        max_flat_dev = max(abs(v - nominal_v) for v in flat_speeds) if flat_speeds else 0.0

        # Also measure toe-tip sweep speed during terminal stance (after flat_contact through toe_off)
        term_frames = ordered_contact[ordered_contact.index(flat_frames[-1]):] if flat_frames and flat_frames[-1] in ordered_contact else []
        term_toe_speeds = [-toe_fwd_vels[f] for f in term_frames[:-1]] if len(term_frames) > 1 else []
        mean_term_toe_v = sum(term_toe_speeds) / len(term_toe_speeds) if term_toe_speeds else 0.0

        gait_summary[side] = {
            "heel_strike_frame": start_f,
            "heel_strike_phase": round(start_f / n_frames, 4),
            "flat_contact_frames": [flat_frames[0], flat_frames[-1]] if flat_frames else None,
            "flat_contact_phase_range": [
                round(flat_frames[0] / n_frames, 4),
                round(flat_frames[-1] / n_frames, 4),
            ] if flat_frames else None,
            "toe_off_frame": end_f,
            "toe_off_phase": round(end_f / n_frames, 4),
            "swing_frames": [swing_start_f, swing_end_f],
            "swing_phase_range": [
                round(swing_start_f / n_frames, 4),
                round(swing_end_f / n_frames, 4),
            ],
            "duty_factor": round(len(ordered_contact) / float(n_frames), 4),
            "sole_min_z_m": round(min_z_all, 4),
            "sole_max_clearance_m": round(max_z_all, 4),
            "max_ground_penetration_m": round(max(0.0, -min_z_all), 4),
            "flat_contact_sweep_speed_mps": round(mean_flat_v, 4),
            "flat_contact_speed_deviation_from_nominal_mps": round(max_flat_dev, 4),
            "terminal_stance_toe_sweep_speed_mps": round(mean_term_toe_v, 4),
        }

    payload = {
        "asset": "assets/characters/hiker_character.glb",
        "blender_source": "assets/characters/hiker_character.blend",
        "generator_script": "assets/characters/build_hiker_character.py",
        "extractor_script": "assets/characters/extract_gait_contacts.py",
        "clip_names": {
            "blender_action": "Walk_Loop",
            "godot_animation_player": "Walk",
        },
        "timing": {
            "fps": fps,
            "frame_start": f_start,
            "frame_end": f_end,
            "cycle_frames": n_frames,
            "clip_duration_s": round(duration_s, 4),
            "in_place": True,
            "root_motion": False,
            "nominal_stride_length_m": 1.3019,
            "nominal_walk_speed_mps": 0.9764,
        },
        "coordinate_conventions": {
            "blender_character_space": {
                "axes": "+X right-left lateral (left foot at +X), -Y forward, +Z up",
                "origin": "Ground plane at character center (0, 0, 0) in A_TPose",
            },
            "gltf_raw_space": {
                "axes": "+X left, +Y up, +Z forward",
                "origin": "(0, 0, 0) at feet",
            },
            "godot_runtime_space": {
                "note": "With model.rotation.y = PI under CharacterBody3D as in runtime/hiker_visual.gd",
                "axes": "+X right, +Y up, -Z forward",
            },
        },
        "skeleton_bones": {
            "root": "root",
            "hips": "DEF-hips",
            "left_leg": ["DEF-thigh.L", "DEF-shin.L", "DEF-foot.L", "DEF-toe.L"],
            "right_leg": ["DEF-thigh.R", "DEF-shin.R", "DEF-foot.R", "DEF-toe.R"],
        },
        "foot_sole_offsets": sole_offsets,
        "contact_phases": gait_summary,
        "contact_detection_threshold_m": contact_thresh_m,
        "limitations": [
            "Walk_Loop is an authored in-place gait clip with cyclic stance foot sweep; stance sweep speed varies slightly over the contact phase (see max_stance_speed_deviation_from_nominal_mps), so minor foot sliding (~few cm) occurs when played at constant linear CharacterBody3D velocity without foot-locking IK.",
            "Lowest foot mesh vertices dip below Z=0 during stance/push-off (max_ground_penetration_m ~0.025 m). Runtime foot IK raycasts should clamp DEF-foot.L/.R target height to terrain_surface_y + sole_below_foot_bone_m.",
            "Contact windows are derived geometrically from mesh sole height <= 0.015 m rather than force-plate data; adjust contact_detection_threshold_m or phase transitions by +/-1 frame if IK blending requires earlier lock.",
        ],
        "per_frame_samples": samples,
    }

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    print("Gait summary:", json.dumps(gait_summary, indent=2))
    print("Sole offsets:", json.dumps(sole_offsets, indent=2))
    print(f"Saved {OUT_JSON}")


if __name__ == "__main__":
    main()
