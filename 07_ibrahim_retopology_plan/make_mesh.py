"""Writes Retopology_Mesh.gpkg from the subdivided "Retopology" object in Fuheis OSM.blend.

Two steps, because Blender's Python has no GDAL:
  blender -b "Fuheis OSM.blend" -P make_mesh.py -- mesh.json      (reads the mesh with its modifiers)
  python-qgis-ltr.bat make_mesh.py mesh.json                      (writes the GeoPackage)

One subdivision level turns every cage face into four quads. The layers keep that hierarchy:
  cage_blocks   the faces modelled by hand, each split into 4 quads        -> city blocks
  quads         the subdivided faces                                       -> house groups, fields
  edges         level "cage" (on a modelled edge) or "inner" (added by the subdivision)
  vertices      kind corner / edge / centre
"""
import json
import os
import sys

try:
    import bpy
except ImportError:
    bpy = None

if bpy:
    ob = bpy.data.objects['Retopology']
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    sc = bpy.context.scene
    json.dump(dict(base=[len(ob.data.vertices), len(ob.data.edges), len(ob.data.polygons)],
                   origin=[sc['crs x'], sc['crs y']],
                   v=[list((ob.matrix_world @ v.co)[:]) for v in ev.vertices],
                   e=[list(e.vertices) for e in ev.edges], f=[list(p.vertices) for p in ev.polygons]),
              open(sys.argv[-1], 'w'))
    raise SystemExit

import collections

import numpy as np
import shapely
from osgeo import ogr, osr
from shapely.geometry import LineString, Point, Polygon

ogr.UseExceptions()
osr.UseExceptions()
OUT = os.environ.get('RETOPO_MESH', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'Retopology_Mesh.gpkg'))
M = json.load(open(sys.argv[1]))
nv, ne, nf = M['base']
assert len(M['v']) == nv + ne + nf and len(M['f']) == 4 * nf, 'expected one subdivision level on an all-quad cage'

src, dst = osr.SpatialReference(), osr.SpatialReference()
src.ImportFromEPSG(3857)
dst.ImportFromEPSG(32636)
for s in (src, dst):
    s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
ct = osr.CoordinateTransformation(src, dst)
ox, oy = M['origin']
V = np.array(ct.TransformPoints([(x + ox, y + oy) for x, y, z in M['v']]))[:, :2]

# Blender lists the cage corners first, then the edge points, then the face points
kind = ['corner'] * nv + ['edge'] * ne + ['centre'] * nf
faces_of_edge = collections.defaultdict(list)
for k, f in enumerate(M['f']):
    assert sorted(kind[i] for i in f) == ['centre', 'corner', 'edge', 'edge']
    for a, b in zip(f, f[1:] + f[:1]):
        faces_of_edge[frozenset((a, b))].append(k)
around = collections.defaultdict(list)
for a, b in M['e']:
    around[a].append(b)
    around[b].append(a)


def angles(f):
    P = V[f]
    u, w = np.roll(P, -1, 0) - P, np.roll(P, 1, 0) - P
    return np.degrees(np.arccos(np.clip((u * w).sum(1) / np.linalg.norm(u, axis=1) / np.linalg.norm(w, axis=1), -1, 1)))


def report(label):
    A = np.array([angles(f) for f in M['f']])
    print(label, 'quads with a corner under 50 or over 130 degrees:', int(((A < 50) | (A > 130)).any(1).sum()),
          '| sharpest', round(A.min()), 'widest', round(A.max()))
    return A


# The subdivision pinched the joints in the south-east wedge, between the three real street
# junctions, and pulled the south-east corner off the site edge. Mesh point -> where it belongs
# (m east of 760000, north of 3545000): on the junctions, along the streets, on the site edge.
JOINTS = {
    # west street of the wedge, from the north junction down to the fork
    (1633, 572): (1640, 575), (1611, 523): (1609, 523), (1595, 482): (1589, 479), (1580, 436): (1573, 434), (1566, 386): (1564, 388),
    # north-east street down to the lower junction
    (1669, 533): (1668, 541), (1713, 499): (1698, 506), (1723, 468): (1726, 471), (1738, 438): (1753, 436), (1730, 527): (1729, 533),
    # south side: along the fork street, then across to the loop road
    (1592, 372): (1593, 367), (1617, 372): (1622, 347), (1638, 400): (1646, 383), (1660, 423): (1670, 419),
    (1687, 415): (1696, 399), (1715, 401): (1721, 382), (1735, 411): (1734, 411),
    # inside the wedge
    (1644, 502): (1648, 498), (1626, 464): (1630, 450), (1676, 472): (1685, 462), (1608, 420): (1611, 409), (1705, 442): (1711, 435),
    # the two mesh columns west of it, straightened
    (1571, 533): (1569, 530), (1561, 490): (1559, 486), (1552, 443): (1553, 441), (1544, 392): (1550, 392),
    (1523, 492): (1529, 491), (1520, 444): (1532, 445), (1529, 381): (1536, 397),
    # south-east edge and corner, back on the site boundary
    (1521, 348): (1543, 349), (1518, 305): (1543, 306), (1516, 266): (1540, 267), (1515, 232): (1538, 235), (1514, 203): (1535, 204),
    (1513, 176): (1532, 176), (1508, 154): (1530, 149), (1494, 140): (1528, 121), (1460, 139): (1472, 127), (1463, 158): (1473, 153),
}


# The old dirt track from the market ridge to the hill crossed the quads diagonally. The street that
# replaces it is an edge loop: this mesh line is laid where a car can climb, down from the ridge, over
# the head of the wadi and on to the contour of the hill. The lines beside it ease out of its way.
CLIMB = {
    (1138, 803): (1154, 803), (1151, 769): (1170, 782), (1163, 733): (1198, 741), (1173, 699): (1222, 701),
    (1181, 668): (1242, 669), (1188, 637): (1250, 639), (1194, 605): (1232, 604), (1198, 570): (1214, 569),
    (1200, 531): (1205, 531),
}
EASE = (.62, .30, .10)


def set_climb():
    origin = np.array([760000.0, 3545000.0])
    hits = {k: int(np.argmin(np.linalg.norm(V - origin - k, axis=1))) for k in CLIMB}
    if not all(np.linalg.norm(V[p] - origin - k) < 4 for k, p in hits.items()):
        print('the cage changed between the haras, CLIMB was not applied')
        return
    on_line, move = set(hits.values()), {p: origin + CLIMB[k] - V[p] for k, p in hits.items()}
    for p in list(on_line):
        for q in around[p]:
            a, b, shift = p, q, move[p]
            if q in on_line or len(faces_of_edge[frozenset((p, q))]) < 2:
                continue
            if any(onward(c, p) == q for c in on_line if c in around[p]):      # the line itself, carried on
                continue
            for w in EASE:
                move[b] = move.get(b, 0) + w * shift
                a, b = b, onward(a, b)
                if b is None:
                    break
    for p, d in move.items():
        V[p] += d


def set_joints():
    report('before')
    origin = np.array([760000.0, 3545000.0])
    hits = {k: int(np.argmin(np.linalg.norm(V - origin - k, axis=1))) for k in JOINTS}
    if all(np.linalg.norm(V[p] - origin - k) < 4 for k, p in hits.items()) and len(set(hits.values())) == len(hits):
        for k, p in hits.items():
            V[p] = origin + JOINTS[k]
    else:
        print('the cage changed near the south-east wedge, JOINTS was not applied')
    # corners of the border, rounded off by the subdivision: square them up
    for f in M['f']:
        for t, p in enumerate(f):
            a, b, c = V[f[t - 1]], V[f[(t + 1) % 4]], V[f[(t + 2) % 4]]
            if len(around[p]) == 2 and angles(f)[t] > 118:
                V[p] = .3 * V[p] + .7 * (a + b - c)
    report('after ')


def onward(a, b):
    """The edge that carries straight on from a through b, if b is a regular mesh point."""
    if len(around[b]) != 4:
        return None
    mine = set(faces_of_edge[frozenset((a, b))])
    far = [c for c in around[b] if c != a and not mine & set(faces_of_edge[frozenset((b, c))])]
    return far[0] if len(far) == 1 else None


set_climb()
set_joints()


def rim_onward(a, b):
    rim = [c for c in around[b] if c != a and len(faces_of_edge[frozenset((b, c))]) == 1]
    if len(rim) != 1 or len(faces_of_edge[frozenset((a, b))]) != 1:
        return None
    u, w = V[b] - V[a], V[rim[0]] - V[b]
    return rim[0] if np.dot(u, w) > .5 * np.linalg.norm(u) * np.linalg.norm(w) else None


def curve(a, b, n=5):
    """Smooth line from a to b, bending with the mesh flow on both sides."""
    p0, p3 = onward(b, a) or rim_onward(b, a), onward(a, b) or rim_onward(a, b)
    A, B = V[a], V[b]
    L = np.linalg.norm(B - A)
    ta = (B - V[p0]) if p0 is not None else (B - A)
    tb = (V[p3] - A) if p3 is not None else (B - A)
    ta, tb = ta / np.linalg.norm(ta) * L, tb / np.linalg.norm(tb) * L
    t = np.linspace(0, 1, n)[:, None]
    return ((2 * t**3 - 3 * t**2 + 1) * A + (t**3 - 2 * t**2 + t) * ta + (-2 * t**3 + 3 * t**2) * B + (t**3 - t**2) * tb)


line = {}
for a, b in M['e']:
    c = curve(a, b)
    line[a, b], line[b, a] = c, c[::-1]

quads, blocks = [], collections.defaultdict(list)
for k, f in enumerate(M['f']):
    i = next(j for j, p in enumerate(f) if kind[p] == 'corner')
    f = f[i:] + f[:i]                                     # corner, edge, centre, edge
    ring = np.concatenate([line[a, b][:-1] for a, b in zip(f, f[1:] + f[:1])])
    block = f[2] - nv - ne + 1
    g = Polygon(ring)
    quads.append((g, dict(quad_id=f'Q-{k + 1:04d}', block_id=f'RB-{block:03d}', corner=f[0], edge_a=f[1],
                          centre=f[2], edge_b=f[3], area_m2=round(g.area))))
    blocks[block].append(g)

srs = dst
if os.path.exists(OUT):
    ds = ogr.GetDriverByName('GPKG').Open(OUT, 1)
    for old in [ds.GetLayer(k).GetName() for k in range(ds.GetLayerCount())]:
        ds.DeleteLayer(old)
else:
    ds = ogr.GetDriverByName('GPKG').CreateDataSource(OUT)


def write(name, gtype, records):
    layer = ds.CreateLayer(name, srs, gtype)
    for f, v in records[0][1].items():
        layer.CreateField(ogr.FieldDefn(f, ogr.OFTInteger if isinstance(v, int) else ogr.OFTString))
    layer.StartTransaction()
    for g, attrs in records:
        ft = ogr.Feature(layer.GetLayerDefn())
        for k, v in attrs.items():
            ft.SetField(k, v)
        ft.SetGeometry(ogr.CreateGeometryFromWkb(shapely.to_wkb(g)))
        layer.CreateFeature(ft)
    layer.CommitTransaction()


whole = [(shapely.unary_union([q.buffer(.01) for q in qs]).buffer(-.01), dict(block_id=f'RB-{b:03d}')) for b, qs in sorted(blocks.items())]
write('cage_blocks', ogr.wkbPolygon, whole)
write('quads', ogr.wkbPolygon, quads)
write('edges', ogr.wkbLineString, [(LineString(line[a, b]), dict(edge_id=k + 1, a=a, b=b, level='cage' if 'corner' in (kind[a], kind[b]) else 'inner'))
                                   for k, (a, b) in enumerate(M['e'])])
write('vertices', ogr.wkbPoint, [(Point(p), dict(vertex_id=k, kind=kind[k])) for k, p in enumerate(V)])
ds = None
print('quads', len(quads), 'blocks', len(whole), 'median quad m2', int(np.median([a['area_m2'] for g, a in quads])),
      'invalid', sum(not g.is_valid for g, a in quads))
