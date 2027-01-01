# Triund Segment Regional Ground Cover Research

**Target segment:** Triund Ridge segment, Kangra District, Himachal Pradesh, India  
**Segment coordinates & elevation (from `research/trail.md`):** ~`32.262° N, 76.353° E`, elevation `2,795.52 m – 2,841.26 m` ASL, open ridge and oak–rhododendron margin with `15%–42%` grassy slope flanking a `1.9 m` benched dirt tread and `> 42%` exposed slate outcrops.

---

## 1. Selected Species / Vegetation Form

- **Representative species:** *Poa alpina* L. (Alpine Meadow-Grass / Alpine Bluegrass, family Poaceae) representing a **Himalayan subalpine tussock grass tuft** form.
- **Co-occurring Dhauladhar / Himachal turf context (`~2,500–3,000+ m`):** *Themeda anathera* (`700–3,000 m`), *Carex* sedges (e.g., *Carex nubigena*, `2,600–3,800 m` grasslands), *Festuca* spp., and *Kobresia* turf patches.
- **Selection rationale for this vertical slice:**
  1. Densely tufted (`caespitose`) habit without aggressive runners matches patchy grass clumps growing along rocky Triund ridge shoulders, beside *Cotoneaster microphyllus* shrubs, and along dirt trail margins.
  2. Low stature (`10–40 cm` tall tufts/culms) provides realistic micro-scale terrain breakup without obstructing camera sightlines or hiker leg animations.
  3. Solid, tapered low-poly grass blades and dried basal thatch collars render cleanly in Godot `gl_compatibility` without alpha-clip sorting overhead.

---

## 2. Botanical Evidence, Habitat & Morphology

### Ecological context of Triund / Himachal grasslands (~2,800 m ASL)
- Western Himalayan and Dhauladhar grassland zonation surveys place open pastures and high-elevation grassy slopes around **`2,600–3,800 m`** in cold-hardy *Poa*–*Festuca*–*Carex*–*Kobresia* assemblages, bordered slightly lower/warmer by seral *Themeda anathera* (`700–3,000 m`) slopes.
- Grazing by seasonal pastoralists (Gaddis) and heavy trekker foot traffic around Triund tend to keep grass tufts relatively low and compacted near the ridge trail, with taller culms persisting inside rock crevices or un-trampled tussock margins.

### *Poa alpina* traits & realistic scale
- **Elevation range in Himachal Pradesh:** Recorded across high-altitude meadows and passes in Himachal Pradesh (`2,700–5,500 m` noted by Flowers of India).
- **Growth habit:** Densely tufted perennial grass (`caespitose`) arising from fibrous roots, thickened at the base by **persistent, dried fibrous remains of old leaf sheaths** (warm tan/straw thatch collar).
- **Dimensions:**
  - **Culms (seed stems):** Erect or rising `10–40 cm` high (commonly `15–30 cm` in regional Asian floras).
  - **Leaf blades:** Flat, arching `3–12 cm` long and `2–5 mm` wide (wider visually when grouped into low-poly clumps for real-time rendering), tapering abruptly to hooded tips.

---

## 3. Source Links

1. **Flowers of India** — *Alpine Meadow-Grass / Poa alpina* (Himachal Pradesh distribution `2,700–5,500 m`, densely tufted `15–30 cm` perennial habit, persistent fibrous basal leaf-sheaths):  
   https://www.flowersofindia.net/catalog/slides/Alpine%20Meadow-Grass.html
2. **Flora of North America / eFloras** — *Poa alpina* taxonomic description (caespitose habit, persistent basal sheath cluster, `10–40 cm` culms, `3–12 cm` blades):  
   https://www.efloras.org/florataxon.aspx?flora_id=5&taxon_id=200025982
3. **Wikipedia** — *Poa alpina* distribution & tufted alpine meadow ecology:  
   https://en.wikipedia.org/wiki/Poa_alpina
4. **Flowers of India** — *Loonder Grass / Themeda anathera* (co-occurring Western Himalayan mountain slope grass, `700–3,000 m` in Himachal Pradesh):  
   https://www.flowersofindia.net/catalog/slides/Loonder%20Grass.html
5. **CEE India Himalayan Grasslands Resource (`5-parks.pdf`)** — Western Himalayan Zone III alpine/subalpine *Carex*–*Poa*–*Themeda* grassland zonation (`2,600–3,800 m`):  
   https://www.ceeindia.org/CEE-Academy-resouce/PDF/5-parks.pdf
6. **NCBI PMC Study (`PMC12484762`)** — Western Himalayan high-altitude grassland vegetation noting *Carex nubigena* and *Kobresia* turf co-occurrence:  
   https://pmc.ncbi.nlm.nih.gov/articles/PMC12484762/

---

## 4. Explicit Uncertainty & Evidence Scope

- **No species-level grass survey at the exact segment coordinates:** Using *Poa alpina* as the anchor species (`2,700+ m` in Himachal Pradesh) and modeling a subalpine tussock tuft is a **plausible regional ecological inference**, not an identification verified from geotagged Triund ridge specimens. Actual turf along the `346.10 m` trail segment likely mixes multiple local *Poa*, *Festuca*, *Carex*, *Themeda*, and trampled lawn/pasture species depending on aspect and grazing intensity.
- **Stylized low-poly blade geometry:** Individual `2–5 mm` grass blades are broadened (`~1.2–2.2 cm` cluster ribbons) and grouped into `~180–280` triangle tussock variations so each clump reads cleanly from third-person camera distance while staying lightweight in Godot `gl_compatibility`.
