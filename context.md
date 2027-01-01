# Feature iteration log

Timestamps use Asia/Kolkata. Append a short entry for each feature iteration, including limitations when relevant.

## 2027-01-01 15:25 IST
- Integrated three Triund shrub variations with deterministic terrain sampling and trail clearance. Toggle with V. Placement is illustrative and needs visual review.
- Added a Godot capture utility for periodic views of the playable course.
- Existing prototype includes Triund terrain, a rigged v4 hiker, slope and load pacing, terrain foot adjustments, and optional detail textures.

## 2027-01-01 15:12 IST (Antigravity)
- Added regional Triund shrub research ([research/vegetation.md](research/vegetation.md)) and 3 lightweight *Cotoneaster microphyllus* variations in [triund_shrub.glb](assets/vegetation/triund_shrub.glb) (`2,074` tris total, `+Y` up, metres, `-0.045 m` root skirt) with preview render and manifest.
- Limitations: species selection is regional inference (`2,000–3,000 m` Himachal range) rather than a site quadrat survey; low-poly faceted pads omit wind-sway attributes and collision meshes.

## 2027-01-01 15:32 IST (Antigravity)
- Added Triund ground-cover research ([research/ground_cover.md](research/ground_cover.md)) and 3 lightweight *Poa alpina* tussock grass variations in [triund_grass_tuft.glb](assets/vegetation/triund_grass_tuft.glb) (`549` tris total across 4 `doubleSided` materials, `+Y` up, metres, `-0.040 m` thatch skirt) with closeup render and manifest.
- Limitations: representative species (`2,700–5,500 m` Himachal range) is regional ecological inference without site quadrat sampling; grass blades are broadened solid ribbons (`158–198` tris per tuft) without wind vertex colors or collision.

## 2027-01-01 15:34 IST
- Integrated three grass tuft variants with deterministic slope and trail clearance filtering. Toggle with B. Godot import and headless startup passed; visual density still needs review.
