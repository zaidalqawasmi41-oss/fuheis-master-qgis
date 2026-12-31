# Comprehensive Urban Design Dossier — Zone 03: Eco-Adventure & Valley Park (Al-Fuheis)

**Course:** Urban Planning (1) — `0932454` | University of Jordan — Department of Architecture — Group 4  
**Coordinate System:** `EPSG:32636` (WGS 84 / UTM Zone 36N) | **Primary GIS Sources:** Copernicus DEM (5 m / 10 m) & `Zone03_design.gpkg`  
**Live Interactive 3D & Procedural Studio (Public):** https://zaidalqawasmi41-oss.github.io/fuheis-master-qgis/zone3_3d.html  
**All-3-Zones 3D Master Atlas (Public):** https://zaidalqawasmi41-oss.github.io/fuheis-master-qgis/

---

## 1. Executive Summary & Design Vision

**Zone 03 (Eco-Adventure & Valley Park)** spans **71.16 hectares** across the southwestern mountain-and-wadi terrain of the Al-Fuheis Master Plan, characterized by a dramatic **221 m vertical relief** (from **516 m** on the wadi floor up to **737 m** along the summit ridge). Because **63.9%** of the site exceeds a **40% slope**, the urban design strategy follows a strict **"Work With the Mountain, Not Against It"** philosophy:

- **Environmental Conservation & Strict No-Build (>45%):** Preserves **47.26 ha (66.4%)** as protected Conservation Forest. Enforces a unified **>45% No-Build code (`H0`)**—removing 7 non-compliant structures—leaving **19 compliant single-floor eco-structures (`≤ 4.2 m`)** with a maximum roof elevation of **731.4 m (< 737 m crest)** and **0 skyline breaches**.
- **All-Ages Inclusivity (4–80+ Years):** Integrates **6 age-calibrated hiking trails (`3.46 km`)** across 3 difficulty tiers (Easy / Medium / Hard) so seniors, children, strollers, and wheelchairs enjoy the flat Ridge Promenade (`5.9%` avg grade) and **5.95 ha Valley Park**, while youth and adventure hikers experience contour switchbacks and steep escarpment loops.
- **Local Economic Activation & Fuheis Identity:** Anchors **14 modular Eco-Kiosks (`K01–K14`, `220.4 m²`)** and **14 shaded rest lounges (`S01–S14`, `391 seats`)** constructed from local Fuheis limestone and timber louvers to support local crafts, taboun bakery, olive oil, honey, pottery, and eco-hospitality, supported by **61 dry-stone retaining walls (`Muretti a Secco`, `3,700.3 m`)**.
- **Real-Time Procedural 3D Modeling (CGA Rules):** Connects QGIS & Copernicus DEM directly to a live WebGL Procedural Modeling Studio (`docs/zone3_3d.html`) and Blender Python generator (`Zone03_Procedural_Blender.py`), replacing abstract trail tubes with **1.66 km of flat paved walkways** and **1,556 procedural stepped stone stairs + 95 rest landings**, an interactive eye-level **`Walk Tour`**, and live **`.OBJ`** export.

### Key Performance Indicators (Extracted Directly from QGIS)

| Indicator | Exact Verified Value | Planning Significance |
|---|---|---|
| **Total Zone 03 Area** | **71.16 ha** | 66.4% dedicated to protected Conservation Forest |
| **Topographic Relief** | **516 m → 737 m (221 m)** | Full Mediterranean altitude gradient (Wadi → Ridge) |
| **Valley Park Basin** | **5.95 ha** | Woodland, creekside, picnic lawns, kids play & pond |
| **Solar Reserve (Excluded)** | **11.27 ha** | Protected renewable energy zone (255 PV arrays; no trails) |
| **Age-Based Trail Network** | **6 Trails • 3,464 m (3.46 km)** | Easy (1.11 km) • Medium (1.29 km) • Hard (1.07 km) |
| **Trail Eco-Kiosks** | **14 Kiosks (`220.4 m²`)** | `4.5×3.5×3.2 m` Fuheis stone base + timber louvers |
| **Shaded Rest Lounges** | **14 Lounges (`391 seats`)** | 7 Start/End Trailhead Hubs + 7 Age-Spaced Mid-Rests |
| **Eco-Facilities & Pavilions** | **8 Facilities + 4 Pavilions (`412 m²`)** | Strict 1-floor cap (`≤ 4.2 m`) — 0 skyline breaches |
| **Landscape Engineering** | **61 Dry-Stone Walls (`3.70 km`) + 342 Trees** | Slope stabilization, stormwater drainage & native canopy |
| **Procedural 3D Geometry** | **1,556 Steps • 95 Landings • 547 Trees** | Zero cylindrical tubes; live CGA controls + `.OBJ` export |

---

## 2. Topographic & 3-Category Slope Heat Map Analysis

Derived from the **5 m Copernicus DEM**, Zone 03 is classified into three clear slope categories driving every land-use and engineering decision:

| Slope Category | Gradient Range | Area (ha) | Share (%) | Planning & Engineering Directive |
|---|---|---:|---:|---|
| **Gentle** | `0% – 15%` | **5.95 ha** | **8.4%** | Family Valley Park, Easy Trails (`T-E1, T-E2`), Gateway Visitor Facilities |
| **Moderate** | `15% – 40%` | **19.75 ha** | **27.7%** | Contour Switchback Trails (`T-M1, T-M2`), Productive Orchards & Stone Terraces |
| **Steep** | `> 40%` | **45.49 ha** | **63.9%** | Protected Conservation Forest & Adventure Escarpment (`>45%` = Strict `H0` No-Build) |

### No-Build (`>45%`) Enforcement & Skyline Protection
- All terrain exceeding **45% slope** is strictly designated **`H0 — No-Build`** to prevent landslide hazards and rock scarring.
- In the All-3-Zones Compliance Audit (`Sheet 45`), **7 non-compliant structures** on `>45%` cliffs in Zone 03 were removed, leaving **19 compliant single-floor eco-structures (`H1: 2.8–4.2 m`)** with a maximum roof height of **731.4 m** strictly below the **737 m** natural crest (**`0 / 19` skyline breaches**).

---

## 3. Land-Use Budget & Valley Park (`5.95 ha`)

### A. Zone 03 Land-Use Budget (`71.16 ha`)

| Land-Use Category | Area (ha) | Share (%) | Environmental & Urban Role |
|---|---:|---:|---|
| **Conservation Forest** | 47.26 | 66.4% | Steep hillside habitat protection & Aleppo pine forest |
| **Solar Reserve (Excluded)** | 11.27 | 15.8% | Protected solar generation zone excluded from trail routing |
| **Productive Orchards & Terraces** | 4.77 | 6.7% | Olive, almond, and carob terraces on dry-stone walls |
| **Recreation & Ridge Promenade** | 3.42 | 4.8% | Panoramic ridge walkway, plazas & scenic lookouts |
| **Blue-Green Wadi Corridor** | 3.19 | 4.5% | Seasonal wadi channel & rainwater harvesting pond |
| **Circulation & Trail Network** | 1.22 | 1.7% | Paved walkways, stepped stone stairs & trailhead gateways |
| **Eco-Service Facilities** | 0.02 | <0.1% | 8 low-impact single-floor visitor & safety structures (`237 m²`) |

### B. Valley Park Program (`5.95 ha` — Elevation `578–602 m`)
1. **Park Woodland (`2.56 ha` / `25,630 m²`):** Dense native oak, cypress, and olive shade canopy.
2. **Creekside Park (`1.38 ha` / `13,775 m²`):** Natural stone seating and shaded paths along the seasonal stream.
3. **Lawn & Family Picnic (`1.22 ha` / `12,234 m²`):** Open terraced meadows for weekend family gatherings.
4. **Rainwater Harvesting & Reflection Pond (`0.45 ha` / `4,530 m²`):** Captures hillside runoff for irrigation and microclimate cooling.
5. **Natural Kids Play Area (`0.34 ha` / `3,374 m²`):** Timber playground enclosed by parent observation lounge `S12` and pergola `VPP02`.
6. **4 Valley Park Pavilions (`VPP01–VPP04`, `175 m²` total):** Main Valley Pavilion (`60 m²`), Kids Shade Pergola (`40 m²`), Pond Wooden Deck (`40 m²`), and South Wadi Gazebo (`35 m²`).

---

## 4. Case-Study Informed Age-Based Hiking Trail Network (`3.46 km`)

Trail geometry is grounded in **4 international and regional mountain-trail precedents**:
1. **USFS / IMBA Half-Rule:** Keeps trail grade below half the cross-slope grade to shed stormwater laterally and prevent erosion (`92.6%` compliance on `T-E1`).
2. **Swiss 3-Tier `Wanderwege` Classification:** Clear visual hierarchy—Easy (Green), Medium (Amber), Hard (Crimson).
3. **Cinque Terre (Italy):** **61 dry-stone retaining walls (`Muretti a Secco`, `3,700.3 m`)** stabilizing contour switchbacks without impermeable concrete.
4. **Dana Biosphere Reserve (RSCN Jordan):** Community-run local eco-kiosks and heritage trail hospitality tailored to Jordanian highlands.

| Code | Trail Name | Tier | Target Age Group | Length | Width | Avg Grade | Walk Time | Elevation |
|---|---|---|---|---:|---:|---:|---:|---|
| **T-E1** | Easy Trail — Ridge Panoramic Walk | Easy | 4–80+ yrs (Kids, Families, Seniors, Wheelchair) | 784 m | 4.0 m | 8.2% | 15 min | 709–736 m |
| **T-E2** | Easy Trail — Valley Park Family Loop | Easy | 4–80+ yrs (Kids, Families, Seniors, Wheelchair) | 526 m | 3.5 m | 9.3% | 11 min | 582–605 m |
| **T-M1** | Medium Trail — Contour Descent to South Wadi | Medium | 13–55 yrs (Youth & Active Adults) | 450 m | 2.5 m | 26.2% | 8 min | 617–715 m |
| **T-M2** | Medium Trail — Orchard Traverse to Valley Park | Medium | 13–55 yrs (Youth & Active Adults) | 584 m | 2.4 m | 18.5% | 12 min | 598–662 m |
| **T-H1** | Hard Trail — Mountain Climb & Adventure Loop | Hard | 18–45 yrs (Athletes & Adventure Hikers) | 669 m | 1.8 m | 25.2% | 28 min | 585–715 m |
| **T-H2** | Hard Trail — North Escarpment Challenge | Hard | 18–45 yrs (Athletes & Adventure Hikers) | 487 m | 1.6 m | 25.7% | 22 min | 618–726 m |

---

## 5. Complete Amenities Schedules (14 Kiosks, 14 Lounges & 8 Facilities)

### A. 14 Trail Eco-Kiosks (`K01–K14` • Total `220.4 m²` • `4.5×3.5×3.2 m` Local Stone & Timber)
| Code | Trail | Function & Local Offering | Category | Elevation | Area |
|---|---|---|---|---:|---:|
| **K01** | T-E1 (Easy) | Welcome, Trail Maps & Fuheis Coffee | Welcome & Coffee | 719.8 m | 15.7 m² |
| **K02** | T-E1 (Easy) | Taboun Bakery & Fresh Juices | Local Food | 723.5 m | 15.7 m² |
| **K03** | T-E1 (Easy) | Fuheis Pottery & Local Crafts | Local Crafts | 729.2 m | 15.8 m² |
| **K04** | T-E1 (Easy) | Cold Drinks & Gelato Kiosk | Refreshments | 722.8 m | 15.7 m² |
| **K05** | T-E2 (Easy) | Valley Gate Family & Stroller Hub | Family Hub | 592.8 m | 15.7 m² |
| **K06** | T-E2 (Easy) | Fuheis Olive Oil & Honey Market | Local Produce | 586.4 m | 15.7 m² |
| **K07** | T-E2 (Easy) | Kids Healthy Snacks & Juice Kiosk | Kids & Drinks | 605.2 m | 15.7 m² |
| **K08** | T-M1 (Medium) | Wild Herbal Tea & Hydration Kiosk | Herbal Tea | 705.0 m | 15.7 m² |
| **K09** | T-M1 (Medium) | Trail Mix, Dried Fruit & Water | Trail Snacks | 672.0 m | 15.8 m² |
| **K10** | T-M1 (Medium) | South Wadi Creekside Café Kiosk | Wadi Café | 638.3 m | 15.8 m² |
| **K11** | T-M2 (Medium) | Orchard Produce & Cold Drinks | Local Produce | 631.7 m | 15.8 m² |
| **K12** | T-M2 (Medium) | Arabic Coffee & First-Aid Kiosk | Coffee & Safety | 610.9 m | 15.8 m² |
| **K13** | T-H1 (Hard) | Adventure Gear, Water & First-Aid | Adventure & Safety | 590.4 m | 15.8 m² |
| **K14** | T-H2 (Hard) | Mountain Recovery & Hydration Kiosk | Hydration & Safety | 707.2 m | 15.7 m² |

### B. 14 Shaded Seating & Rest Lounges (`S01–S14` • `391` Total Seats • 100% Start/End Coverage)
| Code | Lounge Name | Spatial Role | Trails Served | Capacity | Elevation |
|---|---|---|---|---:|---:|
| **S01** | East Gate Trailhead Rest (Start T-E1) | Start | T-E1 (Start) | 30 seats | 720.1 m |
| **S03** | Ridge Court Summit Rest (End T-H2 / Mid T-E1) | End & Hub | T-H2 (End), T-E1 (Mid) | 40 seats | 726.0 m |
| **S04** | South Lookout Hub (End T-E1,T-H1 / Start T-M1) | Start & End Hub | T-E1 (End), T-H1 (End), T-M1 (Start) | 36 seats | 715.0 m |
| **S06** | Saddle Hub Lounge (Start T-M2 / Mid T-M1) | Start & Hub | T-M2 (Start), T-M1 (Mid) | 26 seats | 653.6 m |
| **S07** | South Wadi Park Rest (End T-M1) | End | T-M1 (End) | 30 seats | 616.8 m |
| **S09** | Adventure Cliff Hub (Start T-H2 / Mid T-H1) | Start & Hub | T-H2 (Start), T-H1 (Mid) | 18 seats | 618.5 m |
| **S11** | Valley Park Gateway Hub (Start/End T-E2, End T-M2, Start T-H1) | Start & End Hub | T-E2 (Start/End), T-M2 (End), T-H1 (Start) | 55 seats | 598.1 m |
| **S02** | Café & Amphitheatre Lounge (Mid T-E1) | Mid-Trail Rest | T-E1 (Mid) | 42 seats | 719.9 m |
| **S05** | Switchback Terrace Rest (Mid T-M1) | Mid-Trail Rest | T-M1 (Mid) | 16 seats | 696.9 m |
| **S08** | Orchard Terrace Rest (Mid T-M2) | Mid-Trail Rest | T-M2 (Mid) | 20 seats | 652.5 m |
| **S10** | Upper Climb Recovery Rest (Mid T-H1) | Mid-Trail Rest | T-H1 (Mid) | 12 seats | 634.0 m |
| **S12** | Kids Play & Family Lounge (Mid T-E2) | Mid-Trail Rest | T-E2 (Mid) | 32 seats | 584.8 m |
| **S13** | Wadi Pond Overlook Lounge (Mid T-E2) | Mid-Trail Rest | T-E2 (Mid) | 22 seats | 596.2 m |
| **S14** | North Escarpment Mid Rest (Mid T-H2) | Mid-Trail Rest | T-H2 (Mid) | 12 seats | 702.6 m |

### C. 8 Eco-Service Facilities (`F01–F08` • Total `237.0 m²` • Strict 1-Floor `≤ 4.2 m`)
| Code | Facility | Planning Pocket | Area | Elevation |
|---|---|---|---:|---:|
| **F01** | Visitor centre | 01 Gateway | 48 m² | 719.5 m |
| **F02** | Public toilets | 01 Gateway | 24 m² | 719.3 m |
| **F03** | Trail information | 01 Gateway | 18 m² | 719.3 m |
| **F04** | First aid and maintenance | 01 Gateway | 28 m² | 719.1 m |
| **F05** | Eco cafe | 02 Cultural terrace | 45 m² | 714.5 m |
| **F06** | Local produce kiosk | 02 Cultural terrace | 20 m² | 713.0 m |
| **F07** | Shade pavilion | 03 Ridge court | 30 m² | 727.1 m |
| **F08** | Adventure station | 04 Lookout | 24 m² | 716.9 m |

---

## 6. Real-Time Procedural 3D Modeling System (CGA Rules)

Zone 03 bridges GIS directly into an interactive **Procedural 3D Modeling Studio** (`docs/zone3_3d.html`) and a companion **Blender Python Procedural Script** (`Zone03_Procedural_Blender.py`):
1. **Procedural Walkways & Stepped Stairs (`Trail_Network`):** Replaces abstract cylindrical tubes with **1.66 km of flat paved walkways** (with auto-retaining side curbs) on grades `≤ 12%`, automatically transitioning into **1,556 individual horizontal stone/timber stair treads + 95 rest landings** wherever slope exceeds `12%`. Live sliders adjust paving material (Fuheis Limestone / Cedar Wood / Basalt), width (`2.2–5.4 m`), and stair trigger slope (`6%–24%`).
2. **4 Live Architectural Kiosk Grammars (`Zone03_Kiosk`):** Instant switching between *Fuheis Stone Vault*, *Timber Eco-Pavilion*, *Cliff Cantilever Deck*, and *Butterfly Solar Canopy*, each anchored by an automatic downhill retaining foundation (`AutoPlinth(demSlope)`).
3. **Parametric Pergolas & Steep-Slope Hardware:** Live shade-rib count (`3–10` bays) on all 14 lounges plus **200 downhill timber guardrail posts** auto-generated along trail segments steeper than `18%`.
4. **Elevation-Driven Mediterranean Forest Biome (`Biome_Forest`):** Seeded procedural ecology placing **Aleppo Pines** (`> 655 m`), **Olive Groves** (`595–655 m`), and **Valley Oaks & Cypresses** (`< 595 m`) while buffering trails, pond, and Solar Reserve.
5. **Continuous Eye-Level `Walk Tour` & Live `.OBJ` Export:** Smooth first-person camera walkthrough gliding along the actual walkways and stairs past all 8 original stations (`S01 → S11`), plus one-click `.OBJ` export for Blender, Rhino, or SketchUp.

---

## 7. Master Plan Integration (All 3 Zones)

- **Zone 01 (`Al-Qanater`)** remains **100% unmodified (`398` original buildings intact)** and connects directly to Zone 03 along its eastern ridge via the **East Visitor Gateway (`S01 / F01–F04`)**, providing a shared recreational green lung for Zones 01 and 02.
- All three zones share the unified **3-Category Slope Heat Map (`Sheet 42`)** and **No-Build >45% & Zero-Skyline-Breach Code (`Sheets 43 & 45`)**, achieving **0 / 548 skyline breaches** across the entire Al-Fuheis master plan.

---

## 8. Jury Q&A Defense Cheat-Sheet (7 Anticipated Questions)

1. **Why dedicate Zone 03 to eco-adventure and a Valley Park rather than residential housing?**  
   Because **63.9%** of its area (`45.49 ha`) exceeds a `40%` slope across `221 m` of relief; residential development would require destructive cut-and-fill, whereas an eco-park protects the mountain while serving as the green lung and economic catalyst for Zones 01 and 02.
2. **How does a steep mountain site accommodate children, seniors, and wheelchair users?**  
   Through two dedicated Easy trails—`T-E1` along the flat ridge (`5.9%` avg grade, `4.0 m` wide) and `T-E2` looping inside the Valley Park (`3.5 m` wide)—with shaded rest lounges every `90–120 m` and step-free paving.
3. **How are soil erosion and stormwater runoff prevented on sloped trails?**  
   By applying the **USFS/IMBA Half-Rule**, constructing **61 permeable dry-stone retaining walls (`3.70 km`)** that relieve hydrostatic pressure, and channeling surface runoff into the **0.45 ha Rainwater Harvesting Pond**.
4. **Do Zone 03 structures respect the skyline and the >45% No-Build rule?**  
   Yes, 100%: **7** structures exceeding `45%` slope were removed, and all **19** remaining single-floor eco-structures (`≤ 4.2 m`) peak at `731.4 m`—strictly below the `737 m` ridge (**0 skyline breaches**).
5. **What is the local economic benefit for the Al-Fuheis community?**  
   **14 distributed local kiosks** and an eco-café create direct micro-enterprise outlets for Al-Fuheis olive oil, honey, taboun bakery, pottery, wild herbs, and local trail guiding.
6. **How is the 11.27 ha Solar Reserve handled?**  
   Kept strictly protected as an **Excluded Solar Reserve** with zero intrusive trails inside the photovoltaic field, preserving safety and solar efficiency while keeping visual awareness from the upper ridges.
7. **Why add Procedural 3D Modeling to an Urban Planning project?**  
   It turns static planning rules (walkway width, `>12%` stair transition, downhill foundation plinths, altitude-zoned vegetation) into a live, testable 3D system directly driven by QGIS terrain data—viewable by any jury member on mobile or laptop at https://zaidalqawasmi41-oss.github.io/fuheis-master-qgis/zone3_3d.html.
