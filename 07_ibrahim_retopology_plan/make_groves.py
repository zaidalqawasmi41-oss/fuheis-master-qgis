"""Houses among the trees: small buildings placed between the trunks of the groves and on the oak slopes.

Imported by make_landscape.py after the walks are laid. One house at most stands on a mesh quad, at the
edge of its block and along a mesh line, so that the middle of every block stays grove. A house is moved
along its lane until it touches no tree; where that fails, one tree may be replanted beside it.
Steep ground, wadis and their buffers stay closed, as in make_plan.py.
"""
import collections
import math

import networkx as nx
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import substring, unary_union

import make_plan as P
from make_plan import CAR_LINES, DEM, GROVES, ROW_ALL, SITE, SLOPE, STEEP_G, WADI, clean, key, polys, quad_at, quad_sides, z_at

O = np.array([760000.0, 3545000.0])
NEAR_CAR = 85.0          # m on foot from a car street: every quad may hold a house
FAR_CAR = 190.0          # m: every second quad, diagonally across the block
CABIN_WALK = 620.0       # m on foot for guest cabins, which are served by a small electric cart
HUBS = [                 # cabin groups: a shared forest room with cabins around it, by a walk
    ('North ridge forest rooms', 'غرف الغابة الشمالية', 1255, 1310, 12),
    ('Oak slope cabins', 'أكواخ البلوط', 1470, 1215, 10),
    ('East cliff cabins', 'أكواخ الجرف الشرقي', 1735, 1010, 10),
    ('Ridge orchard cabins', 'أكواخ بستان الحافة', 835, 690, 10),
    ('West lookout cabins', 'أكواخ المطل الغربي', 440, 765, 8),
    ('South terraces cabins', 'أكواخ المدرجات الجنوبية', 1130, 225, 10)]


def build(T, walks, farm, trees):
    """T: graph of walkable mesh edges; walks: lines already laid; trees: n x 2 array of trunks."""
    house_union = unary_union([g for g, a in P.houses_out])
    plot_union = unary_union([g for g, a in P.plots_out])
    public = unary_union([g for g, a in P.public_out])
    courts = unary_union([g for g, a in P.courts])
    closed = unary_union([STEEP_G, WADI, P.HOUSES.buffer(5), ROW_ALL.buffer(1.2), plot_union.buffer(2.5), public.buffer(2), courts,
                          walks.buffer(2.6), farm.buffer(3.5)])
    room = SITE.buffer(-5).difference(closed)
    shapely.prepare(room)
    tree = shapely.STRtree(shapely.points(trees))

    # walking distance from the car streets along mesh lines
    sources = [n for n in T if Point(n).distance(CAR_LINES) < 17]
    W = nx.Graph()
    for a, b, d in T.edges(data=True):
        laid = d['geom'].intersection(walks.buffer(.5)).length > .6 * d['geom'].length
        W.add_edge(a, b, geom=d['geom'], grade=d['grade'], cost=d['geom'].length * (1 + 4 * max(0, d['grade'] - .12)) * (.55 if laid or d['street'] else 1),
                   L=d['geom'].length, laid=laid)
    far, path = nx.multi_source_dijkstra(W, sources, weight='cost')

    forms = {'grove': [(11, 7.5), (10, 7), (9, 7), (8, 6.5)], 'cabin': [(7.5, 5.2), (6.5, 5)]}
    out, doors, moved = [], [], set()
    centres = collections.defaultdict(list)

    def crowded(x, y, gap):
        i, j = int(x // 20), int(y // 20)
        return any((x - u) ** 2 + (y - v) ** 2 < gap * gap for a in (-1, 0, 1) for b in (-1, 0, 1) for u, v in centres[(i + a, j + b)])

    def try_quad(q, form, gap, limit, trees_lost):
        best = None
        mid = np.array(quad_at[q].centroid.coords[0])
        for side in quad_sides(q):
            a, b = key(side.coords[0]), key(side.coords[-1])
            if not W.has_edge(a, b) or min(far.get(a, 1e9), far.get(b, 1e9)) > limit:
                continue
            steep_lane = W[a][b]['grade']
            for t in (.5, .35, .65, .22, .78):
                p, r = (np.array(side.interpolate(np.clip(t + s, 0, 1), normalized=True).coords[0]) for s in (-.04, .04))
                u = (r - p) / (np.linalg.norm(r - p) or 1)
                n = np.array([-u[1], u[0]])
                n = n if n @ (mid - p) > 0 else -n
                for w, d in form:
                    for back in (3.4, 5, 7, 9.5):
                        c = (p + r) / 2 + n * (back + d / 2)
                        if crowded(*c, gap):
                            continue
                        h = Polygon([c + u * s * w / 2 + n * v * d / 2 for s, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
                        if not room.contains(h):
                            continue
                        hit = [k for k in tree.query(h.buffer(1.1), 'intersects') if k not in moved]
                        if len(hit) > trees_lost:
                            continue
                        z = DEM.at(*np.array(h.exterior.coords)[:-1].T)
                        score = 9 * len(hit) + 1.1 * float(z.max() - z.min()) + 14 * steep_lane + .25 * back - .05 * w * d - (2.5 if W[a][b]['laid'] else 0)
                        if best is None or score < best[0]:
                            best = (score, h, -n, hit, (a, b))
        return best

    def settle(best, use, zone_name, name=''):
        _, h, normal, hit, lane = best
        h = h if h.exterior.is_ccw else h.reverse()
        c = h.centroid
        xy = np.array(h.exterior.coords)[:-1]
        g = DEM.at(xy[:, 0], xy[:, 1])
        slope = float(np.nanmean(SLOPE.inside(h, 2.5)))
        door = z_at(np.array([c.x, c.y]) + normal * 6)
        crown = P.CROWN.contains(c)
        above = 1 if crown or use == 'forest_cabin' or slope > 24 else 2
        below = 0 if crown or use == 'forest_cabin' or slope < 14 else 1
        datum = float(min(max(g.max() - .3, door - .6), g.min() + 3.4 * below + 2.4))
        zone = P.zone_of(c)
        high = above * 3.2
        if datum + high > P.CREST[zone]:
            if above == 1:
                return False
            above, high = 1, 3.2
            if datum + high > P.CREST[zone]:
                return False
        moved.update(hit)
        centres[(int(c.x // 20), int(c.y // 20))].append((c.x, c.y))
        a, b = lane
        doors.append(((a, b), c))
        out.append((h, dict(bldg_id='', plot_id=zone_name, land_use=use, footprint_m2=round(h.area), zone_id=zone,
                            tier_code='H1' if crown else 'H2' if slope < 15 else 'H3' if slope < 28 else 'H4', floors=above + below,
                            floors_above_road=above, floors_downslope=below, height_m=round(3.2 * (above + below), 1), upslope_h_m=round(high, 1),
                            slope_pct=round(slope, 1), elev_m=round(datum, 1), crest_elev_m=P.CREST[zone], roof_m=round(datum + high, 1))))
        return True

    busy = unary_union([plot_union, public, courts])
    block_of = {f['quad_id']: b for b, kids in P.children.items() for f in kids}
    place_of = {f['quad_id']: k for b, kids in P.children.items() for k, f in enumerate(sorted(kids, key=lambda f: f['corner']))}
    spots = []
    # cabin groups first, so that their sites are not taken
    for name, arabic, x, y, count in HUBS:
        hub, got = Point(O + (x, y)), 0
        order = sorted((q for q in quad_at if quad_at[q].distance(hub) < 130), key=lambda q: quad_at[q].centroid.distance(hub))
        for q in order + order:
            if got >= count:
                break
            best = try_quad(q, forms['cabin'], 13.5, CABIN_WALK, 0)
            if best and settle(best, 'forest_cabin', name):
                got += 1
                if got == 1:
                    spots.append((name, arabic, best[1].centroid))
        print('cabins', name, got)
    # houses in the groves and on open ground beside them
    near = lambda q: min((far.get(key(s.coords[0]), 1e9) for s in quad_sides(q)), default=1e9)
    for q in sorted(quad_at, key=near):
        g = quad_at[q]
        if g.intersection(busy).area > .25 * g.area or near(q) > FAR_CAR:
            continue
        if near(q) > NEAR_CAR and place_of[q] % 2:
            continue
        wooded = g.intersection(GROVES).area > .35 * g.area
        for _ in range(2 if g.area > 1150 and near(q) < NEAR_CAR else 1):
            best = try_quad(q, forms['grove'], 13.0 if wooded else 11.5, FAR_CAR, 1 if wooded else 0)
            if best:
                settle(best, 'grove_house', block_of[q])
    # the lanes: grown door by door from what is already there, so that neighbours share them
    # lanes keep to the contour and run straight on; the few climbs are short and direct
    for a, b, d in W.edges(data=True):
        on_way = len(tree.query(d['geom'].buffer(1.1), 'intersects'))
        d['cost'] = d['L'] * (1 + 16 * max(0, d['grade'] - .07)) + 7 * on_way
    lanes, reached = {}, set(sources) | {n for a, b, d in W.edges(data=True) if d['laid'] for n in (a, b)}
    for (a, b), c in sorted(doors, key=lambda t: min(far.get(n, 1e9) for n in t[0])):
        if W[a][b]['laid'] or T[a][b]['street']:
            continue
        route = P.route_on_mesh(W, [a, b], lambda n: n in reached,
                                lambda u, v, d: d['cost'] * (.6 if frozenset((u, v)) in lanes else 1), 40.0)
        if route is None:
            continue
        end = route[0]
        for u, v in zip(route, route[1:]):
            if not W[u][v]['laid'] and not T[u][v]['street']:
                lanes[frozenset((u, v))] = (W[u][v]['geom'], W[u][v]['grade'])
            reached |= {u, v}
        # the last stretch runs only as far as the door
        g, e = W[a][b]['geom'], frozenset((a, b))
        s = g.project(c)
        s = (0, min(g.length, s + 3)) if Point(g.coords[0]).distance(Point(end)) < 1 else (max(0, s - 3), g.length)
        if e in lanes and lanes[e][0].length < g.length - 1:
            old = sorted(g.project(Point(p)) for p in (lanes[e][0].coords[0], lanes[e][0].coords[-1]))
            s = (min(s[0], old[0]), max(s[1], old[1]))
        if e not in lanes or lanes[e][0].length < g.length - 1:
            lanes[e] = (substring(g, *s), W[a][b]['grade'])
    lanes = list(lanes.values())
    clusters = collections.Counter(a['plot_id'] for h, a in out if a['land_use'] == 'grove_house')
    commons = []
    for b, n in clusters.items():
        if n >= 3:
            c = unary_union([quad_at[f['quad_id']] for f in P.children[b] if f['quad_id'] in quad_at]).centroid
            commons.append((b, c))
    return out, lanes, sorted(moved), commons, spots
