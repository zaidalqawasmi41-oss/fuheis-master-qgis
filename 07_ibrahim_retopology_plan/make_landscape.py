"""Trails, fields, walls, planting, water and public furniture around the plan of make_plan.py.

Running this file runs make_plan.py first and then adds the landscape layers to the same
GeoPackage. Every layer is REPLACED, including edits made to it in QGIS.

Nothing here is a building on no-build ground: the steep, wooded and wadi quads of the mesh get
planting, dry-stone walls, small check dams and footpaths.

Run with QGIS's Python:  python-qgis-ltr.bat make_landscape.py
"""
import collections
import math

import networkx as nx
import numpy as np
import shapely
from contourpy import contour_generator
from osgeo import ogr
from scipy import ndimage
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import linemerge, unary_union

import make_groves
import make_plan as P
from make_plan import (CAR_LINES, DEM, GROVES, HOUSES, ROW_ALL, SITE, SLOPE, STEEP_G, WADI, clean, key,
                       lines, polys, quad_at, rows, z_at)

O = np.array([760000.0, 3545000.0])
at_xy = lambda x, y: Point(O + (x, y))
rng = np.random.default_rng(7)
house_union = unary_union([g for g, a in P.houses_out])
site_of = {a['kind']: g for g, a in P.public_out}
house_of = {a['kind']: next((h for h, b in P.houses_out if b['plot_id'] == a['site_id']), None) for g, a in P.public_out}
plot_union = unary_union([g for g, a in P.plots_out])
court_union = unary_union([g for g, a in P.courts])
public_union = unary_union(list(site_of.values()))
BUILT = unary_union([ROW_ALL, plot_union, court_union, public_union, HOUSES])


def downhill(p, d=12):
    gx = (DEM.at(p.x + d, p.y) - DEM.at(p.x - d, p.y)) / (2 * d)
    gy = (DEM.at(p.x, p.y + d) - DEM.at(p.x, p.y - d)) / (2 * d)
    v = -np.array([float(gx), float(gy)])
    return v / (np.linalg.norm(v) or 1)


def bearing(v):
    """Degrees from east, counter-clockwise."""
    return round(math.degrees(math.atan2(v[1], v[0])), 1)


def unit(v):
    return np.asarray(v, float) / (np.linalg.norm(v) or 1)


# ---------------------------------------------------------------- trails on mesh lines
T = nx.Graph()
wadi_core = unary_union([g.buffer(3) for g in P.wadis])
for f, g in rows(P.MESH, 'edges'):
    if g.intersection(SITE.buffer(12)).length < .7 * g.length or g.intersection(HOUSES.buffer(2)).length > 2 \
            or g.intersection(plot_union).length > 3 or g.intersection(house_union.buffer(1)).length > 0:
        continue
    a, b = key(g.coords[0]), key(g.coords[-1])
    grade = abs(z_at(b) - z_at(a)) / g.length
    on_street = g.intersection(CAR_LINES.buffer(8)).length > .6 * g.length
    T.add_edge(a, b, geom=g, grade=grade, street=on_street,
               cost=g.length * (1 + 10 * max(0, grade - .08) + 160 * max(0, grade - .25)) * (.8 if on_street else 1)
               * (1 + 1.5 * g.intersection(wadi_core).length / g.length))
T = T.subgraph(max(nx.connected_components(T), key=len)).copy()
nodes_t = np.array(list(T.nodes))


def node_near(p):
    return tuple(nodes_t[np.argmin(np.linalg.norm(nodes_t - (p.x, p.y), axis=1))])


gates = {f['code']: g for f, g in rows('03_zone02_mohammed/Zone02_Completed_Streets.gpkg', 'z2_completed_junctions')}
west = gates.get('J01', at_xy(620, 487))
start = node_near(west)


def clear_link(a, b):
    """Shortest link between two shapes that goes round the houses: straight, or with one bend."""
    edge = a if a.geom_type == 'LineString' else a.exterior if a.geom_type == 'Polygon' else None
    tries = [shapely.shortest_line(a, b)]
    if edge is not None:
        tries += [shapely.shortest_line(edge.interpolate(t), b) for t in np.arange(0, edge.length, 2.0)]
    free = [l for l in tries if l.length < .1 or l.distance(house_union) > 1.3]
    if not free:
        for m in shapely.points(np.array([(x, y) for x in np.arange(-60, 61, 5) for y in np.arange(-60, 61, 5)]) + a.centroid.coords[0]):
            if m.distance(house_union) > 2 and m.distance(b) > 2:
                p, q = shapely.shortest_line(a, m).coords[0], shapely.shortest_line(m, b).coords[1]
                l = LineString([p, m.coords[0], q])
                if l.distance(house_union) > 1.3:
                    free.append(l)
    return min(free or tries[:1], key=lambda l: l.length)


# each named walk is the cheapest way along mesh lines between its stops
WALKS = [
    ('Olive ring', 'حلقة الزيتون', [(620, 487), (745, 560), (860, 690), (945, 790), (1100, 860), (1240, 925), (1330, 1080), (1420, 1215),
                                     (1560, 1120), (1650, 975), (1760, 880), (1800, 740), (1640, 575), (1480, 540), (1300, 600),
                                     (1160, 290), (985, 340), (860, 410), (745, 460), (620, 487)]),
    ('Wadi walk', 'ممشى الوادي', [(620, 487), (480, 600), (420, 730), (520, 790), (680, 960), (790, 1060), (960, 1050), (1080, 1160),
                                   (1200, 1320), (1390, 1440), (1520, 1330), (1560, 1120)]),
    ('Ridge link', 'وصلة الحافة', [(680, 960), (800, 870), (945, 790)]),
    ('South terraces walk', 'ممشى المدرجات الجنوبية', [(985, 340), (1040, 235), (1250, 205), (1450, 215), (1500, 330)]),
    ('East wadi walk', 'ممشى الوادي الشرقي', [(1560, 1120), (1700, 1040), (1800, 960), (1878, 860)]),
]
trail_edges = {}
for name, arabic, stops in WALKS:
    for p, q in zip(stops, stops[1:]):
        a, b = node_near(at_xy(*p)), node_near(at_xy(*q))
        if a == b:
            continue
        route = P.route_on_mesh(T, [a], lambda n: n == b, lambda u, v, d: d['cost'], 45.0)
        for u, v in zip(route, route[1:]):
            d = T[u][v]
            trail_edges.setdefault(frozenset((u, v)), (name, arabic, d))
            d['cost'] = min(d['cost'], d['geom'].length * .5)
trail_recs = []
taken_ground = unary_union([ROW_ALL, HOUSES])
for e, (name, arabic, d) in trail_edges.items():
    for part in lines(d['geom'].difference(taken_ground)):
        if part.length > 4:
            trail_recs.append((part, 'steps' if d['grade'] > .2 else 'trail', name, arabic, d['grade']))
# the gate into Zone 03
s01 = [g for f, g in rows('04_zone03_ecoadventure/Zone03_design.gpkg', 'seating_lounges_pts') if f['code'] == 'S01']
if s01:
    g = LineString([*clear_link(s01[0], west).coords, start])  # round the houses, not through them
    trail_recs.append((g, 'trail', 'Olive ring', 'حلقة الزيتون', abs(z_at(start) - z_at(s01[0].coords[0])) / g.length))

# service lane to the olive press, along mesh lines and off the groves where it can be
lane_graph = nx.Graph()
for a, b, d in T.edges(data=True):
    g = d['geom']
    bad = g.intersection(GROVES).length / g.length
    lane_graph.add_edge(a, b, geom=g, grade=d['grade'], cost=g.length * (1 + 30 * max(0, d['grade'] - .1) + 2 * bad))
press = site_of['press']
ends = [n for n in lane_graph if Point(n).distance(CAR_LINES) < 22 and Point(n).distance(press) < 420]
dist, path = nx.multi_source_dijkstra(lane_graph, ends, weight='cost')
goal = min((n for n in lane_graph if Point(n).distance(press) < 8 and n in dist), key=dist.get)
route = path[goal]
farm_recs = [(lane_graph[u][v]['geom'], lane_graph[u][v]['grade']) for u, v in zip(route, route[1:])]
join = shapely.shortest_line(Point(route[0]), CAR_LINES)
if join.length > .5:
    farm_recs.append((join, abs(z_at(join.coords[0]) - z_at(join.coords[-1])) / join.length))
FARM = unary_union([g for g, _ in farm_recs])
trail_recs = [t for t in trail_recs if t[0].intersection(FARM.buffer(1)).length < .5 * t[0].length]
PATHS = unary_union([t[0] for t in trail_recs] + [FARM])


def street_row(g, k, name, grade, row, way=0.0):
    P.streets_out.append((g, dict(street_id=f'ST-{len(P.streets_out) + 1:03d}', name=name, street_type=k, row_width_m=row,
                                  carriageway_m=way, sidewalk_m=round((row - way) / 2, 2), length_m=round(g.length, 1),
                                  max_grade_pct=round(100 * grade, 1), cut_fill_m=0.0, status='proposed')))


for g, k, name, arabic, grade in trail_recs:
    street_row(g, k, name, grade, 2.0 if k == 'steps' else 2.5)
for g, grade in farm_recs:
    street_row(g, 'farm', 'Farm lane to the press', grade, 4.0, 4.0)

# ---------------------------------------------------------------- landscape: what each open quad grows
trees_now = np.loadtxt(P.os.path.join(P.HERE, 'existing_trees.csv'), delimiter=',', skiprows=1)
trees_now = trees_now[shapely.contains_xy(GROVES, trees_now[:, 0], trees_now[:, 1])]
under_way = shapely.contains_xy(unary_union([ROW_ALL] + [g.buffer(1) for g in P.OLD_HOUSES]), trees_now[:, 0], trees_now[:, 1])
trees_now = trees_now[~under_way]
in_path = shapely.contains_xy(unary_union([FARM.buffer(2)]), trees_now[:, 0], trees_now[:, 1])
# houses between the trees, reached by lanes on mesh lines
grove_houses, grove_lanes, replanted, commons, forest_rooms = make_groves.build(T, unary_union([t[0] for t in trail_recs]), FARM, trees_now[:, :2])
for g, grade in grove_lanes:
    trail_recs.append((g, 'steps' if grade > .2 else 'walk', 'Grove lane', 'درب البستان', grade))
    street_row(g, 'steps' if grade > .2 else 'walk', 'Grove lane', grade, 3.0 if grade <= .2 else 2.0)
PATHS = unary_union([PATHS] + [g for g, _ in grove_lanes])
P.houses_out += [(h, {**a, 'bldg_id': f'RB-{len(P.houses_out) + k + 1:03d}'}) for k, (h, a) in enumerate(grove_houses)]
GROVE_UNION = unary_union([h for h, a in grove_houses])
house_union = unary_union([house_union, GROVE_UNION])
BUILT = unary_union([BUILT, GROVE_UNION.buffer(1.5)])
in_path = in_path | shapely.contains_xy(unary_union([g.buffer(1.0) for g, _ in grove_lanes] or [Polygon()]), trees_now[:, 0], trees_now[:, 1])
lane_trees = int(in_path.sum())
in_path[replanted] = True
KINDS = {'olive_kept': 'Olive grove, kept and worked', 'riparian': 'Wadi planting',
         'oak_slope': 'Oak and pistachio on half-moon bunds', 'orchard': 'New terrace orchard',
         'vines': 'Vine terraces', 'gardens': 'Neighbourhood food gardens'}
path_clear = PATHS.buffer(2.2)
open_land = SITE.difference(unary_union([BUILT, PATHS.buffer(1.3)]))
fields, walls, planting = [], [], []
grown = collections.defaultdict(list)
taken_tree = {}


def free_spot(x, y, gap):
    c = (int(x // 6), int(y // 6))
    return not any((q[0] - x) ** 2 + (q[1] - y) ** 2 < gap * gap
                   for i in (-1, 0, 1) for j in (-1, 0, 1) for q in taken_tree.get((c[0] + i, c[1] + j), ()))


def plant(x, y, species, h, gap=3.0):
    if not free_spot(x, y, gap):
        return False
    taken_tree.setdefault((int(x // 6), int(y // 6)), []).append((x, y))
    status = 'existing' if species in ('olive_kept', 'wadi_tree') else 'proposed'
    planting.append((Point(x, y), dict(species=str(species), height_m=round(float(h), 1), status=status)))
    return True


wet_zone = WADI.buffer(14)
for (x, y), lost in zip(trees_now, in_path):
    if not lost:
        wet = wet_zone.contains(Point(x, y))
        plant(x, y, 'wadi_tree' if wet else 'olive_kept', rng.uniform(4.5, 7.5) if wet else rng.uniform(3.2, 4.8), 2.0)


for q, g in quad_at.items():
    piece = clean(g.intersection(open_land))
    if piece.is_empty or piece.area < 60:
        continue
    c = piece.centroid
    slope = float(np.nanmean(SLOPE.inside(piece, 4)))
    near_home = c.distance(plot_union) < 38
    near_press = min(c.distance(press), c.distance(site_of['guesthouse'])) < 150
    for kind, area in (('olive_kept', piece.intersection(GROVES)), ('riparian', piece.intersection(WADI).difference(GROVES))):
        for p in polys(clean(area)):
            if p.area > 25:
                fields.append((p, dict(quad_id=q, kind=kind, name=KINDS[kind], slope_pct=round(slope, 1), area_m2=round(p.area))))
    rest = clean(piece.difference(unary_union([GROVES, WADI])))
    kind = None
    if not rest.is_empty and rest.area > 40:
        kind = ('vines' if near_press and slope < 44 else 'oak_slope' if slope > (47 if near_home else 36)
                else 'gardens' if near_home else 'orchard')
        for p in polys(rest):
            if p.area > 25:
                fields.append((p, dict(quad_id=q, kind=kind, name=KINDS[kind], slope_pct=round(slope, 1), area_m2=round(p.area))))
    # what is worked here; the walls and rows are set out afterwards, across all the quads at once
    worked = clean(piece.difference(WADI).difference(path_clear))
    if kind in ('vines', 'gardens', 'orchard'):
        grown['terrace_new'].append(worked)
    elif slope > 14 and piece.intersection(GROVES).area > .4 * piece.area:
        grown['terrace_old'].append(clean(worked.intersection(GROVES)))
    if kind:
        grown[kind].append(clean(rest.difference(path_clear)))

# ---------------------------------------------------------------- terraces and rows follow the contours
x0, y0, x1, y1 = SITE.buffer(20).bounds
cx, cy = np.meshgrid(np.arange(x0, x1, 2.0), np.arange(y0, y1, 2.0))
cz = ndimage.gaussian_filter(DEM.at(cx.ravel(), cy.ravel()).reshape(cx.shape), 3.5)
cg = contour_generator(cx, cy, cz)
CONTOURS = []
for level_ in np.arange(math.floor(cz.min() * 2) / 2, cz.max(), .5):
    for c in cg.lines(level_):
        if len(c) > 3:
            l = LineString(c)
            CONTOURS.append((float(level_), np.array([l.interpolate(d).coords[0] for d in np.arange(0, l.length, 2.0)])))
CONTOURS = [c for c in CONTOURS if len(c[1]) > 3]


class Taken:
    """Points already used, so that neighbouring rows keep their distance."""
    def __init__(self):
        self.cells = collections.defaultdict(list)

    def near(self, x, y, r):
        k = int(r // 4) + 1
        i, j = int(x // 4), int(y // 4)
        return any((x - u) ** 2 + (y - v) ** 2 < r * r for a in range(-k, k + 1) for b in range(-k, k + 1)
                   for u, v in self.cells.get((i + a, j + b), ()))

    def add(self, pts):
        for x, y in pts:
            self.cells[int(x // 4), int(y // 4)].append((x, y))


def bands(parts_, rise, offset=0.0, shortest=12.0, gap=3.6, inset=.8, taken=None):
    """Whole contour lines at every `rise` metres of fall, cut only where the worked ground stops.
    Lines closer than `gap` to one already set out are left off, which happens on the steepest ground."""
    area = unary_union([p.buffer(.3) for p in parts_ if not p.is_empty]).buffer(-.3 - inset)
    if area.is_empty:
        return []
    shapely.prepare(area)
    taken = Taken() if taken is None else taken
    out = []
    for z, pts in CONTOURS:
        if abs((z - offset) % rise) > .01 and abs((z - offset) % rise - rise) > .01:
            continue
        inside = shapely.contains_xy(area, pts[:, 0], pts[:, 1])
        run, done = [], []
        for p, ok in zip(pts, inside):
            if ok and not taken.near(p[0], p[1], gap):
                run.append(p)
                continue
            done.append(run)
            run = []
        for run in done + [run]:
            if 2.0 * (len(run) - 1) >= shortest:
                out.append((z, LineString(run)))
                taken.add(run)
    return out


def along_row(l, step, first=2.0):
    return [l.interpolate(d) for d in np.arange(first, l.length, step)]


# dry-stone walls every 2.5 m of fall, the trees half way between two walls
stone = Taken()
for label, key_ in (('new', 'terrace_new'), ('repaired', 'terrace_old')):
    for z, l in bands(grown[key_], 2.5, 0.0, 12.0, 4.0, taken=stone):
        m = l.interpolate(.5, normalized=True)
        h = float(np.clip(float(SLOPE.at(m.x, m.y)) / 100 * 5.0, .7, 1.8))
        walls.append((l.simplify(.25), dict(kind='terrace', status=label, height_m=round(h, 1))))
for kind in ('orchard', 'gardens'):
    seen = Taken()
    seen.cells.update({k: list(v) for k, v in stone.cells.items()})
    rows_ = bands(grown[kind], 2.5, 1.5, 7.0, 3.0, taken=seen)
    rows_ += bands(grown[kind], 2.5, .5, 14.0, 7.5, taken=seen)        # a second row where the terrace is wide
    for z, l in rows_:
        k = int(round(z / 2.5))
        if kind == 'gardens' and k % 4 == 2:                           # every fourth garden terrace is lavender
            walls.append((l.simplify(.25), dict(kind='lavender', status='new', height_m=.5)))
            continue
        # one crop to a terrace, so that each band of the hill reads in its own colour
        sp = (['olive', 'olive', 'almond', 'olive', 'fig', 'olive'] if kind == 'orchard' else
              ['pomegranate', 'fig', 'almond', 'lemon', 'olive', 'fig'])[k % 6]
        for p in along_row(l, 6.4, 2.0 + rng.uniform(0, 1.5)):
            plant(p.x, p.y, sp, rng.uniform(2.8, 4.0), 4)
for z, l in bands(grown['vines'], 1.0, 0.0, 6.0, 2.7, 1.0):
    walls.append((l.simplify(.2), dict(kind='vine_row', status='new', height_m=1.3)))
for z, l in bands(grown['oak_slope'], 7.0, 3.0, 10.0, 8.0):
    for p in along_row(l, 10.0, 3.0 + rng.uniform(0, 3)):
        s = float(SLOPE.at(p.x, p.y))
        if s > 85 or rng.random() < .12:                                # bare rock faces stay bare
            continue
        if plant(p.x, p.y, rng.choice(['oak', 'pistachio', 'pine'], p=[.6, .25, .15]), rng.uniform(3.2, 6.5), 5) and s < 62:
            d = downhill(p)
            t0 = math.atan2(d[1], d[0])
            arc = LineString([(p.x + 2.6 * math.cos(t0 + t), p.y + 2.6 * math.sin(t0 + t)) for t in np.linspace(-1.35, 1.35, 7)])
            walls.append((arc, dict(kind='bund', status='new', height_m=.5)))

# ---------------------------------------------------------------- wadi: check dams, pools, footbridges
channel = unary_union([g for g in P.wadis]).intersection(SITE.buffer(10))
channel = linemerge(channel) if channel.geom_type == 'MultiLineString' else channel
water, places, channels = [], [], []
for l in lines(channel):
    if l.length < 30:
        continue
    c = np.array(l.simplify(7).coords)
    for _ in range(3):                                   # round the raster stair-steps of the stream line
        c = np.concatenate([c[:1], np.stack([.75 * c[:-1] + .25 * c[1:], .25 * c[:-1] + .75 * c[1:]], 1).reshape(-1, 2), c[-1:]])
    channels.append(LineString(c))
for l in channels:
    for d in np.arange(28, l.length - 10, 62):
        p, r = l.interpolate(d), l.interpolate(d + 2)
        if not SITE.buffer(6).contains(p):
            continue
        c, t = np.array([p.x, p.y]), unit([r.x - p.x, r.y - p.y])
        n = np.array([-t[1], t[0]])
        up = -1 if DEM.at(*(c - 14 * t)) >= DEM.at(*(c + 14 * t)) else 1
        walls.append((LineString([c - 5.5 * n, c + 5.5 * n]), dict(kind='check_dam', status='new', height_m=1.2)))
        m = c + up * 9 * t
        ring = [m + 8 * math.cos(a) * t + (3.2 + .5 * math.sin(3 * a)) * math.sin(a) * n for a in np.linspace(0, 2 * math.pi, 20)[:-1]]
        water.append((Polygon(ring), dict(kind='pool', name='Pool behind a check dam')))
        for s in range(5):
            x, y = m + rng.uniform(-10, 10) * t + rng.choice([-1, 1]) * rng.uniform(5, 9) * n
            if not path_clear.contains(Point(x, y)) and not BUILT.contains(Point(x, y)):
                plant(x, y, 'willow', rng.uniform(4, 6.5), 4)


def place(kind, name, arabic, p, angle=0.0, note=''):
    p = p if isinstance(p, Point) else Point(p)
    places.append((p, dict(place_id=f'PL-{len(places) + 1:02d}', kind=kind, name=name, name_ar=arabic,
                           angle_deg=round(float(angle), 1), elev_m=round(z_at((p.x, p.y)), 1), note=note)))


for l in channels:
    for g, *_ in trail_recs:
        for p in shapely.get_parts(g.intersection(l)):
            if p.geom_type == 'Point' and all(p.distance(q) > 25 for q, a in places if a['kind'] == 'footbridge'):
                d = g.project(p)
                u, v = g.interpolate(max(0, d - 3)), g.interpolate(min(g.length, d + 3))
                place('footbridge', 'Stone footbridge', 'جسر حجري للمشاة', p, bearing((v.x - u.x, v.y - u.y)))

# ---------------------------------------------------------------- lookouts, rests and watchtowers
trail_line = unary_union([t[0] for t in trail_recs])


def on_trail(x, y):
    return Point(shapely.shortest_line(trail_line, at_xy(x, y)).coords[0])


for kind, name, arabic, x, y, note in [
        ('belvedere', 'North lookout', 'المطل الشمالي', 1420, 1260, 'Level platform with a pergola at the north tip of the ridge'),
        ('belvedere', 'Ridge lookout', 'مطل الحافة', 930, 805, 'End of the souq street, facing the wadi'),
        ('belvedere', 'West lookout', 'المطل الغربي', 430, 760, 'Above the bend of the wadi'),
        ('belvedere', 'East wadi lookout', 'مطل الوادي الشرقي', 1755, 1000, 'Over the cliff and the eastern wadi'),
        ('watchtower', 'Grove watchtower', 'قصر الزيتون', 770, 610, 'Dry-stone field tower, tool store below and seat on top'),
        ('watchtower', 'South grove watchtower', 'قصر الكرم الجنوبي', 1190, 330, 'Dry-stone field tower at the edge of the terraces'),
        ('lounge', 'Ring rest stop', 'استراحة الحلقة', 1250, 1040, 'Shaded seats on the Olive ring'),
        ('lounge', 'Wadi rest stop', 'استراحة الوادي', 1100, 1190, 'Shaded seats on the Wadi walk'),
        ('lounge', 'South rest stop', 'استراحة الجنوب', 1260, 205, 'Shaded seats above the southern wadi')]:
    p = on_trail(x, y)
    d = downhill(p)
    c = Point(np.array([p.x, p.y]) + d * (6 if kind != 'watchtower' else -7))
    if c.within(WADI) or c.distance(house_union) < 6:
        c = p
    place(kind, name, arabic, c, bearing(d), note)

# ---------------------------------------------------------------- squares, theatre, school yard, parks
details, furniture = [], []


def thing(kind, p, angle=0.0):
    furniture.append((Point(p), dict(kind=kind, angle_deg=round(float(angle), 1))))


def detail(g, kind, name):
    details.extend((p, dict(kind=kind, name=name, area_m2=round(p.area))) for p in polys(g))


def fit(site, w, d, avoid, toward=None):
    """Most level place for a w x d rectangle inside a site, clear of what is there, near `toward`."""
    room = clean(site.buffer(-1.5).difference(avoid))
    if room.is_empty:
        return None
    best = None
    x0, y0, x1, y1 = site.bounds
    axis = np.array(site.minimum_rotated_rectangle.exterior.coords)
    base = math.atan2(*(axis[1] - axis[0])[::-1])
    shapely.prepare(room)
    for a in (base, base + math.pi / 2):
        u, v = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
        for x in np.arange(x0, x1, 3):
            for y in np.arange(y0, y1, 3):
                c = np.array([x, y])
                r = Polygon([c - u * w / 2 - v * d / 2, c + u * w / 2 - v * d / 2, c + u * w / 2 + v * d / 2, c - u * w / 2 + v * d / 2])
                if not room.contains(r):
                    continue
                z = DEM.at(*np.array(r.exterior.coords)[:-1].T)
                score = z.max() - z.min() + (0 if toward is None else .05 * toward.distance(r))
                if best is None or score < best[0]:
                    best = (score, r, math.degrees(a))
    return best and best[1:]


NONE = Polygon()
hall_of = lambda what, d: house_of[what].buffer(d) if house_of.get(what) is not None else NONE

# souq square: cistern fountain, stalls, pergolas and cafe tables, a row of plane trees on each long side, open in the middle
sq = site_of['square']
mr = np.array(sq.minimum_rotated_rectangle.exterior.coords)
u = unit(max((mr[1] - mr[0], mr[2] - mr[1]), key=np.linalg.norm))
v = np.array([-u[1], u[0]])
inner = clean(sq.buffer(-4))
detail(sq.buffer(-.6), 'paving', 'Souq square paving')
mid = np.array(sq.centroid.coords[0])
place('fountain', 'Souq square cistern', 'بئر ساحة السوق', mid, bearing(u), 'Rainwater cistern under the paving, basin on top')
used_pts = [mid]
layout = [(6 * s, 6.5, 'stall') for s in range(-5, 6) if s] + [(-16, -2, 'pergola'), (17, -2, 'pergola')] + [(x, -8, 'cafe') for x in (-34, -26, -8, 8, 26, 34)]
for a, b, kind in layout:
    p = mid + a * u + b * v
    if inner.contains(Point(p)):
        thing(kind, p, bearing(u))
        used_pts.append(p)
for a in np.arange(-49.5, 50, 11.0):
    for b in (-13, 12.5):
        p = mid + a * u + b * v
        if inner.contains(Point(p)) and min(np.linalg.norm(p - q) for q in used_pts) > 4.5:
            plant(*p, 'plane', rng.uniform(6, 7.5), 4)

# hill square
sa = site_of['saha']
room = max(polys(clean(sa.difference(hall_of('saha', 3))).buffer(-3)), key=lambda p: p.area)
m = room.centroid if room.contains(room.centroid) else room.representative_point()
detail(sa.buffer(-.6), 'paving', 'Hill square paving')
place('fountain', 'Hill square cistern', 'بئر ساحة التل', m, 0, 'Rainwater cistern under the paving, basin on top')
for k in range(8):
    a = k * math.pi / 4
    p = np.array([m.x, m.y]) + 9 * np.array([math.cos(a), math.sin(a)])
    if room.contains(Point(p)):
        if k % 2 == 0:
            plant(*p, 'plane', rng.uniform(5.5, 7), 4)
        else:
            thing('bench', p, math.degrees(a) + 90)

# festival theatre: stone tiers on the natural bowl, stage at the foot
room = max(polys(clean(site_of['theatre'].difference(hall_of('theatre', 5)).buffer(-2))), key=lambda p: p.area)


def sector(foot, facing, r0, r1, spread):
    ts = np.linspace(-spread, spread, 22)
    arc = lambda r, seq: [foot + r * np.array([math.cos(facing + t), math.sin(facing + t)]) for t in seq]
    return Polygon(arc(r0, ts) + arc(r1, ts[::-1]))


best = None
for x in np.arange(room.bounds[0], room.bounds[2], 3):
    for y in np.arange(room.bounds[1], room.bounds[3], 3):
        if not room.contains(Point(x, y)):
            continue
        d = downhill(Point(x, y), 16)
        fan = sector(np.array([x, y]), math.atan2(-d[1], -d[0]), .5, 27, 1.15)
        inside = fan.intersection(room).area / fan.area
        if best is None or inside > best[0] + 1e-6:
            best = (inside, np.array([x, y]), d)
_, foot, d = best
facing = math.atan2(-d[1], -d[0])                       # from the stage up the slope
for k in range(9):
    detail(sector(foot, facing, 8.5 + 2.1 * k, 10.6 + 2.1 * k, 1.15).intersection(room), 'theatre_tier', f'Theatre tier {k + 1}')
side = np.array([-d[1], d[0]])
detail(Polygon([foot + 6.5 * side, foot + 6.5 * side + 5 * d, foot - 6.5 * side + 5 * d, foot - 6.5 * side]), 'stage', 'Festival stage')
place('theatre', 'Fuheis festival theatre', 'مسرح مهرجان الفحيص', foot, math.degrees(facing), 'Open-air stone tiers on the natural bowl')
tiers = unary_union([g for g, a in details if a['kind'] in ('theatre_tier', 'stage')])

# school: ball court and play yard
sc, busy = site_of['school'], hall_of('school', 5)
court = fit(sc, 28, 16, busy)
if court:
    detail(court[0], 'sports_court', 'Shared ball court, open to the hara after school')
    busy = unary_union([busy, court[0].buffer(2)])
yard = fit(sc, 16, 12, busy, toward=house_of['school'])
if yard:
    detail(yard[0], 'playground', 'School play yard')
    place('playground', 'School play yard', 'ملعب المدرسة', yard[0].centroid, yard[1])
    busy = unary_union([busy, yard[0].buffer(2)])

# park-once court: bays under solar shade
pk = site_of['parking']
bay = next((b for b in (fit(pk, w, d, NONE) for w, d in ((38, 16), (34, 16), (30, 11), (24, 11), (18, 11))) if b), None)
if bay:
    bays = int(bay[0].minimum_rotated_rectangle.length / 2 // 2.5)
    detail(bay[0], 'parking', 'Shared parking bays')
    place('solar', 'Solar shade over the bays', 'مظلة شمسية', bay[0].centroid, bay[1], f'about {bays} bays')

# neighbourhood parks: loop path, play area, pergola, shade trees
for what, nm, ar in (('park_upper', 'Upper park', 'الحديقة العليا'), ('park_east', 'East park', 'الحديقة الشرقية'),
                     ('park_hill', 'Hill belvedere', 'مطل التل'), ('park_gate', 'East gate garden', 'حديقة البوابة')):
    pg = site_of.get(what)
    if pg is None:
        continue
    avoid = NONE
    for p in polys(pg.buffer(-5)):
        l = LineString(p.exterior.coords)
        if l.length > 30:
            street_row(l, 'walk', f'{nm} path', 0.0, 2.0)
            avoid = unary_union([avoid, l.buffer(1.5)])
            entry = clear_link(l, CAR_LINES)
            entry = entry if entry.length < 60 else clear_link(l, ROW_ALL)
            e = np.array(entry.coords)
            entry = LineString([*e[:-1], e[-1] + .5 * unit(e[-1] - e[-2])])
            street_row(entry, 'walk', f'{nm} path', abs(z_at(e[0]) - z_at(e[-1])) / max(1, entry.length), 2.0)
    spot = fit(pg, 13, 10, avoid) if what in ('park_upper', 'park_east') else None
    if spot:
        detail(spot[0], 'playground', f'{nm} playground')
        place('playground', f'{nm} playground', 'ملعب الأطفال', spot[0].centroid, spot[1])
        avoid = unary_union([avoid, spot[0].buffer(2)])
    spot = fit(pg, 8, 6, avoid)
    if spot:
        place('belvedere' if what in ('park_hill', 'park_gate') else 'lounge', nm, ar, spot[0].centroid, bearing(downhill(pg.centroid)), 'Pergola and seats')
        avoid = unary_union([avoid, spot[0].buffer(2)])
    x0, y0, x1, y1 = pg.bounds
    for x in np.arange(x0, x1, 7.5):
        for y in np.arange(y0, y1, 7.5):
            p = Point(x + rng.uniform(-1.5, 1.5), y + rng.uniform(-1.5, 1.5))
            if pg.buffer(-2).contains(p) and not avoid.contains(p) and rng.random() < .75:
                plant(p.x, p.y, rng.choice(['oak', 'almond', 'carob', 'pine']), rng.uniform(4, 6.5), 4.5)

for what, keep_free, sp in (('school', busy, 'carob'), ('theatre', unary_union([hall_of('theatre', 5), tiers.buffer(2)]), 'almond'),
                            ('guesthouse', hall_of('guesthouse', 3), 'olive'), ('press', hall_of('press', 4), 'olive'),
                            ('parking', bay[0].buffer(1) if bay else NONE, 'carob')):
    for p in polys(clean(site_of[what].buffer(-2.2))):
        edge = LineString(p.exterior.coords)
        for t in np.arange(0, edge.length, 8):
            x = edge.interpolate(t)
            if not keep_free.contains(x):
                plant(x.x, x.y, sp, rng.uniform(4, 5.5), 5)

# the middle of each grove block stays common ground: a shared oven, seats, a cistern
for b, c in commons:
    if c.distance(CAR_LINES) < 11 or c.distance(GROVE_UNION) < 5:          # not on a street, not at a front door
        continue
    place('commons', f'Grove commons {b[3:]}', 'ساحة البستان', c, bearing(downhill(c)), 'Shared oven, cistern and seats between the olives')
for name, arabic, c in forest_rooms:
    busy = unary_union([GROVE_UNION.buffer(8), unary_union([g.buffer(a['row_width_m'] / 2 + 6.5) for g, a in P.streets_out if g.distance(c) < 90])])
    free = [q for q in (Point(c.x + r * math.cos(t), c.y + r * math.sin(t)) for r in range(0, 61, 4) for t in np.linspace(0, 2 * math.pi, 16, endpoint=False))
            if SITE.buffer(-10).contains(q) and not busy.contains(q)]
    if not free:
        continue
    c = free[0]
    place('lodge', name, arabic, c, bearing(downhill(c)), 'Guest cabins on posts, reached on foot and by a small electric cart')

# each courtyard: cistern, trees in the corners, benches, a rain garden at its low corner
for g, a in P.courts:
    c = np.array(g.centroid.coords[0])
    place('cistern', f"Hosh {a['hosh_id'][2:]} cistern", 'بئر الحوش', c, 0, 'Collects roof water of the houses around the court')
    core = g.buffer(-3.5)
    if core.area < 20:
        continue
    r = np.array(core.minimum_rotated_rectangle.exterior.coords)[:-1]
    low = int(np.argmin([z_at(p) for p in r]))
    for k, p in enumerate(r):
        if k == low:
            water.append((Point(p).buffer(3).intersection(g.buffer(-.8)), dict(kind='rain_garden', name='Courtyard rain garden')))
        elif g.contains(Point(p)):
            plant(*p, rng.choice(['lemon', 'mulberry', 'almond']), rng.uniform(3.2, 4.6), 3)
    for s in (-1, 1):
        p = c + s * 5 * unit(r[1] - r[0])
        if g.contains(Point(p)):
            thing('bench', p, bearing(r[1] - r[0]) + 90)


# ---------------------------------------------------------------- kiosks in the Zone 03 family, bus stops
def beside_street(x, y, off):
    p = at_xy(x, y)
    b = np.array(shapely.shortest_line(CAR_LINES, p).coords[0])
    l = min(lines(CAR_LINES), key=lambda s: s.distance(Point(b)))
    s = l.project(Point(b))
    a0, a1 = l.interpolate(max(0, s - 2)), l.interpolate(min(l.length, s + 2))
    t = unit([a1.x - a0.x, a1.y - a0.y])
    n = np.array([-t[1], t[0]])
    n = n if np.dot(n, np.array([p.x, p.y]) - b) >= 0 else -n
    return Point(b + n * off), bearing(-n)


for kind, nm, ar, x, y, off in (('kiosk', 'Souq coffee kiosk', 'كشك قهوة السوق', 1060, 770, 8), ('kiosk', 'Hill square kiosk', 'كشك ساحة التل', 1065, 462, 8),
                                ('bus_stop', 'Souq bus stop', 'موقف حافلات السوق', 1180, 800, 5.8), ('bus_stop', 'Hill bus stop', 'موقف حافلات التل', 1072, 430, 5.8),
                                ('bus_stop', 'East gate bus stop', 'موقف حافلات البوابة الشرقية', 1875, 830, 5.8)):
    p, angle = beside_street(x, y, off)
    place(kind, nm, ar, p, angle)
spot = fit(press, 6, 5, hall_of('press', 3))
if spot:
    place('kiosk', 'Olive harvest kiosk', 'كشك موسم الزيتون', spot[0].centroid, spot[1])

# ---------------------------------------------------------------- shade and lamps along streets in the haras
STAIRS = unary_union([g for g, a in P.streets_out if a['street_type'] in ('stair', 'walk')])
hara = unary_union([plot_union.buffer(22), public_union.buffer(14)])
for g, a in P.streets_out:
    if a['street_type'] not in ('main', 'local', 'existing'):
        continue
    off = a['carriageway_m'] / 2 + (1.9 if a['street_type'] == 'main' else 1.3)
    for side in (-1, 1):
        for d in np.arange(6 if side > 0 else 12, g.length - 4, 12):
            p, q = g.interpolate(d), g.interpolate(d + .5)
            t = unit([q.x - p.x, q.y - p.y])
            x, y = np.array([p.x, p.y]) + side * off * np.array([-t[1], t[0]])
            w = Point(x, y)
            if not hara.contains(w) or w.distance(CAR_LINES) < off - .6 or w.distance(STAIRS) < 2.6 or w.distance(house_union) < 2.2:
                continue
            if int(d / 12) % 3 == 2:
                thing('lamp', (x, y), bearing(t))
            else:
                plant(x, y, 'street_tree', rng.uniform(4.2, 5.6), 5)
for g, *_ in trail_recs:
    if g.length > 30 and rng.random() < .45:
        p, q = g.interpolate(g.length / 2), g.interpolate(g.length / 2 + 1)
        t = unit([q.x - p.x, q.y - p.y])
        thing('bench', np.array([p.x, p.y]) + 1.9 * np.array([-t[1], t[0]]), bearing(t))

# no new tree inside a house, on a path or in the water
block = unary_union([house_union.buffer(1.2), PATHS.buffer(1.4), tiers.buffer(.5)] + [g for g, a in water if a['kind'] == 'pool']
                    + [g for g, a in details if a['kind'] in ('sports_court', 'playground', 'parking')])
xy = np.array([(g.x, g.y) for g, a in planting])
hit = shapely.contains_xy(block, xy[:, 0], xy[:, 1])
planting[:] = [p for p, h in zip(planting, hit) if not h or p[1]['status'] == 'existing']
# one or two garden trees for most house plots
for g, a in P.plots_out:
    yard = clean(g.buffer(-1.6).difference(house_union.buffer(1.8)))
    for p in sorted(polys(yard), key=lambda p: -p.area)[:2]:
        if p.area > 22:
            c = p.representative_point()
            plant(c.x, c.y, rng.choice(['lemon', 'olive', 'fig', 'almond']), rng.uniform(2.8, 4.2), 3)

# ---------------------------------------------------------------- join what stops short of the network
def network_body():
    net = unary_union([g.buffer(a['row_width_m'] / 2 + .3) for g, a in P.streets_out] + [P.every_way.buffer(1.6)])
    return max(polys(net), key=lambda p: p.area)


for _ in range(40):
    body = network_body()
    loose = [(g, a['name']) for g, a in P.streets_out if not g.intersects(body)]
    loose += [(g, a['name'] + ' entrance') for g, a in P.public_out if g.distance(body) > .5]
    loose = [(g, n, clear_link(g, body)) for g, n in loose]
    loose = [t for t in loose if t[2].length < 45]
    if not loose:
        break
    g, n, l = min(loose, key=lambda t: t[2].length)
    e = np.array(l.coords)
    e = [e[0] - 1.2 * unit(e[1] - e[0]), *e[1:-1], e[-1] + 1.2 * unit(e[-1] - e[-2])]
    street_row(LineString(e), 'walk', n, abs(z_at(e[0]) - z_at(e[-1])) / l.length if l.length > 1 else 0, 4.0 if 'entrance' in n else 3.0)
    block = unary_union([block, P.streets_out[-1][0].buffer(2.2)])
planting[:] = [p for p in planting if p[1]['status'] == 'existing' or not block.contains(p[0])]

# a house between the trees gives way to a path laid later
ways = unary_union([g.buffer(a['carriageway_m'] / 2 if a['carriageway_m'] else .8) for g, a in P.streets_out])
P.houses_out = [(g, a) for g, a in P.houses_out if a['land_use'] not in ('grove_house', 'forest_cabin') or g.intersection(ways).area < .1]

# ---------------------------------------------------------------- write
sections = [(p, dict(street_type=a['street_type'])) for g, a in P.streets_out
            for p in polys(g.buffer(a['row_width_m'] / 2, cap_style='flat' if a['street_type'] in ('stair', 'walk', 'steps') else 'round').intersection(SITE))]
P.ds = ogr.GetDriverByName('GPKG').Open(P.OUT, 1)
for name in ('streets', 'street_sections', 'buildings'):
    P.ds.DeleteLayer(name)
P.write('buildings', ogr.wkbPolygon, P.houses_out)
P.write('streets', ogr.wkbLineString, P.streets_out)
P.write('street_sections', ogr.wkbPolygon, sections)
P.write('fields', ogr.wkbPolygon, fields)
P.write('walls', ogr.wkbLineString, walls)
P.write('planting', ogr.wkbPoint, planting)
P.write('water', ogr.wkbPolygon, [(p, a) for g, a in water for p in polys(g)])
P.write('channels', ogr.wkbLineString, [(g, dict(name='Seasonal wadi channel')) for g in channels])
P.write('public_detail', ogr.wkbPolygon, details)
P.write('places', ogr.wkbPoint, places)
P.write('furniture', ogr.wkbPoint, furniture)
P.ds = None

# ---------------------------------------------------------------- checks
print('--- landscape')
ha = collections.Counter()
for g, a in fields:
    ha[a['kind']] += g.area / 1e4
print('fields ha', {k: round(v, 1) for k, v in ha.items()})
print('planting', dict(collections.Counter(a['species'] for g, a in planting)), 'total', len(planting))
wl = collections.Counter()
for g, a in walls:
    wl[a['kind'] + ' ' + a['status']] += g.length
print('walls m', {k: round(v) for k, v in wl.items()}, 'bunds', sum(a['kind'] == 'bund' for g, a in walls),
      'check dams', sum(a['kind'] == 'check_dam' for g, a in walls))
by = collections.defaultdict(lambda: [0, 0, 0.0])
for g, k, name, arabic, grade in trail_recs:
    by[name][0] += g.length
    by[name][1] += g.length if k == 'steps' else 0
    by[name][2] = max(by[name][2], grade)
print('walks', {k: f'{v[0]:.0f} m, {v[1]:.0f} m stepped, max {100 * v[2]:.0f} %' for k, v in by.items()})
print('farm lane m', round(sum(g.length for g, _ in farm_recs)), 'max grade %', round(100 * max(k for _, k in farm_recs), 1),
      'in groves m', round(FARM.intersection(GROVES).length))
print('places', dict(collections.Counter(a['kind'] for g, a in places)))
print('furniture', dict(collections.Counter(a['kind'] for g, a in furniture)))
print('CHECK trees detected in tree land', len(under_way), 'already on streets or roofs', int(under_way.sum()),
      'lost to the farm lane', int(in_path.sum()), 'kept', sum(a['status'] == 'existing' for g, a in planting))
uses = collections.Counter(a['land_use'] for g, a in P.houses_out)
fu = [g for g, a in P.houses_out]
print('ALL BUILDINGS', len(fu), dict(uses), 'grove lanes m', round(sum(g.length for g, _ in grove_lanes)))
print('trees replanted beside grove houses', len(replanted), 'moved for lanes', lane_trees, '| commons', len(commons))
ways = unary_union([g.buffer(a['carriageway_m'] / 2 if a['carriageway_m'] else .8) for g, a in P.streets_out])
print('CHECK any house on any street or path m2', round(unary_union(fu).intersection(ways).area, 1), [(a['bldg_id'], a['land_use'], b['name'], round(g.intersection(w.buffer(.8)).area, 1)) for g, a in P.houses_out if g.intersection(ways).area > .5 for w, b in P.streets_out if w.buffer(.8).intersection(g).area > .5])
print('CHECK house overlap m2', round(sum(g.area for g in fu) - unary_union(fu).area, 2),
      '| on steep ground', round(unary_union(fu).intersection(STEEP_G).area, 1), '| in wadi', round(unary_union(fu).intersection(WADI).area, 1),
      '| roofs above skyline', sum(a['roof_m'] > a['crest_elev_m'] for g, a in P.houses_out))
print('grove cover %', round(100 * GROVE_UNION.intersection(GROVES).area / GROVES.area, 1))
main = network_body()
off = [(a['street_id'], a['street_type'], a['name'], round(g.length)) for g, a in P.streets_out if not g.intersects(main)]
print('CHECK ways not joined to the network', len(off), off[:12])
print('CHECK public sites off the network', [(a['name'], round(g.distance(main), 1)) for g, a in P.public_out if g.distance(main) > 3])
