# Triund Hiker Clothing & Equipment Review (`v4` -> `v5`)

**Target trail context:** Upper Triund Ridge segment (`2,795–2,841 m` ASL, Kangra District, Himachal Pradesh, India) — sustained steep switchbacks (`~17–28%` grades) with brisk ridge winds and exposed slate/scree footing.

---

## 1. Practical Himalayan Day-to-Overnight Trekking Gear Reference

1. **Layered Apparel System:**
   - Recommended Himalayan trekking apparel avoids cotton and uses a **moisture-wicking base + breathable mid/outer windproof shell layer** (`3–4` layer principle for rapid elevation/temperature changes on exposed ridges like Triund).
   - **Trousers & boots:** Durable synthetic trekking trousers with **articulated/reinforced knees and ankle scuff panels**, paired with **high-ankle waterproof hiking boots** featuring protective toe rands and deep rubber sole lugs for slate/scree grip.
2. **Backpack Capacity & Ergonomic Fit (`~25–35 L` Daypack / Light Rucksack):**
   - For day or light overnight treks like Triund (`20–30 L` typical daypack load modeled near `8 kg` in `course.gd`), proper load transfer relies on:
     - **Padded hip belt** resting snugly on the **iliac crest** (`~70–80%` load transfer to hips, zero floating gap around the waist).
     - **Contoured shoulder straps** hugging the upper shoulder/chest cleanly without pinching neck skin or floating above the deltoid.
     - **45° load-lifter straps** pulling the upper pack body close to the upper thoracic spine.
     - **Mid-chest sternum strap** keeping shoulder straps centered during climbs and arm swing.

### Reference Links
- **Decathlon India — Trekking Backpacks & Rucksacks Fit Guide** (pack volume sizing `20–30 L` vs multi-day, hip-belt weight transfer `70–80%`, sternum strap stabilization):  
  https://www.decathlon.in/c/trekking-backpacks-rucksacks-26135
- **Reccy — *The Himalayan Trek Packing Guide*** (layering shell jacket, fleece, high-ankle lugged boots):  
  https://www.reccy.in/blogs/get-out-with-reccy/the-himalayan-trek-packing-guide
- **TrekList — Backpacks Fit & Load Lifter Reference**:  
  https://treklist.in/backpacks/

---

## 2. Visual Audit of `v4` & Targeted `v5` Fixes

Inspecting [hiker_review_views_v4.png](../assets/characters/hiker_review_views_v4.png) and [hiker_preview_angles_v4.png](../assets/characters/hiker_preview_angles_v4.png) identified the following artificially blocky or floating features:
1. **Boxy Deltoid Shelves (`Hiker_Jacket`):** Sleeve root cylinders started too high (`Z = 1.380 m`, radius `0.082 m` protruding up to `1.462 m` above the torso shoulder line), forming square shoulder-pad corners.
2. **Floating Waist Belt & Shoulder-Top Strap Artifacts (`Hiker_Backpack`):** The `v4` belt (`Z = 1.00 m`) sat too high and floated `~2–3 cm` forward of the jacket torso in side view; shoulder straps cleared awkwardly near the collarbone and lacked load-lifters.
3. **Rigid Boxy Pack Hull:** Main compartment and pockets used flat rectangular blocks (`add_rounded_box`) rather than a tapered, spine-hugging rucksack contour with angled lid, side pocket bottle, and compression details.
4. **Smooth Seamless Garments:** Jacket, trousers, and boots lacked storm zipper plackets, collar/hood folds, reinforced knee/cuff patches, thigh pocket, rubber toe rands, and clear boot sole welts.

---

## 3. Uncertainties & Scope Limits

- **Representative trekking outfit, not a specific brand scan:** Materials remain procedural solid PBR zones (`Mat_Hiker_Jacket`, `Mat_Hiker_Trousers`, `Mat_Backpack_Fabric`, etc.) without scanned cloth weave textures, fold-simulation wrinkles, or brand logos so vertex counts stay lightweight (`~5–7k` tris) for Godot `gl_compatibility`.
- **Rig & physics contract strictly preserved:** Original `53` Quaternius `Rig` bones, `24 fps` `Idle_Loop` / `Walk_Loop` / `A_TPose`, `1.75 m` nominal frame (`1.76 m` with MakeHuman `hm08` hair), and boot sole clearance (`sole_min_z = 0.0004 m` in `A_TPose`) remain unchanged so [hiker_gait_contacts.json](../assets/characters/hiker_gait_contacts.json) works identically for `v5`.
