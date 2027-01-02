"""Builds Retopology_Plan.qgz: a copy of the master project with the new plan on top
and the earlier Zone 01 / Zone 02 proposals switched off (not removed).

Run with QGIS's Python after make_landscape.py:  python-qgis-ltr.bat build_project.py [preview.png]
"""
import os
import sys

from qgis.core import *
from qgis._3d import *
from qgis.PyQt.QtCore import QSize, Qt
from qgis.PyQt.QtGui import QColor, QFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
GPKG = os.path.join(HERE, 'Retopology_Plan.gpkg').replace('\\', '/')
MESH = os.path.join(HERE, 'Retopology_Mesh.gpkg').replace('\\', '/')
OUT = os.path.join(HERE, 'Retopology_Plan.qgz').replace('\\', '/')

app = QgsApplication([], False)
app.initQgis()
project = QgsProject.instance()
assert project.read(os.path.join(ROOT, 'Fuheis_Master_AllZones.qgz'))
tree = project.layerTreeRoot()

# switch off what this plan replaces
for group in tree.children():
    name = group.name()
    if name.startswith(('00B', 'IBRAHIM — HILLSIDE', 'ZONE 01', 'ZONE 02', '00A', 'BASEMAPS')):
        group.setItemVisibilityChecked(False)
    if name.startswith('IBRAHIM RETOPOLOGY'):
        for node in group.findLayers():
            node.setItemVisibilityChecked(False)

TIERS = [('H4', '#9b2c2c', 'H4  3–4 floors stepped (28–45 % slope)'),
         ('H3', '#ea580c', 'H3  2–3 floors stepped (15–28 %)'),
         ('H2', '#eab308', 'H2  1–2 floors (0–15 %)'),
         ('H1', '#0f766e', 'H1  1 floor (summit crown)')]
USES = [('residential', '#f3e3bd', 'Residential plots'), ('mixed_use', '#efb470', 'Mixed use'),
        ('public_facility', '#a9bfe3', 'School / community'), ('square', '#dccbaa', 'Central square'),
        ('park', '#8fcd6e', 'Neighbourhood park'), ('hosh_courtyard', '#e7c27d', 'Hosh, shared courtyard'), ('community_gardens_terraces', '#cfe09a', 'Gardens and terraces'),
        ('olive_grove_kept', '#a9c080', 'Olive grove, kept'), ('wadi_green_corridor', '#a6d5cf', 'Wadi green corridor'),
        ('natural_slope', '#d9c7b2', 'Natural slope, over 45 %'), ('open_hillside', '#e8e4d3', 'Open hillside'),
        ('street', '#f7f7f5', 'Street'), ('existing_building', '#9a9a9a', 'Existing building plot')]


def layer(name, title, source=GPKG):
    lyr = QgsVectorLayer(f'{source}|layername={name}', title, 'ogr')
    assert lyr.isValid(), name
    project.addMapLayer(lyr, False)
    return lyr


def fill(color, outline='#000000', width=0.0, alpha=255, style='solid'):
    c = QColor(color)
    c.setAlpha(alpha)
    props = {'color': f'{c.red()},{c.green()},{c.blue()},{c.alpha()}', 'outline_color': outline,
             'outline_width': str(width or 0.1), 'style': style,
             'outline_style': 'solid' if width else 'no'}
    return QgsFillSymbol.createSimple(props)


def categorized(lyr, field, entries, make):
    cats = [QgsRendererCategory(value, make(color), label) for value, color, label in entries]
    lyr.setRenderer(QgsCategorizedSymbolRenderer(field, cats))


def lines(lyr, field, entries):
    cats = []
    for value, color, width, dash, label in entries:
        sym = QgsLineSymbol.createSimple({'line_color': color, 'line_width': str(width), 'line_style': dash,
                                          'capstyle': 'round', 'joinstyle': 'round'})
        cats.append(QgsRendererCategory(value, sym, label))
    lyr.setRenderer(QgsCategorizedSymbolRenderer(field, cats))


def dots(lyr, field, entries, unit=Qgis.RenderUnit.MetersInMapUnits):
    cats = []
    for value, color, size, shape, label in entries:
        sym = QgsMarkerSymbol.createSimple({'name': shape, 'color': color, 'size': str(size),
                                            'outline_color': '#ffffff' if shape != 'circle' else color,
                                            'outline_width': '0.1'})
        sym.setSizeUnit(unit)
        cats.append(QgsRendererCategory(value, sym, label))
    lyr.setRenderer(QgsCategorizedSymbolRenderer(field, cats))


def closer_than(lyr, scale):
    lyr.setScaleBasedVisibility(True)
    lyr.setMinimumScale(scale)


def labels(lyr, expr, size, color='#222222', halo=True, is_expr=False, min_scale=0):
    s = QgsPalLayerSettings()
    s.fieldName, s.isExpression = expr, is_expr
    fmt = QgsTextFormat()
    fmt.setFont(QFont('Segoe UI'))
    fmt.setSize(size)
    fmt.setColor(QColor(color))
    if halo:
        b = QgsTextBufferSettings()
        b.setEnabled(True)
        b.setSize(0.8)
        fmt.setBuffer(b)
    s.setFormat(fmt)
    if min_scale:
        s.scaleVisibility = True
        s.minimumScale, s.maximumScale = min_scale, 1
    lyr.setLabeling(QgsVectorLayerSimpleLabeling(s))
    lyr.setLabelsEnabled(True)


# buildings, coloured by height tier, extruded in 3D
buildings = layer('buildings', 'Buildings and heights')
categorized(buildings, 'tier_code', TIERS, lambda c: fill(c, '#3b2a1e', 0.12))
labels(buildings, 'concat("floors", \'F\')', 7, min_scale=2200, is_expr=True)
root_rule = QgsRuleBased3DRenderer.Rule(None)
for code, color, label in TIERS:
    symbol = QgsPolygon3DSymbol()
    symbol.setAltitudeClamping(Qgis.AltitudeClamping.Terrain)
    symbol.setAltitudeBinding(Qgis.AltitudeBinding.Centroid)
    symbol.setExtrusionHeight(6)
    props = symbol.dataDefinedProperties()
    props.setProperty(QgsAbstract3DSymbol.Property.ExtrusionHeight, QgsProperty.fromField('height_m'))
    symbol.setDataDefinedProperties(props)
    material = QgsPhongMaterialSettings()
    material.setDiffuse(QColor(color))
    material.setAmbient(QColor(color).darker(160))
    symbol.setMaterialSettings(material)
    root_rule.appendChild(QgsRuleBased3DRenderer.Rule(symbol, f'"tier_code" = \'{code}\'', label))
buildings.setRenderer3D(QgsRuleBased3DRenderer(root_rule))

# small houses between the trees carry their own outline, so that they read apart from the haras
grove = layer('buildings', 'Houses between the olives, forest cabins')
categorized(grove, 'land_use', [('grove_house', '#3f7d3a', 'House between the olives'), ('forest_cabin', '#8a5a2b', 'Forest cabin')],
            lambda c: fill('#000000', c, 0.45, style='no'))
existing = layer('existing_buildings', 'Existing buildings (real roof outlines)')
existing.setRenderer(QgsSingleSymbolRenderer(fill('#8f8b84', '#4b4842', 0.2)))

sections = layer('street_sections', 'Street widths')
categorized(sections, 'street_type', [('existing', '#8b8f94', 'Existing street or track'),
                                      ('main', '#2f3b4c', 'Main street 12 m'),
                                      ('local', '#55657a', 'Local street 9 m'),
                                      ('stair', '#c0712f', 'Daraj stair street 3 m'),
                                      ('walk', '#d9a86c', 'Walking lane 4 m'),
                                      ('trail', '#d8c59a', 'Landscape walk'),
                                      ('steps', '#b98a52', 'Landscape walk, stepped'),
                                      ('farm', '#a89878', 'Farm lane to the press')], lambda c: fill(c))

streets = layer('streets', 'Streets and trails (centre lines)')
cats = []
for value, color, width, dash, label in [
        ('main', '#ffffff', .35, 'dash', 'Main street'), ('local', '#ffffff', .2, 'dash', 'Local street'),
        ('existing', '#ffffff', .15, 'dot', 'Existing'), ('stair', '#6b3a10', .3, 'dot', 'Stair steps'),
        ('walk', '#8a5a2b', .2, 'dash', 'Walking lane'), ('trail', '#2e7d32', .7, 'solid', 'Green trail'),
        ('steps', '#2e7d32', .7, 'dot', 'Trail steps'),
        ('farm', '#6f5f3c', .35, 'dash', 'Farm lane')]:
    sym = QgsLineSymbol.createSimple({'line_color': color, 'line_width': str(width), 'line_style': dash})
    cats.append(QgsRendererCategory(value, sym, label))
streets.setRenderer(QgsCategorizedSymbolRenderer('street_type', cats))

public = layer('public_sites', 'Public places')
public.setRenderer(QgsSingleSymbolRenderer(fill('#000000', '#1f4d2b', 0.5, style='no')))
labels(public, 'name', 8.5, '#14351e')

plots = layer('plots', 'Plots')
plots.setRenderer(QgsSingleSymbolRenderer(fill('#000000', '#6e5c3f', 0.15, style='no')))
labels(plots, 'plot_id', 6, '#5a4a30', min_scale=1500)

site = layer('site_boundary', 'Site: Zone 01 + Zone 02')
site.setRenderer(QgsSingleSymbolRenderer(fill('#000000', '#f59e0b', 1.1, style='no')))

land = layer('land_use', 'Land use')
categorized(land, 'land_use', USES, lambda c: fill(c, alpha=215))

nobuild = layer('no_build', 'Check: no-build ground')
categorized(nobuild, 'reason', [('slope over 45 %', '#dc2626', 'Slope over 45 %'),
                                ('olive groves and trees', '#15803d', 'Olive groves and trees'),
                                ('wadi buffer', '#0284c7', 'Wadi buffer'),
                                ('existing buildings + 6 m', '#444444', 'Existing buildings + 6 m')],
            lambda c: fill(c, alpha=120))
seen = layer('added_from_imagery', 'Check: groves and buildings traced from imagery')
seen.setRenderer(QgsSingleSymbolRenderer(fill('#000000', '#ff00ff', 0.5, style='no')))
tracks = layer('tracks_from_imagery', 'Check: old dirt tracks, replaced by streets on the mesh')
tracks.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple(
    {'line_color': '#ff00ff', 'line_width': '0.5', 'line_style': 'dash'})))
levels = layer('street_levels', 'Check: street level against today\'s ground (m)')
levels.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple(
    {'name': 'circle', 'color': '#111827', 'size': '1.6', 'outline_color': '#ffffff'})))
labels(levels, "if(cut_fill_m>=0,'+','')||round(cut_fill_m,1)", 7, '#111827', is_expr=True)

# the mesh the plan stands on
mesh = layer('edges', 'Mesh: 339 blocks, 1356 quads', MESH)
lines(mesh, 'level', [('cage', '#c2410c', .35, 'solid', 'Block edge: streets and stairs'),
                      ('inner', '#c2410c', .12, 'solid', 'Inner edge: lanes and plot lines')])
mesh.setOpacity(.55)

# the worked landscape and the small scale
fields = layer('fields', 'Landscape fields')
categorized(fields, 'kind', [('olive_kept', '#a9c080', 'Olive grove, kept and worked'),
                             ('oak_slope', '#c9c295', 'Oak and pistachio on half-moon bunds'),
                             ('orchard', '#c8d58a', 'New terrace orchard'),
                             ('gardens', '#d5e3a2', 'Neighbourhood food gardens'),
                             ('vines', '#c7b7c9', 'Vine terraces'),
                             ('riparian', '#a6d5cf', 'Wadi planting')], lambda c: fill(c))
walls = layer('walls', 'Terrace walls, bunds, check dams')
root = QgsRuleBasedRenderer.Rule(None)
for expr, color, width, label in [
        ("kind='terrace' and status='repaired'", '#8a7a5c', .22, 'Terrace wall, repaired'),
        ("kind='terrace' and status='new'", '#5f4b2d', .3, 'Terrace wall, new'),
        ("kind='bund'", '#9a7b4f', .18, 'Half-moon stone bund'),
        ("kind='check_dam'", '#0e6f8c', .7, 'Check dam'),
        ("kind='vine_row'", '#7a4f7d', .15, 'Vine row'),
        ("kind='lavender'", '#9b7fc4', .5, 'Lavender terrace')]:
    sym = QgsLineSymbol.createSimple({'line_color': color, 'line_width': str(width)})
    root.appendChild(QgsRuleBasedRenderer.Rule(sym, 0, 0, expr, label))
walls.setRenderer(QgsRuleBasedRenderer(root))
closer_than(walls, 9000)
planting = layer('planting', 'Trees')
dots(planting, 'species', [('olive_kept', '#5f7a3a', 4.4, 'circle', 'Olive, kept'), ('olive', '#8aa657', 3.6, 'circle', 'Olive, new'),
                           ('oak', '#3f6b35', 5, 'circle', 'Oak'), ('pistachio', '#7d8b3b', 4, 'circle', 'Wild pistachio'),
                           ('pine', '#2f5b46', 4.6, 'circle', 'Pine'), ('carob', '#4c6a2b', 5, 'circle', 'Carob'),
                           ('almond', '#d3a7ae', 3.2, 'circle', 'Almond'), ('fig', '#6f9a4a', 3.6, 'circle', 'Fig'),
                           ('pomegranate', '#b5533c', 2.6, 'circle', 'Pomegranate'), ('lemon', '#c9b52f', 2.6, 'circle', 'Lemon'),
                           ('mulberry', '#55803c', 5, 'circle', 'Mulberry'), ('plane', '#6b9440', 6, 'circle', 'Plane'),
                           ('street_tree', '#4f8a4a', 4.2, 'circle', 'Street tree'), ('willow', '#7fb08a', 4.4, 'circle', 'Willow'),
                           ('wadi_tree', '#4d8f74', 4.6, 'circle', 'Wadi tree')])
planting.setOpacity(.8)
closer_than(planting, 12000)
water = layer('water', 'Pools and rain gardens')
categorized(water, 'kind', [('pool', '#4aa3c7', 'Pool behind a check dam'),
                            ('rain_garden', '#8ccbb5', 'Courtyard rain garden')], lambda c: fill(c, '#2b7a99', .1))
channels = layer('channels', 'Seasonal wadi channel')
channels.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple({'line_color': '#2f86ad', 'line_width': '0.7'})))
hosh = layer('hosh_courtyards', 'Hosh courtyards')
hosh.setRenderer(QgsSingleSymbolRenderer(fill('#e7c27d', '#a8702a', .35)))
labels(hosh, 'hosh_id', 7, '#7a4a12', min_scale=3000)
detail = layer('public_detail', 'Paving, stage, seats, play areas')
categorized(detail, 'kind', [('paving', '#eadcbd', 'Stone paving'), ('theatre_tier', '#d8c49c', 'Theatre seat rows'),
                             ('stage', '#b98a52', 'Festival stage'), ('playground', '#e9a86b', 'Playground'),
                             ('sports_court', '#c8694a', 'Shared ball court')], lambda c: fill(c, '#8a7350', .12))
places = layer('places', 'Small places')
dots(places, 'kind', [('belvedere', '#b4532a', 2.8, 'triangle', 'Lookout'), ('watchtower', '#6b4a2b', 3, 'square', 'Stone watchtower'),
                      ('footbridge', '#3b5f78', 2.4, 'diamond', 'Footbridge'), ('fountain', '#2f86ad', 2.4, 'circle', 'Fountain'),
                      ('cistern', '#2f6f86', 2, 'circle', 'Cistern'), ('kiosk', '#c0712f', 2.4, 'square', 'Kiosk'),
                      ('bus_stop', '#1f4e9c', 2.6, 'square', 'Bus stop'), ('commons', '#4d7a2e', 2.2, 'circle', 'Grove commons: oven, cistern, seats'),
                      ('lodge', '#5a3d99', 2.8, 'square', 'Cabin group lodge'), ('lounge', '#5b7f3a', 2.4, 'pentagon', 'Shaded rest place'),
                      ('playground', '#d97b29', 2.4, 'star', 'Playground'), ('theatre', '#7a2f4a', 3, 'star', 'Festival theatre')],
     Qgis.RenderUnit.Millimeters)
labels(places, 'name', 6.5, '#3a2c1c', min_scale=3000)
closer_than(places, 12000)
furniture = layer('furniture', 'Stalls, pergolas, benches, lamps')
dots(furniture, 'kind', [('stall', '#c0392b', 3, 'square', 'Market stall'), ('pergola', '#7a5a34', 4.5, 'square', 'Pergola'),
                         ('cafe', '#d98a3a', 2, 'circle', 'Cafe table'), ('bench', '#6b4a2b', 1.4, 'square', 'Bench'),
                         ('lamp', '#333333', .8, 'circle', 'Lamp')])
closer_than(furniture, 2500)

group = tree.insertGroup(0, 'ZONE 01 + 02 — PLAN ON RETOPOLOGY MESH (07)')
for lyr, on in [(site, True), (public, True), (places, True), (furniture, True), (planting, True),
                (grove, True), (buildings, True), (existing, True), (plots, True), (mesh, True), (streets, True), (detail, True), (hosh, True),
                (sections, True), (water, True), (channels, True), (walls, True), (fields, True), (land, True),
                (levels, False), (nobuild, False), (seen, False), (tracks, False)]:
    node = group.addLayer(lyr)
    node.setItemVisibilityChecked(on)
    node.setExpanded(lyr in (buildings, sections, mesh))

ext = site.extent()
ext.grow(80)
project.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(ext, project.crs()))
project.setTitle('Fuheis  |  Zone 01 + 02 plan on the retopology mesh')
assert project.write(OUT), project.error()
print('wrote', OUT)

if len(sys.argv) > 1:
    visible = [n.layer() for n in tree.findLayers() if n.isVisible() and n.layer() and n.layer().isValid()]
    rect = ext
    if len(sys.argv) > 2:
        rect = QgsRectangle(*map(float, sys.argv[2].split(',')))
    ms = QgsMapSettings()
    ms.setLayers(visible)
    ms.setDestinationCrs(project.crs())
    ms.setExtent(rect)
    ms.setOutputSize(QSize(2000, int(2000 * rect.height() / rect.width())))
    ms.setOutputDpi(110)
    ms.setBackgroundColor(QColor('white'))
    job = QgsMapRendererParallelJob(ms)
    job.start()
    job.waitForFinished()
    job.renderedImage().save(sys.argv[1])
    print('bad layers', [l.name() for l in project.mapLayers().values() if not l.isValid()])
