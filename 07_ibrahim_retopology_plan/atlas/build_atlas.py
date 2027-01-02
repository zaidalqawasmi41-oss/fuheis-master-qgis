"""Builds the 3D atlas page from Retopology_Plan.gpkg. Read-only on every GIS source.

Run with QGIS's Python after make_landscape.py:
    python-qgis-ltr.bat atlas/build_atlas.py
Writes Fuheis_Retopology_Atlas.html next to the GeoPackage: one file, opens offline by double-click.
"""
import base64
import json
import math
import os
import re
import sys

import networkx as nx
import numpy as np
import shapely
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
import shapely.affinity
from osgeo import gdal, ogr
from scipy import ndimage
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

ogr.UseExceptions()
gdal.UseExceptions()
sys.stdout.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__))
PLAN = os.path.dirname(HERE)
ROOT = os.path.dirname(PLAN)
GPKG = os.environ.get('RETOPO_OUT', os.path.join(PLAN, 'Retopology_Plan.gpkg'))
OUT = os.environ.get('RETOPO_HTML', os.path.join(PLAN, 'Fuheis_Retopology_Atlas.html'))
OX, OY = 760000.0, 3545000.0
EXT = (-560.0, -760.0, 2025.0, 1560.0)          # all three zones and the edge of the town
STEP = 3.0
STEP_RISE = 1.5                          # m between the levels of a paved square or courtyard


def rows(path, name):
    d = ogr.Open(path)
    for f in d.GetLayerByName(name):
        g = f.GetGeometryRef()
        if g is not None:
            g = g.Clone()
            g.FlattenTo2D()
            yield f.items(), shapely.affinity.translate(shapely.from_wkb(bytes(g.ExportToWkb())), -OX, -OY)


plan = lambda name: list(rows(GPKG, name))
base = lambda f: os.path.join(ROOT, f)
parts = lambda g, t='Polygon': [p for p in shapely.get_parts(g) if p.geom_type == t]
unit = lambda v: np.asarray(v, float) / (np.linalg.norm(v) or 1)

# ---------------------------------------------------------------- ground
ds = gdal.Open(base('01_base_data/dem_copernicus_10m.tif'))
dem = ds.GetRasterBand(1).ReadAsArray().astype(float)
gx0, gdx, _, gy0, _, gdy = ds.GetGeoTransform()
xs = np.arange(EXT[0], EXT[2] + .1, STEP)
ys = np.arange(EXT[1], EXT[3] + .1, STEP)
X, Y = np.meshgrid(xs, ys)
smooth = ndimage.gaussian_filter(dem, .6)
H = ndimage.map_coordinates(smooth, [(Y + OY - gy0) / gdy - .5, (X + OX - gx0) / gdx - .5], order=3, mode='nearest')
H0 = H.copy()
NX, NY = len(xs), len(ys)


def sample(grid, x, y):
    at = np.atleast_1d(np.asarray(y, float) - EXT[1]) / STEP, np.atleast_1d(np.asarray(x, float) - EXT[0]) / STEP
    z = ndimage.map_coordinates(grid, at, order=1, mode='nearest')
    return z if np.ndim(x) else z[0]


def cells(g, grow=0.0):
    """Indices of the ground points inside a shape."""
    g = g.buffer(grow) if grow else g
    x0, y0, x1, y1 = g.bounds
    i0, i1 = max(0, int((x0 - EXT[0]) / STEP)), min(NX, int((x1 - EXT[0]) / STEP) + 2)
    j0, j1 = max(0, int((y0 - EXT[1]) / STEP)), min(NY, int((y1 - EXT[1]) / STEP) + 2)
    if i0 >= i1 or j0 >= j1:
        return np.array([], int), np.array([], int)
    m = shapely.contains_xy(g, X[j0:j1, i0:i1], Y[j0:j1, i0:i1])
    j, i = np.where(m)
    return j + j0, i + i0


site = plan('site_boundary')[0][1]
buildings = plan('buildings')
streets = plan('streets')


def fillet(l, r=12.0):
    """Round the corners where a street turns from one mesh loop to the next."""
    c = np.array(l.simplify(.4).coords)
    out = [c[0]]
    for a, v, b in zip(c, c[1:], c[2:]):
        u, w = unit(v - a), unit(b - v)
        if u @ w > .9:
            out.append(v)
            continue
        p = v - u * min(r, .45 * np.linalg.norm(v - a))
        q = v + w * min(r, .45 * np.linalg.norm(b - v))
        out += [(1 - t) ** 2 * p + 2 * t * (1 - t) * v + t * t * q for t in np.linspace(0, 1, 9)]
    out.append(c[-1])
    return LineString(out)


streets = [(a, fillet(g) if a['status'] == 'realigned' and g.geom_type == 'LineString' else g) for a, g in streets]
details = plan('public_detail')
courts = plan('hosh_courtyards')

# house pads: the uphill ground is cut back to the entrance level, the downhill side is left to the lower floors
for a, g in buildings:
    j, i = cells(g, 6)
    d = shapely.distance(g, shapely.points(X[j, i], Y[j, i]))
    H[j, i] = np.minimum(H[j, i], a['elev_m'] - .12 + np.maximum(0, d - .8) * .85)

# paved squares and courtyards step down the slope in level terraces
slabs = []


def terraces(g, kind, rise=STEP_RISE):
    j, i = cells(g, 1)
    if len(j) < 4:
        return
    A = np.c_[X[j, i], Y[j, i], np.ones(len(j))]
    (ax, ay, c), *_ = np.linalg.lstsq(A, H0[j, i], rcond=None)
    s = math.hypot(ax, ay)
    up = np.array([ax, ay]) / (s or 1)
    t = np.array(g.exterior.coords) @ up
    n = max(1, int(round(s * (t.max() - t.min()) / rise)))
    cuts = np.linspace(t.min(), t.max(), n + 1)
    across = np.array([-up[1], up[0]])
    for k in range(n):
        lo, hi = cuts[k] - (1 if k == 0 else 0), cuts[k + 1] + (1 if k == n - 1 else 0)
        mid = np.array(g.centroid.coords[0]) @ across
        band = Polygon([up * lo + across * (mid - 90), up * hi + across * (mid - 90), up * hi + across * (mid + 90), up * lo + across * (mid + 90)])
        z = c + s * (cuts[k] + cuts[k + 1]) / 2
        for p in parts(g.intersection(band)):
            if p.area < 3:
                continue
            rec = dict(k=kind, r=p, z=round(z, 2))
            if k < n - 1:                                     # a flight of steps up to the next level
                e = p.intersection(LineString([up * (hi - .05) + across * (mid - 90), up * (hi - .05) + across * (mid + 90)]))
                if e.length > 6:
                    m = e.interpolate(.5, normalized=True) if e.geom_type == 'LineString' else e.representative_point()
                    rec['st'] = [round(m.x, 2), round(m.y, 2), round(math.degrees(math.atan2(up[1], up[0])), 1), round(s * (cuts[k + 2] - cuts[k]) / 2, 2)]
            slabs.append(rec)
            jj, ii = cells(p)
            H[jj, ii] = z - .2


house_zone = unary_union([g for a, g in buildings]).buffer(1.2)
for a, g in details:
    if a['kind'] == 'paving':
        for p in parts(g.difference(house_zone)):
            terraces(p, 'paving')
for a, g in courts:
    for p in parts(g.buffer(-.4).difference(house_zone)):
        terraces(p, 'court')
for a, g in details:
    if a['kind'] in ('sports_court', 'playground', 'parking'):
        z = float(np.mean(sample(H0, *np.array(g.exterior.coords).T)))
        slabs.append(dict(k=a['kind'], r=g, z=round(z, 2)))
        jj, ii = cells(g, 1)
        H[jj, ii] = z - .2
tiers = [(a, g) for a, g in details if a['kind'] in ('theatre_tier', 'stage')]
stage = next(g for a, g in tiers if a['kind'] == 'stage')
zs = float(sample(H0, stage.centroid.x, stage.centroid.y)) + .2
slabs.append(dict(k='stage', r=stage, z=round(zs + .5, 2)))
for a, g in tiers:
    if a['kind'] != 'theatre_tier':
        continue
    n = int(a['name'].split()[-1])
    z = zs + .15 + .5 * n
    slabs.append(dict(k='tier', r=g, z=round(z, 2)))
    jj, ii = cells(g, .5)
    H[jj, ii] = np.minimum(H[jj, ii], z - .25)
jj, ii = cells(stage.buffer(7))
H[jj, ii] = np.minimum(H[jj, ii], zs)


# ---------------------------------------------------------------- streams: a bed that always falls, cut before the streets
def smooth_line(l):
    c = np.array(l.simplify(7).coords)
    for _ in range(3):
        c = np.concatenate([c[:1], np.stack([.75 * c[:-1] + .25 * c[1:], .25 * c[:-1] + .75 * c[1:]], 1).reshape(-1, 2), c[-1:]])
    return LineString(c)


new_streets = [l for a, g in streets if a['street_type'] in ('main', 'local') for l in parts(g, 'LineString')]
channel_lines = [g for a, g in plan('channels')]
inside_site = unary_union([l.buffer(14) for l in channel_lines])
for a, g in rows(base('01_base_data/topography.gpkg'), 'drainage_derived'):      # the same wadis beyond the two zones
    for l in parts(g.intersection(box(*EXT).buffer(-4)).difference(inside_site), 'LineString'):
        if l.length > 40:
            channel_lines.append(smooth_line(l))
streams = []
for l in channel_lines:
    n = max(4, int(l.length / 3))
    at = np.linspace(0, l.length, n)
    c = np.array([l.interpolate(d).coords[0] for d in at])
    if sample(H0, *c[:3].T).mean() < sample(H0, *c[-3:].T).mean():
        c, l = c[::-1], LineString(l.coords[::-1])
    t = np.gradient(c, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    nrm = np.c_[-t[:, 1], t[:, 0]]
    z = np.min([sample(H0, *(c + o * nrm).T) for o in (-5, -2.5, 0, 2.5, 5)], axis=0)
    for s in new_streets:                                                # dig deeper where the street crosses on arches
        if s.distance(l) < 1:
            x = s.intersection(l).representative_point()
            z -= 1.5 * np.exp(-(np.linalg.norm(c - (x.x, x.y), axis=1) / 24) ** 2)
    bed = np.minimum.accumulate(ndimage.gaussian_filter1d(z, 2, mode='nearest')) - 1.0
    bed = np.minimum.accumulate(ndimage.gaussian_filter1d(bed, 1.5, mode='nearest'))
    jj, ii = cells(l.buffer(15))
    d = shapely.distance(l, shapely.points(X[jj, ii], Y[jj, ii]))
    b = np.interp(shapely.line_locate_point(l, shapely.points(X[jj, ii], Y[jj, ii])), np.linspace(0, l.length, n), bed)
    h = np.minimum(H[jj, ii], b + .5 * np.maximum(0, d - 2.2))
    H[jj, ii] = np.where((d > 3.5) & (d < 9), np.maximum(h, b + np.minimum(1.1, (d - 3) * .4)), h)
    streams.append((l, c, bed))


def bed_at(p):
    l, c, bed = min(streams, key=lambda s: s[0].distance(p))
    return float(np.interp(l.project(p), np.linspace(0, l.length, len(bed)), bed)), l


wet_lines = unary_union([l for l, _, _ in streams])
dams, pools = [], []
for a, g in plan('walls'):
    if a['kind'] == 'check_dam':
        m = g.interpolate(.5, normalized=True)
        z, l = bed_at(m)
        c = np.array(g.coords)
        q = l.interpolate(l.project(m) + 2)
        down = unit((q.x - m.x, q.y - m.y))
        dams.append([round(m.x, 2), round(m.y, 2), round(math.degrees(math.atan2(down[1], down[0])), 1), round(z, 2)])
        jj, ii = cells(Point(m.x - 5 * down[0], m.y - 5 * down[1]).buffer(5))
        H[jj, ii] = np.minimum(H[jj, ii], z + .25)
for a, g in plan('water'):
    if a['kind'] == 'pool':
        k = min(dams, key=lambda d: math.dist(d[:2], g.centroid.coords[0]))
        pools.append((g, k[3] + 1.15))

# ---------------------------------------------------------------- streets and paths: level across, graded along.
# New car streets take the levels worked out in make_plan.py
level_pts = [((g.x, g.y), a['elev_m']) for a, g in plan('street_levels')]


def profile(line, at):
    on = sorted((line.project(Point(p)), z) for p, z in level_pts if line.distance(Point(p)) < .6)
    return np.interp(at, [d for d, _ in on], [z for _, z in on]) if len(on) > 1 else None


# where a new street stands clear of the ground on both sides it is an open viaduct, the qanater of Fuheis:
# the ground and the stream run on underneath
ground_free = H.copy()
bridges, runs = [], {}
for a, g in streets:
    if a['street_type'] not in ('main', 'local'):
        continue
    for l in parts(g, 'LineString'):
        at = np.arange(0, l.length, 1.0)
        deck = profile(l, at)
        if deck is None:
            continue
        deck = ndimage.gaussian_filter1d(deck, 6, mode='nearest')
        c = np.array([l.interpolate(d).coords[0] for d in at])
        t = np.gradient(c, axis=0)
        t = ndimage.gaussian_filter1d(t / np.linalg.norm(t, axis=1)[:, None], 3, axis=0, mode='nearest')
        t /= np.linalg.norm(t, axis=1)[:, None]
        nrm = np.c_[-t[:, 1], t[:, 0]]
        w = a['row_width_m'] / 2
        clear = np.minimum(deck - sample(H, *(c + (w + .6) * nrm).T), deck - sample(H, *(c - (w + .6) * nrm).T))
        ok = ndimage.binary_closing(np.pad(clear > 1.15, 12), iterations=10)[12:-12]
        lab, k = ndimage.label(ok)
        for r in range(1, k + 1):
            on = np.where(lab == r)[0]
            if len(on) < 26 or clear[on].max() < 2.2:
                continue
            lo, hi = on[0], on[-1]
            cross = [l.project(p) for s, _, _ in streams for p in shapely.get_parts(s.intersection(l)) if p.geom_type == 'Point']
            cross = [d for d in cross if lo < d < hi]
            bay = 9.5 if a['street_type'] == 'main' else 7.5
            if cross:                                            # the middle of one arch stands over the stream
                n0, n1 = int((cross[0] - lo) // bay), int((hi - cross[0]) // bay)
                cuts = [cross[0] + (k + .5) * bay for k in range(-n0 - 1, n1 + 1)]
                cuts = [d for d in cuts if lo - 2 <= d <= hi + 2]
            else:
                cuts = list(np.linspace(lo, hi, max(2, int(round((hi - lo) / bay))) + 1))
            pick = lambda d: int(np.clip(round(d), 0, len(at) - 1))
            lo, hi = pick(min(cuts)), pick(max(cuts))
            runs.setdefault(a['street_id'], []).append((lo, hi))
            bridges.append(dict(w=w, main=int(a['street_type'] == 'main'),
                                c=[[r_, q_, z_] for r_, q_, z_ in zip(c[lo:hi + 1:2, 0].round(2).tolist(), c[lo:hi + 1:2, 1].round(2).tolist(), deck[lo:hi + 1:2].round(2).tolist())],
                                f=[[round(float(v), 3) for v in (*c[pick(d)], *nrm[pick(d)], deck[pick(d)])] for d in cuts]))
            print('viaduct', a['street_id'], 'm', hi - lo, 'bays', len(cuts) - 1, 'clear height up to', round(float((deck - sample(H, *c.T))[lo:hi].max()), 1),
                  'stream' if cross else '')
deck_lines = [(LineString([p[:2] for p in b['c']]), np.array([p[2] for p in b['c']]), b['w']) for b in bridges]


def deck_at(p):
    for l, z, w in deck_lines:
        if l.distance(p) < w + .3:
            return float(np.interp(l.project(p, normalized=True), np.linspace(0, 1, len(z)), z))
    return None


# ---------------------------------------------------------------- stairs, lanes and paths: one way up or down
# A flight that climbs to a hump and comes down again is wrong. Each stair or lane gets a design level that
# only rises or only falls between the places where it meets a street, a square or another way's level;
# the ground is then cut and filled to that level. Where a path crosses the stream it may dip to the bridge.
PED = ('stair', 'steps', 'walk', 'trail', 'farm')


def design_ways():
    car = [(a, l) for a, g in streets if a['street_type'] in ('main', 'local', 'existing') for l in parts(g, 'LineString')]
    car_levels = []
    for a, l in car:
        at = np.arange(0, l.length + .5, 2.0)
        z = profile(l, at) if a['street_type'] != 'existing' else None
        if z is None:
            c = np.array([l.interpolate(d).coords[0] for d in at])
            z = ndimage.gaussian_filter1d(sample(H, *c.T), 5, mode='nearest')
        car_levels.append((a, l, at, z))
    car_tree = shapely.STRtree([l for a, l, _, _ in car_levels])

    ways, pts = [], []
    for a, g in streets:
        if a['street_type'] not in PED:
            continue
        for l in parts(g, 'LineString'):
            n = max(2, int(math.ceil(l.length / 2.5)) + 1)
            c = np.array([l.interpolate(d).coords[0] for d in np.linspace(0, l.length, n)])
            ways.append((a, l, c, len(pts)))
            pts += list(c)
    pts = np.array(pts)
    # one level where ways meet
    root = list(range(len(pts)))

    def find(i):
        while root[i] != i:
            root[i] = root[root[i]]
            i = root[i]
        return i

    tree = cKDTree(pts)
    ends = [o + k for a, l, c, o in ways for k in (0, len(c) - 1)]
    for i in ends:
        for j in tree.query_ball_point(pts[i], 1.4):
            if j != i:
                root[find(j)] = find(i)
    node = {}
    ident = np.array([node.setdefault(find(i), len(node)) for i in range(len(pts))])
    N = len(node)
    xy = np.zeros((N, 2))
    for i, k in enumerate(ident):
        xy[k] = pts[i]
    ground = sample(H, *xy.T)
    anchor = np.full(N, np.nan)
    for k in range(N):
        p = Point(xy[k])
        for s_ in slabs:
            if s_['k'] in ('paving', 'court') and s_['r'].distance(p) < .6:
                anchor[k] = s_['z']
                break
        i = car_tree.nearest(p)
        a, l, at, z = car_levels[i]
        if l.distance(p) < a['row_width_m'] / 2 + .6 and not any(dl.distance(p) < w + .6 for dl, _, w in deck_lines):
            anchor[k] = float(np.interp(l.project(p), at, z))

    # long strokes: at every junction the two straightest ways carry on as one
    seqs = [list(ident[o:o + len(c)]) for a, l, c, o in ways]
    at_end = {}
    for w, q in enumerate(seqs):
        for e, i, j in ((0, 0, 1), (1, -1, -2)):
            at_end.setdefault(q[i], []).append((w, e, unit(xy[q[j]] - xy[q[i]])))
    mate = {}
    for k, here in at_end.items():
        pairs_ = sorted((float(u @ v), w, e, w2, e2) for n_, (w, e, u) in enumerate(here) for w2, e2, v in here[n_ + 1:])
        for dot, w, e, w2, e2 in pairs_:
            if dot < -.6 and (w, e) not in mate and (w2, e2) not in mate and w != w2:
                mate[w, e], mate[w2, e2] = (w2, e2), (w, e)
    used, strokes = set(), []
    for w in sorted(range(len(seqs)), key=lambda w: (w, 0) in mate and (w, 1) in mate):
        if w in used:
            continue
        e = 1 if (w, 0) in mate and (w, 1) not in mate else 0
        chain, cur, enter = [], w, e
        while cur is not None and cur not in used:
            used.add(cur)
            q = seqs[cur] if enter == 0 else seqs[cur][::-1]
            chain += q if not chain else q[1:]
            nxt = mate.get((cur, 1 - enter))
            cur, enter = (nxt if nxt else (None, 0))
        strokes.append(chain)

    rows_, rhs, cost, nv = [], [], [0.0] * N, N

    def var(c_):
        nonlocal nv
        cost.append(c_)
        nv += 1
        return nv - 1

    def le(terms, b):
        rows_.append(terms)
        rhs.append(b)

    def soft_abs(terms, target, weight):
        v = var(weight)
        le(terms + [(v, -1)], target)
        le([(i, -c_) for i, c_ in terms] + [(v, -1)], -target)

    for k in range(N):
        soft_abs([(k, 1)], float(ground[k]), 1.0)
        if np.isfinite(anchor[k]):
            soft_abs([(k, 1)], float(anchor[k]), 60.0)
    steep = dict(stair=.62, steps=.55, walk=.5, trail=.45, farm=.17)
    limit = {}
    for (a, l, c, o), q in zip(ways, seqs):
        for i, j in zip(q, q[1:]):
            limit[i, j] = limit[j, i] = steep[a['street_type']]
    for q in strokes:
        seg = [float(np.linalg.norm(xy[j] - xy[i])) or .1 for i, j in zip(q, q[1:])]
        for (i, j), d in zip(zip(q, q[1:]), seg):
            g_ = limit.get((i, j), .5)
            v = var(12.0)
            le([(j, 1), (i, -1), (v, -1)], g_ * d)
            le([(i, 1), (j, -1), (v, -1)], g_ * d)
        for a_, m, b_ in zip(q, q[1:], q[2:]):
            soft_abs([(a_, 1), (m, -2), (b_, 1)], 0.0, 2.5)
        # sections between fixed levels, none longer than 75 m, each going one way only
        cuts, run = [0], 0.0
        for n_ in range(1, len(q) - 1):
            run += seg[n_ - 1]
            if np.isfinite(anchor[q[n_]]) or run > 75:
                cuts.append(n_)
                run = 0.0
        cuts.append(len(q) - 1)
        for i0, i1 in zip(cuts, cuts[1:]):
            if i1 <= i0:
                continue
            line = LineString(xy[q[i0:i1 + 1]])
            if any(line.crosses(s_) for s_, _, _ in streams):
                continue
            za, zb = (anchor[q[n_]] if np.isfinite(anchor[q[n_]]) else ground[q[n_]] for n_ in (i0, i1))
            for n_ in range(i0, i1):
                i, j, d = q[n_], q[n_ + 1], seg[n_]
                v = var(45.0)
                if abs(zb - za) < .7:
                    le([(j, 1), (i, -1), (v, -1)], .03 * d)
                    le([(i, 1), (j, -1), (v, -1)], .03 * d)
                else:
                    sign = 1.0 if zb > za else -1.0
                    le([(j, -sign), (i, sign), (v, -1)], 0.0)
    data = [c_ for r in rows_ for _, c_ in r]
    ri = [n_ for n_, r in enumerate(rows_) for _ in r]
    ci = [i for r in rows_ for i, _ in r]
    A = coo_matrix((data, (ri, ci)), shape=(len(rows_), nv)).tocsr()
    res = linprog(cost, A_ub=A, b_ub=rhs, bounds=[(None, None)] * N + [(0, None)] * (nv - N), method='highs')
    assert res.status == 0, res.message
    z = res.x[:N]
    # where a way still has to leave the ground far behind, the hump is real: report it
    print('ways: levels solved for', N, 'points; largest cut', round(float((ground - z).max()), 1), 'm, largest fill', round(float((z - ground).max()), 1), 'm')
    out = {}
    for (a, l, c, o), q in zip(ways, seqs):
        zz = z[q]
        out.setdefault(a['street_id'], []).append((c, zz, ground[q]))
        if (ground[q] - zz).max() > 2.5:
            i = int((ground[q] - zz).argmax())
            print('   deep cut', a['street_id'], a['street_type'], a['name'], 'm', round(float((ground[q] - zz)[i]), 1), 'at', c[i].round())
        # what is left going up and then down by more than a step or two
        hump = float(max((min(zz[i] - zz[:i + 1].min(), zz[i] - zz[i:].min()) for i in range(len(zz))), default=0))
        if a['street_type'] in ('stair', 'steps', 'walk') and hump > 1.0 and l.length < 90:
            print('   still a hump', a['street_id'], a['street_type'], 'm', round(hump, 1), 'at', c[len(c) // 2].round(), 'length', round(l.length))
    return out


WAYZ = design_ways()


def grade(kinds, half, fade, sigma):
    P, Z = [], []
    for a, g in streets:
        if a['street_type'] not in kinds:
            continue
        if a['street_type'] in PED:
            for c, zz, _ in WAYZ.get(a['street_id'], ()):
                keep = shapely.distance(wet_lines, shapely.points(c)) > 5.0
                for dl, _, w in deck_lines:
                    keep &= shapely.distance(dl, shapely.points(c)) > w + 1
                P.append(c[keep])
                Z.append(zz[keep])
            continue
        for l in parts(g, 'LineString'):
            n = max(3, int(l.length / 2) + 1)
            at = np.linspace(0, l.length, n)
            p = np.array([l.interpolate(d).coords[0] for d in at])
            z = sample(H, *p.T)
            design = profile(l, at) if a['street_type'] in ('main', 'local') else None
            keep = np.ones(n, bool)
            if design is not None:
                for lo, hi in runs.get(a['street_id'], ()):
                    keep &= (at < lo + 2) | (at > hi - 2)
                P.append(p[keep])
                Z.append(ndimage.gaussian_filter1d(design, 3, mode='nearest')[keep])
                continue
            if 'existing' not in kinds:                                # paths cross a stream on bridges, not on a bank
                keep = shapely.distance(wet_lines, shapely.points(p)) > 6.5
            for dl, _, w in deck_lines:
                keep &= shapely.distance(dl, shapely.points(p)) > w + 1
            inner = ndimage.gaussian_filter1d(z, sigma, mode='nearest')
            w = np.minimum(1, np.minimum(np.arange(n), np.arange(n)[::-1]) / 5)       # ends keep the junction level
            P.append(p[keep])
            Z.append((z * (1 - w) + inner * w)[keep])
    P, Z = np.concatenate(P), np.concatenate(Z)
    tree = cKDTree(P)
    d, k = tree.query(np.c_[X.ravel(), Y.ravel()], k=6, distance_upper_bound=half + fade)
    near = np.isfinite(d[:, 0])
    w = 1 / np.maximum(d[near], .3) ** 2
    w[~np.isfinite(d[near])] = 0
    z = (w * Z[np.minimum(k[near], len(Z) - 1)]).sum(1) / w.sum(1)
    f = np.clip(1 - (d[near, 0] - half) / fade, 0, 1)
    f = f * f * (3 - 2 * f)
    flat = H.ravel()
    flat[near] = flat[near] * (1 - f) + (z - .05) * f
    H[:] = flat.reshape(H.shape)


grade(('trail', 'steps'), 1.6, 3.0, 2)
grade(('stair', 'walk', 'farm'), 2.4, 3.0, 2)
grade(('existing',), 5.4, 5.0, 6)
grade(('main', 'local'), 6.2, 3.5, 6)
for s in slabs:                                     # a street may not bury a square
    jj, ii = cells(s['r'], -.2) if s['r'].area > 30 else ([], [])
    if len(jj):
        H[jj, ii] = np.minimum(H[jj, ii], s['z'] - .15)
for l, z, w in deck_lines:                          # nothing may fill the arches again
    core = l.buffer(w + 3.5, cap_style='flat').difference(unary_union([Point(l.coords[k]).buffer(9) for k in (0, -1)]))
    for p in parts(core):
        jj, ii = cells(p)
        H[jj, ii] = np.minimum(H[jj, ii], ground_free[jj, ii])
# the ground may not stand proud of a stair
cand = [(c, zz) for a, g in streets if a['street_type'] in ('stair', 'steps', 'walk') for c, zz, _ in WAYZ.get(a['street_id'], ())]
wp = np.concatenate([c for c, _ in cand])
wz = np.concatenate([zz for _, zz in cand])
d_, k_ = cKDTree(wp).query(np.c_[X.ravel(), Y.ravel()], distance_upper_bound=2.2)
flat = H.ravel()
hit = np.isfinite(d_)
car_zone = unary_union([g.buffer(a['row_width_m'] / 2) for a, g in streets if a['street_type'] in ('main', 'local', 'existing')])
hit &= ~shapely.contains_xy(car_zone, X.ravel(), Y.ravel())
flat[hit] = np.minimum(flat[hit], wz[k_[hit]] - .06)
H[:] = flat.reshape(H.shape)

# ---------------------------------------------------------------- the main street opens to the valley
# On the side where the hill falls away the pavement grows into a promenade on slender columns, with a
# parapet or railing, benches, trees in stone pits and lamps.
houses_all = shapely.union_all([g for a, g in buildings]).buffer(.8)
shapely.prepare(houses_all)
others = unary_union([g for a, g in streets if a['street_type'] in ('main', 'local', 'existing')])
OUT_W = 2.8
prom = []
for a, g in streets:
    if a['street_type'] != 'main':
        continue
    for l in parts(g, 'LineString'):
        at = np.arange(0, l.length + .1, 2.0)
        deck = profile(l, at)
        if deck is None:
            continue
        deck = ndimage.gaussian_filter1d(deck, 3, mode='nearest')
        c = np.array([l.interpolate(d).coords[0] for d in at])
        t = np.gradient(c, axis=0)
        t /= np.linalg.norm(t, axis=1)[:, None]
        nrm = np.c_[-t[:, 1], t[:, 0]]
        w = a['row_width_m'] / 2
        drop = {s_: deck - sample(H0, *(c + s_ * (w + 3.5) * nrm).T) for s_ in (1, -1)}
        side = np.where(ndimage.uniform_filter1d(drop[1], 9) >= ndimage.uniform_filter1d(drop[-1], 9), 1, -1)
        ok = np.zeros(len(at), bool)
        for i, d in enumerate(at):
            s_ = side[i]
            if drop[s_][i] < .45 or any(lo - 3 < d < hi + 3 for lo, hi in runs.get(a['street_id'], ())):
                continue
            strip = [Point(c[i] + s_ * o * nrm[i]) for o in (w + .4, w + OUT_W * .6, w + OUT_W)]
            if any(houses_all.contains(q) for q in strip):
                continue
            if others.distance(strip[-1]) < w + OUT_W - 1.0:
                continue
            ok[i] = True
        lab, k = ndimage.label(ok)
        for r in range(1, k + 1):
            on = np.where(lab == r)[0]
            on = on[side[on] == side[on[0]]]
            if len(on) < 7:
                continue
            s_ = side[on[0]]
            inner = c[on] + s_ * (w - .25) * nrm[on]
            outer = c[on] + s_ * (w + OUT_W) * nrm[on]
            low = sample(H0, *outer.T)
            prom.append([[r2_ for r2_ in (round(float(p[0]), 2), round(float(p[1]), 2), round(float(q[0]), 2), round(float(q[1]), 2),
                                          round(float(z), 2), round(float(min(g0, z - .4)), 2))]
                         for p, q, z, g0 in zip(inner, outer, deck[on], low)])
            area = Polygon(np.r_[c[on] + s_ * (w + .3) * nrm[on], outer[::-1]]).buffer(1.2)
            jj, ii = cells(area)
            if len(jj):
                zc = np.array([deck[on][np.argmin(np.hypot(*(c[on] - (X[j, i], Y[j, i])).T))] for j, i in zip(jj, ii)])
                H[jj, ii] = np.minimum(H[jj, ii], zc - .55)
print('promenade', len(prom), 'runs,', 2 * sum(len(p) for p in prom), 'm')

# ---------------------------------------------------------------- pack
r1 = lambda v: round(float(v), 1)
r2 = lambda v: round(float(v), 2)
ring = lambda p, tol=.25: [r1(v) for c in list(p.simplify(tol).exterior.coords)[:-1] for v in c]
path = lambda l, tol=.15: [r1(v) for c in l.simplify(tol).coords for v in c]


def holes(p, tol=.25):
    return [[r1(v) for c in list(Polygon(h).simplify(tol).exterior.coords)[:-1] for v in c] for h in p.interiors if Polygon(h).area > 8]


def poly(p, tol=.25):
    h = holes(p, tol)
    return [ring(p, tol)] + h


frame = box(*EXT)
car = unary_union([g for a, g in streets if a['street_type'] in ('main', 'local', 'existing')])
anyway = unary_union([g for a, g in streets] + [g.exterior for a, g in courts])
plots = {a['plot_id']: (a, g) for a, g in plan('plots')}

D = dict(ext=EXT, step=STEP, nx=NX, ny=NY)
lo = float(H.min())
D['h0'] = lo
D['hs'] = .01
D['h'] = base64.b64encode(np.round((H - lo) / .01).astype('<u2').tobytes()).decode()

sl = gdal.Open(base('01_base_data/Fuheis_All3Zones_Slope_Percent_5m.tif'))
slope = sl.GetRasterBand(1).ReadAsArray().astype(float)
sx0, sdx, _, sy0, _, sdy = sl.GetGeoTransform()
SX, SY = np.meshgrid(np.arange(EXT[0] + 3, EXT[2], 6), np.arange(EXT[1] + 3, EXT[3], 6))
z3page = open(base('docs/zone3_3d.html'), encoding='utf-8').read()               # the team's Zone 03 page
Z3 = json.loads(re.search(r'<script id="z3-data"[^>]*>(.*?)</script>', z3page, re.S).group(1))
Z3X, Z3Y = 150.0, -100.0                          # its origin in the local metres used here; its z axis points south
zone3 = Polygon([(p[0] + Z3X, -p[2] + Z3Y) for p in Z3['bnd']]).buffer(0)
inside = shapely.contains_xy(unary_union([site, zone3]), SX, SY)
sv = slope[np.clip(((SY + OY - sy0) / sdy).astype(int), 0, slope.shape[0] - 1), np.clip(((SX + OX - sx0) / sdx).astype(int), 0, slope.shape[1] - 1)]
sv = np.nan_to_num(sv, nan=20)
cls = np.where(~inside, 0, np.where(sv > 45, 4, np.where(sv > 28, 3, np.where(sv > 15, 2, 1)))).astype('u1')
D['slope'] = dict(nx=cls.shape[1], ny=cls.shape[0], step=6, d=base64.b64encode(cls.tobytes()).decode())

D['site'] = ring(site, .5)
D['prom'] = prom
D['via'] = bridges


def setback(g, hill):
    """The top floor steps back from the valley side, so that its roof terrace looks over the house below."""
    xy = np.array(g.exterior.coords)
    t = xy @ hill
    if t.max() - t.min() < 9:
        return None
    a, b = np.array([-hill[1], hill[0]]), np.array(g.centroid.coords[0])
    lo = hill * (t.min() + 3.2)
    along = a * float(b @ a)
    keep = Polygon([lo + along - a * 60, lo + along + a * 60, lo + along + a * 60 + hill * 90, lo + along - a * 60 + hill * 90])
    top = max(parts(g.intersection(keep)), key=lambda p: p.area, default=None)
    return shapely.geometry.polygon.orient(top, 1) if top is not None and top.area > .5 * g.area else None


D['buildings'] = []
house_tree = shapely.STRtree([g for a, g in buildings])
for a, g in buildings:
    g = shapely.geometry.polygon.orient(g, 1)
    c = list(g.exterior.coords)
    best = None
    for k in range(len(c) - 1):
        m = Point((c[k][0] + c[k + 1][0]) / 2, (c[k][1] + c[k + 1][1]) / 2)
        L = math.dist(c[k], c[k + 1])
        d = min(m.distance(car) - 6, m.distance(anyway)) - .25 * L
        if L > 4 and (best is None or d < best[0]):
            best = (d, k)
    gx, gy = (float(sample(H0, c[0][0] + dx, c[0][1] + dy) - sample(H0, c[0][0] - dx, c[0][1] - dy)) for dx, dy in ((8, 0), (0, 8)))
    # snap the setback to the house walls: the wall direction closest to straight uphill
    walls = [unit(np.subtract(q, p)) for p, q in zip(c, c[1:])]
    hill = max(walls, key=lambda w: w @ unit((gx, gy)))
    top = setback(g, hill) if a['floors_above_road'] > 1 and a['land_use'] in ('residential', 'mixed_use') else None
    party = []                                                   # walls shared with the next house carry no windows
    for k in range(len(c) - 1):
        e = unit(np.subtract(c[k + 1], c[k]))
        m = Point((c[k][0] + c[k + 1][0]) / 2 + e[1] * .9, (c[k][1] + c[k + 1][1]) / 2 - e[0] * .9)
        if any(buildings[q][0]['bldg_id'] != a['bldg_id'] for q in house_tree.query(m, 'intersects')):
            party.append(k)
    pa = plots.get(a['plot_id'], ({}, None))[0]
    D['buildings'].append(dict(id=a['bldg_id'], r=[r2(v) for p in c[:-1] for v in p], z=r2(a['elev_m']), a=a['floors_above_road'], b=a['floors_downslope'],
                               h=a['height_m'], t=a['tier_code'], u=a['land_use'], f=best[1], s=a['slope_pct'], m=a['footprint_m2'],
                               p=a['plot_id'], pm=pa.get('area_m2', 0), zn=a['zone_id'], cr=a['crest_elev_m'],
                               **({'pw': party} if party else {}), **({'r2': [r2(v) for p in list(top.exterior.coords)[:-1] for v in p]} if top is not None else {})))
D['plots'] = [dict(i=a['plot_id'], u=a['land_use'], r=ring(g)) for a, g in plan('plots')]
D['public'] = [dict(i=a['site_id'], k=a['kind'], n=a['name'], ar=a['name_ar'], m=a['area_m2'], r=ring(g)) for a, g in plan('public_sites')]
D['courts'] = [dict(i=a['hosh_id'], m=a['area_m2'], r=ring(g)) for a, g in courts]
D['slabs'] = [dict(k=s['k'], r=poly(s['r'], .1), z=s['z'], **({'st': s['st']} if 'st' in s else {})) for s in slabs]
D['streets'] = [dict(i=a['street_id'], n=a['name'], t=a['street_type'], w=a['row_width_m'], c=a['carriageway_m'], l=r1(l.length), g=a['max_grade_pct'],
                     p=path(l)) for a, g in streets if a['street_type'] not in PED for l in parts(g, 'LineString')]
for a, g in streets:                                              # stairs and paths carry their own levels
    for c, zz, _ in WAYZ.get(a['street_id'], ()) if a['street_type'] in PED else ():
        seg = np.hypot(*np.diff(c, axis=0).T)
        D['streets'].append(dict(i=a['street_id'], n=a['name'], t=a['street_type'], w=a['row_width_m'], c=a['carriageway_m'], l=r1(seg.sum()),
                                 g=r1(100 * float(np.percentile(np.abs(np.diff(zz)) / np.maximum(seg, .5), 95))),
                                 p=[r2(v) for q in c for v in q], z=[r2(v) for v in zz]))
D['fields'] = [dict(k=a['kind'], q=a['quad_id'], s=a['slope_pct'], m=a['area_m2'], r=poly(g, .4)) for a, g in plan('fields')]
D['walls'] = [dict(k=a['kind'], s=a['status'][0], h=a['height_m'], p=path(g, .12)) for a, g in plan('walls')]
D['water'] = [dict(k='pool', r=ring(g, .1), z=r2(z)) for g, z in pools] + [dict(k=a['kind'], r=ring(g, .1)) for a, g in plan('water') if a['kind'] != 'pool']
D['dams'] = dams
D['streams'] = [[r2(v) for k in sorted({*range(0, len(c), 2), len(c) - 1}) for v in (c[k][0], c[k][1], bed[k])] for l, c, bed in streams]
trees = {}
rooms = [(g, dict(lodge=7.5, commons=5).get(a['kind'])) for a, g in plan('places') if a['kind'] in ('lodge', 'commons')]
for a, g in plan('planting'):
    if deck_at(g) is not None or any(l.distance(g) < w + 2 for l, _, w in deck_lines):
        continue                                             # no tree grows through a deck
    if any(q.distance(g) < r for q, r in rooms):
        continue
    trees.setdefault(a['species'], []).extend((r1(g.x), r1(g.y), r1(a['height_m'])))
D['trees'] = trees


def level(p):
    for s in slabs:
        if s['r'].contains(p):
            return s['z']
    z = deck_at(p)
    if z is not None:
        return z
    return float(sample(H, p.x, p.y))


D['places'] = [dict(i=a['place_id'], k=a['kind'], n=a['name'], ar=a['name_ar'], a=a['angle_deg'], note=a['note'] or '', x=r2(g.x), y=r2(g.y), z=r2(level(g) if a['kind'] != 'footbridge' else float(sample(H, g.x, g.y)))) for a, g in plan('places')]
for q in D['places']:                                             # a footbridge always spans the stream, also where the path follows it
    if q['k'] == 'footbridge':
        l = min((s[0] for s in streams), key=lambda l: l.distance(Point(q['x'], q['y'])))
        d = l.project(Point(q['x'], q['y']))
        u, v, m = l.interpolate(max(0, d - 4)), l.interpolate(d + 4), l.interpolate(d)
        along = math.degrees(math.atan2(v.y - u.y, v.x - u.x))
        if abs(math.sin(math.radians(q['a'] - along))) < .75:
            q.update(a=round(along + 90, 1), x=r2(m.x), y=r2(m.y))
D['furniture'] = [dict(k=a['kind'], a=a['angle_deg'], x=r2(g.x), y=r2(g.y), z=r2(level(g))) for a, g in plan('furniture')]

# the walk: on the plan's own streets and paths, from place to place
net = nx.Graph()
pace = dict(walk=1, stair=1, trail=1, steps=1, main=1.3, local=1.3, existing=1.6, farm=1.2)
noded = []
allw = unary_union([g for a, g in streets])
kinds = [(g, a['street_type']) for a, g in streets]
for l in parts(allw, 'LineString'):
    mid = l.interpolate(.5, normalized=True)
    k = min(kinds, key=lambda r: r[0].distance(mid))[1]
    a, b = (tuple(round(v, 1) for v in l.coords[i]) for i in (0, -1))
    net.add_edge(a, b, w=l.length * pace[k], g=l)
for a in list(net):                                             # close gaps narrower than a street
    for b in list(net):
        if a < b and not net.has_edge(a, b) and math.dist(a, b) < 9:
            net.add_edge(a, b, w=3 * math.dist(a, b) + 1, g=LineString([a, b]))
WALK = ['Souq square', 'Fuheis festival theatre', 'Hosh 01', (1250, 639), 'Hill square', (957, 370)]
spot = lambda w: w if isinstance(w, tuple) else next((q['x'], q['y']) for q in D['places'] if q['n'].startswith(w))
main_part = max(nx.connected_components(net), key=len)
stops = [min(main_part, key=lambda n: math.dist(n, spot(w))) for w in WALK]
way, at = [], []
for a, b in zip(stops, stops[1:]):
    at.append(len(way))
    route = nx.shortest_path(net, a, b, weight='w')
    for u, v in zip(route, route[1:]):
        c = list(net[u][v]['g'].coords)
        c = c if math.dist(c[0], u) < math.dist(c[-1], u) else c[::-1]
        way += c if not way else c[1:]
D['route'] = dict(p=path(LineString(way), .3), l=round(LineString(way).length))

mesh = os.path.join(PLAN, 'Retopology_Mesh.gpkg')
D['mesh'] = [dict(c=int(a['level'] == 'cage'), p=path(g, .2)) for a, g in rows(mesh, 'edges') if g.intersects(site.buffer(5))]

# what is already there: real roofs inside the zones, OpenStreetMap outlines in the town, none of them on a road
osm_ways = [(a['highway'], g) for a, g in rows(base('01_base_data/fuheis_osm.gpkg'), 'osm_roads')]
tarmac = unary_union([g.buffer(3.4) for k, g in osm_ways if k not in ('track', 'path', 'footway', 'steps')]
                     + [g.buffer(a['carriageway_m'] / 2 + .6) for a, g in streets if a['carriageway_m']])
known = [(g, None) for a, g in plan('existing_buildings')]
seen = unary_union([g for g, _ in known] + [g for a, g in plan('added_from_imagery') if a['what'] == 'existing building'])
for a, g in rows(base('01_base_data/fuheis_osm.gpkg'), 'osm_buildings'):
    if g.within(frame) and g.area > 25:
        known += [(p, a['levels']) for p in parts(shapely.make_valid(g)) if not p.intersects(seen)]
ours = unary_union([g for a, g in buildings])
D['context'] = []
for p, lv in known:
    q = max(parts(p.difference(tarmac)), key=lambda g: g.area, default=None) if p.intersects(tarmac) else p
    if q is None or q.area < .45 * p.area or q.area < 25 or q.intersects(ours):
        continue
    try:
        n = int(float(lv))
    except (TypeError, ValueError):
        n = 0
    D['context'].append(dict(r=ring(shapely.geometry.polygon.orient(q, 1), .4), n=n, near=int(q.distance(site) < 120)))
D['roads'] = []
for k, g in osm_ways:
    out = g.intersection(frame).difference(site.buffer(1))
    w = 2 if k in ('track', 'path', 'footway', 'steps') else 6
    D['roads'] += [dict(w=w, p=path(l, .5)) for l in parts(out, 'LineString') if l.length > 5]

# low shrubs on the open slopes around the three zones, drawn only to give the surroundings scale
rng = np.random.default_rng(5)
xy = np.c_[rng.uniform(EXT[0] + 15, EXT[2] - 15, 26000), rng.uniform(EXT[1] + 15, EXT[3] - 15, 26000)]
off = unary_union([site.buffer(6), zone3.buffer(6)] + [Polygon(np.reshape(f['r'], (-1, 2))).buffer(5) for f in D['context']]
                  + [LineString(np.reshape(r['p'], (-1, 2))).buffer(r['w'] / 2 + 3) for r in D['roads']] + [l.buffer(4) for l, _, _ in streams])
shapely.prepare(off)
xy = xy[~shapely.contains_xy(off, xy[:, 0], xy[:, 1])]
patch = np.sin(xy[:, 0] * .013 + 1.4 * np.sin(xy[:, 1] * .009)) + np.sin(xy[:, 1] * .017 + 1.1 * np.sin(xy[:, 0] * .011))
damp = np.exp(-(shapely.distance(wet_lines, shapely.points(xy)) / 45) ** 2)
xy = xy[rng.random(len(xy)) < np.clip(.05 + .11 * patch + .32 * damp, .012, .5)]
D['scrub'] = [v for x, y in xy for v in (r1(x), r1(y), r1(rng.uniform(1.3, 3.4)))]
print('shrubs outside', len(xy))

# Zone 03 as its authors drew it: their data, read from their page, and their own building rules (see zone3.js)
T3 = Z3['terrain']
flat3 = lambda pts: [[r1(p[0]), 0, r1(p[2])] for p in pts]
D['z3'] = dict(
    ox=Z3X, oy=Z3Y, nx=T3['nx'], ny=T3['ny'], x0=T3['x0'], x1=T3['x1'], z0=T3['z0'], z1=T3['z1'], oz=T3['oz'],
    lc=base64.b64encode(bytes(T3['lc'])).decode(), slp=base64.b64encode(bytes(min(255, int(v)) for v in T3['slp'])).decode(),
    bnd=[v for p in Z3['bnd'] for v in (r1(p[0] + Z3X), r1(-p[2] + Z3Y))],
    wadis=[flat3(w) for w in Z3['wadis']], trails=[{**t, 'pts': flat3(t['pts'])} for t in Z3['trails']],
    kiosks=Z3['kiosks'], lounges=[{k: v for k, v in l.items() if k != 'pts'} for l in Z3['lounges']],
    facs=[{k: v for k, v in f.items() if k != 'pts'} for f in Z3['facs']],
    walls=[dict(h=w['h'], pts=flat3(w['pts'])) for w in Z3['walls']], trees=flat3(Z3['trees']), stations=Z3['stations'])
i3, j3 = z3page.index('// Shared PBR Architectural Materials'), z3page.index('// 4. MASTER PROCEDURAL REGENERATION LOOP')
z3code = z3page[i3:z3page.rindex('\n', 0, z3page.rindex('// ----', 0, j3))]
for old, new in (('const all = [...pines, ...olives, ...oaks, ...cypresses];', 'return PLANT(pines, olives, oaks, cypresses);'),):
    assert z3code.count(old) == 1, old
    z3code = z3code.replace(old, new)

stat = lambda f: round(sum(f))
D['stats'] = dict(
    site=r1(site.area / 1e4), houses=sum(a['land_use'] != 'public_facility' for a, g in buildings), all=len(buildings),
    grove=sum(a['land_use'] == 'grove_house' for a, g in buildings), cabins=sum(a['land_use'] == 'forest_cabin' for a, g in buildings), plots=len(plots), courts=len(courts),
    mixed=sum(a['land_use'] == 'mixed_use' for a, g in buildings),
    tiers={t: sum(a['tier_code'] == t for a, g in buildings) for t in ('H1', 'H2', 'H3', 'H4')},
    kept=len(trees.get('olive_kept', [])) // 3 + len(trees.get('wadi_tree', [])) // 3, trees=sum(len(v) for v in trees.values()) // 3,
    walks=stat(a['length_m'] for a, g in streets if a['street_type'] in ('trail', 'steps')),
    stairs=stat(a['length_m'] for a, g in streets if a['street_type'] == 'stair'),
    newcar=stat(a['length_m'] for a, g in streets if a['street_type'] in ('main', 'local')),
    bunds=sum(w['k'] == 'bund' for w in D['walls']), dams=sum(w['k'] == 'check_dam' for w in D['walls']),
    repaired=stat(g.length for a, g in plan('walls') if a['status'] == 'repaired'),
    terraces=stat(g.length for a, g in plan('walls') if a['kind'] == 'terrace' and a['status'] == 'new'),
    oakha=r1(sum(g.area for a, g in plan('fields') if a['kind'] == 'oak_slope') / 1e4),
    groveha=r1(sum(g.area for a, g in plan('fields') if a['kind'] == 'olive_kept') / 1e4))

read = lambda f: open(os.path.join(HERE, 'src', f), encoding='utf-8').read()
html = read('index.html')
code = '\n'.join(read(f) for f in ('ground.js', 'build.js', 'landscape.js', 'kit.js', 'streets.js', 'promenade.js', 'details.js', 'zone3.js', 'app.js')).replace('/*ZONE3_RULES*/', z3code.replace('</script', '<\\/script'))
for mark, text in (('/*CSS*/', read('style.css')), ('/*DATA*/', json.dumps(D, ensure_ascii=False, separators=(',', ':'))),
                   ('/*THREE*/', read('three.bundle.js').replace('</script', '<\\/script')), ('/*APP*/', code)):
    html = html.replace(mark, text)
open(OUT, 'w', encoding='utf-8', newline='\n').write(html)
print('wrote', OUT, f'{os.path.getsize(OUT) / 1e6:.2f} MB')
print({k: len(v) for k, v in D.items() if isinstance(v, list)})
print('largest cut', r1((H0 - H).max()), 'largest fill', r1((H - H0).max()), '| stats', D['stats'])
