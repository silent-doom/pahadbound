"""Run Godot's headless acceptance checks with bounded execution time."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
MAC_GODOT = Path("/Applications/Godot.app/Contents/MacOS/Godot")
TESTS = (
    "effort_test", "live_fatigue_pace_test", "slope_fatigue_pace_test", "course_smoke_test", "course_acceptance_test",
    "step_climb_test", "step_presentation_test", "live_step_test", "step_surface_audit",
    "camera_collision_test", "camera_motion_test", "camera_controls_test", "foot_contact_test",
    "sole_contact_test", "live_sole_contact_test", "foot_pose_continuity_test", "tread_lookahead_audit", "pole_physics_test",
    "baked_rock_geometry_test", "terrain_surface_alignment_test", "outcrop_test", "boulder_clearance_test", "meadow_test", "tree_integration_test", "reset_contacts_test", "visibility_controls_test",
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", default=os.environ.get("GODOT"))
    parser.add_argument("--quick", action="store_true", help="Skip the full route traversal")
    args = parser.parse_args()
    godot = args.godot or shutil.which("godot") or (str(MAC_GODOT) if MAC_GODOT.exists() else None)
    if not godot:
        parser.error("Set GODOT or pass --godot to the Godot executable")
    checks = [(name, []) for name in TESTS]
    if not args.quick:
        checks.append(("trail_follow_test", ["--", "--full"]))
    failed = 0
    for name, extra in checks:
        command = [godot, "--headless", "--fixed-fps", "60", "--path", str(ROOT),
                   "--script", f"res://tests/{name}.gd", *extra]
        start = time.monotonic()
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=90)
            output = result.stdout + result.stderr
            passed = result.returncode == 0 and "SCRIPT ERROR:" not in output and "Failed to load script" not in output
        except subprocess.TimeoutExpired:
            output, passed = "Timed out after 90 seconds", False
        except OSError as exc:
            print(f"Cannot run Godot: {exc}", file=sys.stderr)
            return 1
        print(f"{'PASS' if passed else 'FAIL'} {name} ({time.monotonic() - start:.1f}s)", flush=True)
        if not passed:
            failed += 1
            print("\n".join(output.splitlines()[-25:]), flush=True)
    print(f"{len(checks) - failed}/{len(checks)} checks passed")
    return int(failed > 0)


if __name__ == "__main__":
    raise SystemExit(main())
