# Zone 01 + Zone 02 plan on the retopology mesh

- `Retopology_Plan.qgz`: the plan in QGIS. Earlier Zone 01 / Zone 02 proposals are switched off in
  this project, not deleted. The master project and the other members' files are unchanged.
- `Fuheis_Retopology_Atlas.html`: the 3D page. One file, opens in any browser without internet.

## Idea

One mesh, three scales. The edges of the 339 mesh blocks carry streets and stairs. The edges inside a
block carry lanes and plot lines. Gentle blocks hold houses around a shared hosh and steeper ones hold
attached stepped rows. Blocks under trees take one or two small houses on their edge and keep a grove yard
in the middle. The rest becomes worked landscape: terraces, vines, oak and pistachio on half-moon bunds,
and check dams in the wadi. Terrace walls and tree rows run along the contours, unbroken from one block
to the next.

Where the main street and one local street cross low ground they stand on open arches (qanater). The
stream, animals and a footpath pass underneath. In the 3D page the Rain button shows how the water runs.

The 3D page also draws the street life: shop fronts with timber canopies on the main street, granite setts,
a promenade on slender columns where the ground falls away, arched passages over the lanes, olive seat
planters and lamps at dusk. These are design intent and are not layers in the QGIS project.

## Rules used

- No building on slopes over 45 %, in the wadi buffer, on streets or paths, or on existing buildings.
- **Tree land: the team rule keeps it free of buildings. This version relaxes that rule** to let small
  houses and cabins stand in gaps between the mapped trees. They cover 4.4 % of the grove, and no car street
  goes in. To return to the strict rule, drop the buildings with `land_use` `grove_house` and `forest_cabin`.
- Heights from Sheet 43: H1 1 floor (summit crown), H2 1–2, H3 2–3, H4 3–4 stepped; roofs below 850 m (Zone 01) / 851 m (Zone 02).
- New car streets follow mesh edges and climb 12 % at most. Where an edge is too steep it becomes a daraj stair street.
- Mapped unmade streets are redrawn along mesh lines (`status` `realigned`, 2.6 km). This is a proposal,
  not what exists today. One 480 m stretch in the south stays as mapped, or a house would lose its street.
- A stair or lane flight runs one way: it does not climb and then drop again.

## Result

699 buildings: 343 in the two haras and the east hamlet (51 of them mixed use, 5 public), 299 houses between the
olives and 57 forest cabins in 6 groups. 338 plots (median 239 m²), 6 hosh courtyards, 11 public places,
48 grove commons. 1.6 km of new car streets, 4.2 km of stairs, 5.7 km of grove lanes, 246 m of promenade.
About 4,700 existing trees kept, 99 of them moved a few metres for lanes, 29 replanted beside a new house.
8.9 km of new terrace walls, 15.3 km repaired.

## Rebuild

Run with QGIS's `python-qgis-ltr.bat`, in this order:

1. `make_mesh.py` → `Retopology_Mesh.gpkg`. Subdivided mesh from `Fuheis OSM.blend`, with the joints on
   the site border straightened and one mesh line (`CLIMB`) bent so that a car can climb it.
2. `make_landscape.py` → `Retopology_Plan.gpkg`. It runs `make_plan.py` first (streets, plots, hara buildings),
   then `make_groves.py` (houses between the trees, lanes), then adds landscape, trees and small places.
   **Re-running it replaces the layers, including edits made in QGIS.**
3. `build_project.py` → `Retopology_Plan.qgz`.
4. `atlas/build_atlas.py` → `Fuheis_Retopology_Atlas.html`.

The 3D page includes the Zone 03 eco-park of the Zone 03 team
(https://zaidalqawasmi41-oss.github.io/fuheis-master-qgis/zone3_3d.html). `build_atlas.py` reads their data and
their building rules from `docs/zone3_3d.html`, so a change on their page shows up at the next build. Changed here:
everything sits on the shared ground, kiosks and lounges are drawn smaller, the forest is denser, and their terrace
walls follow the slope. Credits are in the page's About panel.

## Review limits

- Studio concept on the 10 m Copernicus terrain model. No survey.
- The main street stands up to about 6.7 m above the wadi bed on arches, and some stretches are cut or filled by
  up to 6 m. See the layer "Check: street level against today's ground".
- The lower ring street and the upper main street are joined only by stairs. The slope between them is too
  steep for a 12 % street.
- 169 of 338 plots front only a stair or lane, and 17 hara houses are more than 60 m from a car street.
- Grove houses are up to 170 m and cabins up to 340 m from a car street, in a straight line. Fire access, water
  for firefighting and a tree-root survey are open questions.
- Stream width and rain levels in the 3D page show the idea. They are not a hydraulic calculation.
- Existing and realigned streets are steep in places and need a survey and regrading.
- Some stairs sit in cuttings up to 5.9 m deep where they meet a street that is itself in cutting.
- Two walking loops still rise and fall (4.9 m and 1.2 m).
- One existing building overlaps an existing carriageway by about 2 m².
- Some groves, buildings and existing trees were traced from satellite imagery. Confirm them on site.
