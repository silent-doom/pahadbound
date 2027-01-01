# Trekking simulator — first prototype

## Goal

Build one short, credible walking experience on a real trail in India or Nepal. Prioritize terrain, foot placement and believable effort over map size or visual spectacle. Treat realism as something to measure and review.

## First playable slice

- One 200–400 m trail segment, approximately 5–10 minutes including stops.
- Third-person walking, camera orbit, stop, look and reset. One human character with a consistent scale and a modest backpack.
- One terrain patch with surveyed or licensed elevation data, a trail centerline and manually checked surface detail. Include a slope transition and a few obstacles.
- Walking speed responds to grade, load and fatigue. Implement simple energy and recovery estimates as tunable approximations. Show exhaustion through pace and posture where supported by animation. No medical or safety predictions.
- **Load-weighted fatigue & trekking poles (`core/` + `runtime/`):** Fatigue buildup scales nonlinearly with carried pack ratio (`load_kg / body_kg`) so heavy packs (`16+ kg`) tax climbs noticeably faster than light daypacks. Toggleable paired **trekking poles** (`P`) redistribute lower-limb impact and propulsion to the upper body, reducing fatigue accumulation by an evidence-grounded **`15%–25%`** (`~20%` uphill, `~25%` downhill eccentric unloading, `~15%` level) while visibly equipping poles in the hiker's hands.
- **Terrain traction, pack inertia & obstacle physics:** Prevent walking through terrain or climbing implausibly steep faces; model pack-mass inertia on acceleration/braking, downhill gravitational slip above loose slate steepness thresholds (`> ~30°`), and active trekking-pole ground stabilization + downhill braking assistance across embedded steps, dry-stone walls, and low deadfall obstacles.
- Ground contact, slope limits, collision and step handling. Prevent walking through terrain or climbing implausibly steep faces.
- Daylight and a single weather condition. No open world, multiplayer, wildlife or expedition systems in this slice.

## Workflow

1. Select a trail segment and record source, license, coordinate reference system, elevation resolution and uncertainty. Use photographs only with appropriate rights. Confirm the trail alignment against available evidence.
2. Build terrain and a measured scale reference in Blender. Use Blender MCP if available, with saved scene files and repeatable scripts. Export meshes and animations into the runtime engine.
3. Use Godot 4 with Jolt Physics for the initial runtime. Keep Blender as the asset and animation tool. Target the MacBook Air M4 for development and measure performance on the device.
4. Implement a deterministic movement controller and a small effort model. Log distance, elevation change, speed, load, elapsed time and fatigue.
5. Compare against reference measurements and human review. Iterate before expanding the map.

## Responsibilities

| Owner | Work | Deliverable |
| --- | --- | --- |
| Codex, lead | Scope, architecture, integration, runtime physics, tests and review | Working build and acceptance report |
| Antigravity with Gemini | Use Gemini within Antigravity for Blender scene and asset production, trail and movement research, and review of assumptions | Editable scene, source assets, exports and cited research notes |

These are proposed assignments. Gemini operates within Antigravity. Tool access and handoffs must be established before execution. Use a shared repository and separate branches or folders. Codex owns integration and resolves conflicting assumptions. Keep scene editing under one owner at a time.

## Acceptance checks

- Verify world scale and elevation against the selected source, recording its limitations.
- Walk uphill, downhill and across the slope. Check foot sliding, penetration, camera clipping and collision at normal and low frame rates.
- Compare unloaded and loaded walking over the same route. Confirm effort rises with grade and load and recovers during rest. Record parameters and test results.
- Review screenshots and a full traversal against references. Remove repeated props, floating objects and unsupported geographic details.
- Keep data provenance and licenses alongside assets. Label approximations explicitly.

## Immediate next steps

Confirm Blender MCP connectivity and install Godot 4.6 or later for the runtime. Select one documented trail segment with usable data. Agree on source formats and produce a greybox before character detailing.

## Runtime direction

Use GDScript for gameplay and the custom effort model, and Jolt for 3D collisions and rigid bodies. Use Blender Python for asset production. Start with small terrain patches, modest mesh density and simple lighting. Profile on the MacBook Air before adding detailed vegetation or expensive rendering features.

Keep effort calculations in the shared C++ core for eventual Unreal integration. The Godot prototype includes a GDScript fallback. See PORTING.md for build instructions and current limits.
