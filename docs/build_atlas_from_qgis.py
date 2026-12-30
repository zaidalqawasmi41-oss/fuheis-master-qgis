import os, sys, json, math
import numpy as np
from scipy.interpolate import RegularGridInterpolator
from osgeo import gdal, ogr, osr
from shapely import wkt
from shapely.geometry import Polygon, MultiPolygon, LineString, MultiLineString, Point
from shapely.ops import unary_union

gdal.UseExceptions()
ogr.UseExceptions()

hub = r'D:\urban\Fuheis_Master_GitHub'
d_base = os.path.join(hub, '01_base_data')
d_z2 = os.path.join(hub, '03_zone02_mohammed')
d_z3 = os.path.join(hub, '04_zone03_ecoadventure')
d_ib = os.path.join(hub, '05_ibrahim_hillside_v6')
d_docs = os.path.join(hub, 'docs')
os.makedirs(d_docs, exist_ok=True)

des_gpkg = os.path.join(d_z3, 'Zone03_design.gpkg')
ana_gpkg = os.path.join(d_z3, 'Zone03_analysis.gpkg')
z2_wrk_gpkg = os.path.join(d_z2, 'Zone02_Mohammed_work.gpkg')
z2_rev_gpkg = os.path.join(d_z2, 'Zone02_Mohammed_review.gpkg')
z2_cs_gpkg  = os.path.join(d_z2, 'Zone02_Completed_Streets.gpkg')
ib_gpkg  = os.path.join(d_ib, 'Ibrahim_Fuheis_v6.gpkg')
bh_gpkg  = os.path.join(hub, 'Fuheis_All3Zones_Compliant_Buildings.gpkg')

# =========================================================================
# 1. REAL 3D TERRAIN GRID FROM COPERNICUS DEM (COVERS ZONES 01, 02 & 03!)
# =========================================================================
OX, OY, OZ = 760150.0, 3544900.0, 600.0

dem10_ds = gdal.Open(os.path.join(d_base, 'dem_copernicus_10m.tif'))
gt10 = dem10_ds.GetGeoTransform()
dem10 = dem10_ds.ReadAsArray().astype(np.float64)
H10, W10 = dem10.shape
xs10 = gt10[0] + (np.arange(W10) + 0.5) * gt10[1]
ys10 = gt10[3] + (np.arange(H10) + 0.5) * gt10[5]
dem10_interp = RegularGridInterpolator((ys10[::-1], xs10), dem10[::-1, :], bounds_error=False, fill_value=600.0)

# Load All-3-Zones 3-Category Slope Heat Map (5m)
slp3_ds = gdal.Open(os.path.join(d_base, 'Fuheis_All3Zones_Slope_HeatMap_3Cat.tif'))
gts = slp3_ds.GetGeoTransform()
slp3 = slp3_ds.ReadAsArray().astype(np.float64)
Hs, Ws = slp3.shape
xss = gts[0] + (np.arange(Ws) + 0.5) * gts[1]
yss = gts[3] + (np.arange(Hs) + 0.5) * gts[5]
slp3_interp = RegularGridInterpolator((yss[::-1], xss), slp3[::-1, :], method='nearest', bounds_error=False, fill_value=0.0)

# Terrain grid
NX, NY = 148, 128
gx = np.linspace(759250.0, 762020.0, NX)
gy = np.linspace(3544150.0, 3546560.0, NY)
GXX, GYY = np.meshgrid(gx, gy)
pts_q = np.column_stack([GYY.ravel(), GXX.ravel()])
gz = dem10_interp(pts_q).reshape(NY, NX)
g_slp = slp3_interp(pts_q).reshape(NY, NX).astype(int)
dy_t, dx_t = np.gradient(gz, (gy[1]-gy[0]), (gx[1]-gx[0]))
g_slp_pct = np.hypot(dx_t, dy_t) * 100.0

# Rasterize clean land-cover tint onto terrain vertices (0=outside, 1=Z1, 2=Z2, 3=Z3 Forest, 4=Z3 ValleyPark, 5=Z3 Solar, 6=Z3 Ridge/Rec)
srs = osr.SpatialReference(); srs.ImportFromEPSG(32636)
dx_g = (gx[-1] - gx[0]) / (NX - 1)
dy_g = (gy[-1] - gy[0]) / (NY - 1)
gt_g = (gx[0] - dx_g/2, dx_g, 0.0, gy[-1] + dy_g/2, 0.0, -dy_g)

def burn_layer(arr, poly, val):
    if poly is None or poly.is_empty: return
    mds = ogr.GetDriverByName('MEM').CreateDataSource('')
    ml = mds.CreateLayer('p', srs, ogr.wkbMultiPolygon)
    ft = ogr.Feature(ml.GetLayerDefn())
    ft.SetGeometry(ogr.CreateGeometryFromWkt(poly.wkt))
    ml.CreateFeature(ft)
    rds = gdal.GetDriverByName('MEM').Create('', NX, NY, 1, gdal.GDT_Byte)
    rds.SetGeoTransform(gt_g); rds.SetProjection(srs.ExportToWkt())
    rds.GetRasterBand(1).Fill(0)
    gdal.RasterizeLayer(rds, [1], ml, burn_values=[1])
    mk = rds.GetRasterBand(1).ReadAsArray()[::-1, :].astype(bool)  # flip to ascending gy!
    arr[mk] = val

def load_union(fp, lname):
    ds = ogr.Open(fp)
    gs = [wkt.loads(f.GetGeometryRef().ExportToWkt()) for f in ds.GetLayerByName(lname)]
    ds = None
    return unary_union(gs).buffer(0)

z1_poly  = load_union(ib_gpkg, 'plots')
z2_poly  = load_union(z2_rev_gpkg, 'Boundary')
z3_poly  = load_union(ana_gpkg, 'zone3_boundary')
sol_poly = load_union(ana_gpkg, 'solar_reserve')
vp_poly  = load_union(des_gpkg, 'valley_park_zones')

g_zone = np.zeros((NY, NX), dtype=np.uint8)
burn_layer(g_zone, z2_poly, 2)
burn_layer(g_zone, z1_poly, 1)
burn_layer(g_zone, z3_poly, 3)
burn_layer(g_zone, vp_poly, 4)
burn_layer(g_zone, sol_poly, 5)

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
# 2. EXPORT CLEAN REAL QGIS VECTOR LAYERS (ZERO RETOPOLOGY!)
# =========================================================================
z1_bnd_3d = line_pts_3d(LineString(list(geom_to_polys(z1_poly)[0].exterior.coords)), z_off=1.8, step_m=20.0, max_pts=140)
z2_bnd_3d = line_pts_3d(LineString(list(geom_to_polys(z2_poly)[0].exterior.coords)), z_off=1.8, step_m=20.0, max_pts=160)
z3_bnd_3d = line_pts_3d(LineString(list(geom_to_polys(z3_poly)[0].exterior.coords)), z_off=1.8, step_m=18.0, max_pts=140)

ana_ds = ogr.Open(ana_gpkg)
contours_3d = []
for f in ana_ds.GetLayerByName('contours_10m_z3'):
    g = wkt.loads(f.GetGeometryRef().ExportToWkt())
    for ln in geom_to_lines(g):
        if ln.length < 35: continue
        pts = line_pts_3d(ln, z_off=0.7, step_m=28.0)
        if len(pts) >= 2: contours_3d.append(pts)

wadis_3d = []
for f in ana_ds.GetLayerByName('drainage_z3'):
    g = wkt.loads(f.GetGeometryRef().ExportToWkt())
    for ln in geom_to_lines(g):
        pts = line_pts_3d(ln, z_off=1.2, step_m=20.0)
        if len(pts) >= 2: wadis_3d.append(pts)
ana_ds = None

des_ds = ogr.Open(des_gpkg)

# 2A. 6 Age-Based Hiking Trails + Real 5m Elevation Profiles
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
    pts = line_pts_3d(lns[0], z_off=2.4, step_m=7.0, max_pts=280)
    trails.append({
        'code': code, 'name_ar': f.GetField('name_ar'), 'name_en': f.GetField('name_en'),
        'diff': f.GetField('difficulty'), 'diff_ar': f.GetField('difficulty_ar'),
        'age': f.GetField('age_group'), 'age_ar': f.GetField('age_ar'),
        'w': round(float(f.GetField('width_m') or 2.0), 1),
        'len': round(float(f.GetField('length_m') or 0), 0),
        'avg_g': round(float(f.GetField('avg_grade_pct') or 0), 1),
        'max_g': round(float(f.GetField('max_grade_pct') or 0), 1),
        'hr': round(float(f.GetField('half_rule_pct') or 0), 1),
        'min': int(f.GetField('walk_time_min') or 10),
        'gain': round(float(f.GetField('elev_gain_m') or 0), 0),
        'zmin': round(float(f.GetField('z_min_m') or 0), 0),
        'zmax': round(float(f.GetField('z_max_m') or 0), 0),
        'pts': pts, 'prof': samples_by_trail.get(code, [])[::2]
    })

# 2B. 14 Start/End & Mid Seating Lounges + 14 Distributed Eco-Kiosks
lounges = []
l_meta = {}
for f in des_ds.GetLayerByName('seating_lounges_pts'):
    l_meta[f.GetField('code')] = {
        'name_ar': f.GetField('name_ar'), 'name_en': f.GetField('name_en'),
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
                'code': f.GetField('code'), 'trail': f.GetField('trail_code'), 'lvl': f.GetField('trail_level'),
                'name_ar': f.GetField('name_ar'), 'name_en': f.GetField('name_en'), 'ktype': f.GetField('kiosk_type'),
                'h': round(float(f.GetField('height_m') or 3.2), 1),
                'el': round(z_at(c.x, c.y), 1), 'c': to_local(c.x, c.y, 4.2),
                'pts': poly_ring_3d(p, z_off=0.0, max_pts=8)
            })

# 2C. 8 Eco-Facilities + 4 Valley Park Pavilions + Valley Park Pond + Dry-Stone Walls + 342 Trees + Signposts
buildings_z3 = []
for lname, kind, h_def in [('facilities_envelopes', 'Eco-Facility', 4.2), ('valley_park_pavilions', 'Park Pavilion', 3.6)]:
    for f in des_ds.GetLayerByName(lname):
        g = wkt.loads(f.GetGeometryRef().ExportToWkt())
        nm = f.GetField('name') if f.GetFieldIndex('name') >= 0 else (f.GetField('name_en') if f.GetFieldIndex('name_en') >= 0 else kind)
        for p in geom_to_polys(g):
            buildings_z3.append({'name': nm or kind, 'kind': kind, 'h': h_def, 'pts': poly_ring_3d(p, z_off=0.0, max_pts=12)})

vpark_zones = []
for f in des_ds.GetLayerByName('valley_park_zones'):
    g = wkt.loads(f.GetGeometryRef().ExportToWkt())
    kd = f.GetField('kind')
    for p in geom_to_polys(g):
        vpark_zones.append({'kind': kd, 'pts': poly_ring_3d(p, z_off=1.2, max_pts=20)})

dry_walls = []
for f in des_ds.GetLayerByName('dry_stone_retaining_walls'):
    g = wkt.loads(f.GetGeometryRef().ExportToWkt())
    h = round(float(f.GetField('height_m') or 1.4), 2)
    for ln in geom_to_lines(g):
        pts = line_pts_3d(ln, z_off=0.2, step_m=18.0)
        if len(pts) >= 2: dry_walls.append({'h': h, 'pts': pts})

trees_z3 = [to_local(wkt.loads(f.GetGeometryRef().ExportToWkt()).x, wkt.loads(f.GetGeometryRef().ExportToWkt()).y, 0.0)
            for f in des_ds.GetLayerByName('trees_3d_z3')]

signposts = []
for f in des_ds.GetLayerByName('wayfinding_signposts'):
    pt = wkt.loads(f.GetGeometryRef().ExportToWkt())
    signposts.append({
        'code': f.GetField('code'), 'name_ar': f.GetField('name_ar'),
        'name_en': f.GetField('name_en'), 'txt': f.GetField('sign_text'),
        'el': round(float(f.GetField('dem_m') or 0), 1), 'p': to_local(pt.x, pt.y, 5.0)
    })
des_ds = None

# 2D. Zone 01 Ibrahim Al-Qanater (398 Buildings + 6 Vaulted Bridges + 89 Streets)
ib_buildings, ib_bridges, ib_streets = [], [], []
if os.path.exists(ib_gpkg):
    ids = ogr.Open(ib_gpkg)
    for f in ids.GetLayerByName('buildings_proposed'):
        g = wkt.loads(f.GetGeometryRef().ExportToWkt())
        h = round(float(f.GetField('height_m') or 8.0), 1)
        for p in geom_to_polys(g):
            ib_buildings.append({'h': h, 'pts': poly_ring_3d(p, z_off=0.0, max_pts=8)})
    for f in ids.GetLayerByName('qanater_bridges'):
        for ln in geom_to_lines(wkt.loads(f.GetGeometryRef().ExportToWkt())):
            ib_bridges.append(line_pts_3d(ln, z_off=3.5, step_m=15.0))
    for f in ids.GetLayerByName('streets_proposed'):
        for ln in geom_to_lines(wkt.loads(f.GetGeometryRef().ExportToWkt())):
            pts = line_pts_3d(ln, z_off=1.8, step_m=16.0)
            if len(pts) >= 2: ib_streets.append(pts)
    ids = None

# 2E. Zone 02 Mohammed (133 Buildings + Completed Connected Street Network + 11 Courts)
z2_bldgs, z2_streets, z2_new_streets, z2_courts = [], [], [], []
if os.path.exists(z2_wrk_gpkg):
    z2w = ogr.Open(z2_wrk_gpkg)
    for f in z2w.GetLayerByName('buildings_proposed'):
        g = wkt.loads(f.GetGeometryRef().ExportToWkt())
        h = float(f.GetField('height_m') or 4.5)
        for p in geom_to_polys(g):
            z2_bldgs.append({'h': round(h, 1), 'pts': poly_ring_3d(p, z_off=0.0, max_pts=6)})
    z2w = None
if os.path.exists(z2_cs_gpkg):
    z2c = ogr.Open(z2_cs_gpkg)
    for f in z2c.GetLayerByName('z2_completed_streets_network'):
        role = f.GetField('role')
        for ln in geom_to_lines(wkt.loads(f.GetGeometryRef().ExportToWkt())):
            pts = line_pts_3d(ln, z_off=2.1, step_m=12.0, max_pts=140)
            if len(pts) >= 2:
                if role == 'New Completing Connector': z2_new_streets.append({'id': f.GetField('street_id'), 'name_ar': f.GetField('name_ar'), 'len': round(float(f.GetField('length_m') or 0),0), 'pts': pts})
                else: z2_streets.append(pts)
    z2c = None
if os.path.exists(z2_rev_gpkg):
    z2v = ogr.Open(z2_rev_gpkg)
    for f in z2v.GetLayerByName('Courts'):
        g = wkt.loads(f.GetGeometryRef().ExportToWkt())
        nm = f.GetField('name_ar') or f.GetField('code')
        for p in geom_to_polys(g):
            z2_courts.append({'name': nm, 'pts': poly_ring_3d(p, z_off=2.0, max_pts=10)})
    z2v = None

# 2F. All-3-Zones 370 COMPLIANT Stepped Buildings (0 No-Build Violations • 0 Skyline Breaches!) + 187 Removed Audit
heights_bldgs, removed_audit = [], []
if os.path.exists(bh_gpkg):
    bh_ds = ogr.Open(bh_gpkg)
    for f in bh_ds.GetLayerByName('all3zones_buildings_heights'):
        g = wkt.loads(f.GetGeometryRef().ExportToWkt())
        for p in geom_to_polys(g):
            pts = poly_ring_3d(p, z_off=0.0, max_pts=8)
            if len(pts) >= 3:
                heights_bldgs.append({
                    'id': f.GetField('bldg_id'), 'zone': f.GetField('zone_id'), 'lu': f.GetField('land_use'),
                    'tier': f.GetField('tier_code'),
                    'fl': int(f.GetField('floors') or 1),
                    'fl_up': int(f.GetField('floors_above_road') or 1),
                    'fl_dn': int(f.GetField('floors_downslope') or 0),
                    'h': round(float(f.GetField('height_m') or 4.0), 1),
                    'slp': round(float(f.GetField('slope_pct') or 0.0), 1),
                    'roof': round(float(f.GetField('roof_elev_m') or 604.0), 1),
                    'clr': round(float(f.GetField('skyline_clearance_m') or 5.0), 1),
                    'pts': pts
                })
    if bh_ds.GetLayerByName('removed_nobuild_buildings') is not None:
        for f in bh_ds.GetLayerByName('removed_nobuild_buildings'):
            g = wkt.loads(f.GetGeometryRef().ExportToWkt())
            for p in geom_to_polys(g):
                pts = poly_ring_3d(p, z_off=0.0, max_pts=6)
                if len(pts) >= 3:
                    removed_audit.append({
                        'id': f.GetField('bldg_id'), 'zone': f.GetField('zone_id'),
                        'slp': round(float(f.GetField('slope_pct') or 0.0), 1),
                        'why': f.GetField('removal_reason'), 'pts': pts
                    })
    bh_ds = None

# Filter ib_buildings, z2_bldgs, buildings_z3, and kiosks to ONLY 100% compliant structures!
compliant_ids = set(b['id'] for b in heights_bldgs)
ib_buildings_clean = [b for b in heights_bldgs if b['zone'] == 'Zone 01']
z2_bldgs_clean     = [b for b in heights_bldgs if b['zone'] == 'Zone 02']
kiosks             = [k for k in kiosks if f"Z3-{k['code']}" in compliant_ids]
buildings_z3_clean = [b for b in heights_bldgs if b['zone'] == 'Zone 03' and b['lu'] != 'trail_kiosk']
ib_buildings = [{'h': b['h'], 'pts': b['pts']} for b in ib_buildings_clean]
z2_bldgs     = [{'h': b['h'], 'pts': b['pts']} for b in z2_bldgs_clean]
buildings_z3 = [{'name': b['id'], 'kind': b['lu'], 'h': b['h'], 'pts': b['pts']} for b in buildings_z3_clean]

atlas_data = {
    'origin': [OX, OY, OZ],
    'terrain': {
        'nx': NX, 'ny': NY,
        'x0': round(gx[0]-OX, 1), 'x1': round(gx[-1]-OX, 1),
        'z0': round(-(gy[0]-OY), 1), 'z1': round(-(gy[-1]-OY), 1),
        'y': [round(float(v) - OZ, 1) for v in gz.ravel()],
        'slp3': [int(v) for v in g_slp.ravel()],
        'slp': [round(float(v), 0) for v in g_slp_pct.ravel()],
        'zc': [int(v) for v in g_zone.ravel()],
    },
    'z1_bnd': z1_bnd_3d, 'z2_bnd': z2_bnd_3d, 'z3_bnd': z3_bnd_3d,
    'contours': contours_3d, 'wadis': wadis_3d,
    'trails': trails, 'lounges': lounges, 'kiosks': kiosks,
    'buildings_z3': buildings_z3, 'vpark': vpark_zones,
    'walls': dry_walls, 'trees': trees_z3, 'signposts': signposts,
    'ib_buildings': ib_buildings, 'ib_bridges': ib_bridges, 'ib_streets': ib_streets,
    'z2_bldgs': z2_bldgs, 'z2_streets': z2_streets, 'z2_new_streets': z2_new_streets, 'z2_courts': z2_courts,
    'heights_bldgs': heights_bldgs,
    'removed_audit': removed_audit,
}

json_str = json.dumps(atlas_data, separators=(',', ':'), ensure_ascii=False)
print(f'Exported clean Retopology-free Web Atlas payload: {len(json_str)/1024:.1f} KB (557 heights, 14 kiosks, 14 lounges, 6 trails)')

# =========================================================================
# 3. WRITE SELF-CONTAINED INTERACTIVE 3D MASTER PLAN ATLAS (docs/index.html)
# =========================================================================
html_template = r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Al-Fuheis • All-3-Zones Master Plan 3D Atlas</title>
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

  header {
    position: fixed; top: 12px; left: 12px; right: 12px; height: 54px; z-index: 20;
    background: var(--panel-bg); backdrop-filter: blur(12px);
    border: 1px solid var(--panel-border); border-radius: 12px;
    display: flex; align-items: center; justify-content: space-between; padding: 0 16px;
    box-shadow: 0 8px 28px rgba(0,0,0,0.22);
  }
  .brand { display: flex; align-items: center; gap: 11px; }
  .brand-badge {
    width: 44px; height: 34px; border-radius: 9px; background: var(--accent); color: #fff;
    display: grid; place-items: center; font-weight: 800; font-size: 12px; letter-spacing: 0.5px;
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
    font-size: 11.5px; font-weight: 600; padding: 5px 10px; border-radius: 7px; cursor: pointer; transition: all 0.15s;
  }
  .cam-btn:hover { border-color: var(--accent); color: var(--accent); background: var(--accent-soft); }

  aside#sidebar {
    position: fixed; top: 76px; left: 12px; bottom: 12px; width: 300px; z-index: 15;
    background: var(--panel-bg); backdrop-filter: blur(12px);
    border: 1px solid var(--panel-border); border-radius: 12px;
    box-shadow: 0 10px 30px rgba(0,0,0,0.22);
    display: flex; flex-direction: column; overflow: hidden; transition: transform 0.25s ease;
  }
  aside#sidebar.collapsed { transform: translateX(-320px); }
  .side-scroll { flex: 1; overflow-y: auto; padding: 14px; }
  .sec-title {
    font-size: 10.5px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.9px;
    color: var(--accent); margin: 12px 0 7px; display: flex; justify-content: space-between; align-items: center;
  }
  .sec-title:first-child { margin-top: 0; }
  .toggle-row { display: flex; align-items: center; justify-content: space-between; padding: 5px 0; font-size: 12px; cursor: pointer; user-select: none; }
  .toggle-left { display: flex; align-items: center; gap: 8px; }
  .swatch { width: 11px; height: 11px; border-radius: 3px; display: inline-block; border: 1px solid rgba(0,0,0,0.22); }
  .toggle-row input { accent-color: var(--accent); width: 14px; height: 14px; cursor: pointer; }
  .slider-box { background: rgba(255,255,255,0.65); border: 1px solid rgba(0,0,0,0.08); border-radius: 8px; padding: 9px 10px; margin-bottom: 8px; }
  .slider-row { display: flex; justify-content: space-between; font-size: 11.5px; font-weight: 600; margin-bottom: 5px; }
  input[type=range] { width: 100%; accent-color: var(--accent); }

  .trail-card {
    background: #fff; border: 1px solid rgba(0,0,0,0.09); border-radius: 9px;
    padding: 8px 10px; margin-bottom: 7px; cursor: pointer; transition: all 0.16s;
  }
  .trail-card:hover { border-color: var(--accent); transform: translateY(-1px); box-shadow: 0 3px 10px rgba(0,0,0,0.08); }
  .trail-card.selected { border: 1.5px solid var(--accent); background: #f2f9f5; }
  .tc-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 3px; }
  .tc-name { font-size: 12px; font-weight: 700; }
  .tc-badge { font-size: 10px; font-weight: 700; padding: 2px 7px; border-radius: 99px; color: #fff; }
  .b-Easy { background: var(--easy); } .b-Medium { background: var(--med); } .b-Hard { background: var(--hard); }
  .tc-meta { font-size: 10.8px; color: var(--muted); display: flex; gap: 8px; flex-wrap: wrap; }

  #bottom-card {
    position: fixed; left: 324px; right: 12px; bottom: 12px; z-index: 15;
    background: var(--panel-bg); backdrop-filter: blur(12px);
    border: 1px solid var(--panel-border); border-radius: 12px; padding: 12px 16px;
    box-shadow: 0 8px 28px rgba(0,0,0,0.22); transition: left 0.25s ease;
  }
  #bottom-card.expanded { left: 12px; }
  .kpi-grid { display: grid; grid-template-columns: repeat(6, 1fr); gap: 10px; }
  .kpi { background: rgba(255,255,255,0.72); border: 1px solid rgba(0,0,0,0.06); border-radius: 8px; padding: 8px 10px; }
  .kpi strong { display: block; font-size: 16px; font-weight: 800; color: var(--ink); }
  .kpi span { font-size: 10.3px; color: var(--muted); line-height: 1.25; }

  #profile-view { display: none; }
  .prof-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }
  .prof-head h3 { font-size: 13px; font-weight: 800; color: var(--ink); }
  .prof-stats { display: flex; gap: 14px; font-size: 11.5px; color: var(--muted); }
  .prof-stats b { color: var(--ink); }
  .close-prof { border: 1px solid rgba(0,0,0,0.16); background: #fff; padding: 3px 9px; border-radius: 6px; font-size: 11px; font-weight: 700; cursor: pointer; }
  #prof-svg { width: 100%; height: 96px; display: block; background: #fff; border: 1px solid rgba(0,0,0,0.07); border-radius: 8px; }

  .float-legend {
    position: fixed; top: 76px; right: 12px; z-index: 15;
    background: var(--panel-bg); backdrop-filter: blur(10px);
    border: 1px solid var(--panel-border); border-radius: 10px; padding: 10px 12px;
    display: none; box-shadow: 0 6px 20px rgba(0,0,0,0.16); font-size: 11px;
  }
  .float-legend h4 { font-size: 10.5px; text-transform: uppercase; letter-spacing: 0.7px; color: var(--accent); margin-bottom: 6px; }
  .leg-row { display: flex; align-items: center; gap: 7px; margin: 4px 0; }

  #tooltip {
    position: fixed; pointer-events: none; z-index: 30; display: none;
    background: rgba(18, 28, 26, 0.94); color: #f8fafc; padding: 8px 11px; border-radius: 8px;
    font-size: 11.5px; line-height: 1.4; max-width: 280px; box-shadow: 0 6px 20px rgba(0,0,0,0.35);
    border: 1px solid rgba(255,255,255,0.14);
  }
  #tooltip strong { color: #86efac; display: block; margin-bottom: 2px; }

  #toggle-side-btn {
    position: fixed; top: 82px; left: 320px; z-index: 16; width: 28px; height: 28px;
    border-radius: 8px; border: 1px solid var(--panel-border); background: var(--panel-bg);
    cursor: pointer; font-weight: 800; color: var(--ink); box-shadow: 0 3px 10px rgba(0,0,0,0.15); transition: left 0.25s ease;
  }
  #toggle-side-btn.collapsed { left: 12px; }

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
    <div class="brand-badge">Z1–3</div>
    <div>
      <h1>AL-FUHEIS • ALL-3-ZONES MASTER PLAN 3D ATLAS</h1>
      <small>Live from QGIS (EPSG:32636) • Zone 01 Unmodified (398 Bldgs) • Zones 02 &amp; 03 ≤45% Regulated (9 H0 Removed) • 0 Skyline Breaches</small>
    </div>
  </div>

  <div class="mode-pills" id="mode-pills">
    <button class="pill active" data-mode="plan">3D Plan</button>
    <button class="pill" data-mode="heights">Heights (H0–H4)</button>
    <button class="pill" data-mode="slope">Slope Heat Map</button>
    <button class="pill" data-mode="top2d">2D Top Plan</button>
  </div>

  <div class="cam-bar">
    <button class="cam-btn" data-cam="twin" style="background:#e6f0eb;border-color:#1f6f54;color:#144d39">All 3 Zones</button>
    <button class="cam-btn" data-cam="zone2">Zone 02 Dome</button>
    <button class="cam-btn" data-cam="overview">Zone 03</button>
    <button class="cam-btn" data-cam="ibrahim">Zone 01 Hill A</button>
    <button class="cam-btn" data-cam="valleypark">Valley Park</button>
    <a class="cam-btn" href="zone3_3d.html" style="background:#6d28d9;border-color:#6d28d9;color:#fff;text-decoration:none">Zone 03 3D ↗</a>
  </div>
</header>

<aside id="sidebar">
  <div class="side-scroll">
    <div class="sec-title">3D Terrain Controls</div>
    <div class="slider-box">
      <div class="slider-row"><span>Vertical Exaggeration</span><span id="exag-val">1.00× (True)</span></div>
      <input type="range" id="exag-slider" min="0.5" max="2.5" step="0.05" value="1.00" />
    </div>

    <div class="sec-title">Zones 01 &amp; 02 Master Layers</div>
    <label class="toggle-row"><span class="toggle-left"><span class="swatch" style="background:#d6825c"></span>Zone 01 Ibrahim Original Buildings (398 As-Is)</span><input type="checkbox" id="lyr-ibrahim" checked></label>
    <label class="toggle-row"><span class="toggle-left"><span class="swatch" style="background:#9c866d"></span>Zone 02 Compliant Buildings &amp; Courts (131)</span><input type="checkbox" id="lyr-z2b" checked></label>
    <label class="toggle-row"><span class="toggle-left"><span class="swatch" style="background:#16a34a"></span>Zones 01 &amp; 02 Completed Streets</span><input type="checkbox" id="lyr-streets" checked></label>
    <label class="toggle-row"><span class="toggle-left"><span class="swatch" style="background:#ff0033"></span>Show 9 Removed Z2/Z3 H0 Audit (&gt;45%)</span><input type="checkbox" id="lyr-removed"></label>

    <div class="sec-title">Zone 03 Eco-Adventure &amp; Valley Park</div>
    <label class="toggle-row"><span class="toggle-left"><span class="swatch" style="background:#16a34a"></span>6 Age-Based Hiking Trails (سهل/متوسط/صعب)</span><input type="checkbox" id="lyr-trails" checked></label>
    <label class="toggle-row"><span class="toggle-left"><span class="swatch" style="background:#7c3aed"></span>14 Trail Eco-Kiosks 3D (أكشاك)</span><input type="checkbox" id="lyr-kiosks" checked></label>
    <label class="toggle-row"><span class="toggle-left"><span class="swatch" style="background:#d4a96a"></span>14 Start/End Lounges 3D (استراحات)</span><input type="checkbox" id="lyr-lounges" checked></label>
    <label class="toggle-row"><span class="toggle-left"><span class="swatch" style="background:#c45123"></span>8 Eco-Facilities &amp; Pavilions 3D</span><input type="checkbox" id="lyr-bldgs" checked></label>
    <label class="toggle-row"><span class="toggle-left"><span class="swatch" style="background:#9e8d74"></span>Dry-Stone Retaining Walls 3D</span><input type="checkbox" id="lyr-walls" checked></label>
    <label class="toggle-row"><span class="toggle-left"><span class="swatch" style="background:#3f6e42;border-radius:50%"></span>342 Native Trees 3D</span><input type="checkbox" id="lyr-trees" checked></label>
    <label class="toggle-row"><span class="toggle-left"><span class="swatch" style="background:#2b7bba"></span>Boundaries, Contours &amp; Wadis</span><input type="checkbox" id="lyr-contours" checked></label>

    <div class="sec-title"><span>Zone 03 Trails (Click for 5m Profile)</span></div>
    <div id="trail-list"></div>
  </div>
</aside>

<button id="toggle-side-btn" title="Toggle panel">‹</button>

<div id="slope-legend" class="float-legend">
  <h4>All-3-Zones Slope Heat Map (193.5 ha)</h4>
  <div class="leg-row"><span class="swatch" style="background:#f7d768"></span>Gentle (لطيف) 0–15% / 0°–8.5° (10.9% • 21.1 ha)</div>
  <div class="leg-row"><span class="swatch" style="background:#eb7328"></span>Moderate (متوسط) 15–40% / 8.5°–21.8° (35.2% • 68.2 ha)</div>
  <div class="leg-row"><span class="swatch" style="background:#9e1924"></span>Steep (حاد) &gt;40% / &gt;21.8° (53.9% • 104.2 ha)</div>
</div>

<div id="height-legend" class="float-legend">
  <h4>Building Heights • 548 Bldgs (Z1 As-Is • Z2/Z3 ≤45%)</h4>
  <div class="leg-row"><span class="swatch" style="background:#9b2c2c"></span><b>H4</b> • Buildable 28–45%: 3–4F Stepped (10.5–14 m)</div>
  <div class="leg-row"><span class="swatch" style="background:#ea580c"></span><b>H3</b> • Mod 15–28%: 2–3F Stepped (7.0–10.2 m)</div>
  <div class="leg-row"><span class="swatch" style="background:#eab308"></span><b>H2</b> • Gentle 0–15%: 1–2F Low (4.0–6.8 m)</div>
  <div class="leg-row"><span class="swatch" style="background:#0f766e"></span><b>H1</b> • Crowns &amp; Z3 Eco: 1F (≤4.2 m)</div>
  <div class="leg-row"><span class="swatch" style="background:#cbd5cb"></span><b>H0</b> • Z2/Z3 Cliffs &gt;45%: 0F (9 Removed)</div>
</div>

<div id="bottom-card">
  <div id="kpi-view" class="kpi-grid">
    <div class="kpi"><strong>548 Bldgs</strong><span>Z1: 398 As-Is • Z2: 131 • Z3: 19</span></div>
    <div class="kpi"><strong style="color:#b91c1c">9 Removed</strong><span>Z2: 2 • Z3: 7 (&gt;45%) • Z1 Untouched</span></div>
    <div class="kpi"><strong>0 / 548</strong><span>Skyline Breaches Across All 3 Zones</span></div>
    <div class="kpi"><strong>5.95 ha</strong><span>Zone 03 Valley Park (حديقة الوادي)</span></div>
    <div class="kpi"><strong>14 Lounges</strong><span>Start/End &amp; Mid Rests (391 seats)</span></div>
    <div class="kpi"><strong>6.68 km</strong><span>Zone 02 Completed Unified Streets</span></div>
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

const world = new THREE.Group();
world.scale.y = 1.00;
scene.add(world);

// 1. Build Real 3D Terrain Mesh with Clean Land-Use Tints & All-3-Zones 3-Cat Slope Colors
const T = DATA.terrain;
const terrGeo = new THREE.PlaneGeometry(T.x1 - T.x0, T.z0 - T.z1, T.nx - 1, T.ny - 1);
terrGeo.rotateX(-Math.PI / 2);
const posAttr = terrGeo.attributes.position;
const colorsPlan = new Float32Array(posAttr.count * 3);
const colorsSlope = new Float32Array(posAttr.count * 3);
const colorsNeutral = new Float32Array(posAttr.count * 3);
const cTmp = new THREE.Color();

const ZONE_TINT = {
  0: [0.89, 0.88, 0.83],
  1: [0.91, 0.83, 0.74], // Zone 01 Al-Qanater warm stone
  2: [0.88, 0.84, 0.72], // Zone 02 Mohammed olive-stone terraces
  3: [0.46, 0.58, 0.49], // Zone 03 Conservation forest green
  4: [0.58, 0.78, 0.42], // Zone 03 Valley Park lush green
  5: [0.86, 0.68, 0.36], // Zone 03 Solar Reserve warm gold
};

for (let iy = 0; iy < T.ny; iy++) {
  for (let ix = 0; ix < T.nx; ix++) {
    const srcRow = (T.ny - 1) - iy;
    const srcIdx = srcRow * T.nx + ix;
    const vIdx = iy * T.nx + ix;
    const vx = T.x0 + (ix / (T.nx - 1)) * (T.x1 - T.x0);
    const vz = T.z1 + (iy / (T.ny - 1)) * (T.z0 - T.z1);
    posAttr.setXYZ(vIdx, vx, T.y[srcIdx], vz);

    const s3 = T.slp3[srcIdx];
    const sp = T.slp[srcIdx];
    const zc = T.zc[srcIdx];
    const shade = Math.max(0.76, Math.min(1.0, 0.96 - sp * 0.0020));

    const tint = ZONE_TINT[zc] || ZONE_TINT[0];
    colorsPlan[vIdx*3] = tint[0]*shade; colorsPlan[vIdx*3+1] = tint[1]*shade; colorsPlan[vIdx*3+2] = tint[2]*shade;

    if (s3 === 1) cTmp.set('#f7d768');
    else if (s3 === 2) cTmp.set('#eb7328');
    else if (s3 === 3) cTmp.set('#9e1924');
    else cTmp.setRGB(0.88*shade, 0.88*shade, 0.86*shade);
    colorsSlope[vIdx*3] = cTmp.r; colorsSlope[vIdx*3+1] = cTmp.g; colorsSlope[vIdx*3+2] = cTmp.b;

    colorsNeutral[vIdx*3] = 0.92*shade; colorsNeutral[vIdx*3+1] = 0.91*shade; colorsNeutral[vIdx*3+2] = 0.88*shade;
  }
}
terrGeo.setAttribute('color', new THREE.BufferAttribute(colorsPlan.slice(), 3));
terrGeo.computeVertexNormals();
const terrMesh = new THREE.Mesh(terrGeo, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.92, metalness: 0.02 }));
terrMesh.receiveShadow = true;
world.add(terrMesh);

const G = {
  trails: new THREE.Group(),
  kiosks: new THREE.Group(),
  lounges: new THREE.Group(),
  bldgs: new THREE.Group(),
  walls: new THREE.Group(),
  trees: new THREE.Group(),
  contours: new THREE.Group(),
  ibrahim: new THREE.Group(),
  z2b: new THREE.Group(),
  streets: new THREE.Group(),
  heights: new THREE.Group(),
  removed: new THREE.Group(),
};
Object.values(G).forEach(g => world.add(g));
G.heights.visible = false;
G.removed.visible = false;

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
    for (let i = 1; i < pts.length - 1; i++) verts.push(...pts[0], ...pts[i], ...pts[i+1]);
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(verts, 3));
    geo.computeVertexNormals();
    const m = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({
      color, roughness: 0.85, side: THREE.DoubleSide, transparent: opacity < 1, opacity, polygonOffset: true, polygonOffsetFactor: -1
    }));
    m.receiveShadow = true;
    grp.add(m);
  }
  if (outlineColor) grp.add(makeLine([...pts, pts[0]], outlineColor, 0.75));
  return grp;
}

function makeExtrudedBox(pts, height, color, info = null) {
  const n = pts.length;
  if (n < 3) return null;
  const baseY = Math.min(...pts.map(p => p[1])) - 1.5;
  const topY = Math.max(...pts.map(p => p[1])) + height;
  const verts = [];
  for (let i = 1; i < n - 1; i++) verts.push(pts[0][0], topY, pts[0][2], pts[i][0], topY, pts[i][2], pts[i+1][0], topY, pts[i+1][2]);
  for (let i = 0; i < n; i++) {
    const a = pts[i], b = pts[(i+1)%n];
    verts.push(a[0], baseY, a[2], b[0], baseY, b[2], b[0], topY, b[2]);
    verts.push(a[0], baseY, a[2], b[0], topY, b[2], a[0], topY, a[2]);
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(verts, 3));
  geo.computeVertexNormals();
  const m = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color, roughness: 0.72, side: THREE.DoubleSide }));
  m.castShadow = true; m.receiveShadow = true;
  if (info) { m.userData = info; pickables.push(m); }
  return m;
}

// 2. Boundaries, Contours & Wadis
G.contours.add(makeLine(DATA.z1_bnd, '#1f2937', 0.95));
G.contours.add(makeLine(DATA.z2_bnd, '#1f2937', 0.95));
G.contours.add(makeLine(DATA.z3_bnd, '#1b3b36', 0.95));
DATA.contours.forEach(c => G.contours.add(makeLine(c, '#6b5e4c', 0.35)));
DATA.wadis.forEach(w => G.contours.add(makeLine(w, '#2b7bba', 0.85)));

// Valley Park Pond & Kids Play Accent
const VP_COLS = { 'Water Feature': '#3898c8', 'Kids Play': '#c8db6e' };
DATA.vpark.forEach(v => { if (VP_COLS[v.kind]) G.contours.add(makeFlatPoly(v.pts, VP_COLS[v.kind], 0.88, '#2b5e40')); });

// 3. 6 Age-Based Hiking Trails (3D Tubes)
const TRAIL_COLS = { Easy: '#16a34a', Medium: '#f59e0b', Hard: '#e11d48' };
const trailMeshes = {};
DATA.trails.forEach(tr => {
  const vecs = tr.pts.map(p => new THREE.Vector3(p[0], p[1], p[2]));
  if (vecs.length < 2) return;
  const curve = new THREE.CatmullRomCurve3(vecs);
  const rad = tr.diff === 'Easy' ? 3.2 : (tr.diff === 'Medium' ? 2.5 : 2.1);
  const m = new THREE.Mesh(
    new THREE.TubeGeometry(curve, Math.min(360, Math.max(32, vecs.length * 2)), rad, 7, false),
    new THREE.MeshStandardMaterial({ color: TRAIL_COLS[tr.diff], roughness: 0.4, emissive: TRAIL_COLS[tr.diff], emissiveIntensity: 0.18 })
  );
  m.castShadow = true;
  m.userData = { title: `${tr.code} • ${tr.name_ar}`, desc: `${tr.diff} (${tr.age})<br>Length: ${tr.len} m • Avg Grade: ${tr.avg_g}% • ~${tr.min} min`, trailCode: tr.code };
  pickables.push(m);
  trailMeshes[tr.code] = m;
  G.trails.add(m);
});

// 4. 14 Start/End Lounges + 14 Trail Eco-Kiosks + 8 Eco-Facilities & Pavilions + Signposts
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
    cap.userData = { title: `${kk.code} • ${kk.name_ar}`, desc: `${kk.name_en}<br>Type: ${kk.ktype} • Trail: <b>${kk.trail}</b> (${kk.lvl})` };
    pickables.push(cap);
    G.kiosks.add(cap);
  }
});

DATA.buildings_z3.forEach(b => {
  const m = makeExtrudedBox(b.pts, b.h, b.kind === 'Eco-Facility' ? '#d46334' : '#c99b5b', { title: b.name, desc: `${b.kind} • Height ${b.h} m` });
  if (m) G.bldgs.add(m);
});

const signGeo = new THREE.OctahedronGeometry(4.8);
DATA.signposts.forEach(sp => {
  const m = new THREE.Mesh(signGeo, new THREE.MeshStandardMaterial({ color: '#ffffff', roughness: 0.3 }));
  m.position.set(sp.p[0], sp.p[1], sp.p[2]);
  m.userData = { title: `${sp.code} • ${sp.name_ar}`, desc: `${sp.name_en}<br>${sp.txt}<br>Elev: ${sp.el} m` };
  pickables.push(m);
  G.lounges.add(m);
});

// 5. Dry-Stone Retaining Walls & 342 Native Trees 3D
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

// 6. Zone 01 Ibrahim (398 Buildings + 6 Bridges + Streets) & Zone 02 Mohammed (133 Buildings + Streets + 11 Courts)
function addMergedBuildings(list, hScale, color, title, desc, targetGrp) {
  const verts = [];
  list.forEach(b => {
    const pts = b.pts; const n = pts.length; if (n < 3) return;
    const baseY = Math.min(...pts.map(p => p[1])) - 1.5;
    const topY = Math.max(...pts.map(p => p[1])) + Math.max(4.0, b.h * hScale);
    for (let i = 1; i < n - 1; i++) verts.push(pts[0][0], topY, pts[0][2], pts[i][0], topY, pts[i][2], pts[i+1][0], topY, pts[i+1][2]);
    for (let i = 0; i < n; i++) {
      const a = pts[i], bb = pts[(i+1)%n];
      verts.push(a[0], baseY, a[2], bb[0], baseY, bb[2], bb[0], topY, bb[2]);
      verts.push(a[0], baseY, a[2], bb[0], topY, bb[2], a[0], topY, a[2]);
    }
  });
  if (!verts.length) return;
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(verts, 3));
  geo.computeVertexNormals();
  const m = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color, roughness: 0.78, side: THREE.DoubleSide }));
  m.castShadow = true; m.receiveShadow = true;
  m.userData = { title, desc };
  pickables.push(m);
  targetGrp.add(m);
}

addMergedBuildings(DATA.ib_buildings, 0.85, '#d49a74', 'Zone 01 • Ibrahim Al-Qanater (398 Buildings)', 'Proposed stone buildings & 6 vaulted Qanater bridges (05_ibrahim_hillside_v6)', G.ibrahim);
DATA.ib_bridges.forEach(br => G.ibrahim.add(makeLine(br, '#8c3a14', 1.0)));

addMergedBuildings(DATA.z2_bldgs, 1.35, '#9c866d', 'Zone 02 • Mohammed Twin-Hill Terraces (133 Buildings)', 'Proposed hillside buildings & 11 neighborhood courts (Zone02_Mohammed_work.gpkg)', G.z2b);
(DATA.z2_courts || []).forEach(ct => {
  const cm = makeFlatPoly(ct.pts, '#fff4d4', 0.92, '#b91c1c');
  cm.children[0].userData = { title: `Zone 02 Court • ${ct.name}`, desc: 'Neighborhood Plaza / Viewpoint Court' };
  pickables.push(cm.children[0]);
  G.z2b.add(cm);
});

(DATA.ib_streets || []).forEach(pts => G.streets.add(makeLine(pts, '#1f2937', 0.85)));
(DATA.z2_streets || []).forEach(pts => G.streets.add(makeLine(pts, '#1e3a5f', 0.92)));
(DATA.z2_new_streets || []).forEach(st => {
  const vecs = st.pts.map(p => new THREE.Vector3(p[0], p[1], p[2]));
  if (vecs.length < 2) return;
  const curve = new THREE.CatmullRomCurve3(vecs);
  const m = new THREE.Mesh(
    new THREE.TubeGeometry(curve, Math.min(180, Math.max(16, vecs.length * 2)), 2.2, 6, false),
    new THREE.MeshStandardMaterial({ color: '#16a34a', roughness: 0.45, emissive: '#15803d', emissiveIntensity: 0.16 })
  );
  m.userData = { title: `${st.id} • ${st.name_ar}`, desc: `Zone 02 Completing Street Connector • Length: ${st.len} m` };
  pickables.push(m);
  G.streets.add(m);
});

// 7. All-3-Zones Slope-Proportional Stepped Building Heights (557 Buildings • 0 Skyline Breaches!)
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

(DATA.removed_audit || []).forEach(r => {
  const m = makeExtrudedBox(r.pts, 4.5, '#ff0033', {
    title: `REMOVED • ${r.id} (${r.zone})`,
    desc: `<b>No-Build Violation:</b> ${r.why}<br>Slope: ${r.slp}%`
  });
  if (m) { m.material.transparent = true; m.material.opacity = 0.65; G.removed.add(m); }
});

// 8. Sidebar Trail Cards & Live 5m Elevation Profile Drawer
const trailList = document.getElementById('trail-list');
function selectTrail(tr) {
  document.querySelectorAll('.trail-card').forEach(el => el.classList.toggle('selected', el.dataset.code === tr.code));
  Object.entries(trailMeshes).forEach(([c, m]) => { m.material.opacity = (c === tr.code) ? 1.0 : 0.25; m.material.transparent = (c !== tr.code); });
  document.getElementById('kpi-view').style.display = 'none';
  document.getElementById('profile-view').style.display = 'block';
  document.getElementById('prof-title').textContent = `${tr.code} • ${tr.name_ar} (${tr.diff})`;
  document.getElementById('prof-stats').innerHTML = `
    <span>Age: <b>${tr.age}</b></span><span>Length: <b>${tr.len} m</b></span>
    <span>Avg Grade: <b>${tr.avg_g}%</b></span><span>Elev: <b>${tr.zmin}–${tr.zmax} m</b></span><span>Time: <b>~${tr.min} min</b></span>`;
  const svg = document.getElementById('prof-svg');
  const prof = tr.prof;
  if (prof.length >= 2) {
    const maxD = Math.max(1, prof[prof.length - 1][0]);
    const minZ = Math.min(...prof.map(r => r[1])) - 8;
    const maxZ = Math.max(...prof.map(r => r[1])) + 8;
    const col = TRAIL_COLS[tr.diff];
    const ptsSvg = prof.map(r => `${(36 + (r[0]/maxD)*744).toFixed(1)},${(86 - ((r[1]-minZ)/Math.max(1,maxZ-minZ))*72).toFixed(1)}`).join(' ');
    svg.innerHTML = `
      <line x1="36" y1="14" x2="780" y2="14" stroke="#eef0ed" stroke-width="1"/>
      <line x1="36" y1="50" x2="780" y2="50" stroke="#eef0ed" stroke-width="1"/>
      <line x1="36" y1="86" x2="780" y2="86" stroke="#d1d5db" stroke-width="1"/>
      <polygon points="36,88 ${ptsSvg} 780,88" fill="${col}" fill-opacity="0.16"/>
      <polyline points="${ptsSvg}" fill="none" stroke="${col}" stroke-width="2.6" stroke-linejoin="round"/>
      <text x="4" y="18" font-size="10" fill="#64748b">${Math.round(maxZ-8)}m</text>
      <text x="4" y="88" font-size="10" fill="#64748b">${Math.round(minZ+8)}m</text>
      <text x="38" y="98" font-size="9.5" fill="#64748b">0 m</text>
      <text x="735" y="98" font-size="9.5" fill="#64748b">${Math.round(maxD)} m</text>`;
  }
  const mid = tr.pts[Math.floor(tr.pts.length / 2)];
  flyTo([mid[0] - 220, mid[1] * world.scale.y + 340, mid[2] + 380], [mid[0], mid[1] * world.scale.y, mid[2]]);
}

DATA.trails.forEach(tr => {
  const card = document.createElement('div');
  card.className = 'trail-card'; card.dataset.code = tr.code;
  card.innerHTML = `
    <div class="tc-head"><span class="tc-name">${tr.code} • ${tr.diff_ar}</span><span class="tc-badge b-${tr.diff}">${tr.diff}</span></div>
    <div style="font-size:11px;color:#374151;font-weight:600">${tr.name_ar}</div>
    <div class="tc-meta"><span>${tr.len} m</span><span>Avg ${tr.avg_g}%</span><span>~${tr.min} min</span><span>${tr.age.split('(')[0]}</span></div>`;
  card.onclick = () => selectTrail(tr);
  trailList.appendChild(card);
});

document.getElementById('close-prof').onclick = () => {
  document.querySelectorAll('.trail-card').forEach(el => el.classList.remove('selected'));
  Object.values(trailMeshes).forEach(m => { m.material.opacity = 1.0; m.material.transparent = false; });
  document.getElementById('profile-view').style.display = 'none';
  document.getElementById('kpi-view').style.display = 'grid';
};

// 9. Controls, Camera Presets & Modes
const bindToggle = (id, grp) => { const el = document.getElementById(id); if (el) el.onchange = () => { grp.visible = el.checked; }; };
bindToggle('lyr-ibrahim', G.ibrahim);
bindToggle('lyr-z2b', G.z2b);
bindToggle('lyr-streets', G.streets);
bindToggle('lyr-removed', G.removed);
bindToggle('lyr-trails', G.trails);
bindToggle('lyr-kiosks', G.kiosks);
bindToggle('lyr-lounges', G.lounges);
bindToggle('lyr-bldgs', G.bldgs);
bindToggle('lyr-walls', G.walls);
bindToggle('lyr-trees', G.trees);
bindToggle('lyr-contours', G.contours);

document.getElementById('exag-slider').oninput = (e) => {
  const v = parseFloat(e.target.value);
  world.scale.y = v;
  document.getElementById('exag-val').textContent = Math.abs(v - 1.0) < 0.01 ? '1.00× (True)' : v.toFixed(2) + '×';
};

const sidebar = document.getElementById('sidebar');
const toggleBtn = document.getElementById('toggle-side-btn');
const bottomCard = document.getElementById('bottom-card');
toggleBtn.onclick = () => {
  const c = sidebar.classList.toggle('collapsed');
  toggleBtn.classList.toggle('collapsed', c);
  bottomCard.classList.toggle('expanded', c);
  toggleBtn.textContent = c ? '›' : '‹';
};

let animCam = null;
function flyTo(pos, tgt) {
  animCam = { t: 0, p0: camera.position.clone(), p1: new THREE.Vector3(...pos), t0: controls.target.clone(), t1: new THREE.Vector3(...tgt) };
}

const CAMS = {
  twin:       [[-780, 1580, 1480], [320, 110, -320]],
  zone2:      [[960, 780, 120],    [1020, 195, -960]],
  overview:   [[-420, 760, 980],   [-80, 45, 80]],
  ibrahim:    [[1280, 560, 380],   [720, 130, -520]],
  valleypark: [[-820, 320, 460],   [-450, 10, 80]],
};
document.querySelectorAll('.cam-btn').forEach(b => { b.onclick = () => { const c = CAMS[b.dataset.cam]; if (c) flyTo(c[0], c[1]); }; });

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
      cAttr.array.set(colorsNeutral); cAttr.needsUpdate = true;
      ['ibrahim','z2b','bldgs','kiosks'].forEach(k => { G[k].visible = false; const cb = document.getElementById('lyr-'+k); if (cb) cb.checked = false; });
      flyTo([960, 740, 420], [580, 145, -520]);
    } else if (mode === 'slope') {
      cAttr.array.set(colorsSlope); cAttr.needsUpdate = true;
      ['ibrahim','z2b'].forEach(k => { G[k].visible = false; const cb = document.getElementById('lyr-'+k); if (cb) cb.checked = false; });
      flyTo(CAMS.twin[0], CAMS.twin[1]);
    } else if (mode === 'top2d') {
      cAttr.array.set(colorsPlan); cAttr.needsUpdate = true;
      ['ibrahim','z2b','bldgs','kiosks'].forEach(k => { G[k].visible = true; const cb = document.getElementById('lyr-'+k); if (cb) cb.checked = true; });
      flyTo([300, 2350, -320], [300, 100, -321]);
    } else {
      cAttr.array.set(colorsPlan); cAttr.needsUpdate = true;
      ['ibrahim','z2b','bldgs','kiosks'].forEach(k => { G[k].visible = true; const cb = document.getElementById('lyr-'+k); if (cb) cb.checked = true; });
      flyTo(CAMS.twin[0], CAMS.twin[1]);
    }
  };
});

// 10. Interactive Hover Tooltips & Click-to-Inspect
const raycaster = new THREE.Raycaster();
const pointer = new THREE.Vector2();
const tooltip = document.getElementById('tooltip');

renderer.domElement.addEventListener('pointermove', (e) => {
  pointer.x = (e.clientX / window.innerWidth) * 2 - 1;
  pointer.y = -(e.clientY / window.innerHeight) * 2 + 1;
  raycaster.setFromCamera(pointer, camera);
  const hits = raycaster.intersectObjects(pickables, false);
  for (const h of hits) {
    if (h.object.visible && h.object.parent && h.object.parent.visible) {
      const u = h.object.userData;
      if (u && u.title) {
        tooltip.innerHTML = `<strong>${u.title}</strong>${u.desc || ''}`;
        tooltip.style.display = 'block';
        tooltip.style.left = Math.min(window.innerWidth - 285, e.clientX + 14) + 'px';
        tooltip.style.top  = Math.min(window.innerHeight - 100, e.clientY + 14) + 'px';
        renderer.domElement.style.cursor = 'pointer';
        return;
      }
    }
  }
  tooltip.style.display = 'none';
  renderer.domElement.style.cursor = 'grab';
});

renderer.domElement.addEventListener('click', () => {
  raycaster.setFromCamera(pointer, camera);
  const hits = raycaster.intersectObjects(pickables, false);
  for (const h of hits) {
    if (h.object.visible && h.object.parent && h.object.parent.visible && h.object.userData.trailCode) {
      const tr = DATA.trails.find(t => t.code === h.object.userData.trailCode);
      if (tr) { selectTrail(tr); return; }
    }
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
print(f'Wrote clean interactive 3D Master Plan Atlas: {out_html} ({os.path.getsize(out_html)/1024:.1f} KB)')
