# Triund Segment Regional Vegetation Research

**Target segment:** Triund Ridge segment, Kangra District, Himachal Pradesh, India  
**Segment coordinates & elevation (from `research/trail.md`):** ~`32.262° N, 76.353° E`, elevation `2,795.52 m – 2,841.26 m` ASL, length `346.10 m`, open ridge/edge-of-forest rocky & grassy corridor (`> 42%` steep slate exposures beside `15%–42%` grassy hillside and `~1.9 m` benched dirt tread).

---

## 1. Selected Species

- **Scientific name:** *Cotoneaster microphyllus* Wall. ex Lindl. (Rosaceae)
- **Common / regional names:** Rockspray Cotoneaster, Small-leaved Cotoneaster; local Himalayan name **Khilgu** (reported across western Himalayan hills).
- **Selection rationale for this vertical slice:**
  1. Fits the **`2,795–2,841 m`** Dhauladhar ridge ecotone (upper moist temperate oak–rhododendron margin transitioning to rocky grassy ridge slopes).
  2. Prostrate, low mat-forming habit (`0.10–0.60 m` tall) hugs exposed slate outcrops and trail shoulders without blocking sightlines on the `1.9 m` benched dirt tread or requiring heavy tree-canopy alpha cards.
  3. Evergreen, wind-tolerant woody structure provides year-round grounded visual scale and slope-hugging ground cover compatible with low-draw-call `gl_compatibility` rendering.

---

## 2. Botanical Evidence, Habitat & Distribution

### Ecological context of Triund / Dhauladhar (~2,800 m ASL)
- Studies of the Dharamshala–Triund altitudinal gradient in the Dhauladhar range (Kangra District, Himachal Pradesh) place **1,500–3,300 m** in the **moist temperate zone**, transitioning near **2,800–2,850 m** from closed oak–rhododendron forest (*Quercus semecarpifolia*, *Rhododendron arboreum*, with coniferous associates *Abies pindrow*, *Pinus wallichiana*) into open rocky ridge grasslands and subalpine shrub margins.
- On wind-exposed ridge shoulders and rocky slate clearings around ~2,800 m, tall trees give way to low cushion/prostrate shrubs alongside herbaceous flora (*Primula*, *Potentilla*, *Anemone*, tussock grasses).

### *Cotoneaster microphyllus* traits & habitat
- **Elevation range:** Recorded across the Himalayas from **~2,000 m to 5,400 m** ASL, including western Himalayan / Himachal Pradesh localities (Flowers of India cites `2,000–3,000 m` in Himachal Pradesh and up to `5,400 m` in broader Himalayan/alpine distribution; Flora of China notes thickets and mountain slopes `2,000–4,200 m`).
- **Native range:** Himalayas (northern India including Himachal Pradesh and Uttarakhand, Pakistan, Nepal, Bhutan, Tibet), southwestern China, and Myanmar.
- **Substrate & micro-habitat:** Trailing and creeping directly over rocks, exposed cliff ledges, gravelly/rocky mountain slopes, and dry or well-drained grassy hillsides in open sun.
- **Morphology & scale:**
  - **Height:** Typically **`0.10–0.60 m`** (low, prostrate mounding habit), spreading horizontally wider than tall (`~0.5–1.5+ m` across mature mats).
  - **Branches & stems:** Stiff, tortuous, divaricately spreading dark grey-brown woody branches that layer and anchor closely over uneven stone/soil surfaces.
  - **Foliage:** Evergreen or semi-evergreen, very small (`4–13 mm`), leathery, glossy dark olive-green elliptic-ovate leaves packed densely into layered leafy sprays; dull greyish-green/woolly underneath.
  - **Flowers & fruit:** Small solitary white to pinkish-white blooms (`8–10 mm`, May–June) followed by persistent globose dull-to-bright scarlet berries (`5–10 mm`) into autumn/winter.

---

## 3. Source Links

1. **Plants For A Future (PFAF)** — *Cotoneaster microphyllus* profile (elevation `2,000–5,400 m`, prostrate rocky slope habit, dimensions `~0.5 m` tall × `1.5 m` spread):  
   https://pfaf.org/user/Plant.aspx?LatinName=Cotoneaster%20microphyllus
2. **Flowers of India** — *Rockspray Cotoneaster / Cotoneaster microphyllus* (Himachal Pradesh distribution, `2,000–3,000 m`, prostrate evergreen habit, leaf/flower/berry morphology):  
   http://www.flowersofindia.net/catalog/slides/Rockspray%20Cotoneaster.html
3. **Flora of China (eFloras)** — *Cotoneaster microphyllus* taxonomic description (mountain slopes, rocks, thickets, leaf size `4–10(–13) mm`, persistent red pomes):  
   http://www.efloras.org/florataxon.aspx?flora_id=2&taxon_id=200010752
4. **Missouri Botanical Garden Plant Finder** — *Cotoneaster microphyllus* horticultural & structural habit reference (stiff spreading branches creeping over rocks, dense small glossy foliage):  
   https://plantfinder.mobot.org/PlantFinderDetails.aspx?taxonid=286566&isprofile=0&pt=2
5. **Wikipedia** — *Cotoneaster microphyllus* overview & Himalayan native range:  
   https://en.wikipedia.org/wiki/Cotoneaster_microphyllus
6. **Dhauladhar / Dharamshala–Triund vegetation zonation study (IJISRT PDF)** — altitudinal bands around Triund (`1,500–3,300 m` moist temperate oak–rhododendron transition at `~2,800–2,850 m`):  
   https://www.ijisrt.com/assets/upload/files/IJISRT24DEC990.pdf

---

## 4. Explicit Uncertainty & Evidence Scope

- **No field botanical survey at exact segment coordinates:** The presence of *Cotoneaster microphyllus* on this specific `346.10 m` OSM trail segment (`triund_segment_data.json`) is a **plausible regional inference** based on Himachal Pradesh / Dhauladhar altitudinal zone records (`2,000–3,000 m`), not a ground-truthed quadrat survey or geotagged specimen record from those exact metres of ridge.
- **No quantitative spacing/cover data:** Exact shrub density, patch clump frequency, and species dominance vs. *Berberis*, *Juniperus squamata*, or pasture-grazed turf on this heavily visited tourist ridge are not measured here. Heavily trampled sections near Triund camp/ridge crest likely show reduced woody cover compared to steeper rocky shoulders.
- **Geometric abstraction for real-time rendering:** Individual `4–13 mm` leaves are represented as lightweight faceted evergreen foliage pads (`~400–650` triangles per shrub variation) rather than micro-leaf alpha cards so the vertical slice stays fast under Godot `gl_compatibility` without alpha-clip overdraw.
