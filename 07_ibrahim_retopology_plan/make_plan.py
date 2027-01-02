"""Plan for Zone 01 + Zone 02 laid out on Ibrahim's subdivided retopology mesh.

The mesh carries the plan at two scales. Edges of the hand-modelled cage are where streets and
stair streets run. The subdivision quads inside each cage block are house groups, and on gentle
ground the four quads of a block turn inward to a shared courtyard (hosh) on the block's centre point.

Streets, plots, courtyards, buildings and land use. make_landscape.py imports this file and
adds trails, planting, walls, water and public furniture, so run that one.

Reads the shared data and Retopology_Mesh.gpkg (see make_mesh.py), writes Retopology_Plan.gpkg next to
this file. Re-running REPLACES that GeoPackage, including any edits made to it in QGIS.

Run with QGIS's Python:  python-qgis-ltr.bat make_landscape.py
"""
import collections
import itertools
import heapq
import math
import os
import sys

import networkx as nx
import numpy as np
import shapely
from osgeo import gdal, ogr, osr
from scipy.optimize import linprog
from scipy.sparse import lil_matrix
from scipy.spatial import cKDTree
from shapely.geometry import LineString, MultiLineString, Point, Polygon, box
from shapely.ops import linemerge, substring, unary_union

ogr.UseExceptions()
gdal.UseExceptions()
sys.stdout.reconfigure(encoding='utf-8')

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.environ.get('RETOPO_OUT', os.path.join(HERE, 'Retopology_Plan.gpkg'))

# ---------------------------------------------------------------- rules
STEEP = 45.0            # % slope above which nothing is built (Sheets 43 / 45)
MAX_GRADE = 0.12        # new car streets
MAX_EARTH = 6.0         # m of cut or fill
ROW = {'main': 12.0, 'local': 9.0, 'existing': 10.0, 'stair': 3.0, 'walk': 4.0, 'trail': 2.5}
CARRIAGE = {'main': 6.0, 'local': 5.5, 'existing': 6.0}
FLOOR_H = 3.4
CREST = {'Zone 01': 850.0, 'Zone 02': 851.0}   # skyline cap, Sheet 43
LOT_WIDTH = 12.6        # three houses to a mesh quad, built as a stepped row
MIN_LOT = 110.0
MAX_COVER = 0.52        # share of the plot the house may cover
CAR_REACH = 75.0        # m from a house plot to a car street, the rest on foot
HOSH_SLOPE = 33.0       # % mean slope up to which a block is laid out around a shared courtyard
HOSH_HALF = (17.0, 14.0)  # m from the block centre to the sides of the courtyard, less in small blocks
HOSH_LOT = 20.0         # m from the street centre line to the courtyard, room for a house and its garden
HOSH_PASS = 3.5         # m, width of the passage from the street into the courtyard

# Public places: the mesh quads that hold them, by a point inside each quad
# (m east of 760000, north of 3545000). Every other buildable quad that can be reached is housing.
ROLES = {
    'square': [(1115, 780), (1073, 768)],                   # upper hara: market square off the ridge road
    'theatre': [(1262, 785), (1280, 742), (1230, 735)],     # 27 % bowl on the climbing street: community centre, festival theatre below it
    'school': [(1320, 765), (1375, 775), (1365, 815), (1315, 800)],
    'parking': [(1350, 845)],                               # park once, walk the rest
    'park_upper': [(1400, 820), (1425, 780)],
    'saha': [(1073, 467), (1048, 463)],                     # hill hara: small square, kindergarten, clinic
    'park_hill': [(972, 400), (957, 372)],                  # lookout on the prow of the hill
    'park_east': [(1650, 975)],
    'park_gate': [(1878, 850), (1870, 880)],
    'guesthouse': [(628, 390), (648, 382)],                 # beside the Zone 03 trail gate
    'press': [(860, 690), (877, 668)],                      # olive press between two groves
}
# Buildable on paper, kept open on purpose: cut off by cliffs or wadi, or wanted for a lookout.
KEEP_OPEN = [(1668, 1075), (1710, 1035), (1755, 998), (1775, 1005), (1825, 970), (1857, 930), (407, 800), (423, 780),
             (410, 760), (1225, 1320), (1250, 1305), (1265, 1360), (1272, 1345), (1457, 1237), (1475, 1200), (1467, 1180),
             (752, 635), (785, 655), (817, 680), (847, 705), (868, 730), (893, 655), (1017, 690), (1048, 725), (680, 605),
             (668, 380), (1093, 235), (1148, 210), (1388, 190), (1000, 275), (968, 300), (1245, 905)]

# Olive groves and buildings visible on the satellite image but missing from OSM.
# Coordinates are metres east of 760000 and north of 3545000, traced by eye.
GROVES_SEEN = [
    [(1510, 1252), (1550, 1245), (1556, 1205), (1530, 1155), (1498, 1150), (1495, 1175)],
    [(1670, 955), (1705, 960), (1750, 925), (1745, 850), (1655, 850), (1650, 905)],
    [(1700, 1020), (1720, 1015), (1755, 965), (1730, 955), (1700, 990)],
    [(1050, 720), (1070, 730), (1165, 678), (1185, 650), (1150, 642), (1050, 610),
     (1000, 600), (965, 620), (990, 650), (1030, 680)],
    # wooded floor of the southern wadi
    [(862, 334), (905, 294), (948, 250), (982, 257), (1062, 219), (1148, 186), (1325, 170), (1325, 106), (1177, 114), (1114, 134), (1034, 171), (934, 234), (862, 306)],
]
BUILDINGS_SEEN = [
    [(1262, 965), (1330, 978), (1362, 900), (1340, 862), (1295, 848), (1260, 882)],
    [(1392, 1235), (1445, 1235), (1445, 1160), (1392, 1160)],
    [(1438, 1045), (1485, 1072), (1522, 1040), (1480, 995), (1438, 1000)],
    [(1630, 915), (1690, 920), (1700, 845), (1635, 840)],
    [(880, 780), (930, 778), (948, 720), (900, 712)],
    [(964, 792), (996, 792), (996, 768), (964, 768)],
    [(1360, 522), (1404, 522), (1404, 468), (1360, 468)],
    [(1343, 342), (1418, 342), (1418, 302), (1343, 302)],
    [(1404, 386), (1438, 386), (1438, 348), (1404, 348)],
    [(1448, 368), (1472, 368), (1472, 346), (1448, 346)],
]

# The houses standing on those plots, traced on the satellite image roof by roof.
FOOTPRINTS_SEEN = [
    [(1279.1, 899.2), (1324, 934), (1337.9, 915.7), (1298.3, 884.9), (1286.2, 887.1)],
    [(1310.8, 956.4), (1326.9, 960.8), (1342.3, 939.9), (1361, 909.1), (1356.1, 895.3), (1340.5, 914.5), (1324.6, 935)],
    [(1394.7, 1205.9), (1424, 1226.1), (1440.5, 1211.8), (1416.3, 1190.9), (1398.7, 1194.9)],
    [(1459.4, 1043.6), (1480.3, 1032.6), (1467.1, 1015.4), (1446.2, 1021.6)],
    [(1492.4, 1068.9), (1512.2, 1052.4), (1502.3, 1041.4), (1483.6, 1054.6)],
    [(1645.1, 877.8), (1674.8, 861.3), (1671.5, 845.9), (1648.4, 849.2)],
    [(889.2, 735.4), (906.8, 751.9), (914.5, 736.5), (900.2, 724.4)],
    [(967.9, 781.8), (991, 786.4), (992.1, 779.5), (970.1, 775.2)],
    [(1369.9, 498), (1395, 498), (1395.5, 482), (1382, 476.5), (1368.8, 480)],
    [(1354.1, 333), (1381.2, 334.1), (1381.2, 315.4), (1354.1, 314.3)],
    [(1384.2, 333), (1413.5, 334.1), (1414.6, 316.5), (1384.9, 314.3)],
    [(1405.6, 376.9), (1426.5, 376.9), (1426.5, 358.2), (1406.7, 354.9)],
    [(1449, 365.8), (1469.9, 364.7), (1469.9, 347.1), (1450.1, 348.2)],
    [(1438, 335.5), (1456.7, 333.9), (1455.6, 324.4), (1438, 325.5)],
    [(1486.4, 332.3), (1506.2, 331.2), (1505.1, 319.6), (1487.5, 319.6)],
]

# Streets laid out by hand, as runs of mesh points: every metre of them is a mesh edge.
# The climb: ridge road - head of the wadi - contour of the hill - hill square.
# The ring: from the valley road round the prow of the hill, along the arcs of the mesh.
LOOPS = {
    'climb': [(1170, 782), (1222, 701), (1250, 639), (1214, 569), (1097, 558), (1100, 486), (1101, 447)],
    'ring': [(915, 284), (945, 306), (923, 340), (905, 412), (928, 492), (993, 565), (1097, 614)],
}

# dirt tracks visible on the image but not in OSM. They cross the quads diagonally, so the plan does not
# keep them: LOOPS above replaces both, and their ground goes back to the blocks and the groves.
TRACKS_SEEN = [
    [(1180, 776), (1195, 750), (1210, 710), (1225, 675), (1238, 635), (1241, 615), (1230, 595), (1200, 560),
     (1160, 525), (1125, 500), (1095, 475), (1077, 450), (1072, 410), (1077, 385), (1095, 355), (1115, 332),
     (1135, 310), (1160, 291)],
    [(1050, 800), (1058, 750), (1100, 715), (1150, 685), (1190, 660), (1208, 642), (1190, 638), (1155, 641),
     (1100, 620), (1042, 586), (982, 543), (945, 500), (914, 448), (885, 400), (862, 363)],
]


def local_polys(rings):
    return [Polygon([(760000 + x, 3545000 + y) for x, y in r]) for r in rings]


# ---------------------------------------------------------------- data
def rows(path, name):
    d = ogr.Open(os.path.join(ROOT, path))
    for f in d.GetLayerByName(name):
        g = f.GetGeometryRef()
        if g is None:
            continue
        g = g.Clone()
        g.FlattenTo2D()
        yield f.items(), shapely.from_wkb(bytes(g.ExportToWkb()))


def polys(g):
    return [p for p in shapely.get_parts(g) if p.geom_type == 'Polygon' and p.area > 1]


def clean(g):
    return unary_union(polys(shapely.make_valid(g)))


def lines(g):
    return [p for p in shapely.get_parts(g) if p.geom_type == 'LineString' and p.length > .2]


class Raster:
    def __init__(self, path):
        d = gdal.Open(os.path.join(ROOT, path))
        self.a = d.GetRasterBand(1).ReadAsArray().astype(float)
        nd = d.GetRasterBand(1).GetNoDataValue()
        if nd is not None:
            self.a[self.a == nd] = np.nan
        self.x0, self.dx, _, self.y0, _, self.dy = d.GetGeoTransform()

    def at(self, x, y):
        a = self.a
        c = (np.asarray(x) - self.x0) / self.dx - .5
        r = (np.asarray(y) - self.y0) / self.dy - .5
        c0 = np.clip(np.floor(c).astype(int), 0, a.shape[1] - 2)
        r0 = np.clip(np.floor(r).astype(int), 0, a.shape[0] - 2)
        fc, fr = np.clip(c - c0, 0, 1), np.clip(r - r0, 0, 1)
        return (a[r0, c0] * (1 - fc) * (1 - fr) + a[r0, c0 + 1] * fc * (1 - fr)
                + a[r0 + 1, c0] * (1 - fc) * fr + a[r0 + 1, c0 + 1] * fc * fr)

    def inside(self, g, step=2.5):
        x0, y0, x1, y1 = g.bounds
        xs, ys = np.meshgrid(np.arange(x0 + step / 2, x1, step), np.arange(y0 + step / 2, y1, step))
        xs, ys = xs.ravel(), ys.ravel()
        m = shapely.contains_xy(g, xs, ys)
        if not m.any():
            p = g.representative_point()
            return self.at([p.x], [p.y])
        return self.at(xs[m], ys[m])


DEM = Raster('01_base_data/dem_copernicus_10m.tif')
SLOPE = Raster('01_base_data/Fuheis_All3Zones_Slope_Percent_5m.tif')

gap_r, gap_c = np.where(np.isnan(SLOPE.a))
gx, gy = SLOPE.x0 + (gap_c + .5) * SLOPE.dx, SLOPE.y0 + (gap_r + .5) * SLOPE.dy
SLOPE.a[gap_r, gap_c] = 100 * np.hypot((DEM.at(gx + 10, gy) - DEM.at(gx - 10, gy)) / 20,
                                      (DEM.at(gx, gy + 10) - DEM.at(gx, gy - 10)) / 20)


def z_at(p):
    return float(DEM.at(p[0], p[1]))


zones = {f['zone_id']: clean(g) for f, g in rows('01_base_data/Fuheis_All3Zones_Slope_HeatMap.gpkg',
                                                 'all3zones_slope_summary')}
SITE = max(polys(zones['Zone 01'].union(zones['Zone 02']).buffer(3).buffer(-3)), key=lambda g: g.area)
NEAR = SITE.buffer(60)


def steep_ground():
    a = SLOPE.a
    bx0, by0, bx1, by1 = SITE.bounds
    cells = []
    for r in range(max(0, int((SLOPE.y0 - by1) / 5)), min(a.shape[0], int((SLOPE.y0 - by0) / 5) + 1)):
        cols = np.where(a[r] > STEEP)[0]
        if not len(cols):
            continue
        for run in np.split(cols, np.where(np.diff(cols) > 1)[0] + 1):
            cells.append(box(SLOPE.x0 + run[0] * 5, SLOPE.y0 - (r + 1) * 5,
                             SLOPE.x0 + (run[-1] + 1) * 5, SLOPE.y0 - r * 5))
    return unary_union(cells).intersection(SITE)


envelope = collections.defaultdict(list)
for f, g in rows('Fuheis_All3Zones_Compliant_Buildings.gpkg', 'height_zoning_envelope'):
    envelope[f['tier_code']].append(clean(g))
CROWN = unary_union(envelope['H1']).intersection(SITE)

STEEP_G = steep_ground()
GROVES = unary_union(
    [clean(g) for f, g in rows('01_base_data/fuheis_osm.gpkg', 'osm_landuse') if f['landuse'] in ('orchard', 'forest')]
    + local_polys(GROVES_SEEN)
    + [g.buffer(2) for f, g in rows('01_base_data/vegetation.gpkg', 'tree_canopy') if g.intersects(SITE)]
).intersection(SITE)
wadis = [g for f, g in rows('01_base_data/topography.gpkg', 'drainage_derived') if g.intersects(SITE.buffer(20))]
WADI = unary_union([g.buffer(10) for g in wadis] + [clean(g) for f, g in rows(
    '03_zone02_mohammed/Zone02_Mohammed_review.gpkg', 'Drainage_buffer')]).intersection(SITE)
existing_houses = [clean(g) for f, g in rows('01_base_data/fuheis_osm.gpkg', 'osm_buildings') if g.intersects(NEAR)]
existing_houses += local_polys(BUILDINGS_SEEN)
HOUSES = unary_union(existing_houses).intersection(NEAR)          # with their plots: kept free of new building
traced = local_polys(FOOTPRINTS_SEEN)
plots_seen = unary_union(local_polys(BUILDINGS_SEEN) + [g.buffer(2) for g in traced])
OLD_HOUSES = traced + [g for g in existing_houses[:-len(BUILDINGS_SEEN)] if g.intersection(plots_seen).area < .1 * g.area]
H0 = unary_union(envelope['H0']).intersection(SITE)
NOBUILD = unary_union([STEEP_G, GROVES, WADI, H0, HOUSES.buffer(6)])

# ---------------------------------------------------------------- existing streets come first
roads = []
for f, g in rows('01_base_data/fuheis_osm.gpkg', 'osm_roads'):
    if f['highway'] in ('residential', 'unclassified', 'tertiary', 'secondary', 'service') and g.intersects(SITE.buffer(25)):
        roads += lines(g.intersection(SITE.buffer(40)))
TOWN = unary_union([g for f, g in rows('01_base_data/fuheis_osm.gpkg', 'osm_roads')
                    if f['highway'] not in ('footway', 'path', 'steps', 'track')])
ROADS = unary_union(roads)
# ---------------------------------------------------------------- mesh
MESH = os.path.join(HERE, 'Retopology_Mesh.gpkg')
quad_ring, quad_at, children = {}, {}, collections.defaultdict(list)
for f, g in rows(MESH, 'quads'):
    if g.intersection(SITE).area > .2 * g.area:
        quad_ring[f['quad_id']] = np.array(g.exterior.coords)
        quad_at[f['quad_id']] = g
        children[f['block_id']].append(f)
mesh_edges = [(f['edge_id'], g, f['level']) for f, g in rows(MESH, 'edges') if g.intersection(SITE).length > .6 * g.length]
mesh_verts = np.array([(g.x, g.y) for f, g in rows(MESH, 'vertices')])


# ---------------------------------------------------------------- routes that follow the mesh
def route_on_mesh(M, sources, goal, cost, turn=30.0):
    """Cheapest way along mesh edges that prefers to run straight on instead of zigzagging.

    M: graph whose edges carry 'geom'; goal(node) ends the search; cost(a, b, data) prices an edge; turn is the
    price, in metres, of turning a right angle. Returns the list of nodes, or None.
    """
    def leaving(a, b):
        c = np.array(M[a][b]['geom'].coords)
        if np.hypot(*(c[0] - a)) > np.hypot(*(c[-1] - a)):
            c = c[::-1]
        u, v = c[1] - c[0], c[-1] - c[-2]
        return u / (np.linalg.norm(u) or 1), v / (np.linalg.norm(v) or 1)

    seq = itertools.count()
    best, back, done = {}, {}, set()
    heap = [(0.0, next(seq), (None, n), None) for n in sources]
    heapq.heapify(heap)
    while heap:
        d, _, state, heading = heapq.heappop(heap)
        if state in done:
            continue
        done.add(state)
        prev, n = state
        if goal(n):
            path = [n]
            while state[0] is not None:
                path.append(state[0])
                state = back[state]
            return path[::-1]
        for m in M[n]:
            if m == prev or (n, m) in done:
                continue
            out, arrive = leaving(n, m)
            bend = 0.0 if heading is None else turn * (1 - float(np.dot(heading, out)))
            nd = d + cost(n, m, M[n][m]) + bend
            if nd < best.get((n, m), 1e18):
                best[n, m] = nd
                back[n, m] = state
                heapq.heappush(heap, (nd, next(seq), (n, m), arrive))
    return None


# ---------------------------------------------------------------- existing streets that cut across the mesh
def realign(roads):
    """Move the mapped streets onto the mesh loops, wherever every house along them still has a street."""
    k1 = lambda p: (round(p[0], 1), round(p[1], 1))
    M = nx.Graph()
    for f, g in rows(MESH, 'edges'):
        if g.intersection(HOUSES.buffer(1.5)).length < 2:
            a, b = k1(g.coords[0]), k1(g.coords[-1])
            M.add_edge(a, b, geom=g, L=g.length, grade=abs(z_at(b) - z_at(a)) / g.length)
    verts = np.array(list(M.nodes))
    near = lambda p: tuple(verts[np.argmin(np.linalg.norm(verts - p, axis=1))])
    old = lines(unary_union(roads))
    houses = shapely.STRtree(existing_houses)
    inner = SITE.buffer(-4)
    move = [s.length > 10 and s.intersection(inner).length > .75 * s.length for s in old]
    held = {k1(s.coords[i]) for s, m in zip(old, move) if not m for i in (0, -1)}
    # choose the mesh corner for every junction together with the streets that meet there
    pieces_ = [(k, [k1(old[k].coords[0]), k1(old[k].coords[-1])]) for k, m in enumerate(move) if m]
    options = {e: [e] if e in held else
               [tuple(verts[i]) for i in np.argsort(np.linalg.norm(verts - e, axis=1))[:10]
                if np.linalg.norm(verts[i] - e) < 82] or [near(e)]
               for _, ends in pieces_ for e in ends}
    at_ = {e: (near(e) if e in held else o[0]) for e, o in options.items()}
    cache = {}

    def route(k, a, b):
        """The way from corner a to corner b for street k, through the points that keep it in its place:
        the middle of a street that loops round, and the mesh corner beside a house far off the loop."""
        if (k, a, b) not in cache:
            s = old[k]
            ends_ = [s.coords[0], s.coords[-1]]
            fracs = {.3, .7} if math.dist(*ends_) < .6 * s.length and s.length > 150 else set()
            whole = single(k, a, b)
            if whole[0]:
                new = unary_union([M[u][v]['geom'] for u, v in zip(whole[0], whole[0][1:])])
                fracs |= {round(s.project(existing_houses[i].centroid) / s.length, 2)
                          for i in houses.query(s.buffer(18), 'intersects') if new.distance(existing_houses[i]) > 46}
            if fracs:
                backwards = math.dist(a, ends_[0]) > math.dist(a, ends_[1])
                stops = [a] + [near(np.array(s.interpolate(f, normalized=True).coords[0]))
                               for f in sorted(fracs, reverse=backwards)] + [b]
                path, cost = [a], 0.0
                for u, v in zip(stops, stops[1:]):
                    part, c = single(k, u, v) if u != v else ([u], 0.0)
                    if part is None:
                        break
                    path += part[1:]
                    cost += c
                else:
                    i = 1
                    while i < len(path) - 1:                  # cut the spurs where the way doubles back
                        if path[i - 1] == path[i + 1]:
                            del path[i:i + 2]
                            i = max(1, i - 1)
                        else:
                            i += 1
                    whole = (path, cost) if len(path) > 1 else whole
            cache[k, a, b] = whole
        return cache[k, a, b]

    def single(k, a, b):
        if ('one', k, a, b) not in cache:
            s = old[k]
            price = lambda u, v, d: d['L'] * (1 + (s.distance(d['geom'].interpolate(.5, normalized=True)) / 35) ** 2) \
                * (1 + 9 * max(0, d['grade'] - .09))
            # a long clean loop a little way off is better than a staircase that hugs the old line
            path = route_on_mesh(M, [a], lambda n: n == b, price, 140.0) if a != b else None
            cost, last = 1e6, None
            if path:
                cost = 0.0
                for u, v in zip(path, path[1:]):
                    head = unit_(np.subtract(v, u))
                    cost += price(u, v, M[u][v]) + (0 if last is None else 140.0 * (1 - float(head @ last)))
                    last = head
            cache['one', k, a, b] = (path, cost)
        return cache['one', k, a, b]

    unit_ = lambda v: v / (np.linalg.norm(v) or 1)
    for sweep in range(3):
        for e, choices in options.items():
            if len(choices) < 2:
                continue
            here = [(k, ends) for k, ends in pieces_ if e in ends]
            score = []
            for c in choices:
                total, arms = 3.0 * math.dist(c, e), []
                for k, ends in here:
                    a, b = (c if x == e else at_[x] for x in ends)
                    path, cost = route(k, a, b)
                    total += cost
                    if path:
                        arms.append(path[1] if ends[0] == e else path[-2])
                for i, u in enumerate(arms):                      # two streets may not leave a corner side by side
                    for v in arms[i + 1:]:
                        if u != v and unit_(np.subtract(u, c)) @ unit_(np.subtract(v, c)) > .6:
                            total += 500
                score.append(total)
            at_[e] = choices[int(np.argmin(score))]
    out, moved, kept = [s for s, m in zip(old, move) if not m], [], 0
    for k, ends in pieces_:
        s = old[k]
        stops = [at_[e] for e in ends]
        path = route(k, *stops)[0]
        parts = [M[a][b]['geom'] for a, b in zip(path, path[1:])] if path else []
        links = [LineString([e, v]) for e, v in zip(ends, stops) if e in held and np.hypot(e[0] - v[0], e[1] - v[1]) > .3]
        new = unary_union(parts + links)
        stranded = any(new.distance(existing_houses[i]) > 50 for i in houses.query(s.buffer(18), 'intersects'))
        if not parts or stranded or sum(g.length for g in parts) > 1.9 * s.length + 90 \
                or any(l.length > 45 or l.intersection(HOUSES.buffer(2)).length > 1 for l in links):
            out.append(s)
            kept += 1
            why = 'no route' if not parts else 'a house would lose its street' if stranded else 'too long a way round'
            print('   left as mapped: from', [round(v) for v in np.subtract(ends[0], (760000, 3545000))], 'length', round(s.length), '-', why,
                  round(sum(g.length for g in parts)), [round(l.length) for l in links], [round(new.distance(existing_houses[i])) for i in houses.query(s.buffer(18), 'intersects')])
            continue
        out += parts + links
        moved += parts + links
    print('existing streets moved onto the mesh: m', round(sum(g.length for g in moved)), '| pieces left as mapped', kept)
    return out, unary_union(moved)


roads, REALIGNED = realign(roads)
ROADS = unary_union(roads)


def quad_under(xy):
    p = Point(760000 + xy[0], 3545000 + xy[1])
    return min(quad_at, key=lambda i: quad_at[i].distance(p))


blocks = dict(quad_at)
ROLE_OF, HOSH = {}, {}
for what, spots in ROLES.items():
    members = {quad_under(xy) for xy in spots}
    for q in members:
        blocks.pop(q)
    blocks[what] = clean(unary_union([quad_at[q].buffer(.05) for q in members]).buffer(-.05))
    ROLE_OF[what] = what
OPEN_BLOCKS = {quad_under(xy) for xy in KEEP_OPEN}
for b, kids in children.items():
    ids = [k['quad_id'] for k in kids]
    if len(ids) < 4 or any(q not in blocks or q in OPEN_BLOCKS for q in ids):
        continue
    whole = clean(unary_union([quad_at[q].buffer(.05) for q in ids]).buffer(-.05))
    free = whole.intersection(SITE).difference(NOBUILD).difference(ROADS.buffer(ROW['existing'] / 2))
    if free.area < .72 * whole.area or ROADS.intersection(whole.buffer(-12)).length > 20:
        continue
    if float(np.nanmean(SLOPE.inside(whole, 5))) > HOSH_SLOPE:
        continue
    order = [kids[0]]                              # walk round the block centre
    while len(order) < 4:
        order.append(next(k for k in kids if k['edge_b'] == order[-1]['edge_a']))
    spokes = [np.linalg.norm(quad_ring[k['quad_id']][4] - quad_ring[k['quad_id']][8]) for k in order]
    if min(spokes) < HOSH_LOT + 8:                 # too small for houses on both sides of a court
        continue
    for q in ids:
        blocks.pop(q)
    blocks[b] = whole
    HOSH[b] = [k['quad_id'] for k in order]
merged = unary_union([blocks[b].buffer(-3) for b in list(HOSH) + list(ROLE_OF)] or [Polygon()])
mesh_edges = [e for e in mesh_edges if not merged.contains(e[1].interpolate(.5, normalized=True))]

# ---------------------------------------------------------------- street graph
def key(p):
    return (round(p[0], 1), round(p[1], 1))


pieces = [g for _, g, _ in mesh_edges]
cage_lines = unary_union([g for _, g, lv in mesh_edges if lv == 'cage']).buffer(.3)
# short links from mesh points that stop just short of an existing street
for v in mesh_verts:
    p = Point(v)
    if NEAR.contains(p) and .5 < p.distance(ROADS) < 16:
        q = shapely.shortest_line(p, ROADS)
        pieces.append(LineString([q.coords[0], q.coords[-1]]))
noded = lines(unary_union(pieces + roads))
road_zone = ROADS.buffer(.15)
near_road = ROADS.buffer(17)

G = nx.Graph()
for s in noded:
    a, b = key(s.coords[0]), key(s.coords[-1])
    if a == b:
        continue
    L = s.length
    existing = s.intersection(road_zone).length > .9 * L
    za, zb = z_at(a), z_at(b)
    grade = abs(zb - za) / L
    ds = np.linspace(0, L, max(3, int(L / 5)))
    pts = [s.interpolate(d) for d in ds]
    ground = DEM.at([p.x for p in pts], [p.y for p in pts])
    dev = float(np.max(np.abs(ground - (za + (zb - za) * ds / L))))
    share = lambda g: s.intersection(g).length / L
    grove, steep, wet, built = share(GROVES), share(STEEP_G), share(WADI), share(HOUSES.buffer(3))
    cost = L * (1 if share(cage_lines) > .8 else 1.3) * (1 + 14 * max(0, grade - .08)) * (1 + 4 * grove + 2.5 * steep + 4 * wet)
    # a new street may not run alongside an existing one, or through a building
    twin = (not existing) and L > 25 and s.intersection(near_road).length > .6 * L
    car = existing or (grade <= .18 and dev <= 6 and built < .05 and steep <= .3 and grove <= .35 and not twin and share(SITE) > .8)
    attrs = dict(geom=s, L=L, existing=existing, grade=grade, dev=dev, grove=grove, steep=steep,
                 car=car, cost=L * .02 if existing else cost)
    if not G.has_edge(a, b) or G[a][b]['cost'] > attrs['cost']:
        G.add_edge(a, b, **attrs)

CAR = nx.Graph([(a, b, d) for a, b, d in G.edges(data=True) if d['car']])
network = {frozenset((a, b)) for a, b, d in G.edges(data=True) if d['existing']}
road_nodes = {n for e in network for n in e}

# ---------------------------------------------------------------- which blocks can be built on
base_taken = ROADS.buffer(ROW['existing'] / 2)
developable = {}
for i, b in blocks.items():
    free = b.intersection(SITE).difference(NOBUILD).difference(base_taken)
    parts = [p for p in polys(free.buffer(-4).buffer(4)) if p.area > 450]
    if sum(p.area for p in parts) > 420 and i not in OPEN_BLOCKS:
        developable[i] = unary_union(parts)
edge_lines = {frozenset((a, b)): d['geom'] for a, b, d in G.edges(data=True)}
sides_of = {i: [e for e, g in edge_lines.items() if CAR.has_edge(*e) and g.within(blocks[i].exterior.buffer(1.5))]
            for i in developable}


def net_lines():
    return unary_union([edge_lines[e] for e in network])


def served(i, net):
    g = developable[i]                             # most of the block within a short walk of a car street
    return g.distance(net) < 30 and g.difference(net.buffer(58)).area < .2 * g.area


# the two hand-laid streets first
spine = set()
for name, spots in LOOPS.items():
    at = [min((n for n in G), key=lambda n: np.hypot(n[0] - 760000 - x, n[1] - 3545000 - y)) for x, y in spots]
    route = [at[0]]
    for a, b in zip(at, at[1:]):
        route += nx.shortest_path(G, a, b, weight='L')[1:]
    if at[0] not in road_nodes:
        d, p = nx.single_source_dijkstra(G, at[0], weight='L', cutoff=60)
        route = p[min((n for n in d if n in road_nodes), key=d.get)][::-1] + route[1:]
    for a, b in zip(route, route[1:]):
        if not G[a][b]['existing']:
            CAR.add_edge(a, b, **G[a][b])
            network.add(frozenset((a, b)))
            if name == 'climb':
                spine.add(frozenset((a, b)))
    print(name, 'm', round(sum(G[a][b]['L'] for a, b in zip(route, route[1:]))))

# grow the street network from the existing streets, cheapest block first
unreached = []
while True:
    net = net_lines()
    waiting = [i for i in developable if not served(i, net) and i not in unreached]
    if not waiting:
        break
    sources = {n for e in network for n in e if n in CAR}
    dist, path = nx.multi_source_dijkstra(CAR, sources, weight='cost')
    best = None
    for i in waiting:
        for e in sides_of[i]:
            u, v = tuple(e)
            for end, other in ((u, v), (v, u)):
                if end in dist:
                    c = dist[end] + CAR[u][v]['cost']
                    if best is None or c < best[0]:
                        best = (c, i, end, other)
    if best is None:
        unreached += waiting
        break
    c, i, end, other = best
    route = path[end] + [other]
    new = [frozenset(p) for p in zip(route, route[1:]) if frozenset(p) not in network]
    added = sum(CAR[a][b]['L'] for a, b in (tuple(e) for e in new))
    if added > max(200, developable[i].area / 7):
        unreached.append(i)          # costs more street than the block can repay
        continue
    network |= set(new)
    if not new:
        unreached.append(i)

# close dead ends where a short link exists
for _ in range(3):
    N = nx.Graph([tuple(e) for e in network])
    ends = [n for n in N if N.degree(n) == 1 and n not in road_nodes]
    for n in ends:
        if N.degree(n) != 1:
            continue
        H = CAR.copy()
        stem = [n]
        while N.degree(stem[-1]) <= 2:
            nxt = [m for m in N[stem[-1]] if m not in stem]
            if not nxt:
                break
            stem.append(nxt[0])
        H.remove_nodes_from(stem[1:-1])
        if H.has_edge(n, stem[-1]):
            H.remove_edge(n, stem[-1])
        targets = set(N.nodes) - set(stem[:-1])
        if n not in H or not targets:
            continue
        d, p = nx.single_source_dijkstra(H, n, weight='cost', cutoff=420)
        hits = [t for t in targets if t in d and len(p[t]) > 1]
        if not hits:
            continue
        t = min(hits, key=d.get)
        route = p[t]
        length = sum(H[a][b]['L'] for a, b in zip(route, route[1:]))
        if length < 240:
            network |= {frozenset(q) for q in zip(route, route[1:])}
            N.add_edges_from(zip(route, route[1:]))

# remove stubs that serve nothing
while True:
    N = nx.Graph([tuple(e) for e in network])
    drop = set()
    for n in N:
        if N.degree(n) != 1 or n in road_nodes:
            continue
        e = frozenset((n, next(iter(N[n]))))
        rest = unary_union([edge_lines[x] for x in network if x != e])
        if all(served(i, rest) or not served(i, net_lines()) for i in developable
               if developable[i].distance(edge_lines[e]) < 30):
            drop.add(e)
    if not drop:
        break
    network -= drop

# ---------------------------------------------------------------- street levels
nodes = sorted({n for e in network for n in e})
index = {n: k for k, n in enumerate(nodes)}
ground = np.array([z_at(n) for n in nodes])
new_edges = [tuple(e) for e in network if not G[tuple(e)[0]][tuple(e)[1]]['existing']]
n, m = len(nodes), len(new_edges)
A = lil_matrix((2 * m + 3 * n, 3 * n + m))          # levels, cut or fill, cut or fill beyond 2.5 m, excess grade
rhs = np.zeros(2 * m + 3 * n)
for k, (a, b) in enumerate(new_edges):
    i, j, L = index[a], index[b], G[a][b]['L']
    for row, sign in ((2 * k, 1), (2 * k + 1, -1)):
        A[row, i], A[row, j], A[row, 3 * n + k] = sign, -sign, -1
        rhs[row] = MAX_GRADE * .98 * L
for i in range(n):
    r = 2 * m + 2 * i
    A[r, i], A[r, n + i] = 1, -1
    rhs[r] = ground[i]
    A[r + 1, i], A[r + 1, n + i] = -1, -1
    rhs[r + 1] = -ground[i]
    A[2 * m + 2 * n + i, n + i], A[2 * m + 2 * n + i, 2 * n + i], rhs[2 * m + 2 * n + i] = 1, -1, 2.5
cost = np.r_[np.zeros(n), np.ones(n), np.full(n, 6.0), np.full(m, 300.0)]
bounds = []
for i, p in enumerate(nodes):
    if p in road_nodes:
        bounds.append((ground[i], ground[i]))
    else:
        bounds.append((ground[i] - MAX_EARTH, ground[i] + MAX_EARTH))
bounds += [(0, None)] * (2 * n + m)
sol = linprog(cost, A_ub=A.tocsr(), b_ub=rhs, bounds=bounds, method='highs')
assert sol.status == 0, sol.message
level = {p: float(sol.x[i]) for i, p in enumerate(nodes)}

# a link that still cannot reach 12 % stops being a car street
too_steep = {frozenset((a, b)) for a, b in new_edges
             if abs(level[a] - level[b]) / G[a][b]['L'] > MAX_GRADE + .004}
network -= too_steep
N = nx.Graph([tuple(e) for e in network])
for part in list(nx.connected_components(N)):
    if not part & road_nodes:
        network -= {e for e in network if next(iter(e)) in part}

# ---------------------------------------------------------------- street classes
N = nx.Graph([(a, b, G[a][b]) for a, b in (tuple(e) for e in network)])
use = nx.edge_betweenness_centrality(N, weight='L')
fresh = sorted((frozenset(e) for e in use if not N[e[0]][e[1]]['existing']),
               key=lambda e: -use[tuple(e)] if tuple(e) in use else -use[tuple(e)[::-1]])
main_edges, run = spine & network, sum(G[a][b]['L'] for a, b in map(tuple, spine & network))
total_new = sum(G[a][b]['L'] for a, b in (tuple(e) for e in fresh))
for e in fresh:
    if run > .27 * total_new:
        break
    main_edges.add(e)
    run += G[tuple(e)[0]][tuple(e)[1]]['L']
kind = {e: 'existing' if G[tuple(e)[0]][tuple(e)[1]]['existing'] else 'main' if e in main_edges else 'local'
        for e in network}
# ---------------------------------------------------------------- parcels
def quad_sides(q):
    """The four curved sides, starting at the cage corner: to edge A, block centre, edge B and back."""
    r = quad_ring[q]
    return [LineString(r[k:k + 5]) for k in (0, 4, 8, 12)]


def coons(sides):
    s0, s1, s2, s3 = sides
    P = lambda line, t: np.array(line.interpolate(t, normalized=True).coords[0])
    c00, c10, c11, c01 = P(s0, 0), P(s0, 1), P(s2, 0), P(s2, 1)

    def at(u, v):
        bil = (1 - u) * (1 - v) * c00 + u * (1 - v) * c10 + u * v * c11 + (1 - u) * v * c01
        return (1 - v) * P(s0, u) + v * P(s2, 1 - u) + (1 - u) * P(s3, 1 - v) + u * P(s1, v) - bil
    return at


def cell(at, u0, u1, v0, v1):
    us, vs = np.linspace(u0, u1, 5), np.linspace(v0, v1, 5)
    ring = ([at(u, v0) for u in us] + [at(u1, v) for v in vs[1:]]
            + [at(u, v1) for u in us[::-1][1:]] + [at(u0, v) for v in vs[::-1][1:-1]])
    return shapely.make_valid(Polygon(ring))


def street_frac(side, geom, reach):
    pts = [side.interpolate(t, normalized=True) for t in np.linspace(.1, .9, 9)]
    return sum(p.distance(geom) < reach for p in pts) / len(pts)


# ---------------------------------------------------------------- blocks and plots for a given set of streets
def try_lot(shape, free, block, lots, used):
    near = [g for g in used if g.intersects(shape)]
    part = [p for p in polys(shape.intersection(free).difference(unary_union(near) if near else Polygon()).buffer(-1.5, join_style='mitre')
                             .buffer(1.5, join_style='mitre')) if p.area >= MIN_LOT]
    if not part:
        return
    lot = max(part, key=lambda p: p.area)
    mrr = np.array(lot.minimum_rotated_rectangle.exterior.coords)
    short = min(np.linalg.norm(mrr[1] - mrr[0]), np.linalg.norm(mrr[2] - mrr[1]))
    if short < 7.9 or lot.distance(access) > 9 or lot.distance(CAR_LINES) > CAR_REACH:
        return
    lots.append((block, lot))
    used.append(lot)


def layout():
    global by_kind, CAR_LINES, car_row, LINK_LINES, ROW_ALL, access, dev, cent, mean_slope, special, courts, passages
    by_kind = {k: unary_union([edge_lines[e] for e in network if kind[e] == k]) for k in ('main', 'local', 'existing')}
    CAR_LINES = unary_union(list(by_kind.values()))
    car_row = unary_union([by_kind[k].buffer(ROW[k] / 2, cap_style='round') for k in by_kind])
    LINK_LINES = unary_union([g for _, g, _ in links])
    ROW_ALL = unary_union([car_row] + [g.buffer(ROW[k] / 2) for k, g, _ in links])
    access = unary_union([CAR_LINES, LINK_LINES])
    dev = {i: clean(g.difference(ROW_ALL)) for i, g in developable.items()
           if i not in OPEN_BLOCKS and (i in ROLE_OF or served(i, CAR_LINES)
                                        or (g.distance(access) < 8 and g.distance(CAR_LINES) < CAR_REACH))}
    dev = {i: g for i, g in dev.items() if g.area > 420}
    cent = {i: np.array(g.centroid.coords[0]) for i, g in dev.items()}
    mean_slope = {i: float(np.nanmean(SLOPE.inside(g, 5))) for i, g in dev.items()}
    special = {i: ROLE_OF[i] for i in dev if i in ROLE_OF}

    lots, leftovers, courts, passages = [], [], [], []
    for i, free in dev.items():
        used = []
        if i in special:
            leftovers.append(clean(free.difference(max(polys(free), key=lambda p: p.area))))
            continue
        if i in HOSH:
            grids, cells = [coons(quad_sides(q)) for q in HOSH[i]], []
            for k, at in enumerate(grids):
                s0, s1, s2, s3 = quad_sides(HOSH[i][k])
                fu = min(HOSH_HALF[(k + 1) % 2], s2.length - HOSH_LOT) / s2.length
                fv = min(HOSH_HALF[k % 2], s1.length - HOSH_LOT) / s1.length
                n = max(1, int(round((s0.length - 4) / LOT_WIDTH)))
                m = max(1, int(round(((1 - fu) * s0.length - 4) / LOT_WIDTH)))
                cells += [cell(at, c / n, (c + 1) / n, 0, 1 - fv) for c in range(n)]
                cells += [cell(at, c * (1 - fu) / m, (c + 1) * (1 - fu) / m, 1 - fv, 1) for c in range(m)]
                grids[k] = cell(at, 1 - fu, 1, 1 - fv, 1)
            court = clean(unary_union([g.buffer(.05) for g in grids]).intersection(free))
            # the way in follows the mesh line from the nearest street to the block centre
            doors = [quad_sides(q)[1] for q in HOSH[i]]
            door = min(doors, key=lambda l: (round(Point(l.coords[0]).distance(access) / 4), Point(l.coords[0]).distance(CAR_LINES)))
            passages.append(door)
            courts.append((max(polys(court), key=lambda p: p.area),
                           dict(hosh_id=f'H-{len(courts) + 1:02d}', block_id=i, area_m2=round(court.area))))
            room = free.difference(unary_union([court, door.buffer(HOSH_PASS / 2, cap_style='flat')]))
            base_access = access
            access = unary_union([access, court.boundary, door])
            for c in cells:
                try_lot(c, room, i, lots, used)
            access = base_access
            leftovers.append(room.difference(unary_union(used)) if used else room)
            continue
        sides = quad_sides(i)
        score = [(street_frac(s, CAR_LINES, 5) + .3 * street_frac(s, LINK_LINES, 3)) * s.length for s in sides]
        k = int(np.argmax(score))
        s0, s1, s2, s3 = sides = sides[k:] + sides[:k]
        width, depth = (s0.length + s2.length) / 2, (s1.length + s3.length) / 2
        ncols = max(1, int(round((width - 3) / LOT_WIDTH)))
        nrows = 1 if depth < 34 or street_frac(s2, access, 5) < .4 else 2
        reach = 1.0 if nrows == 2 or depth < 36 else 30 / depth      # the rest of a deep quad stays garden
        at = coons(sides)
        for r in range(nrows):
            for c in range(ncols):
                try_lot(cell(at, c / ncols, (c + 1) / ncols, reach * r / nrows, reach * (r + 1) / nrows), free, i, lots, used)
        leftovers.append(free.difference(unary_union(used)) if used else free)
    if passages:
        ROW_ALL = unary_union([ROW_ALL] + [g.buffer(HOSH_PASS / 2, cap_style='flat') for g in passages])
        access = unary_union([access] + passages)
    return lots, leftovers


CAR_LINES = unary_union([edge_lines[e] for e in network])
# ---------------------------------------------------------------- stair streets and lanes
net_points = unary_union([Point(p) for e in network for p in e])
links = []
reached = {key(p) for e in network for p in e}
candidates = []
for eid, g, lv in mesh_edges:
    if g.intersection(CAR_LINES.buffer(9)).length > .5 * g.length:
        continue
    if not any(developable[i].distance(g) < 7 for i in developable):
        continue
    if g.intersection(HOUSES.buffer(2)).length > 1 or g.intersection(WADI).length > .3 * g.length:
        continue
    candidates.append(g)
for hop in range(3):
    new_points = set()
    for g in list(candidates):
        a, b = key(g.coords[0]), key(g.coords[-1])
        # the edge ends on the car network, or on a street node lying part way along it
        touch = a in reached or b in reached or any(g.distance(Point(p)) < 1 for p in reached)
        if not touch:
            continue
        candidates.remove(g)
        new_points |= {a, b}
        grade = abs(z_at(g.coords[-1]) - z_at(g.coords[0])) / g.length
        links.append(('stair' if grade > MAX_GRADE else 'walk', g, grade))
    reached |= new_points
lots, leftovers = layout()

# ---------------------------------------------------------------- drop streets that lead to nothing
used = unary_union([lot for _, lot in lots] + [max(polys(dev[i]), key=lambda p: p.area) for i in special])
ends_of = lambda l: (key(l.coords[0]), key(l.coords[-1]))
street_pts = {p for e in network for p in e}
wanted = [l for l in links if l[1].distance(used) < 4]
# add the links needed to join each wanted one to the car network
joins = nx.Graph()
for l in links:
    a, b = ends_of(l[1])
    on = [p for p in (a, b) if p in street_pts or any(l[1].distance(Point(q)) < 1 for q in street_pts if Point(q).distance(l[1]) < 1)]
    joins.add_edge(a, b, item=l, w=l[1].length)
    for p in on:
        joins.add_edge(p, 'street', w=0)
    if not on and l[1].distance(CAR_LINES) < 1:
        joins.add_edge(a, 'street', w=0)
keep = {id(l): l for l in wanted}
for l in wanted:
    a = ends_of(l[1])[0]
    if 'street' in joins and nx.has_path(joins, a, 'street'):
        route = nx.shortest_path(joins, a, 'street', weight='w')
        for x, y in zip(route, route[1:]):
            if 'item' in joins[x][y]:
                keep[id(joins[x][y]['item'])] = joins[x][y]['item']
links = list(keep.values())


def trim(links):
    """Cut a stair or lane back to the last plot it serves when its far end leads nowhere."""
    out = []
    for item in links:
        k, line, grade = item
        a, b = Point(line.coords[0]), Point(line.coords[-1])

        def anchored(p):
            if p.distance(CAR_LINES) < 2:
                return True
            return any(o is not item and o[1].distance(p) < 1
                       and o[1].intersection(p.buffer(14)).distance(used) < 5 for o in links)
        ha, hb = anchored(a), anchored(b)
        at = [d for d in np.arange(0, line.length + .1, 2.0) if line.interpolate(d).distance(used) < 4]
        lo = 0.0 if ha else (max(0.0, min(at) - 3) if at else line.length)
        hi = line.length if hb else (min(line.length, max(at) + 3) if at else 0.0)
        if hi - lo > 8:
            out.append((k, substring(line, lo, hi), grade))
    return out


links = trim(links)
link_ends = unary_union([Point(p) for l in links for p in ends_of(l[1])])

while True:
    N = nx.Graph([tuple(e) for e in network])
    drop = set()
    for n in N:
        if N.degree(n) != 1 or n in road_nodes:
            continue
        e = frozenset((n, next(iter(N[n]))))
        if edge_lines[e].distance(used) > 9 and Point(n).distance(link_ends) > 1:
            drop.add(e)
    if not drop:
        break
    network -= drop
kind = {e: k for e, k in kind.items() if e in network}
lots, leftovers = layout()

# ---------------------------------------------------------------- buildings
def street_frame(lot, front):
    c = lot.representative_point()
    q = shapely.shortest_line(c, front)
    end = np.array(q.coords[-1])
    normal = end - np.array(c.coords[0])
    normal /= np.linalg.norm(normal) or 1
    return end, normal, np.array([-normal[1], normal[0]])


def forms(slope, mixed):
    """House outlines in local metres: x along the street, y = 0 at the street face, negative going back."""
    bar = lambda w, d: [(-w / 2, 0), (w / 2, 0), (w / 2, -d), (-w / 2, -d)]
    out = []
    for w in (18, 16.5, 15, 13.5, 12, 10.5, 9.5, 8.5, 7.5, 6.8):
        for d in ((10, 9, 8) if slope < 28 else (9, 8, 7)):
            if mixed or slope > 34:
                out.append(bar(w, d))
                continue
            for wing in (6, 4) if w >= 11 else ():       # an L closes the family court behind
                for side in (-1, 1):
                    a, b = side * w / 2, side * (w / 2 - 6)
                    out.append([(-a, 0), (a, 0), (a, -d - wing), (b, -d - wing), (b, -d), (-a, -d)])
            out.append(bar(w, d))
    return sorted(out, key=lambda r: -Polygon(r).area)


def place(lot, outlines, cover=MAX_COVER, setback=3.0, side=1.6, front=None):
    inner = clean(lot.buffer(-side, join_style='mitre')).difference(ROW_ALL.buffer(setback - 1.2))
    if inner.is_empty:
        return None
    _, normal, along = street_frame(lot, access if front is None else front)
    c = np.array(lot.centroid.coords[0])
    near = max(float(np.dot(np.array(v) - c, normal)) for p in polys(inner) for v in p.exterior.coords)
    shapely.prepare(inner)
    for ring in outlines:
        ring = np.array(ring, float)
        if Polygon(ring).area > cover * lot.area:
            continue
        for back in np.arange(0, 42 if front is not None else 20, 1.5):
            for slide in (0, -2, 2, -4, 4, -6, 6):
                mid = c + normal * (near - back) + along * slide
                house = Polygon(mid + ring[:, :1] * along + ring[:, 1:] * normal)
                if inner.contains(house):
                    return house if house.exterior.is_ccw else house.reverse(), normal
    return None


def zone_of(p):
    return 'Zone 01' if zones['Zone 01'].contains(p) else 'Zone 02'


def street_z(house):
    """Level of the new street in front of a house, where there is one."""
    best = min((e for e in network if not G[tuple(e)[0]][tuple(e)[1]]['existing']), key=lambda e: edge_lines[e].distance(house))
    line = edge_lines[best]
    if line.distance(house) > 11:
        return None
    a, b = key(line.coords[0]), key(line.coords[-1])
    t = line.project(house.centroid, normalized=True)
    return level[a] * (1 - t) + level[b] * t


def height_rule(house, normal):
    c = house.centroid
    slope = float(np.nanmean(SLOPE.inside(house, 2.5)))
    xy = np.array(house.exterior.coords)[:-1]
    g = DEM.at(xy[:, 0], xy[:, 1])
    front = np.array(c.coords[0]) + normal * 9
    door = street_z(house)
    door = z_at(front) if door is None else door
    drop = float(door - g.min())              # how far the ground falls below the street side
    if CROWN.contains(c):
        tier, above, below = 'H1', 1, 0
    elif slope < 15:
        tier, above, below = 'H2', 2, 0
    elif slope < 28:
        tier, above, below = 'H3', 2, 1 if drop >= 2.5 else 0
    else:
        tier, above, below = 'H4', 2, 2 if drop >= 6 else 1
    zone = zone_of(c)
    datum = float(min(max(g.max(), g.min() + below * FLOOR_H + .8), max(g.min() - 1.5, door)))
    while above > 1 and datum + above * FLOOR_H > CREST[zone]:
        above -= 1
    floors = above + below
    total = 4.0 if tier == 'H1' else floors * FLOOR_H
    return dict(zone_id=zone, tier_code=tier, floors=floors, floors_above_road=above,
                floors_downslope=below, height_m=round(total, 1),
                upslope_h_m=round(min(total, above * FLOOR_H), 1), slope_pct=round(slope, 1),
                elev_m=round(datum, 1), crest_elev_m=CREST[zone],
                roof_m=round(datum + (4.0 if tier == 'H1' else above * FLOOR_H), 1))


plots_out, houses_out = [], []
for i, lot in lots:
    fronts_street = lot.distance(CAR_LINES) < ROW['main'] / 2 + 5
    mixed = fronts_street and (min(lot.distance(dev[j]) for j, what in special.items() if what in ('square', 'theatre', 'saha')) < 42
                               or lot.distance(by_kind['main']) < ROW['main'] / 2 + 3)          # the main street is the shopping street
    # shop houses stand almost wall to wall, so that the street front reads as one
    placed = place(lot, forms(float(np.nanmean(SLOPE.inside(lot, 4))), mixed), side=.15, cover=.64)
    if not placed:
        leftovers.append(lot)
        continue
    house, normal = placed
    info = height_rule(house, normal)
    if info['roof_m'] > info['crest_elev_m']:      # even one floor would break the skyline
        leftovers.append(lot)
        continue
    use_name = 'mixed_use' if mixed else 'residential'
    pid = f'RP-{len(plots_out) + 1:03d}'
    plots_out.append((lot, dict(plot_id=pid, block_id=i, land_use=use_name, area_m2=round(lot.area),
                                coverage_pct=round(100 * house.area / lot.area), max_floors=info['floors'],
                                status='proposed', author='Ibrahim')))
    houses_out.append((house, dict(bldg_id=f'RB-{len(houses_out) + 1:03d}', plot_id=pid, land_use=use_name,
                                   footprint_m2=round(house.area), **info)))

# civic buildings on their own sites
public_out = []
labels = {'square': 'Souq square', 'theatre': 'Festival theatre and community centre', 'school': 'School',
          'park_upper': 'Upper park', 'parking': 'Park-once court', 'saha': 'Hill square', 'park_hill': 'Hill belvedere park',
          'park_east': 'East park', 'park_gate': 'East gate garden', 'guesthouse': 'Trail guesthouse',
          'press': 'Olive press and farm shop'}
arabic = {'square': 'ساحة السوق', 'theatre': 'مسرح المهرجان والمركز المجتمعي', 'school': 'المدرسة',
          'park_upper': 'الحديقة العليا', 'parking': 'موقف السيارات', 'saha': 'ساحة التل', 'park_hill': 'حديقة المطل',
          'park_east': 'الحديقة الشرقية', 'park_gate': 'حديقة البوابة الشرقية', 'guesthouse': 'نُزل المسار',
          'press': 'معصرة الزيتون'}
land_kind = {'square': 'square', 'saha': 'square', 'theatre': 'public_facility', 'school': 'public_facility',
             'parking': 'public_facility', 'guesthouse': 'public_facility', 'press': 'public_facility'}
U = lambda w, d, a, t: [(-w / 2, 0), (w / 2, 0), (w / 2, -d), (w / 2 - t, -d), (w / 2 - t, -a), (-w / 2 + t, -a),
                        (-w / 2 + t, -d), (-w / 2, -d)]
bar = lambda w, d: [(-w / 2, 0), (w / 2, 0), (w / 2, -d), (-w / 2, -d)]
civic_forms = {'theatre': [bar(38, 12), bar(32, 12), bar(26, 11), bar(20, 10)],
               'school': [U(54, 30, 11, 11), U(46, 27, 10, 10), U(40, 25, 10, 10), bar(34, 12)],
               'saha': [U(24, 18, 8, 7), bar(24, 9), bar(20, 9), bar(16, 9), bar(13, 8)],
               'guesthouse': [U(26, 17, 8, 7), bar(24, 9), bar(18, 9), bar(14, 8)],
               'press': [U(24, 17, 9, 7), bar(22, 10), bar(16, 9), bar(14, 8), bar(12, 7)]}
for i, what in special.items():
    g = max(polys(dev[i]), key=lambda p: p.area)
    public_out.append((g, dict(site_id=f'PB-{len(public_out) + 1:02d}', kind=what, name=labels[what],
                               name_ar=arabic[what], block_id=i, area_m2=round(g.area))))
    if what in civic_forms:
        placed = place(g, civic_forms[what], cover=.4, front=CAR_LINES)
        if placed:
            house, normal = placed
            info = height_rule(house, normal)
            houses_out.append((house, dict(bldg_id=f'RB-{len(houses_out) + 1:03d}', plot_id=public_out[-1][1]['site_id'],
                                           land_use='public_facility', footprint_m2=round(house.area), **info)))
        else:
            print('no room for', what)

# ---------------------------------------------------------------- street records
streets_out = []
names = {'main': 'Main street', 'local': 'Local street', 'existing': 'Existing street',
         'stair': 'Daraj stair street', 'walk': 'Walking lane', 'trail': 'Green trail', 'steps': 'Trail steps'}


def add_street(k, g, grade, earth=0.0):
    row = ROW.get(k, ROW['trail'])
    way = CARRIAGE.get(k, 0.0)
    streets_out.append((g, dict(street_id=f'ST-{len(streets_out) + 1:03d}', name=names[k], street_type=k,
                                row_width_m=row, carriageway_m=way, sidewalk_m=round((row - way) / 2, 2),
                                length_m=round(g.length, 1), max_grade_pct=round(100 * grade, 1),
                                cut_fill_m=round(earth, 1),
                                status='existing' if k == 'existing' else 'proposed')))
    if k == 'existing' and not REALIGNED.is_empty and g.intersection(REALIGNED.buffer(.3)).length > .5 * g.length:
        streets_out[-1][1].update(name='Realigned street', status='realigned')


# merge same-class segments between junctions into one street
degree = collections.Counter(p for e in network for p in e)
for k in ('main', 'local', 'existing'):
    todo = {e for e in network if kind[e] == k}
    while todo:
        chain = [todo.pop()]
        frontier = list(chain[0])
        while frontier:
            p = frontier.pop()
            if degree[p] != 2:
                continue
            for e in [e for e in todo if p in e]:
                todo.remove(e)
                chain.append(e)
                frontier += [q for q in e if q != p]
        g = unary_union([edge_lines[e] for e in chain])
        g = linemerge(g) if g.geom_type == 'MultiLineString' else g
        grade = earth = 0.0
        for e in chain:
            a, b = tuple(e)
            za, zb = (level[a], level[b]) if k != 'existing' else (z_at(a), z_at(b))
            grade = max(grade, abs(za - zb) / G[a][b]['L'])
            if k != 'existing':
                earth = max(earth, abs(level[a] - z_at(a)), abs(level[b] - z_at(b)))
        for part in lines(g):
            add_street(k, part, grade, earth)
for k, g, grade in links:
    add_street(k, g, grade)
for g in passages:
    add_street('walk', g, abs(z_at(g.coords[0]) - z_at(g.coords[-1])) / g.length)
    streets_out[-1][1].update(name='Hosh passage', row_width_m=HOSH_PASS)

# ---------------------------------------------------------------- land use: one tile for every square metre
lu_out = []
taken = Polygon()


def tile(name, geom):
    global taken
    g = clean(geom.intersection(SITE).difference(taken))
    taken = unary_union([taken, g])
    for p in polys(g):
        if p.area > 4:
            lu_out.append((p, dict(land_use=name, area_m2=round(p.area))))


tile('street', ROW_ALL)
tile('existing_building', HOUSES)
for name in ('residential', 'mixed_use'):
    tile(name, unary_union([g for g, a in plots_out if a['land_use'] == name]))
tile('hosh_courtyard', unary_union([g for g, a in courts]))
for name in ('public_facility', 'square', 'park'):
    tile(name, unary_union([g for g, a in public_out if land_kind.get(a['kind'], 'park') == name]))
tile('olive_grove_kept', GROVES)
tile('wadi_green_corridor', WADI)
tile('natural_slope', STEEP_G)
tile('community_gardens_terraces', unary_union(leftovers))
tile('open_hillside', SITE)

# ---------------------------------------------------------------- write
srs = osr.SpatialReference()
srs.ImportFromEPSG(32636)
srs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
# replace layer by layer, so that it also works while the project is open in QGIS
if os.path.exists(OUT):
    ds = ogr.GetDriverByName('GPKG').Open(OUT, 1)
    for old in [ds.GetLayer(k).GetName() for k in range(ds.GetLayerCount())]:
        ds.DeleteLayer(old)
else:
    ds = ogr.GetDriverByName('GPKG').CreateDataSource(OUT)


def write(name, gtype, records):
    layer = ds.CreateLayer(name, srs, gtype)
    fields = list(records[0][1])
    for f in fields:
        v = records[0][1][f]
        t = ogr.OFTInteger if isinstance(v, (int, np.integer)) else ogr.OFTReal if isinstance(v, (float, np.floating)) else ogr.OFTString
        layer.CreateField(ogr.FieldDefn(f, t))
    layer.StartTransaction()
    for g, attrs in records:
        f = ogr.Feature(layer.GetLayerDefn())
        for k, v in attrs.items():
            f.SetField(k, v.item() if isinstance(v, np.generic) else v)
        f.SetGeometry(ogr.CreateGeometryFromWkb(shapely.to_wkb(g)))
        layer.CreateFeature(f)
    layer.CommitTransaction()


write('land_use', ogr.wkbPolygon, lu_out)
write('plots', ogr.wkbPolygon, plots_out)
write('public_sites', ogr.wkbPolygon, public_out)
write('hosh_courtyards', ogr.wkbPolygon, courts)
write('buildings', ogr.wkbPolygon, houses_out)
write('streets', ogr.wkbLineString, streets_out)
sections = [(p, dict(street_type=a['street_type'])) for g, a in streets_out
            if a['street_type'] in ('main', 'local', 'stair', 'walk', 'existing')
            for p in polys(g.buffer(a['row_width_m'] / 2).intersection(SITE))]
write('street_sections', ogr.wkbPolygon, sections)
write('site_boundary', ogr.wkbPolygon, [(SITE, dict(name='Zone 01 + Zone 02', area_ha=round(SITE.area / 1e4, 1)))])
write('no_build', ogr.wkbMultiPolygon, [(shapely.multipolygons(polys(g.intersection(SITE))), dict(reason=r)) for r, g in (
    ('slope over 45 %', STEEP_G), ('olive groves and trees', GROVES), ('wadi buffer', WADI),
    ('existing buildings + 6 m', HOUSES.buffer(6))) if polys(g.intersection(SITE))])
write('existing_buildings', ogr.wkbPolygon, [(g, dict(source='satellite image' if k < len(traced) else 'OpenStreetMap', area_m2=round(g.area)))
                                             for k, g in enumerate(OLD_HOUSES) if g.area > 20])
write('street_levels', ogr.wkbPoint,
      [(Point(p), dict(elev_m=round(level[p], 2), ground_m=round(z_at(p), 2), cut_fill_m=round(level[p] - z_at(p), 2)))
       for p in sorted({q for e in network for q in e if not G[tuple(e)[0]][tuple(e)[1]]['existing']})])
write('tracks_from_imagery', ogr.wkbLineString,
      [(LineString([(760000 + x, 3545000 + y) for x, y in t]), dict(what='existing dirt track')) for t in TRACKS_SEEN])
write('added_from_imagery', ogr.wkbPolygon,
      [(g, dict(what='olive grove')) for g in local_polys(GROVES_SEEN)]
      + [(g, dict(what='existing building')) for g in local_polys(BUILDINGS_SEEN)])
ds = None

# ---------------------------------------------------------------- checks
footprints = [g for g, a in houses_out]
fu = unary_union(footprints)
car_final = nx.Graph([tuple(e) for e in network])
on_mesh = unary_union([g for f, g in rows(MESH, 'edges')]).buffer(.5)
off = [(a['street_type'], round(g.difference(on_mesh).length)) for g, a in streets_out
       if a['street_type'] in ('main', 'local', 'stair', 'walk') and g.difference(on_mesh).length > 2]
print('CHECK new streets off the mesh edges m', sum(k for _, k in off), off)
new_grades = [a['max_grade_pct'] for g, a in streets_out if a['street_type'] in ('main', 'local')]
length = collections.Counter()
for g, a in streets_out:
    length[a['street_type']] += a['length_m']
area = collections.Counter()
for g, a in lu_out:
    area[a['land_use']] += a['area_m2']
car_access = unary_union([edge_lines[e] for e in network])
print('site ha', round(SITE.area / 1e4, 1))
print('plots', len(plots_out), 'median m2', int(np.median([a['area_m2'] for g, a in plots_out])),
      'buildings', len(houses_out))
print('tiers', dict(collections.Counter(a['tier_code'] for g, a in houses_out)),
      'floors', dict(sorted(collections.Counter(a['floors'] for g, a in houses_out).items())))
print('uses', dict(collections.Counter(a['land_use'] for g, a in houses_out)))
print('public', dict(collections.Counter(a['kind'] for g, a in public_out)))
print('street m', {k: round(v) for k, v in length.items()})
print('land use ha', {k: round(v / 1e4, 1) for k, v in area.most_common()})
print('CHECK house on no-build m2', round(fu.intersection(NOBUILD).area, 1))
print('CHECK house slope max mean %', max(a['slope_pct'] for g, a in houses_out))
print('CHECK house overlap m2', round(sum(g.area for g in footprints) - fu.area, 1))
print('CHECK house in street m2', round(fu.intersection(ROW_ALL).area, 1))
carriage = unary_union([g.buffer(a['carriageway_m'] / 2 + .3) for g, a in streets_out if a['carriageway_m'] > 0])
print('CHECK existing house on a carriageway m2', [(i, round(g.intersection(carriage).area, 1)) for i, g in enumerate(OLD_HOUSES) if g.intersection(carriage).area > .1],
      '| new house in existing house m2', round(fu.intersection(unary_union(OLD_HOUSES)).area, 1))
print('CHECK plot overlap m2', round(sum(g.area for g, a in plots_out) - unary_union([g for g, a in plots_out]).area, 1))
print('CHECK new car street max grade %', max(new_grades), 'max cut/fill m', max(a['cut_fill_m'] for g, a in streets_out))
print('CHECK car network parts', nx.number_connected_components(car_final),
      'parts without existing street', sum(1 for c in nx.connected_components(car_final) if not c & road_nodes))
every_way = unary_union([g for f, g in rows('01_base_data/fuheis_osm.gpkg', 'osm_roads') if f['highway'] not in ('footway', 'path', 'steps')])
joined = polys(unary_union([every_way.buffer(1.5)] + [g.buffer(1.5) for g, a in streets_out if a['street_type'] in ('main', 'local', 'existing')]))
town = max(joined, key=lambda p: p.area)
off = [(a['street_id'], a['street_type'], round(g.length), [round(v) for v in np.array(g.coords[0]) - (760000, 3545000)])
       for g, a in streets_out if a['street_type'] in ('main', 'local', 'existing') and not g.intersects(town)]
print('CHECK car street pieces not reaching the town', len(off), off[:10])
print('CHECK plots fronting a car street', sum(g.distance(car_access) <= 10 for g, a in plots_out), 'of', len(plots_out))
far = [round(g.distance(car_access)) for g in footprints if g.distance(car_access) > 60]
print('CHECK houses over 60 m from a car street', len(far))
print('CHECK roofs above skyline cap', sum(a['roof_m'] > a['crest_elev_m'] for g, a in houses_out))
print('CHECK land use total ha', round(sum(area.values()) / 1e4, 1))
print('developable blocks', len(developable), 'built blocks', len({a['block_id'] for g, a in plots_out}),
      'unreached blocks', len(unreached))
