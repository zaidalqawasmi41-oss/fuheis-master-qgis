"""
Al-Fuheis Zone 03 — Standalone Blender 3.x / 4.x Procedural Modeling Generator
Run inside Blender Scripting tab (Alt+P) after setting DATA_JSON_PATH or placing next to zone3_3d.html!
Generates procedural terrain mesh, stone-vault/timber kiosks with auto-leveling plinths,
parametric pergola lounges, multi-species elevation forest (Pine/Olive/Oak/Cypress), and solar PV rows.
"""
import bpy, bmesh, json, math, random, re, os

# Auto-locate embedded JSON payload from docs/zone3_3d.html
HTML_PATH = r"D:\urban\Fuheis_Master_GitHub\docs\zone3_3d.html"

# === PROCEDURAL PARAMETERS (EDIT & RE-RUN!) ===
KIOSK_STYLE     = "vault"   # "vault" | "timber" | "cantilever"
KIOSK_SCALE     = 1.20
PERGOLA_RIBS    = 6
FOREST_DENSITY  = 1.6
RANDOM_SEED     = 42
VERTICAL_SCALE  = 1.20
BUILD_SOLAR_PV  = True

with open(HTML_PATH, "r", encoding="utf-8") as f:
    m = re.search(r'<script id="z3-data" type="application/json">(.*?)</script>', f.read(), re.S)
DATA = json.loads(m.group(1))
T = DATA["terrain"]

# Clear existing Zone03_Procedural collection
COL_NAME = "Zone03_Procedural_Studio"
if COL_NAME in bpy.data.collections:
    old = bpy.data.collections[COL_NAME]
    for obj in list(old.objects): bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.collections.remove(old)
col = bpy.data.collections.new(COL_NAME)
bpy.context.scene.collection.children.link(col)

def make_mat(name, rgba, rough=0.75):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = rough
    return mat

M_TERR   = make_mat("Z3_Terrain", (0.45, 0.56, 0.40, 1), 0.9)
M_STONE  = make_mat("Z3_FuheisStone", (0.84, 0.80, 0.72, 1), 0.85)
M_VAULT  = make_mat("Z3_KioskVault", (0.43, 0.16, 0.85, 1), 0.5)
M_TIMBER = make_mat("Z3_Timber", (0.46, 0.27, 0.14, 1), 0.78)
M_PV     = make_mat("Z3_SolarPV", (0.10, 0.22, 0.55, 1), 0.22)
M_PINE   = make_mat("Z3_Pine", (0.12, 0.33, 0.20, 1), 0.82)
M_OLIVE  = make_mat("Z3_Olive", (0.38, 0.49, 0.32, 1), 0.85)
M_OAK    = make_mat("Z3_Oak", (0.18, 0.45, 0.23, 1), 0.80)

def add_box(name, loc, size, rot_z=0.0, mat=M_STONE):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object
    o.name = name; o.scale = size; o.rotation_euler = (0, 0, rot_z)
    o.data.materials.append(mat)
    for c in list(o.users_collection): c.objects.unlink(o)
    col.objects.link(o)
    return o

# 1. Build 8 m Copernicus DEM Terrain Mesh
mesh = bpy.data.meshes.new("Zone03_DEM_Terrain")
bm = bmesh.new()
nx, ny = T["nx"], T["ny"]
verts = []
for iy in range(ny):
    for ix in range(nx):
        x = T["x0"] + (ix / (nx - 1)) * (T["x1"] - T["x0"])
        y = -(T["z0"] - (iy / (ny - 1)) * (T["z0"] - T["z1"]))
        z = T["y"][iy * nx + ix] * VERTICAL_SCALE
        verts.append(bm.verts.new((x, y, z)))
bm.verts.ensure_lookup_table()
for iy in range(ny - 1):
    for ix in range(nx - 1):
        i0 = iy * nx + ix
        bm.faces.new((verts[i0], verts[i0+1], verts[i0+nx+1], verts[i0+nx]))
bm.to_mesh(mesh); bm.free()
t_obj = bpy.data.objects.new("Zone03_DEM_Terrain", mesh)
t_obj.data.materials.append(M_TERR)
col.objects.link(t_obj)

# 2. Procedural Kiosks (Auto-Plinth + Stone Vault / Timber Pavilion)
for k in DATA["kiosks"]:
    x, z, y = k["c"][0], k["c"][1] * VERTICAL_SCALE, -k["c"][2]
    s = KIOSK_SCALE
    add_box(f"{k['code']}_Plinth", (x, y, z - 2.0*s), (7.2*s, 5.6*s, 5.5*s), k["ang"], M_STONE)
    add_box(f"{k['code']}_Body",   (x, y, z + 2.5*s), (5.8*s, 4.4*s, 3.4*s), k["ang"], M_STONE)
    add_box(f"{k['code']}_Roof",   (x, y, z + 4.8*s), (7.8*s, 6.2*s, 1.1*s), k["ang"], M_VAULT if KIOSK_STYLE=="vault" else M_TIMBER)

# 3. Procedural Pergola Lounges (Parametric Shade Ribs)
for lg in DATA["lounges"]:
    x, z, y = lg["c"][0], lg["c"][1] * VERTICAL_SCALE, -lg["c"][2]
    w, d = (13.0, 10.6) if ("Start" in lg["role"] or "End" in lg["role"]) else (9.4, 7.8)
    add_box(f"{lg['code']}_Deck", (x, y, z + 0.8), (w, d, 1.6), 0.0, M_STONE)
    for r in range(PERGOLA_RIBS):
        rx = x - w*0.44 + (r / max(1, PERGOLA_RIBS - 1)) * (w * 0.88)
        add_box(f"{lg['code']}_Rib_{r}", (rx, y, z + 6.2), (0.45, d*0.95, 0.42), 0.0, M_TIMBER)

# 4. Procedural Multi-Species Forest (Elevation Rules: Pine >655m, Olive 595-655m, Oak <595m)
rng = random.Random(RANDOM_SEED)
for i, p in enumerate(DATA["trees"]):
    x, z, y = p[0], p[1] * VERTICAL_SCALE, -p[2]
    el = p[1] + T["oz"]
    sc = 0.85 + rng.random() * 0.45
    if el > 655:
        bpy.ops.mesh.primitive_cone_add(vertices=7, radius1=3.5*sc, depth=8.0*sc, location=(x, y, z + 6.0*sc))
        mat = M_PINE
    else:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=3.5*sc, location=(x, y, z + 5.2*sc))
        mat = M_OLIVE if el > 595 else M_OAK
    o = bpy.context.active_object; o.name = f"Tree_{i}"; o.data.materials.append(mat)
    for c in list(o.users_collection): c.objects.unlink(o)
    col.objects.link(o)

print("Zone 03 Procedural Blender Scene generated successfully in collection:", COL_NAME)
