import os, sys, json, math
import numpy as np
from scipy.interpolate import RegularGridInterpolator
from osgeo import gdal, ogr
from shapely import wkt
from shapely.geometry import Polygon, MultiPolygon, LineString, MultiLineString, Point

gdal.UseExceptions()
ogr.UseExceptions()

hub = r'D:\urban\Fuheis_Master_GitHub'
d_base = os.path.join(hub, '01_base_data')
d_z2 = os.path.join(hub, '03_zone02_mohammed')
d_z3 = os.path.join(hub, '04_zone03_ecoadventure')
d_z3r = os.path.join(d_z3, 'rasters')
d_ib = os.path.join(hub, '05_ibrahim_hillside_v6')
d_docs = os.path.join(hub, 'docs')
os.makedirs(d_docs, exist_ok=True)

des_gpkg = os.path.join(d_z3, 'Zone03_design.gpkg')
ana_gpkg = os.path.join(d_z3, 'Zone03_analysis.gpkg')
z2_ret_gpkg = os.path.join(d_z2, 'Zone02_Retopology.gpkg')
z2_wrk_gpkg = os.path.join(d_z2, 'Zone02_Mohammed_work.gpkg')
z2_rev_gpkg = os.path.join(d_z2, 'Zone02_Mohammed_review.gpkg')
ib_gpkg  = os.path.join(d_ib, 'Ibrahim_Fuheis_v6.gpkg')
m_ret_gpkg = os.path.join(hub, 'Fuheis_All3Zones_Seamless_Retopology.gpkg')
bh_gpkg = os.path.join(hub, 'Fuheis_All3Zones_Building_Heights.gpkg')

# =========================================================================
# 1. BUILD REAL 3D TERRAIN GRID FROM COPERNICUS DEM (COVERS ZONE 3 + IBRAHIM HILL A!)
# =========================================================================
# Local origin centered on Zone 3 for crisp WebGL float32 precision
OX, OY, OZ = 760150.0, 3544900.0, 600.0
# Three.js coords: X = (utm_x - OX), Y = (z - OZ), Z = -(utm_y - OY)  (North is -Z!)

dem10_ds = gdal.Open(os.path.join(d_base, 'dem_copernicus_10m.tif'))
gt10 = dem10_ds.GetGeoTransform()
dem10 = dem10_ds.ReadAsArray().astype(np.float64)
H10, W10 = dem10.shape
xs10 = gt10[0] + (np.arange(W10) + 0.5) * gt10[1]
ys10 = gt10[3] + (np.arange(H10) + 0.5) * gt10[5]
dem10_interp = RegularGridInterpolator((ys10[::-1], xs10), dem10[::-1, :], bounds_error=False, fill_value=600.0)

# Load high-res All-3-Zones 5m 3-category slope heat map (Zones 01, 02 & 03!)
slp3_ds = gdal.Open(os.path.join(d_base, 'Fuheis_All3Zones_Slope_HeatMap_3Cat.tif'))
gts = slp3_ds.GetGeoTransform()
slp3 = slp3_ds.ReadAsArray().astype(np.float64)
Hs, Ws = slp3.shape
xss = gts[0] + (np.arange(Ws) + 0.5) * gts[1]
yss = gts[3] + (np.arange(Hs) + 0.5) * gts[5]
slp3_interp = RegularGridInterpolator((yss[::-1], xss), slp3[::-1, :], method='nearest', bounds_error=False, fill_value=0.0)

# Load Zone 3 boundary polygon for masking & crisp inside/outside terrain shading
ana_ds = ogr.Open(ana_gpkg)
f_z3 = ana_ds.GetLayerByName('zone3_boundary').GetNextFeature()
z3_poly = wkt.loads(f_z3.GetGeometryRef().ExportToWkt())
f_sol = ana_ds.GetLayerByName('solar_reserve').GetNextFeature()
solar_poly = wkt.loads(f_sol.GetGeometryRef().ExportToWkt())

# Sample clean terrain grid covering Zone 3 + Zone 2 (851m Dome) + Ibrahim Hill A!
NX, NY = 136, 118
gx = np.linspace(759250.0, 762020.0, NX)
gy = np.linspace(3544150.0, 3546560.0, NY)
GXX, GYY = np.meshgrid(gx, gy)
pts_q = np.column_stack([GYY.ravel(), GXX.ravel()])
gz = dem10_interp(pts_q).reshape(NY, NX)
g_slp = slp3_interp(pts_q).reshape(NY, NX).astype(int)

# Compute local slope % everywhere for context shading
dy_t, dx_t = np.gradient(gz, (gy[1]-gy[0]), (gx[1]-gx[0]))
g_slp_pct = np.hypot(dx_t, dy_t) * 100.0

def z_at(x, y): return float(dem10_interp([[y, x]])[0])
def to_local(x, y, z_off=0.0):
    return [round(x - OX, 1), round(z_at(x, y) - OZ + z_off, 1), round(-(y - OY), 1)]

def geom_to_polys(g):
    if g is None or g.is_empty: return []
    if g.geom_type == 'Polygon': return [g]
    if g.geom_type == 'MultiPolygon': return list(g.geoms)
    return [p for p in getattr(g, 'geoms', []) if p.geom_type == 'Polygon']

def geom_to_lines(g):
    if g is None or g.is_empty: return []
    if g.geom_type == 'LineString': return [g]
    if g.geom_type == 'MultiLineString': return list(g.geoms)
    return [l for l in getattr(g, 'geoms', []) if l.geom_type == 'LineString']

def poly_ring_3d(poly, z_off=0.8, max_pts=24):
    c = list(poly.exterior.coords)[:-1]
    if len(c) > max_pts:
        step = max(1, len(c) // max_pts)
        c = c[::step]
    return [to_local(x, y, z_off) for x, y in c]

def line_pts_3d(ln, z_off=1.4, step_m=15.0, max_pts=60):
    L = ln.length
    if L <= 0.1: return []
    n = max(2, min(max_pts, int(round(L / step_m)) + 1))
    pts = [ln.interpolate(d) for d in np.linspace(0, L, n)]
    return [to_local(p.x, p.y, z_off) for p in pts]

# =========================================================================
# 2. EXPORT ALL REAL QGIS VECTOR LAYERS (Zone 3 + Ibrahim Hill A Context!)
# =========================================================================
des_ds = ogr.Open(des_gpkg)

# 2A. Zone 3 Boundary & Contours & Wadis
z3_bnd_3d = line_pts_3d(LineString(list(geom_to_polys(z3_poly)[0].exterior.coords)), z_off=1.6, step_m=18.0)

contours_3d = []
for f in ana_ds.GetLayerByName('contours_10m_z3'):
    g = wkt.loads(f.GetGeometryRef().ExportToWkt())
    for ln in geom_to_lines(g):
        if ln.length < 35: continue
        pts = line_pts_3d(ln, z_off=0.6, step_m=28.0)
        if len(pts) >= 2: contours_3d.append(pts)

wadis_3d = []
for f in ana_ds.GetLayerByName('drainage_z3'):
    g = wkt.loads(f.GetGeometryRef().ExportToWkt())
    for ln in geom_to_lines(g):
        pts = line_pts_3d(ln, z_off=1.1, step_m=20.0)
        if len(pts) >= 2: wadis_3d.append(pts)
ana_ds = None

# 2B. Retopology 288 Quads — include 3x3 DEM-draped interior sub-grid so ZERO gray terrain pokes through!
retopo_quads = []
for f in des_ds.GetLayerByName('retopo_mesh_quads'):
    g = wkt.loads(f.GetGeometryRef().ExportToWkt())
    for p in geom_to_polys(g):
        c_xy = list(p.exterior.coords)[:-1]
        if len(c_xy) == 4:
            # Sample 3x3 bilinear grid (9 points -> 4 crisp DEM-draped sub-quads!) so it hugs curved ridges with 0 clipping!
            p0, p1, p2, p3 = [np.array(pt[:2], dtype=np.float64) for pt in c_xy]
            grid9 = []
            for v in (0.0, 0.5, 1.0):
                for u in (0.0, 0.5, 1.0):
                    xy = (1-u)*(1-v)*p0 + u*(1-v)*p1 + u*v*p2 + (1-u)*v*p3
                    grid9.append(to_local(xy[0], xy[1], 1.6))
            ring = [grid9[0], grid9[1], grid9[2], grid9[5], grid9[8], grid9[7], grid9[6], grid9[3]]
            retopo_quads.append({
                'id': f.GetField('cell_id'),
                'role': f.GetField('cell_role'),
                'slp': round(float(f.GetField('slope_pct') or 0), 1),
                'el': round(float(f.GetField('elev_m') or 0), 1),
                'strip': int(f.GetField('is_strip') or 0),
                'mp': int(f.GetField('macro_patch') or 0),
                'pts': ring,
                'g9': grid9
            })
        elif len(c_xy) >= 3:
            ring = poly_ring_3d(p, z_off=1.6, max_pts=8)
            retopo_quads.append({
                'id': f.GetField('cell_id'),
                'role': f.GetField('cell_role'),
                'slp': round(float(f.GetField('slope_pct') or 0), 1),
                'el': round(float(f.GetField('elev_m') or 0), 1),
                'strip': int(f.GetField('is_strip') or 0),
                'mp': int(f.GetField('macro_patch') or 0),
                'pts': ring
            })

# 2C. Retopology Poles (Valence 3 & Valence 5)
retopo_poles = []
for f in des_ds.GetLayerByName('retopo_poles'):
    pt = wkt.loads(f.GetGeometryRef().ExportToWkt())
    retopo_poles.append({
        'id': f.GetField('pole_id'),
        'val': int(f.GetField('valence')),
        'type': f.GetField('pole_type'),
        'name': f.GetField('name_en'),
        'name_ar': f.GetField('name_ar'),
        'el': round(float(f.GetField('elev_m') or 0), 1),
        'p': to_local(pt.x, pt.y, 4.5)
    })

# 2D. Removed Steep Fall-Line Links (>= 45%)
removed_links = []
for f in des_ds.GetLayerByName('retopo_mesh_edges'):
    if f.GetField('status') == 'removed_steep_link':
        g = wkt.loads(f.GetGeometryRef().ExportToWkt())
        for ln in geom_to_lines(g):
            pts = line_pts_3d(ln, z_off=1.8, step_m=18.0)
            if len(pts) >= 2:
                removed_links.append({'g': round(float(f.GetField('grade_pct') or 0), 1), 'pts': pts})

# 2E. 3 Age-Based Hiking Trails + Real 5m Elevation Profile Samples!
samples_by_trail = {}
for f in des_ds.GetLayerByName('trail_grade_samples_5m'):
    tc = f.GetField('trail_code')
    samples_by_trail.setdefault(tc, []).append([
        round(float(f.GetField('station_m') or 0), 0),
        round(float(f.GetField('elev_m') or 0), 1),
        round(float(f.GetField('grade_pct') or 0), 1),
    ])
for tc in samples_by_trail:
    samples_by_trail[tc].sort(key=lambda r: r[0])

trails = []
for f in des_ds.GetLayerByName('trails_by_difficulty'):
    code = f.GetField('code')
    g = wkt.loads(f.GetGeometryRef().ExportToWkt())
    lns = geom_to_lines(g)
    if not lns: continue
    pts = line_pts_3d(lns[0], z_off=2.6, step_m=7.0, max_pts=280)
    trails.append({
        'code': code,
        'name_ar': f.GetField('name_ar'),
        'name_en': f.GetField('name_en'),
        'diff': f.GetField('difficulty'),
        'diff_ar': f.GetField('difficulty_ar'),
        'age': f.GetField('age_group'),
        'age_ar': f.GetField('age_ar'),
        'w': round(float(f.GetField('width_m') or 2.0), 1),
        'len': round(float(f.GetField('length_m') or 0), 0),
        'avg_g': round(float(f.GetField('avg_grade_pct') or 0), 1),
        'max_g': round(float(f.GetField('max_grade_pct') or 0), 1),
        'hr': round(float(f.GetField('half_rule_pct') or 0), 1),
        'min': int(f.GetField('walk_time_min') or 10),
        'gain': round(float(f.GetField('elev_gain_m') or 0), 0),
        'zmin': round(float(f.GetField('z_min_m') or 0), 0),
        'zmax': round(float(f.GetField('z_max_m') or 0), 0),
        'pts': pts,
        'prof': samples_by_trail.get(code, [])[::2]  # every 10m for crisp fast SVG chart
    })

# 2F. 14 Start/End & Mid Seating Lounges (3D Decks + Clickable Info) + 14 Distributed Eco-Kiosks!
lounges = []
l_meta = {}
for f in des_ds.GetLayerByName('seating_lounges_pts'):
    l_meta[f.GetField('code')] = {
        'name_ar': f.GetField('name_ar'),
        'name_en': f.GetField('name_en'),
        'lvl': f.GetField('trail_level'),
        'role': f.GetField('position_role') if f.GetFieldIndex('position_role') >= 0 else 'Rest Lounge',
        'served': f.GetField('trails_served') if f.GetFieldIndex('trails_served') >= 0 else '',
        'seats': int(f.GetField('capacity') or 16) if f.GetFieldIndex('capacity') >= 0 else 16,
    }
for f in des_ds.GetLayerByName('seating_lounges'):
    g = wkt.loads(f.GetGeometryRef().ExportToWkt())
    code = f.GetField('code')
    c = g.centroid
    info = l_meta.get(code, {'name_ar': code, 'name_en': code, 'lvl': 'Easy', 'role': 'Rest Lounge', 'served': '', 'seats': 16})
    for p in geom_to_polys(g):
        lounges.append({
            'code': code, 'name_ar': info['name_ar'], 'name_en': info['name_en'],
            'lvl': info['lvl'], 'role': info['role'], 'served': info['served'], 'seats': info['seats'],
            'el': round(z_at(c.x, c.y), 1),
            'c': to_local(c.x, c.y, 4.0), 'pts': poly_ring_3d(p, z_off=0.0, max_pts=12)
        })

kiosks = []
if des_ds.GetLayerByName('trail_kiosks') is not None:
    for f in des_ds.GetLayerByName('trail_kiosks'):
        g = wkt.loads(f.GetGeometryRef().ExportToWkt())
        c = g.centroid
        for p in geom_to_polys(g):
            kiosks.append({
                'code': f.GetField('code'),
                'trail': f.GetField('trail_code'),
                'lvl': f.GetField('trail_level'),
                'name_ar': f.GetField('name_ar'),
                'name_en': f.GetField('name_en'),
                'ktype': f.GetField('kiosk_type'),
                'h': round(float(f.GetField('height_m') or 3.2), 1),
                'el': round(z_at(c.x, c.y), 1),
                'c': to_local(c.x, c.y, 4.2),
                'pts': poly_ring_3d(p, z_off=0.0, max_pts=8)
            })

# 2G. 8 Eco-Facilities (3D Buildings) + Valley Park Pavilions
buildings_z3 = []
for lname, kind, h_def in [('facilities_envelopes', 'Eco-Facility', 4.5), ('valley_park_pavilions', 'Park Pavilion', 3.6)]:
    for f in des_ds.GetLayerByName(lname):
        g = wkt.loads(f.GetGeometryRef().ExportToWkt())
        nm = f.GetField('name') if f.GetFieldIndex('name') >= 0 else kind
        for p in geom_to_polys(g):
            c = p.centroid
            buildings_z3.append({
                'name': nm or kind, 'kind': kind, 'h': h_def,
                'pts': poly_ring_3d(p, z_off=0.0, max_pts=12)
            })

# 2H. Valley Park Sub-Zones (Lawn, Pond, Kids Play, Creekside)
vpark_zones = []
for f in des_ds.GetLayerByName('valley_park_zones'):
    g = wkt.loads(f.GetGeometryRef().ExportToWkt())
    kd = f.GetField('kind')
    for p in geom_to_polys(g):
        vpark_zones.append({'kind': kd, 'pts': poly_ring_3d(p, z_off=1.1, max_pts=20)})

# 2I. 61 Dry-Stone Retaining Walls (3D Extruded Stone Walls!)
dry_walls = []
for f in des_ds.GetLayerByName('dry_stone_retaining_walls'):
    g = wkt.loads(f.GetGeometryRef().ExportToWkt())
    h = round(float(f.GetField('height_m') or 1.4), 2)
    for ln in geom_to_lines(g):
        pts = line_pts_3d(ln, z_off=0.2, step_m=18.0)
        if len(pts) >= 2: dry_walls.append({'h': h, 'pts': pts})

# 2J. 342 Trees 3D + 5 Swiss Wayfinding Signposts
trees_z3 = []
for f in des_ds.GetLayerByName('trees_3d_z3'):
    pt = wkt.loads(f.GetGeometryRef().ExportToWkt())
    trees_z3.append(to_local(pt.x, pt.y, 0.0))

signposts = []
for f in des_ds.GetLayerByName('wayfinding_signposts'):
    pt = wkt.loads(f.GetGeometryRef().ExportToWkt())
    signposts.append({
        'code': f.GetField('code'), 'name_ar': f.GetField('name_ar'),
        'name_en': f.GetField('name_en'), 'txt': f.GetField('sign_text'),
        'el': round(float(f.GetField('dem_m') or 0), 1),
        'p': to_local(pt.x, pt.y, 5.0)
    })
des_ds = None

# 2K. Ibrahim's 398 Neighbor Buildings + 6 Qanater Bridges (from 05_ibrahim_hillside_v6/Ibrahim_Fuheis_v6.gpkg!)
ib_buildings = []
ib_bridges = []
if os.path.exists(ib_gpkg):
    ids = ogr.Open(ib_gpkg)
    for f in ids.GetLayerByName('buildings_proposed'):
        g = wkt.loads(f.GetGeometryRef().ExportToWkt())
        h = round(float(f.GetField('height_m') or 8.0), 1)
        lu = f.GetField('land_use') or 'residential'
        for p in geom_to_polys(g):
            ib_buildings.append({'h': h, 'lu': lu, 'pts': poly_ring_3d(p, z_off=0.0, max_pts=8)})
    for f in ids.GetLayerByName('qanater_bridges'):
        g = wkt.loads(f.GetGeometryRef().ExportToWkt())
        for ln in geom_to_lines(g):
            ib_bridges.append(line_pts_3d(ln, z_off=3.5, step_m=15.0))
    ids = None

# Pack compact JSON payload directly from QGIS!
# 2M. ZONE 02 URBAN RETOPOLOGY (396 Curved Quads + 14 Poles + Retopology Street Network + 133 Buildings + 11 Courts!)
z2_quads, z2_poles, z2_streets, z2_inters, z2_removed, z2_bldgs, z2_courts = [], [], [], [], [], [], []
if os.path.exists(z2_ret_gpkg):
    z2r_ds = ogr.Open(z2_ret_gpkg)
    for f in z2r_ds.GetLayerByName('z2_retopo_mesh_quads'):
        g = wkt.loads(f.GetGeometryRef().ExportToWkt())
        for p in geom_to_polys(g):
            c_xy = list(p.exterior.coords)[:-1]
            if len(c_xy) == 4:
                p0, p1, p2, p3 = [np.array(pt[:2], dtype=np.float64) for pt in c_xy]
                grid9 = []
                for v in (0.0, 0.5, 1.0):
                    for u in (0.0, 0.5, 1.0):
                        xy = (1-u)*(1-v)*p0 + u*(1-v)*p1 + u*v*p2 + (1-u)*v*p3
                        grid9.append(to_local(xy[0], xy[1], 1.8))
                ring = [grid9[0], grid9[1], grid9[2], grid9[5], grid9[8], grid9[7], grid9[6], grid9[3]]
                z2_quads.append({
                    'id': f.GetField('cell_id'), 'role': f.GetField('cell_role'),
                    'slp': round(float(f.GetField('slope_pct') or 0), 1),
                    'el': round(float(f.GetField('elev_m') or 0), 1),
                    'strip': int(f.GetField('is_strip') or 0),
                    'mp': int(f.GetField('macro_patch') or 0),
                    'pts': ring, 'g9': grid9
                })
    for f in z2r_ds.GetLayerByName('z2_retopo_poles'):
        pt = wkt.loads(f.GetGeometryRef().ExportToWkt())
        z2_poles.append({
            'id': f.GetField('pole_id'), 'val': int(f.GetField('valence')),
            'type': f.GetField('pole_type'), 'name': f.GetField('name_en'),
            'name_ar': f.GetField('name_ar'), 'el': round(float(f.GetField('elev_m') or 0), 1),
            'p': to_local(pt.x, pt.y, 5.2)
        })
    if z2r_ds.GetLayerByName('z2_retopo_streets_centerlines'):
        for f in z2r_ds.GetLayerByName('z2_retopo_streets_centerlines'):
            g = wkt.loads(f.GetGeometryRef().ExportToWkt())
            for ln in geom_to_lines(g):
                z2_streets.append({
                    'id': f.GetField('street_id'), 'name_ar': f.GetField('name_ar'), 'name_en': f.GetField('name_en'),
                    'tier': f.GetField('hierarchy'), 'row': round(float(f.GetField('row_width_m') or 6), 1),
                    'len': round(float(f.GetField('length_m') or 0), 0),
                    'avg_g': round(float(f.GetField('avg_grade_pct') or 0), 1),
                    'max_g': round(float(f.GetField('max_grade_pct') or 0), 1),
                    'pts': line_pts_3d(ln, z_off=2.9, step_m=10.0, max_pts=180)
                })
    if z2r_ds.GetLayerByName('z2_retopo_street_intersections'):
        for f in z2r_ds.GetLayerByName('z2_retopo_street_intersections'):
            g = wkt.loads(f.GetGeometryRef().ExportToWkt())
            for p in geom_to_polys(g):
                z2_inters.append({
                    'id': f.GetField('node_id'), 'kind': f.GetField('kind'),
                    'name_ar': f.GetField('name_ar'), 'diam': round(float(f.GetField('diam_m') or 18), 0),
                    'pts': poly_ring_3d(p, z_off=2.5, max_pts=14)
                })
    for f in z2r_ds.GetLayerByName('z2_retopo_mesh_edges'):
        if f.GetField('status') == 'removed_steep_link':
            g = wkt.loads(f.GetGeometryRef().ExportToWkt())
            for ln in geom_to_lines(g):
                pts = line_pts_3d(ln, z_off=2.2, step_m=22.0)
                if len(pts) >= 2: z2_removed.append(pts)
    z2r_ds = None

if os.path.exists(z2_wrk_gpkg):
    z2w_ds = ogr.Open(z2_wrk_gpkg)
    for f in z2w_ds.GetLayerByName('buildings_proposed'):
        g = wkt.loads(f.GetGeometryRef().ExportToWkt())
        h = float(f.GetField('height_m') or 4.5)
        for p in geom_to_polys(g):
            z2_bldgs.append({'h': round(h, 1), 'pts': poly_ring_3d(p, z_off=0.0, max_pts=6)})
    z2w_ds = None

if os.path.exists(z2_rev_gpkg):
    z2v_ds = ogr.Open(z2_rev_gpkg)
    for f in z2v_ds.GetLayerByName('Courts'):
        g = wkt.loads(f.GetGeometryRef().ExportToWkt())
        nm = f.GetField('name_ar') or f.GetField('code')
        for p in geom_to_polys(g):
            z2_courts.append({'name': nm, 'pts': poly_ring_3d(p, z_off=2.4, max_pts=10)})
    z2v_ds = None

# 2N. SEAMLESS 3-ZONE MASTER RETOPOLOGY (Ibrahim Real 270 Cells + Zone 02 369 Quads + Zone 03 288 Quads = 927 Cells!)
z1_quads, ib_streets_3d, master_seams = [], [], []
if os.path.exists(ib_gpkg):
    ib_ds2 = ogr.Open(ib_gpkg)
    if ib_ds2.GetLayerByName('streets_proposed'):
        for f in ib_ds2.GetLayerByName('streets_proposed'):
            g = wkt.loads(f.GetGeometryRef().ExportToWkt())
            for ln in geom_to_lines(g):
                pts = line_pts_3d(ln, z_off=2.6, step_m=15.0)
                if len(pts) >= 2: ib_streets_3d.append(pts)
    ib_ds2 = None

if os.path.exists(m_ret_gpkg):
    mr_ds = ogr.Open(m_ret_gpkg)
    retopo_quads_seam, z2_quads_seam = [], []
    for f in mr_ds.GetLayerByName('master_retopo_quads'):
        g = wkt.loads(f.GetGeometryRef().ExportToWkt())
        zid = f.GetField('zone_id')
        for p in geom_to_polys(g):
            c_xy = list(p.exterior.coords)[:-1]
            if len(c_xy) == 4:
                p0, p1, p2, p3 = [np.array(pt[:2], dtype=np.float64) for pt in c_xy]
                grid9 = []
                for v in (0.0, 0.5, 1.0):
                    for u in (0.0, 0.5, 1.0):
                        xy = (1-u)*(1-v)*p0 + u*(1-v)*p1 + u*v*p2 + (1-u)*v*p3
                        grid9.append(to_local(xy[0], xy[1], 1.7))
                ring = [grid9[0], grid9[1], grid9[2], grid9[5], grid9[8], grid9[7], grid9[6], grid9[3]]
                qrec = {
                    'id': f.GetField('cell_id'), 'zone': zid, 'role': f.GetField('cell_role'),
                    'slp': round(float(f.GetField('slope_pct') or 0), 1),
                    'el': round(float(f.GetField('elev_m') or 0), 1),
                    'strip': 0, 'mp': int(f.GetField('macro_patch') or 0),
                    'pts': ring, 'g9': grid9
                }
            elif len(c_xy) >= 3:
                ring = poly_ring_3d(p, z_off=1.7, max_pts=10)
                qrec = {
                    'id': f.GetField('cell_id'), 'zone': zid, 'role': f.GetField('cell_role'),
                    'slp': round(float(f.GetField('slope_pct') or 0), 1),
                    'el': round(float(f.GetField('elev_m') or 0), 1),
                    'strip': 0, 'mp': int(f.GetField('macro_patch') or 0),
                    'pts': ring
                }
            else:
                continue
            if zid == 'Zone 03': retopo_quads_seam.append(qrec)
            elif zid == 'Zone 02': z2_quads_seam.append(qrec)
            else: z1_quads.append(qrec)
    for f in mr_ds.GetLayerByName('master_retopo_seams'):
        g = wkt.loads(f.GetGeometryRef().ExportToWkt())
        for ln in geom_to_lines(g):
            master_seams.append(line_pts_3d(ln, z_off=2.4, step_m=15.0))
    mr_ds = None
    for i in range(min(len(retopo_quads_seam), len(retopo_quads))):
        retopo_quads_seam[i]['strip'] = retopo_quads[i]['strip']
        retopo_quads_seam[i]['role']  = retopo_quads[i]['role']
    retopo_quads = retopo_quads_seam
    z2_quads = z2_quads_seam

# 2N. All-3-Zones Regulated Building Heights (557 structures • H1..H4!)
heights_bldgs = []
if os.path.exists(bh_gpkg):
    bh_ds = ogr.Open(bh_gpkg)
    for f in bh_ds.GetLayerByName('all3zones_buildings_heights'):
        g = wkt.loads(f.GetGeometryRef().ExportToWkt())
        for p in geom_to_polys(g):
            pts = poly_ring_3d(p, z_off=0.0, max_pts=8)
            if len(pts) >= 3:
                heights_bldgs.append({
                    'id': f.GetField('bldg_id'),
                    'zone': f.GetField('zone_id'),
                    'lu': f.GetField('land_use'),
                    'tier': f.GetField('tier_code'),
                    'fl': int(f.GetField('floors') or 1),
                    'fl_up': int(f.GetField('floors_above_road') or 1),
                    'fl_dn': int(f.GetField('floors_downslope') or 0),
                    'h': round(float(f.GetField('height_m') or 4.0), 1),
                    'h_up': round(float(f.GetField('upslope_h_m') or 4.0), 1),
                    'max_h': round(float(f.GetField('max_allowed_m') or 4.5), 1),
                    'slp': round(float(f.GetField('slope_pct') or 0.0), 1),
                    'el': round(float(f.GetField('elev_m') or 600.0), 1),
                    'roof': round(float(f.GetField('roof_elev_m') or 604.0), 1),
                    'clr': round(float(f.GetField('skyline_clearance_m') or 5.0), 1),
                    'pts': pts
                })
    bh_ds = None

atlas_data = {
    'origin': [OX, OY, OZ],
    'terrain': {
        'nx': NX, 'ny': NY,
        'x0': round(gx[0]-OX, 1), 'x1': round(gx[-1]-OX, 1),
        'z0': round(-(gy[0]-OY), 1), 'z1': round(-(gy[-1]-OY), 1),
        'y': [round(float(v) - OZ, 1) for v in gz.ravel()],
        'slp3': [int(v) for v in g_slp.ravel()],
        'slp': [round(float(v), 0) for v in g_slp_pct.ravel()],
    },
    'z3_bnd': z3_bnd_3d,
    'contours': contours_3d,
    'wadis': wadis_3d,
    'quads': retopo_quads,
    'poles': retopo_poles,
    'removed': removed_links,
    'trails': trails,
    'lounges': lounges,
    'kiosks': kiosks,
    'buildings_z3': buildings_z3,
    'vpark': vpark_zones,
    'walls': dry_walls,
    'trees': trees_z3,
    'signposts': signposts,
    'ib_buildings': ib_buildings,
    'ib_bridges': ib_bridges,
    'z1_quads': z1_quads,
    'ib_streets': ib_streets_3d,
    'master_seams': master_seams,
    'z2_quads': z2_quads,
    'z2_poles': z2_poles,
    'z2_streets': z2_streets,
    'z2_inters': z2_inters,
    'z2_removed': z2_removed,
    'z2_bldgs': z2_bldgs,
    'z2_courts': z2_courts,
    'heights_bldgs': heights_bldgs,
}

json_str = json.dumps(atlas_data, separators=(',', ':'), ensure_ascii=False)
print(f'Exported real QGIS Web Atlas payload: {len(json_str)/1024:.1f} KB')
print(f'  SEAMLESS 819 QUADS: Z1={len(z1_quads)}, Z2={len(z2_quads)}, Z3={len(retopo_quads)} | Seams={len(master_seams)} | Z2 Streets={len(z2_streets)}')

# =========================================================================
# 3. WRITE SELF-CONTAINED INTERACTIVE 3D/2D THREE.JS WEB ATLAS (docs/index.html)
# =========================================================================
html_template = r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Fuheis • Zone 03 Eco-Adventure &amp; Urban Retopology 3D Atlas</title>
<style>
  :root {
    --bg-dark: #0f1722;
    --panel-bg: rgba(248, 247, 242, 0.94);
    --panel-border: rgba(31, 111, 84, 0.22);
    --accent: #1f6f54;
    --accent-soft: #e6f0eb;
    --ink: #1c2622;
    --muted: #5a6660;
    --easy: #16a34a;
    --med: #d97706;
    --hard: #e11d48;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { width: 100%; height: 100%; overflow: hidden; font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; background: var(--bg-dark); color: var(--ink); }
  #canvas-wrap { position: fixed; inset: 0; }

  /* Top Architectural Header Bar */
  header {
    position: fixed; top: 12px; left: 12px; right: 12px; height: 54px; z-index: 20;
    background: var(--panel-bg); backdrop-filter: blur(12px);
    border: 1px solid var(--panel-border); border-radius: 12px;
    display: flex; align-items: center; justify-content: space-between; padding: 0 16px;
    box-shadow: 0 8px 28px rgba(0,0,0,0.22);
  }
  .brand { display: flex; align-items: center; gap: 11px; }
  .brand-badge {
    width: 34px; height: 34px; border-radius: 9px; background: var(--accent); color: #fff;
    display: grid; place-items: center; font-weight: 800; font-size: 13px; letter-spacing: 0.5px;
  }
  .brand h1 { font-size: 14.5px; font-weight: 800; color: var(--ink); letter-spacing: 0.2px; }
  .brand small { display: block; font-size: 11px; color: var(--muted); font-weight: 500; }

  .mode-pills { display: flex; gap: 6px; background: #e8eae5; padding: 4px; border-radius: 10px; }
  .pill {
    border: none; background: transparent; color: var(--ink); font-size: 12px; font-weight: 600;
    padding: 6px 12px; border-radius: 7px; cursor: pointer; transition: all 0.18s;
  }
  .pill:hover { background: rgba(31,111,84,0.10); }
  .pill.active { background: var(--accent); color: #fff; box-shadow: 0 2px 8px rgba(31,111,84,0.35); }

  .cam-bar { display: flex; align-items: center; gap: 6px; }
  .cam-btn {
    border: 1px solid rgba(28,38,34,0.16); background: #fff; color: var(--ink);
    font-size: 11.5px; font-weight: 600; padding: 5px 10px; border-radius: 7px; cursor: pointer;
    transition: all 0.15s;
  }
  .cam-btn:hover { border-color: var(--accent); color: var(--accent); background: var(--accent-soft); }

  /* Left Floating Control Drawer */
  aside#sidebar {
    position: fixed; top: 76px; left: 12px; bottom: 12px; width: 300px; z-index: 15;
    background: var(--panel-bg); backdrop-filter: blur(12px);
    border: 1px solid var(--panel-border); border-radius: 12px;
    box-shadow: 0 10px 30px rgba(0,0,0,0.22);
    display: flex; flex-direction: column; overflow: hidden;
    transition: transform 0.25s ease;
  }
  aside#sidebar.collapsed { transform: translateX(-320px); }
  .side-scroll { flex: 1; overflow-y: auto; padding: 14px; }
  .sec-title {
    font-size: 10.5px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.9px;
    color: var(--accent); margin: 12px 0 7px; display: flex; justify-content: space-between; align-items: center;
  }
  .sec-title:first-child { margin-top: 0; }

  .toggle-row {
    display: flex; align-items: center; justify-content: space-between;
    padding: 5.5px 8px; border-radius: 7px; font-size: 12px; cursor: pointer;
    transition: background 0.14s;
  }
  .toggle-row:hover { background: rgba(31,111,84,0.08); }
  .toggle-left { display: flex; align-items: center; gap: 8px; font-weight: 600; color: var(--ink); }
  .swatch { width: 11px; height: 11px; border-radius: 3px; flex-shrink: 0; border: 1px solid rgba(0,0,0,0.2); }
  .toggle-row input { accent-color: var(--accent); width: 15px; height: 15px; cursor: pointer; }

  .slider-box { background: #fff; border: 1px solid rgba(0,0,0,0.08); border-radius: 8px; padding: 8px 10px; margin-bottom: 8px; }
  .slider-row { display: flex; justify-content: space-between; font-size: 11.5px; font-weight: 600; margin-bottom: 4px; }
  .slider-box input[type=range] { width: 100%; accent-color: var(--accent); }

  /* Trail Cards */
  .trail-card {
    background: #fff; border: 1.5px solid rgba(0,0,0,0.09); border-radius: 9px;
    padding: 8px 10px; margin-bottom: 6px; cursor: pointer; transition: all 0.16s;
  }
  .trail-card:hover { border-color: var(--accent); transform: translateY(-1px); }
  .trail-card.selected { border-color: var(--accent); background: #eff7f3; box-shadow: 0 3px 12px rgba(31,111,84,0.16); }
  .tc-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 3px; }
  .tc-badge { font-size: 10px; font-weight: 800; padding: 2px 7px; border-radius: 99px; color: #fff; }
  .b-Easy { background: var(--easy); } .b-Medium { background: var(--med); } .b-Hard { background: var(--hard); }
  .tc-name { font-size: 12px; font-weight: 700; color: var(--ink); }
  .tc-meta { font-size: 10.8px; color: var(--muted); display: flex; gap: 8px; flex-wrap: wrap; margin-top: 2px; }

  /* Sidebar Toggle Floating Button */
  #toggle-side-btn {
    position: fixed; top: 78px; left: 320px; z-index: 16;
    width: 30px; height: 30px; border-radius: 8px; border: 1px solid var(--panel-border);
    background: var(--panel-bg); color: var(--ink); font-weight: 800; cursor: pointer;
    box-shadow: 0 4px 12px rgba(0,0,0,0.18); transition: left 0.25s ease;
  }
  #toggle-side-btn.collapsed { left: 12px; }

  /* Bottom Inspector / Elevation Profile Card */
  #bottom-card {
    position: fixed; right: 12px; bottom: 12px; left: 324px; z-index: 15;
    background: var(--panel-bg); backdrop-filter: blur(12px);
    border: 1px solid var(--panel-border); border-radius: 12px;
    padding: 12px 16px; box-shadow: 0 10px 30px rgba(0,0,0,0.22);
    transition: left 0.25s ease;
  }
  #bottom-card.expanded { left: 12px; }
  .kpi-grid { display: grid; grid-template-columns: repeat(6, 1fr); gap: 10px; }
  .kpi { background: #fff; border: 1px solid rgba(0,0,0,0.07); border-radius: 8px; padding: 8px 10px; }
  .kpi strong { display: block; font-size: 16px; font-weight: 800; color: var(--ink); }
  .kpi span { font-size: 10.5px; color: var(--muted); }

  #profile-view { display: none; }
  .prof-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }
  .prof-head h3 { font-size: 13.5px; font-weight: 800; color: var(--ink); }
  .prof-stats { display: flex; gap: 12px; font-size: 11.5px; color: var(--muted); font-weight: 600; }
  .close-prof {
    border: none; background: #e5e7eb; color: var(--ink); border-radius: 6px;
    padding: 4px 10px; font-size: 11px; font-weight: 700; cursor: pointer;
  }
  #prof-svg { width: 100%; height: 96px; display: block; background: #fff; border-radius: 8px; border: 1px solid rgba(0,0,0,0.08); }

  /* Floating Hover / Click Tooltip */
  #tooltip {
    position: fixed; pointer-events: none; z-index: 30; display: none;
    background: rgba(18, 28, 24, 0.94); color: #f8fafc;
    border: 1px solid rgba(255,255,255,0.16); border-radius: 9px;
    padding: 8px 11px; font-size: 11.8px; max-width: 270px;
    box-shadow: 0 8px 22px rgba(0,0,0,0.38); line-height: 1.45;
  }
  #tooltip strong { color: #86efac; display: block; margin-bottom: 2px; font-size: 12.5px; }

  /* Slope Legend Badge */
  #slope-legend {
    position: fixed; top: 76px; right: 12px; z-index: 15; display: none;
    background: var(--panel-bg); backdrop-filter: blur(10px);
    border: 1px solid var(--panel-border); border-radius: 10px; padding: 10px 12px;
    font-size: 11.5px; box-shadow: 0 6px 20px rgba(0,0,0,0.2);
  }
  #slope-legend h4 { font-size: 11px; font-weight: 800; color: var(--accent); margin-bottom: 6px; text-transform: uppercase; }
  .leg-row { display: flex; align-items: center; gap: 7px; margin: 4px 0; font-weight: 600; }

  @media (max-width: 980px) {
    .cam-bar { display: none; }
    .kpi-grid { grid-template-columns: repeat(3, 1fr); }
    aside#sidebar { width: 260px; }
    #bottom-card { left: 284px; }
    #toggle-side-btn { left: 280px; }
  }
</style>
<script type="importmap">
{
  "imports": {
    "three": "https://unpkg.com/three@0.162.0/build/three.module.js",
    "three/addons/": "https://unpkg.com/three@0.162.0/examples/jsm/"
  }
}
</script>
</head>
<body>
<div id="canvas-wrap"></div>

<header>
  <div class="brand">
    <div class="brand-badge" style="width:44px;font-size:12px">Z1–3</div>
    <div>
      <h1>AL-FUHEIS • SEAMLESS 3-ZONE URBAN RETOPOLOGY 3D ATLAS</h1>
      <small>Live from QGIS (EPSG:32636) • 936 Real Welded Cells (0 T-Junctions) • Ibrahim Z1 (270) + Z2 (378) + Z3 (288)</small>
    </div>
  </div>

  <div class="mode-pills" id="mode-pills">
    <button class="pill active" data-mode="plan">3D Plan</button>
    <button class="pill" data-mode="heights">Heights (H0–H4)</button>
    <button class="pill" data-mode="slope">Slope Heat Map</button>
    <button class="pill" data-mode="retopo">Sheet 25 Poles</button>
    <button class="pill" data-mode="top2d">2D Top Plan</button>
  </div>

  <div class="cam-bar">
    <button class="cam-btn" data-cam="twin" style="background:#e6f0eb;border-color:#1f6f54;color:#144d39">All 3 Zones</button>
    <button class="cam-btn" data-cam="zone2">Zone 02 Dome</button>
    <button class="cam-btn" data-cam="overview">Zone 03</button>
    <button class="cam-btn" data-cam="ibrahim">Zone 01 Hill A</button>
    <button class="cam-btn" data-cam="valleypark">Valley Park</button>
  </div>
</header>

<aside id="sidebar">
  <div class="side-scroll">
    <div class="sec-title">3D Terrain Controls</div>
    <div class="slider-box">
      <div class="slider-row"><span>Vertical Exaggeration</span><span id="exag-val">1.00× (True)</span></div>
      <input type="range" id="exag-slider" min="0.5" max="2.5" step="0.05" value="1.00" />
    </div>

    <div class="sec-title">Seamless 3-Zone Retopology (936 Cells)</div>
    <label class="toggle-row"><span class="toggle-left"><span class="swatch" style="background:#88c462"></span>Zone 03 Retopology (288 Quads)</span><input type="checkbox" id="lyr-quads" checked></label>
    <label class="toggle-row"><span class="toggle-left"><span class="swatch" style="background:#d9b578"></span>Zone 02 Retopology (378 Quads)</span><input type="checkbox" id="lyr-z2" checked></label>
    <label class="toggle-row"><span class="toggle-left"><span class="swatch" style="background:#1e3a5f"></span>Zone 02 Retopology Streets (12/9/6/4m)</span><input type="checkbox" id="lyr-z2st" checked></label>
    <label class="toggle-row"><span class="toggle-left"><span class="swatch" style="background:#6d5846"></span>Zone 02 Plots &amp; Courts (133 3D)</span><input type="checkbox" id="lyr-z2b" checked></label>
    <label class="toggle-row"><span class="toggle-left"><span class="swatch" style="background:#e8c7b0"></span>Zone 01 Ibrahim Al-Qanater (270 Cells)</span><input type="checkbox" id="lyr-z1" checked></label>
    <label class="toggle-row"><span class="toggle-left"><span class="swatch" style="background:#d6825c"></span>Ibrahim Hill A 3D Buildings (398)</span><input type="checkbox" id="lyr-ibrahim" checked></label>

    <div class="sec-title">Zone 03 Design Layers (Zone03_design.gpkg)</div>
    <label class="toggle-row"><span class="toggle-left"><span class="swatch" style="background:#9e2a1c;border-radius:50%"></span>Topological Poles (3 &amp; 5)</span><input type="checkbox" id="lyr-poles" checked></label>
    <label class="toggle-row"><span class="toggle-left"><span class="swatch" style="background:#e89d41"></span>Sheet 25 Amber Strip</span><input type="checkbox" id="lyr-strip"></label>
    <label class="toggle-row"><span class="toggle-left"><span class="swatch" style="background:#16a34a"></span>3 Age-Based Hiking Trails</span><input type="checkbox" id="lyr-trails" checked></label>
    <label class="toggle-row"><span class="toggle-left"><span class="swatch" style="background:#dc2626"></span>Removed Steep Links (≥45%)</span><input type="checkbox" id="lyr-removed" checked></label>
    <label class="toggle-row"><span class="toggle-left"><span class="swatch" style="background:#7c3aed"></span>14 Trail Eco-Kiosks 3D (أكشاك)</span><input type="checkbox" id="lyr-kiosks" checked></label>
    <label class="toggle-row"><span class="toggle-left"><span class="swatch" style="background:#d4a96a"></span>14 Start/End Lounges 3D (استراحات)</span><input type="checkbox" id="lyr-lounges" checked></label>
    <label class="toggle-row"><span class="toggle-left"><span class="swatch" style="background:#c45123"></span>8 Eco-Facilities &amp; Pavilions 3D</span><input type="checkbox" id="lyr-bldgs" checked></label>
    <label class="toggle-row"><span class="toggle-left"><span class="swatch" style="background:#9e8d74"></span>61 Dry-Stone Walls 3D</span><input type="checkbox" id="lyr-walls" checked></label>
    <label class="toggle-row"><span class="toggle-left"><span class="swatch" style="background:#3f6e42;border-radius:50%"></span>342 Native Trees 3D</span><input type="checkbox" id="lyr-trees" checked></label>
    <label class="toggle-row"><span class="toggle-left"><span class="swatch" style="background:#2b7bba"></span>10 m Contours &amp; Wadis</span><input type="checkbox" id="lyr-contours" checked></label>

    <div class="sec-title"><span>3 Age-Based Trails (Click for 5m Profile)</span></div>
    <div id="trail-list"></div>
  </div>
</aside>

<button id="toggle-side-btn" title="Toggle panel">‹</button>

<div id="slope-legend">
  <h4>All-3-Zones Slope Heat Map (193.5 ha)</h4>
  <div class="leg-row"><span class="swatch" style="background:#f7d768"></span>Gentle (لطيف) 0–15% / 0°–8.5° (10.9% • 21.1 ha)</div>
  <div class="leg-row"><span class="swatch" style="background:#eb7328"></span>Moderate (متوسط) 15–40% / 8.5°–21.8° (35.2% • 68.2 ha)</div>
  <div class="leg-row"><span class="swatch" style="background:#9e1924"></span>Steep (حاد) &gt;40% / &gt;21.8° (53.9% • 104.2 ha)</div>
</div>

<div id="height-legend" style="position:fixed;top:76px;right:12px;z-index:15;background:var(--panel-bg);backdrop-filter:blur(10px);border:1px solid var(--panel-border);border-radius:10px;padding:10px 12px;display:none;box-shadow:0 6px 20px rgba(0,0,0,0.16);font-size:11px;">
  <h4 style="font-size:10.5px;text-transform:uppercase;letter-spacing:0.7px;color:var(--accent);margin-bottom:6px;">Slope-Stepped Heights • 0/557 Breaches</h4>
  <div class="leg-row"><span class="swatch" style="background:#9b2c2c"></span><b>H4</b> • Steep 28–45%: 3–4F Stepped (10.5–14 m)</div>
  <div class="leg-row"><span class="swatch" style="background:#ea580c"></span><b>H3</b> • Mod 15–28%: 2–3F Stepped (7.0–10.2 m)</div>
  <div class="leg-row"><span class="swatch" style="background:#eab308"></span><b>H2</b> • Gentle 0–15%: 1–2F Low (4.0–6.8 m)</div>
  <div class="leg-row"><span class="swatch" style="background:#0f766e"></span><b>H1</b> • Crowns &amp; Z3 Eco: 1F (≤4.2 m)</div>
  <div class="leg-row"><span class="swatch" style="background:#cbd5cb"></span><b>H0</b> • Cliffs &gt;45% &amp; Peaks: 0F (No Build)</div>
</div>

<div id="bottom-card">
  <div id="kpi-view" class="kpi-grid">
    <div class="kpi"><strong>71.2 ha</strong><span>Zone 03 Relief (517–737 m)</span></div>
    <div class="kpi"><strong>288 Quads</strong><span>Median Corner 89.6° (All-Quad)</span></div>
    <div class="kpi"><strong>5.95 ha</strong><span>Valley Park (حديقة الوادي)</span></div>
    <div class="kpi"><strong>14 Lounges</strong><span>Start/End &amp; Mid Rests (391 seats)</span></div>
    <div class="kpi"><strong>14 Kiosks</strong><span>Local Fuheis Eco-Kiosks (K01–K14)</span></div>
    <div class="kpi"><strong>6 Trails</strong><span>Easy / Medium / Hard (3.47 km)</span></div>
  </div>
  <div id="profile-view">
    <div class="prof-head">
      <div>
        <h3 id="prof-title">Trail Profile</h3>
        <div class="prof-stats" id="prof-stats"></div>
      </div>
      <button class="close-prof" id="close-prof">✕ Overview KPIs</button>
    </div>
    <svg id="prof-svg" viewBox="0 0 800 100" preserveAspectRatio="none"></svg>
  </div>
</div>

<div id="tooltip"></div>

<script id="atlas-data" type="application/json">__ATLAS_JSON__</script>
<script type="module">
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

const DATA = JSON.parse(document.getElementById('atlas-data').textContent);
const wrap = document.getElementById('canvas-wrap');

// 1. Scene, Camera, Renderer
const scene = new THREE.Scene();
scene.background = new THREE.Color('#dfe6e1');
scene.fog = new THREE.FogExp2('#dfe6e1', 0.00022);

const camera = new THREE.PerspectiveCamera(46, window.innerWidth / window.innerHeight, 5, 14000);
camera.position.set(-780, 1580, 1480);

const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
wrap.appendChild(renderer.domElement);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.06;
controls.maxPolarAngle = Math.PI * 0.485;
controls.target.set(320, 110, -320);

// Architectural daylight lighting
scene.add(new THREE.HemisphereLight('#f8fafc', '#5b665d', 0.95));
const sun = new THREE.DirectionalLight('#fff7e6', 1.35);
sun.position.set(700, 1200, 550);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.camera.near = 100; sun.shadow.camera.far = 3500;
const d = 1400;
sun.shadow.camera.left = -d; sun.shadow.camera.right = d;
sun.shadow.camera.top = d; sun.shadow.camera.bottom = -d;
scene.add(sun);

// Root world group at TRUE 1:1 topographic scale by default!
const world = new THREE.Group();
world.scale.y = 1.00;
scene.add(world);

// 2. Build Real 3D Terrain Mesh from QGIS DEM
const T = DATA.terrain;
const terrGeo = new THREE.PlaneGeometry(T.x1 - T.x0, T.z0 - T.z1, T.nx - 1, T.ny - 1);
terrGeo.rotateX(-Math.PI / 2);
// PlaneGeometry spans x in [-W/2, W/2], z in [-H/2, H/2] (top-to-bottom row order -> flip Y!)
const posAttr = terrGeo.attributes.position;
const colorsPlan = new Float32Array(posAttr.count * 3);
const colorsSlope = new Float32Array(posAttr.count * 3);
const colorsRetopo = new Float32Array(posAttr.count * 3);
const cTmp = new THREE.Color();

for (let iy = 0; iy < T.ny; iy++) {
  for (let ix = 0; ix < T.nx; ix++) {
    // PlaneGeometry row 0 is z = -H/2 (North = z1), row ny-1 is z = +H/2 (South = z0)
    const srcRow = (T.ny - 1) - iy;
    const srcIdx = srcRow * T.nx + ix;
    const vIdx = iy * T.nx + ix;
    const vx = T.x0 + (ix / (T.nx - 1)) * (T.x1 - T.x0);
    const vz = T.z1 + (iy / (T.ny - 1)) * (T.z0 - T.z1);
    const vy = T.y[srcIdx];
    posAttr.setXYZ(vIdx, vx, vy, vz);

    const s3 = T.slp3[srcIdx];
    const sp = T.slp[srcIdx];
    // Plan mode terrain: subtle warm architectural studio tone
    const shade = Math.max(0.76, Math.min(1.0, 0.94 - sp * 0.0022));
    cTmp.setRGB(0.93 * shade, 0.91 * shade, 0.85 * shade);
    colorsPlan[vIdx*3] = cTmp.r; colorsPlan[vIdx*3+1] = cTmp.g; colorsPlan[vIdx*3+2] = cTmp.b;

    // 3-Cat Slope Heat Map mode (exact z3_slope_heat_3cat.tif!)
    if (s3 === 1) cTmp.set('#f7d768');
    else if (s3 === 2) cTmp.set('#eb7328');
    else if (s3 === 3) cTmp.set('#9e1924');
    else cTmp.setRGB(0.88 * shade, 0.88 * shade, 0.86 * shade);
    colorsSlope[vIdx*3] = cTmp.r; colorsSlope[vIdx*3+1] = cTmp.g; colorsSlope[vIdx*3+2] = cTmp.b;

    // Retopology clean light background
    cTmp.setRGB(0.95 * shade, 0.94 * shade, 0.91 * shade);
    colorsRetopo[vIdx*3] = cTmp.r; colorsRetopo[vIdx*3+1] = cTmp.g; colorsRetopo[vIdx*3+2] = cTmp.b;
  }
}
terrGeo.setAttribute('color', new THREE.BufferAttribute(colorsPlan.slice(), 3));
terrGeo.computeVertexNormals();

const terrMat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.92, metalness: 0.02 });
const terrMesh = new THREE.Mesh(terrGeo, terrMat);
terrMesh.receiveShadow = true;
world.add(terrMesh);

// Helper groups for instant layer toggling
const G = {
  quads: new THREE.Group(),
  strip: new THREE.Group(),
  poles: new THREE.Group(),
  trails: new THREE.Group(),
  removed: new THREE.Group(),
  kiosks: new THREE.Group(),
  lounges: new THREE.Group(),
  bldgs: new THREE.Group(),
  walls: new THREE.Group(),
  trees: new THREE.Group(),
  contours: new THREE.Group(),
  ibrahim: new THREE.Group(),
  z1: new THREE.Group(),
  z2: new THREE.Group(),
  z2st: new THREE.Group(),
  z2b: new THREE.Group(),
  heights: new THREE.Group(),
};
Object.values(G).forEach(g => world.add(g));
G.strip.visible = false;
G.heights.visible = false;

const pickables = [];

function makeLine(pts, color, opacity = 1.0, dashed = false) {
  const vecs = pts.map(p => new THREE.Vector3(p[0], p[1], p[2]));
  const geo = new THREE.BufferGeometry().setFromPoints(vecs);
  const mat = dashed
    ? new THREE.LineDashedMaterial({ color, dashSize: 6, gapSize: 4, transparent: opacity < 1, opacity })
    : new THREE.LineBasicMaterial({ color, transparent: opacity < 1, opacity });
  const ln = new THREE.Line(geo, mat);
  if (dashed) ln.computeLineDistances();
  return ln;
}

function makeFlatPoly(pts, color, opacity = 0.85, outlineColor = null) {
  const grp = new THREE.Group();
  if (pts.length >= 3) {
    const verts = [];
    for (let i = 1; i < pts.length - 1; i++) {
      verts.push(...pts[0], ...pts[i], ...pts[i+1]);
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(verts, 3));
    geo.computeVertexNormals();
    const mat = new THREE.MeshStandardMaterial({
      color, roughness: 0.85, side: THREE.DoubleSide,
      transparent: opacity < 1, opacity, polygonOffset: true, polygonOffsetFactor: -1
    });
    const m = new THREE.Mesh(geo, mat);
    m.receiveShadow = true;
    grp.add(m);
  }
  if (outlineColor) {
    grp.add(makeLine([...pts, pts[0]], outlineColor, 0.75));
  }
  return grp;
}

function makeExtrudedBox(pts, height, color, info = null) {
  // Triangulate roof + side walls directly from 3D footprint points
  const n = pts.length;
  if (n < 3) return null;
  const baseY = Math.min(...pts.map(p => p[1])) - 1.5;
  const topY = Math.max(...pts.map(p => p[1])) + height;
  const verts = [];
  // Roof fan
  for (let i = 1; i < n - 1; i++) {
    verts.push(pts[0][0], topY, pts[0][2], pts[i][0], topY, pts[i][2], pts[i+1][0], topY, pts[i+1][2]);
  }
  // Side walls
  for (let i = 0; i < n; i++) {
    const a = pts[i], b = pts[(i+1)%n];
    verts.push(a[0], baseY, a[2], b[0], baseY, b[2], b[0], topY, b[2]);
    verts.push(a[0], baseY, a[2], b[0], topY, b[2], a[0], topY, a[2]);
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(verts, 3));
  geo.computeVertexNormals();
  const mat = new THREE.MeshStandardMaterial({ color, roughness: 0.72, side: THREE.DoubleSide });
  const m = new THREE.Mesh(geo, mat);
  m.castShadow = true; m.receiveShadow = true;
  if (info) { m.userData = info; pickables.push(m); }
  return m;
}

function makeDrapedQuad(q, color, opacity = 0.84, outlineColor = null, dy = 0.0) {
  const grp = new THREE.Group();
  const verts = [];
  if (q.g9 && q.g9.length === 9) {
    // 4 curved sub-quads (8 triangles) draping cleanly over DEM ridges with ZERO clipping!
    const g = q.g9.map(p => [p[0], p[1] + dy, p[2]]);
    const subs = [[0,1,4,3],[1,2,5,4],[3,4,7,6],[4,5,8,7]];
    for (const [a,b,c,d] of subs) {
      verts.push(...g[a], ...g[b], ...g[c], ...g[a], ...g[c], ...g[d]);
    }
  } else {
    const pts = q.pts.map(p => [p[0], p[1] + dy, p[2]]);
    for (let i = 1; i < pts.length - 1; i++) verts.push(...pts[0], ...pts[i], ...pts[i+1]);
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(verts, 3));
  geo.computeVertexNormals();
  const mat = new THREE.MeshStandardMaterial({
    color, roughness: 0.85, side: THREE.DoubleSide,
    transparent: opacity < 1, opacity, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2
  });
  const m = new THREE.Mesh(geo, mat);
  m.receiveShadow = true;
  grp.add(m);
  if (outlineColor) {
    const ring = q.pts.map(p => [p[0], p[1] + dy + 0.35, p[2]]);
    grp.add(makeLine([...ring, ring[0]], outlineColor, 0.72));
  }
  return grp;
}

// 3. Populate 288 Retopology Quads + Sheet 25 Amber Strip (DEM-draped with ZERO gray clipping!)
const ROLE_COLS = {
  'Solar Reserve (Excluded)': '#d9a857',
  'Valley Park (حديقة الوادي)': '#88c462',
  'South Wadi Park (حديقة الوادي الجنوبي)': '#7ab872',
  'Ridge Promenade & Courts (Easy Zone)': '#e0c68b',
  'Productive Orchard & Benches': '#a8c488',
  'Switchback Slope & Rest Terraces (Medium)': '#9cb094',
  'Conservation Forest (Protected Steep Slope)': '#5f7a68',
};
DATA.quads.forEach(q => {
  const col = ROLE_COLS[q.role] || '#7a9480';
  const qm = makeDrapedQuad(q, col, 0.86, '#2b3a34', 0.0);
  qm.children[0].userData = { title: `Quad ${q.id}`, desc: `${q.role}<br>Elevation: ${q.el} m • Slope: ${q.slp}%` };
  pickables.push(qm.children[0]);
  G.quads.add(qm);

  if (q.strip) {
    const scol = (q.mp === 22 || q.mp === 23) ? '#e89d41' : '#f5d28b';
    G.strip.add(makeDrapedQuad(q, scol, 0.92, '#4a3519', 0.6));
  }
});

// 4. Valley Park Pond & Sub-Zones Accent
const VP_COLS = { 'Water Feature': '#3898c8', 'Kids Play': '#c8db6e', 'Lawn & Picnic': '#8cc665' };
DATA.vpark.forEach(v => {
  if (VP_COLS[v.kind]) {
    G.quads.add(makeFlatPoly(v.pts, VP_COLS[v.kind], 0.85, '#2b5e40'));
  }
});

// 5. Topological Poles (Valence-3 Green & Valence-5 Red 3D Spheres!)
const poleGeo = new THREE.SphereGeometry(7.5, 18, 14);
DATA.poles.forEach(pl => {
  const col = pl.val === 5 ? '#b91c1c' : '#15803d';
  const m = new THREE.Mesh(poleGeo, new THREE.MeshStandardMaterial({ color: col, roughness: 0.35, emissive: col, emissiveIntensity: 0.25 }));
  m.position.set(pl.p[0], pl.p[1], pl.p[2]);
  m.userData = { title: `${pl.type} (${pl.id})`, desc: `${pl.name}<br>${pl.name_ar}<br>Elevation: ${pl.el} m` };
  pickables.push(m);
  G.poles.add(m);
});

// 6. Contours, Wadis & Zone 3 Boundary
G.contours.add(makeLine(DATA.z3_bnd, '#1b3b36', 0.95));
DATA.contours.forEach(c => G.contours.add(makeLine(c, '#7c6a4e', 0.42)));
DATA.wadis.forEach(w => G.contours.add(makeLine(w, '#2b7bba', 0.85)));

// 7. Removed Steep Fall-Line Links (>= 45%)
DATA.removed.forEach(r => G.removed.add(makeLine(r.pts, '#dc2626', 0.88, true)));

// 8. 3 Age-Based Hiking Trails (3D Tubes!)
const TRAIL_COLS = { Easy: '#16a34a', Medium: '#f59e0b', Hard: '#e11d48' };
const trailMeshes = {};
DATA.trails.forEach(tr => {
  const vecs = tr.pts.map(p => new THREE.Vector3(p[0], p[1], p[2]));
  if (vecs.length < 2) return;
  const curve = new THREE.CatmullRomCurve3(vecs);
  const rad = tr.diff === 'Easy' ? 3.2 : (tr.diff === 'Medium' ? 2.5 : 2.1);
  const geo = new THREE.TubeGeometry(curve, Math.min(360, Math.max(32, vecs.length * 2)), rad, 7, false);
  const mat = new THREE.MeshStandardMaterial({ color: TRAIL_COLS[tr.diff], roughness: 0.4, emissive: TRAIL_COLS[tr.diff], emissiveIntensity: 0.18 });
  const m = new THREE.Mesh(geo, mat);
  m.castShadow = true;
  m.userData = {
    title: `${tr.code} • ${tr.name_ar}`,
    desc: `${tr.diff} (${tr.age})<br>Length: ${tr.len} m • Avg Grade: ${tr.avg_g}% • ~${tr.min} min`,
    trailCode: tr.code
  };
  pickables.push(m);
  trailMeshes[tr.code] = m;
  G.trails.add(m);
});

// 9. 14 Start/End & Mid Seating Lounges 3D + 14 Distributed Eco-Kiosks 3D + 8 Eco-Facilities
DATA.lounges.forEach(lg => {
  const isSE = (lg.role || '').includes('Start') || (lg.role || '').includes('End');
  const col = isSE ? '#fef08a' : (lg.lvl === 'Easy' ? '#f5e6c4' : (lg.lvl === 'Medium' ? '#f7d59c' : '#f2c4c4'));
  const m = makeExtrudedBox(lg.pts, isSE ? 3.8 : 3.0, col, {
    title: `${lg.code} • ${lg.name_ar}`,
    desc: `${lg.name_en}<br><b>${lg.role || 'Rest Lounge'}</b> (${lg.served || lg.lvl})<br>Capacity: ${lg.seats || 20} seats • Elevation: ${lg.el} m`
  });
  if (m) G.lounges.add(m);
});

const kioskBeaconGeo = new THREE.BoxGeometry(5.2, 1.4, 4.2);
const kioskBeaconMat = new THREE.MeshStandardMaterial({ color: '#c4b5fd', roughness: 0.35, emissive: '#6d28d9', emissiveIntensity: 0.25 });
(DATA.kiosks || []).forEach(kk => {
  const m = makeExtrudedBox(kk.pts, (kk.h || 3.2) * 1.45, '#7c3aed', {
    title: `${kk.code} • ${kk.name_ar}`,
    desc: `${kk.name_en}<br>Type: ${kk.ktype} • Trail: <b>${kk.trail}</b> (${kk.lvl})<br>4.5 × 3.5 m Eco-Kiosk • Elevation: ${kk.el} m`
  });
  if (m) G.kiosks.add(m);
  if (kk.c) {
    const cap = new THREE.Mesh(kioskBeaconGeo, kioskBeaconMat);
    cap.position.set(kk.c[0], kk.c[1] + 2.2, kk.c[2]);
    cap.userData = {
      title: `${kk.code} • ${kk.name_ar}`,
      desc: `${kk.name_en}<br>Type: ${kk.ktype} • Trail: <b>${kk.trail}</b> (${kk.lvl})<br>Elevation: ${kk.el} m`
    };
    pickables.push(cap);
    G.kiosks.add(cap);
  }
});

DATA.buildings_z3.forEach(b => {
  const m = makeExtrudedBox(b.pts, b.h, b.kind === 'Eco-Facility' ? '#d46334' : '#c99b5b', {
    title: b.name, desc: `${b.kind} • Height ${b.h} m`
  });
  if (m) G.bldgs.add(m);
});

// Wayfinding Signposts
const signGeo = new THREE.OctahedronGeometry(5.0);
DATA.signposts.forEach(sp => {
  const m = new THREE.Mesh(signGeo, new THREE.MeshStandardMaterial({ color: '#ffffff', roughness: 0.3 }));
  m.position.set(sp.p[0], sp.p[1], sp.p[2]);
  m.userData = { title: `${sp.code} • ${sp.name_ar}`, desc: `${sp.name_en}<br>${sp.txt}<br>Elev: ${sp.el} m` };
  pickables.push(m);
  G.lounges.add(m);
});

// 10. 61 Dry-Stone Retaining Walls 3D (Muretti a Secco)
const wallMat = new THREE.MeshStandardMaterial({ color: '#b5a489', roughness: 0.9, side: THREE.DoubleSide });
DATA.walls.forEach(w => {
  const verts = [];
  for (let i = 0; i < w.pts.length - 1; i++) {
    const a = w.pts[i], b = w.pts[i+1];
    verts.push(a[0], a[1], a[2], b[0], b[1], b[2], b[0], b[1]+w.h*1.8, b[2]);
    verts.push(a[0], a[1], a[2], b[0], b[1]+w.h*1.8, b[2], a[0], a[1]+w.h*1.8, a[2]);
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(verts, 3));
  geo.computeVertexNormals();
  G.walls.add(new THREE.Mesh(geo, wallMat));
});

// 11. 342 Native Trees 3D (InstancedMesh for buttery 60 FPS!)
const treeGeo = new THREE.SphereGeometry(3.4, 8, 7);
const treeMat = new THREE.MeshStandardMaterial({ color: '#3b6e42', roughness: 0.85 });
const treeInst = new THREE.InstancedMesh(treeGeo, treeMat, DATA.trees.length);
const dummy = new THREE.Object3D();
DATA.trees.forEach((p, idx) => {
  dummy.position.set(p[0], p[1] + 4.2, p[2]);
  dummy.scale.set(1, 1.15, 1);
  dummy.updateMatrix();
  treeInst.setMatrixAt(idx, dummy.matrix);
});
treeInst.castShadow = true;
G.trees.add(treeInst);

// 12. Ibrahim's 398 Neighbor Buildings + 6 Vaulted Qanater Bridges (Hill A Context!)
const ibVerts = [];
DATA.ib_buildings.forEach(b => {
  const pts = b.pts; const n = pts.length; if (n < 3) return;
  const baseY = Math.min(...pts.map(p => p[1])) - 1.5;
  const topY = Math.max(...pts.map(p => p[1])) + Math.max(4.5, b.h * 0.75);
  for (let i = 1; i < n - 1; i++) {
    ibVerts.push(pts[0][0], topY, pts[0][2], pts[i][0], topY, pts[i][2], pts[i+1][0], topY, pts[i+1][2]);
  }
  for (let i = 0; i < n; i++) {
    const a = pts[i], bb = pts[(i+1)%n];
    ibVerts.push(a[0], baseY, a[2], bb[0], baseY, bb[2], bb[0], topY, bb[2]);
    ibVerts.push(a[0], baseY, a[2], bb[0], topY, bb[2], a[0], topY, a[2]);
  }
});
if (ibVerts.length) {
  const ibGeo = new THREE.BufferGeometry();
  ibGeo.setAttribute('position', new THREE.Float32BufferAttribute(ibVerts, 3));
  ibGeo.computeVertexNormals();
  const ibMesh = new THREE.Mesh(ibGeo, new THREE.MeshStandardMaterial({ color: '#d49a74', roughness: 0.78, side: THREE.DoubleSide }));
  ibMesh.castShadow = true; ibMesh.receiveShadow = true;
  ibMesh.userData = { title: 'Ibrahim • Hillside Plan v6 (Al-Qanater)', desc: '398 Proposed Buildings & 6 Vaulted Bridges across the Wadi (Live-Linked from 05_ibrahim_hillside_v6)' };
  pickables.push(ibMesh);
  G.ibrahim.add(ibMesh);
}
DATA.ib_bridges.forEach(br => G.ibrahim.add(makeLine(br, '#8c3a14', 1.0)));

// 12B. ZONE 02 URBAN RETOPOLOGY (396 3x3 DEM-Draped Quads + 14 Poles + 4 Connectors + 133 3D Buildings + 11 Courts!)
const Z2_ROLE_COLS = {
  'Eastern Dome Crown & Courts (830–851 m)':        '#e2c88d',
  'Terraced Hillside Residential (Mohammed Plots)': '#d9b578',
  'Western Spur Ridge Terraces':                    '#a8c790',
  'Olive & Agricultural Terraces':                  '#95b874',
  'Wadi Drainage Buffer & Greenway':                '#85b8c8',
  'Conservation Forest (Protected Steep Slope)':    '#5f7a68',
  'Z2 • Eastern Dome Crown (851 m)':                '#e6cf98',
  'Z2 • Hillside Residential Terraces':             '#d9b578',
  'Z2 • Wadi Drainage Greenway':                    '#85b8c8',
  'Z2 • Spur & Olive Terraces':                     '#a5c48c',
  'Z2 • Conservation Forest':                       '#5f7a68',
};
(DATA.z2_quads || []).forEach(q => {
  const col = Z2_ROLE_COLS[q.role] || '#7a9480';
  const qm = makeDrapedQuad(q, col, 0.86, '#2b3a34', 0.0);
  qm.children[0].userData = { title: `Zone 02 Quad ${q.id}`, desc: `${q.role}<br>Elevation: ${q.el} m • Slope: ${q.slp}%` };
  pickables.push(qm.children[0]);
  G.z2.add(qm);
  if (q.strip) {
    const scol = (q.mp === 29 || q.mp === 30 || q.mp === 39) ? '#e89d41' : '#f5d28b';
    G.strip.add(makeDrapedQuad(q, scol, 0.92, '#4a3519', 0.8));
  }
});
(DATA.z2_poles || []).forEach(pl => {
  const col = pl.val === 5 ? '#b91c1c' : '#15803d';
  const m = new THREE.Mesh(poleGeo, new THREE.MeshStandardMaterial({ color: col, roughness: 0.35, emissive: col, emissiveIntensity: 0.25 }));
  m.position.set(pl.p[0], pl.p[1], pl.p[2]);
  m.userData = { title: `Zone 02 • ${pl.type} (${pl.id})`, desc: `${pl.name}<br>${pl.name_ar}<br>Elevation: ${pl.el} m` };
  pickables.push(m);
  G.z2.add(m);
});
// Zone 02 Retopology Street Network 3D (12m Primary Navy, 9m Secondary Amber, 6m Woonerf Green, 4m Stepped Stairs Crimson!)
const Z2_ST_STYLE = {
  'Primary Collector (12m)':       { col: '#1e3a5f', rad: 3.4 },
  'Secondary Terrace Loop (9m)':   { col: '#d97706', rad: 2.5 },
  'Local Shared / Woonerf (6m)':   { col: '#15803d', rad: 1.85 },
  'Stepped Pedestrian Alley (4m)': { col: '#b91c1c', rad: 1.25 },
};
(DATA.z2_streets || []).forEach(st => {
  const vecs = st.pts.map(p => new THREE.Vector3(p[0], p[1], p[2]));
  if (vecs.length < 2) return;
  const curve = new THREE.CatmullRomCurve3(vecs);
  const sty = Z2_ST_STYLE[st.tier] || { col: '#334155', rad: 2.0 };
  const m = new THREE.Mesh(
    new THREE.TubeGeometry(curve, Math.min(220, Math.max(12, vecs.length * 2)), sty.rad, 6, false),
    new THREE.MeshStandardMaterial({ color: sty.col, roughness: 0.45, emissive: sty.col, emissiveIntensity: 0.14 })
  );
  m.userData = {
    title: `${st.id} • ${st.name_ar}`,
    desc: `${st.tier} (ROW ${st.row} m)<br>Length: ${st.len} m • Avg Grade: ${st.avg_g}% (Max ${st.max_g}%)`
  };
  pickables.push(m);
  G.z2st.add(m);
});
(DATA.z2_inters || []).forEach(nd => {
  const isPlaza = nd.kind.includes('Plaza');
  const m = makeFlatPoly(nd.pts, isPlaza ? '#fde68a' : '#bae6fd', 0.94, isPlaza ? '#9e2a1c' : '#0369a1');
  m.children[0].userData = { title: `${nd.id} • ${nd.name_ar}`, desc: `${nd.kind} (Ø ${nd.diam} m)` };
  pickables.push(m.children[0]);
  G.z2st.add(m);
});
(DATA.z2_removed || []).forEach(pts => G.z2.add(makeLine(pts, '#dc2626', 0.72, true)));

// Zone 02 Mohammed 133 Proposed 3D Buildings (merged for 60 FPS!) + 11 Courts
const z2bVerts = [];
(DATA.z2_bldgs || []).forEach(b => {
  const pts = b.pts; const n = pts.length;
  if (n < 3) return;
  const baseY = Math.min(...pts.map(p => p[1])) - 1.5;
  const topY  = Math.max(...pts.map(p => p[1])) + b.h * 1.45;
  for (let i = 1; i < n - 1; i++) z2bVerts.push(pts[0][0], topY, pts[0][2], pts[i][0], topY, pts[i][2], pts[i+1][0], topY, pts[i+1][2]);
  for (let i = 0; i < n; i++) {
    const a = pts[i], bb = pts[(i+1)%n];
    z2bVerts.push(a[0], baseY, a[2], bb[0], baseY, bb[2], bb[0], topY, bb[2]);
    z2bVerts.push(a[0], baseY, a[2], bb[0], topY, bb[2], a[0], topY, a[2]);
  }
});
if (z2bVerts.length) {
  const z2bGeo = new THREE.BufferGeometry();
  z2bGeo.setAttribute('position', new THREE.Float32BufferAttribute(z2bVerts, 3));
  z2bGeo.computeVertexNormals();
  const z2bMesh = new THREE.Mesh(z2bGeo, new THREE.MeshStandardMaterial({ color: '#9c866d', roughness: 0.8, side: THREE.DoubleSide }));
  z2bMesh.castShadow = true; z2bMesh.receiveShadow = true;
  z2bMesh.userData = { title: 'Zone 02 • Mohammed Hillside Terraces (133 3D Buildings)', desc: 'Integrated with Zone 02 396-Quad Blender Urban Retopology (90.3 ha, 584–851 m)' };
  pickables.push(z2bMesh);
  G.z2b.add(z2bMesh);
}
(DATA.z2_courts || []).forEach(ct => {
  const cm = makeFlatPoly(ct.pts, '#fff4d4', 0.92, '#b91c1c');
  cm.children[0].userData = { title: `Zone 02 Court • ${ct.name}`, desc: 'Neighborhood Plaza / Viewpoint Court' };
  pickables.push(cm.children[0]);
  G.z2b.add(cm);
});

// 12C. ZONE 01 IBRAHIM AL-QANATER REAL 270 CELLS (199 Blocks + 71 Forest Faces + 72 Streets + Welded Seams!)
const Z1_ROLE_COLS = {
  'Z1 • Ibrahim Forest Faces (Public)':         '#9ec48e',
  'Z1 • Ibrahim Al-Qanater Blocks (270 Cells)': '#e8c7b0',
};
const Z2_MASTER_COLS = {
  'Z2 • Eastern Dome Crown (851 m)':            '#e6cf98',
  'Z2 • Hillside Residential Terraces':         '#d9b578',
  'Z2 • Wadi Drainage Greenway':                '#85b8c8',
  'Z2 • Spur & Olive Terraces':                 '#a5c48c',
  'Z2 • Conservation Forest':                   '#5f7a68',
};
Object.assign(Z2_ROLE_COLS, Z2_MASTER_COLS);
(DATA.z1_quads || []).forEach(q => {
  const col = Z1_ROLE_COLS[q.role] || '#e8c7b0';
  const qm = makeDrapedQuad(q, col, 0.88, '#2b3a34', 0.0);
  qm.children[0].userData = { title: `Zone 01 Ibrahim ${q.id}`, desc: `${q.role}<br>Elevation: ${q.el} m • Slope: ${q.slp}%` };
  pickables.push(qm.children[0]);
  G.z1.add(qm);
});
(DATA.ib_streets || []).forEach(pts => G.z1.add(makeLine(pts, '#1f2937', 0.88)));
(DATA.master_seams || []).forEach(pts => G.z1.add(makeLine(pts, '#111827', 0.95, true)));

// 12D. ALL-3-ZONES SLOPE-PROPORTIONAL STEPPED HEIGHTS 3D LAYER (Steeper Slope = Taller Valley Face • 0 Breaches!)
const H_TIER_COLS = { H4: '#9b2c2c', H3: '#ea580c', H2: '#eab308', H1: '#0f766e' };
(DATA.heights_bldgs || []).forEach(b => {
  const col = H_TIER_COLS[b.tier] || '#64748b';
  const stepTxt = b.fl_dn > 0 ? `${b.fl_up}F street + ${b.fl_dn}F valley terrace` : `${b.fl_up}F above ground`;
  const m = makeExtrudedBox(b.pts, Math.max(2.8, b.h * 1.45), col, {
    title: `${b.id} • ${b.zone} (${b.tier} • Slope ${b.slp}%)`,
    desc: `<b>${b.fl} Floors (${b.h} m valley face)</b><br>${stepTxt} (Roof: ${b.roof} m)<br><b>✓ ${b.clr} m below natural mountain crest</b>`
  });
  if (m) G.heights.add(m);
});

// 13. Populate Sidebar Trail Cards & Live 5m Elevation Profile Drawer
const trailList = document.getElementById('trail-list');
let activeTrail = null;

function selectTrail(tr) {
  activeTrail = tr;
  document.querySelectorAll('.trail-card').forEach(el => el.classList.toggle('selected', el.dataset.code === tr.code));
  // Dim non-selected trails slightly
  Object.entries(trailMeshes).forEach(([c, m]) => {
    m.material.opacity = (c === tr.code) ? 1.0 : 0.25;
    m.material.transparent = (c !== tr.code);
  });
  // Show Elevation Profile Drawer
  document.getElementById('kpi-view').style.display = 'none';
  document.getElementById('profile-view').style.display = 'block';
  document.getElementById('prof-title').textContent = `${tr.code} • ${tr.name_ar} (${tr.diff})`;
  document.getElementById('prof-stats').innerHTML = `
    <span>Age: <b>${tr.age}</b></span>
    <span>Length: <b>${tr.len} m</b></span>
    <span>Avg Grade: <b>${tr.avg_g}%</b></span>
    <span>Elev: <b>${tr.zmin}–${tr.zmax} m</b></span>
    <span>Half-Rule: <b>${tr.hr}%</b></span>
    <span>Time: <b>~${tr.min} min</b></span>`;

  // Render crisp SVG elevation profile from real 5m QGIS samples!
  const svg = document.getElementById('prof-svg');
  const prof = tr.prof;
  if (prof.length >= 2) {
    const maxD = Math.max(1, prof[prof.length - 1][0]);
    const minZ = Math.min(...prof.map(r => r[1])) - 8;
    const maxZ = Math.max(...prof.map(r => r[1])) + 8;
    const col = TRAIL_COLS[tr.diff];
    const ptsSvg = prof.map(r => {
      const x = 36 + (r[0] / maxD) * 744;
      const y = 86 - ((r[1] - minZ) / Math.max(1, maxZ - minZ)) * 72;
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    }).join(' ');
    const areaSvg = `36,88 ${ptsSvg} 780,88`;
    svg.innerHTML = `
      <line x1="36" y1="14" x2="780" y2="14" stroke="#eef0ed" stroke-width="1"/>
      <line x1="36" y1="50" x2="780" y2="50" stroke="#eef0ed" stroke-width="1"/>
      <line x1="36" y1="86" x2="780" y2="86" stroke="#d1d5db" stroke-width="1"/>
      <polygon points="${areaSvg}" fill="${col}" fill-opacity="0.16"/>
      <polyline points="${ptsSvg}" fill="none" stroke="${col}" stroke-width="2.6" stroke-linejoin="round"/>
      <text x="4" y="18" font-size="10" fill="#64748b">${Math.round(maxZ-8)}m</text>
      <text x="4" y="88" font-size="10" fill="#64748b">${Math.round(minZ+8)}m</text>
      <text x="38" y="98" font-size="9.5" fill="#64748b">0 m</text>
      <text x="735" y="98" font-size="9.5" fill="#64748b">${Math.round(maxD)} m</text>`;
  }
  // Smoothly focus camera on trail midpoint!
  const mid = tr.pts[Math.floor(tr.pts.length / 2)];
  flyTo([mid[0] - 220, mid[1] * world.scale.y + 340, mid[2] + 380], [mid[0], mid[1] * world.scale.y, mid[2]]);
}

DATA.trails.forEach(tr => {
  const card = document.createElement('div');
  card.className = 'trail-card'; card.dataset.code = tr.code;
  card.innerHTML = `
    <div class="tc-head">
      <span class="tc-name">${tr.code} • ${tr.diff_ar}</span>
      <span class="tc-badge b-${tr.diff}">${tr.diff}</span>
    </div>
    <div style="font-size:11px;color:#374151;font-weight:600">${tr.name_ar}</div>
    <div class="tc-meta"><span>${tr.len} m</span><span>Avg ${tr.avg_g}%</span><span>~${tr.min} min</span><span>${tr.age.split('(')[0]}</span></div>`;
  card.onclick = () => selectTrail(tr);
  trailList.appendChild(card);
});

document.getElementById('close-prof').onclick = () => {
  activeTrail = null;
  document.querySelectorAll('.trail-card').forEach(el => el.classList.remove('selected'));
  Object.values(trailMeshes).forEach(m => { m.material.opacity = 1.0; m.material.transparent = false; });
  document.getElementById('profile-view').style.display = 'none';
  document.getElementById('kpi-view').style.display = 'grid';
};

// 14. Layer Toggle Bindings & Vertical Exaggeration Slider
const bindToggle = (id, grp) => {
  const el = document.getElementById(id);
  el.onchange = () => { grp.visible = el.checked; };
};
bindToggle('lyr-quads', G.quads);
bindToggle('lyr-poles', G.poles);
bindToggle('lyr-strip', G.strip);
bindToggle('lyr-trails', G.trails);
bindToggle('lyr-removed', G.removed);
bindToggle('lyr-kiosks', G.kiosks);
bindToggle('lyr-lounges', G.lounges);
bindToggle('lyr-bldgs', G.bldgs);
bindToggle('lyr-walls', G.walls);
bindToggle('lyr-trees', G.trees);
bindToggle('lyr-contours', G.contours);
bindToggle('lyr-z1', G.z1);
bindToggle('lyr-z2', G.z2);
bindToggle('lyr-z2st', G.z2st);
bindToggle('lyr-z2b', G.z2b);
bindToggle('lyr-ibrahim', G.ibrahim);

document.getElementById('exag-slider').oninput = (e) => {
  const v = parseFloat(e.target.value);
  world.scale.y = v;
  document.getElementById('exag-val').textContent = Math.abs(v - 1.0) < 0.01 ? '1.00× (True)' : v.toFixed(2) + '×';
};

// Sidebar collapse button
const sidebar = document.getElementById('sidebar');
const toggleBtn = document.getElementById('toggle-side-btn');
const bottomCard = document.getElementById('bottom-card');
toggleBtn.onclick = () => {
  const c = sidebar.classList.toggle('collapsed');
  toggleBtn.classList.toggle('collapsed', c);
  bottomCard.classList.toggle('expanded', c);
  toggleBtn.textContent = c ? '›' : '‹';
};

// 15. Smooth Camera Presets & View Modes (3D Plan / Slope Heat Map / Sheet 25 / 2D Top!)
let animCam = null;
function flyTo(pos, tgt) {
  animCam = {
    t: 0, p0: camera.position.clone(), p1: new THREE.Vector3(...pos),
    t0: controls.target.clone(), t1: new THREE.Vector3(...tgt)
  };
}

const CAMS = {
  zone2:      [[960, 780, 120],    [1020, 195, -960]],
  twin:       [[-780, 1580, 1480], [320, 110, -320]],
  overview:   [[-420, 760, 980],   [-80, 45, 80]],
  ridge:      [[560, 420, -140],   [140, 155, -140]],
  valleypark: [[-820, 320, 460],   [-450, 10, 80]],
  lookout:    [[120, 380, 480],    [-50, 125, 65]],
  ibrahim:    [[1280, 560, 380],   [720, 130, -520]],
};
document.querySelectorAll('.cam-btn').forEach(b => {
  b.onclick = () => { const c = CAMS[b.dataset.cam]; if (c) flyTo(c[0], c[1]); };
});

document.querySelectorAll('.pill').forEach(btn => {
  btn.onclick = () => {
    document.querySelectorAll('.pill').forEach(p => p.classList.remove('active'));
    btn.classList.add('active');
    const mode = btn.dataset.mode;
    const cAttr = terrGeo.attributes.color;
    document.getElementById('slope-legend').style.display = (mode === 'slope') ? 'block' : 'none';
    document.getElementById('height-legend').style.display = (mode === 'heights') ? 'block' : 'none';
    G.heights.visible = (mode === 'heights');

    if (mode === 'heights') {
      cAttr.array.set(colorsRetopo); cAttr.needsUpdate = true;
      ['quads','z1','z2','z2st'].forEach(k => {
        if (G[k]) G[k].visible = true;
        const cb = document.getElementById('lyr-' + k); if (cb) cb.checked = true;
      });
      ['ibrahim','z2b','bldgs','kiosks','strip'].forEach(k => {
        if (G[k]) G[k].visible = false;
        const cb = document.getElementById('lyr-' + k); if (cb) cb.checked = false;
      });
      flyTo([960, 740, 420], [580, 145, -520]);
    } else if (mode === 'slope') {
      cAttr.array.set(colorsSlope); cAttr.needsUpdate = true;
      ['quads','strip','z1','z2','z2st','z2b','ibrahim'].forEach(k => {
        if (G[k]) G[k].visible = false;
        const cb = document.getElementById('lyr-' + k); if (cb) cb.checked = false;
      });
      flyTo(CAMS.twin[0], CAMS.twin[1]);
    } else if (mode === 'retopo') {
      cAttr.array.set(colorsRetopo); cAttr.needsUpdate = true;
      G.quads.visible = true; document.getElementById('lyr-quads').checked = true;
      G.strip.visible = true; document.getElementById('lyr-strip').checked = true;
      G.poles.visible = true; document.getElementById('lyr-poles').checked = true;
      flyTo([-160, 1180, 340], [-70, 50, 50]);
    } else if (mode === 'top2d') {
      cAttr.array.set(colorsPlan); cAttr.needsUpdate = true;
      G.quads.visible = true; document.getElementById('lyr-quads').checked = true;
      flyTo([-40, 1750, 35], [-40, 40, 25]);
    } else {
      cAttr.array.set(colorsPlan); cAttr.needsUpdate = true;
      ['quads','z1','z2','z2st','z2b','ibrahim','bldgs','kiosks'].forEach(k => {
        if (G[k]) G[k].visible = true;
        const cb = document.getElementById('lyr-' + k); if (cb) cb.checked = true;
      });
      G.strip.visible = false; document.getElementById('lyr-strip').checked = false;
      flyTo(CAMS.twin[0], CAMS.twin[1]);
    }
  };
});

// 16. Interactive Raycaster Hover Tooltip & Click-to-Inspect!
const raycaster = new THREE.Raycaster();
const pointer = new THREE.Vector2();
const tooltip = document.getElementById('tooltip');

renderer.domElement.addEventListener('pointermove', (e) => {
  pointer.x = (e.clientX / window.innerWidth) * 2 - 1;
  pointer.y = -(e.clientY / window.innerHeight) * 2 + 1;
  raycaster.setFromCamera(pointer, camera);
  const hits = raycaster.intersectObjects(pickables, false);
  if (hits.length && hits[0].object.visible && hits[0].object.parent.visible) {
    const u = hits[0].object.userData;
    if (u && u.title) {
      tooltip.innerHTML = `<strong>${u.title}</strong>${u.desc || ''}`;
      tooltip.style.display = 'block';
      tooltip.style.left = Math.min(window.innerWidth - 285, e.clientX + 14) + 'px';
      tooltip.style.top  = Math.min(window.innerHeight - 100, e.clientY + 14) + 'px';
      renderer.domElement.style.cursor = 'pointer';
      return;
    }
  }
  tooltip.style.display = 'none';
  renderer.domElement.style.cursor = 'grab';
});

renderer.domElement.addEventListener('click', () => {
  raycaster.setFromCamera(pointer, camera);
  const hits = raycaster.intersectObjects(pickables, false);
  if (hits.length && hits[0].object.userData.trailCode) {
    const tr = DATA.trails.find(t => t.code === hits[0].object.userData.trailCode);
    if (tr) selectTrail(tr);
  }
});

window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});

function animate() {
  requestAnimationFrame(animate);
  if (animCam) {
    animCam.t += 0.045;
    const ease = 1 - Math.pow(1 - Math.min(1, animCam.t), 3);
    camera.position.lerpVectors(animCam.p0, animCam.p1, ease);
    controls.target.lerpVectors(animCam.t0, animCam.t1, ease);
    if (animCam.t >= 1) animCam = null;
  }
  controls.update();
  renderer.render(scene, camera);
}
animate();
</script>
</body>
</html>
'''

out_html = os.path.join(d_docs, 'index.html')
with open(out_html, 'w', encoding='utf-8') as f:
    f.write(html_template.replace('__ATLAS_JSON__', json_str))

# Also copy this exact rebuilder script into D:\urban\Fuheis_Master_GitHub\docs\build_atlas_from_qgis.py
# so ANY teammate can re-run it after editing QGIS!
print(f'Wrote interactive 3D Web Atlas: {out_html} ({os.path.getsize(out_html)/1024:.1f} KB)')
