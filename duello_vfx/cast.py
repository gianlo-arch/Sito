"""Cast del duello: due pistoleri MPFB costruiti con il generatore di «La soglia del vento»
(corpo, rig, occhi, espressioni FACS, costume ricavato dal corpo), con volti realistici da western,
spolverino, cappello da cowboy, cinturone con cartucce, fondina e revolver modellati da codice.

Convenzioni MPFB (spazio armatura): il modello guarda -Y, la sua sinistra è +X, l'alto è +Z.
"""
import math
import random
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Matrix, Quaternion, Vector

ROOT = Path(__file__).resolve().parent
LSV = ROOT.parent / "la_soglia_del_vento"
sys.path.insert(0, str(LSV))
from lib import actors as A  # noqa: E402
from lib import common as C  # noqa: E402
from lib import posing as P  # noqa: E402

# --------------------------------------------------------------------------- disegno dei personaggi
# Lo straniero (a sinistra, vince): cappello e spolverino chiari, barba di qualche giorno, occhi chiari.
# Il bandito (a destra, cade): cappello e cappotto neri, baffi, sguardo inquieto.
DESIGNS = {
    "straniero": {
        "macro": {"gender": 1.0, "age": 0.56, "muscle": 0.72, "weight": 0.36, "proportions": 0.85,
                  "height": 0.8, "cupsize": 0.5, "firmness": 0.5,
                  "race": {"asian": 0.0, "caucasian": 0.9, "african": 0.1}},
        "face": {"chin/chin-prominent-incr": 0.45, "chin/chin-width-incr": 0.35, "head/head-rectangular": 0.55,
                 "head/head-age-incr": 0.35, "cheek/l-cheek-volume-decr": 0.6, "cheek/r-cheek-volume-decr": 0.6,
                 "cheek/l-cheek-bones-incr": 0.4, "cheek/r-cheek-bones-incr": 0.4,
                 "eyebrows/eyebrows-trans-down": 0.55, "eyebrows/eyebrows-trans-forward": 0.5,
                 "eyebrows/eyebrows-angle-down": 0.35, "nose/nose-hump-incr": 0.35, "nose/nose-scale-vert-incr": 0.2,
                 "mouth/mouth-scale-horiz-incr": 0.2, "mouth/mouth-lowerlip-volume-decr": 0.4,
                 "mouth/mouth-upperlip-volume-decr": 0.3, "neck/neck-scale-horiz-incr": 0.3,
                 "forehead/forehead-temple-decr": 0.4},
        "skin": ("#d9a77f", "#a8765a", "#5e3b33"), "lips": "#9a6352", "blush": 0.0,
        "brow": "#3b2a20", "hair": ("#5a4330", "#3a2b21", "#1a130f"), "iris": ("#a9bcc6", "#5d7482"),
        "hair_style": "short", "hat": None,
        "beard": "stubble",
        "wardrobe": {"coat": ("#d2bd98", "#9f8a6a", "#4b4038"), "coat_len": -0.3, "gap": (-0.24, 0.06),
                     "trousers": ("#6a5a49", "#473c33", "#211b18"), "boots": ("#4a3426", "#2f2119", "#140e0b"),
                     "belt": ("#5b3d2a", "#3b281c", "#1a110c"), "scarf": ("#7a2a22", "#4e1b16", "#22100d"),
                     "hat": ("#c9b18c", "#94805f", "#45392f"), "hat_style": "cattleman"},
    },
    "bandito": {
        "macro": {"gender": 1.0, "age": 0.66, "muscle": 0.55, "weight": 0.58, "proportions": 0.7,
                  "height": 0.7, "cupsize": 0.5, "firmness": 0.5,
                  "race": {"asian": 0.0, "caucasian": 0.85, "african": 0.15}},
        "face": {"head/head-square": 0.45, "head/head-fat-incr": 0.25, "head/head-age-incr": 0.5,
                 "nose/nose-volume-incr": 0.45, "nose/nose-flaring-incr": 0.4, "nose/nose-curve-convex": 0.4,
                 "eyebrows/eyebrows-trans-down": 0.4, "eyebrows/eyebrows-angle-up": 0.3,
                 "cheek/l-cheek-volume-incr": 0.3, "cheek/r-cheek-volume-incr": 0.3,
                 "chin/chin-jaw-drop-incr": 0.3, "mouth/mouth-angles-down": 0.45,
                 "eyes/l-eye-bag-incr": 0.6, "eyes/r-eye-bag-incr": 0.6},
        "skin": ("#c79270", "#966548", "#52332a"), "lips": "#8e5848", "blush": 0.0,
        "brow": "#1c1512", "hair": ("#2a2220", "#1a1514", "#0b0908"), "iris": ("#6a4c33", "#2e2015"),
        "hair_style": "short", "hat": None,
        "beard": "mustache",
        "wardrobe": {"coat": ("#3b3534", "#262222", "#0f0d0e"), "coat_len": -0.12, "gap": (-0.22, 0.05),
                     "trousers": ("#4b4140", "#302a29", "#141112"), "boots": ("#2a211d", "#1a1412", "#0a0807"),
                     "belt": ("#3a2a20", "#261b15", "#0f0a08"), "scarf": None,
                     "hat": ("#2c2626", "#1c1818", "#0a0909"), "hat_style": "gambler"},
    },
}
for _k in DESIGNS:
    A.DESIGNS[_k] = DESIGNS[_k]
    A.EYE_SCALE[_k] = 0.12
    A.ANIME_AMT[_k] = 0.0
    A.LOCKS[_k] = []

GUN_STEEL = ("#5a5e66", "#30333a", "#0e0f12")
GUN_WOOD = ("#8a6243", "#5a3e2a", "#22160e")
BRASS = ("#e6c879", "#a98a46", "#4b3a1c")


# --------------------------------------------------------------------------- utility
def _smooth(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def _mesh_obj(name, bm, col, mats=()):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    for m in mats:
        o.data.materials.append(m)
    return o


def _tag(bm, before, idx):
    for f in bm.faces:
        if f.index == -1 or f not in before:
            f.material_index = idx


def _cyl(bm, r, length, M, idx, segs=20, r2=None):
    """Cilindro lungo +X locale, dalla base (x=0) alla punta (x=length), trasformato da M."""
    before = set(bm.faces)
    T = M @ Matrix.Translation((length / 2, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Y")
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r,
                          radius2=r if r2 is None else r2, depth=length, matrix=T)
    for f in bm.faces:
        if f not in before:
            f.material_index = idx
            f.smooth = True


def _box(bm, size, M, idx):
    before = set(bm.faces)
    bmesh.ops.create_cube(bm, size=1.0, matrix=M @ Matrix.Diagonal((*size, 1.0)))
    for f in bm.faces:
        if f not in before:
            f.material_index = idx


def _torus(bm, R, r, M, idx, arc=(0.0, 2 * math.pi), segs=24, rsegs=8):
    """Toro (o arco di toro) nel piano XZ locale."""
    before = set(bm.faces)
    closed = abs(arc[1] - arc[0] - 2 * math.pi) < 1e-6
    n = segs if closed else segs + 1
    rings = []
    for i in range(n):
        a = arc[0] + (arc[1] - arc[0]) * i / segs
        c = Vector((R * math.cos(a), 0.0, R * math.sin(a)))
        rad = Vector((math.cos(a), 0.0, math.sin(a)))
        ring = []
        for j in range(rsegs):
            b = 2 * math.pi * j / rsegs
            p = c + rad * (r * math.cos(b)) + Vector((0, r * math.sin(b), 0))
            ring.append(bm.verts.new(M @ p))
        rings.append(ring)
    pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed else [])
    for ra, rb in pairs:
        for j in range(rsegs):
            k = (j + 1) % rsegs
            f = bm.faces.new((ra[j], ra[k], rb[k], rb[j]))
            f.smooth = True
    for f in bm.faces:
        if f not in before:
            f.material_index = idx


def ik2(S, T, L1, L2, pole):
    """Due ossa analitiche: spalla S, bersaglio T, lunghezze, polo del gomito. Ritorna (gomito, polso)."""
    d = T - S
    dist = max(1e-4, min(d.length, L1 + L2 - 1e-4))
    dn = d.normalized()
    ca = (L1 * L1 + dist * dist - L2 * L2) / (2 * L1 * dist)
    a = math.acos(max(-1.0, min(1.0, ca)))
    pp = pole - dn * pole.dot(dn)
    pp = pp.normalized() if pp.length > 1e-6 else Vector((0, 0, -1))
    E = S + (dn * math.cos(a) + pp * math.sin(a)) * L1
    return E, S + dn * dist


def arm_lengths(rig, s):
    b = rig.data.bones
    L1 = b[f"upperarm01.{s}"].length + b[f"upperarm02.{s}"].length
    L2 = b[f"lowerarm01.{s}"].length + b[f"lowerarm02.{s}"].length
    return L1, L2


def arm_to(rig, s, target_arm, pole_arm, wrist_extra=None):
    """Posa del braccio con il polso sul bersaglio (spazio armatura, posa di riposo del busto)."""
    S = rig.data.bones[f"upperarm01.{s}"].head_local
    L1, L2 = arm_lengths(rig, s)
    E, W = ik2(S, Vector(target_arm), L1, L2, Vector(pole_arm))
    return P.arm_pose(rig, s, E - S, W - E, wrist_extra)


def fingers(rig, s, curl=0.35, spread=0.0, index_curl=None, thumb=None, per=None):
    """Dita con flessione anatomica: nocca 35°, falange media 62°, distale 2/3 della media;
    il mignolo si chiude più dell'indice; `per` = offset per dito (2..5), ad es. per il tremito."""
    res = {}
    for f in range(1, 6):
        for seg in range(1, 4):
            name = f"finger{f}-{seg}.{s}"
            if name not in rig.data.bones:
                continue
            if f == 1:
                c = thumb if thumb is not None else curl * 0.6
                deg = (12, 28, 30)[seg - 1] * c
            else:
                c = index_curl if (f == 2 and index_curl is not None) else curl * (1.0 + 0.12 * (f - 2))
                if per:
                    c += per.get(f, 0.0)
                c = max(-0.08, c)
                deg = (35, 62, 42)[seg - 1] * c
            q = Quaternion((1, 0, 0), math.radians(deg))
            if seg == 1 and spread and f > 1:
                q = Quaternion((0, 0, 1), math.radians(spread * (f - 3.5) * 4.5)) @ q
            res[name] = q
    return res


def spine_twist(rig, deg_bend=0.0, deg_twist=0.0, deg_side=0.0):
    """Piccola flessione/rotazione distribuita sulle vertebre (gradi totali)."""
    names = [n for n in ("spine05", "spine04", "spine03", "spine02", "spine01") if n in rig.data.bones]
    q = (Quaternion((0, 0, 1), math.radians(deg_twist / len(names)))
         @ Quaternion((1, 0, 0), math.radians(deg_bend / len(names)))
         @ Quaternion((0, 1, 0), math.radians(deg_side / len(names))))
    return {n: P.to_local(rig, n, q) for n in names}


def stance(rig, spread=9.0, knee=6.0):
    """Gambe aperte del duello: rotazione delle cosce verso l'esterno e ginocchia appena flesse."""
    res = {}
    for s, sx in (("L", 1), ("R", -1)):
        q_out = Quaternion((0, 1, 0), math.radians(-sx * spread))
        res[f"upperleg01.{s}"] = P.to_local(rig, f"upperleg01.{s}", q_out @ Quaternion((1, 0, 0), math.radians(-knee * 0.5)))
        res[f"lowerleg01.{s}"] = P.to_local(rig, f"lowerleg01.{s}", Quaternion((1, 0, 0), math.radians(knee)))
        res[f"foot.{s}"] = P.to_local(rig, f"foot.{s}", Quaternion((0, 1, 0), math.radians(sx * spread * 0.8))
                                      @ Quaternion((1, 0, 0), math.radians(-knee * 0.5)))
    return res


# --------------------------------------------------------------------------- costume
def _finish(act, o, mat, off, sub=1, solid=0.0, z_gain=None):
    # le copie del corpo ereditano il suo Subsurf: via, se no la suddivisione raddoppia (16x poligoni)
    for m in [m for m in o.modifiers if m.type == "SUBSURF"]:
        o.modifiers.remove(m)
    A._inflate(o, off, z_gain)
    C.set_material(o, mat)
    for p in o.data.polygons:
        p.use_smooth = True
    A._add_mods(o, subsurf=sub, solid=solid)
    o["keep"] = True
    act.parts[o.name] = o
    return o


def western_costume(act, d, srcs):
    key, col, rig = act.name, act.col, act.rig
    bones = rig.data.bones
    knee_z = bones["lowerleg01.L"].head_local.z
    hip_z = bones["upperleg01.L"].head_local.z
    ankle_z = bones["foot.L"].head_local.z
    W = d["wardrobe"]
    coat_mat = C.toon_material(f"COAT_{key}", *W["coat"])

    # spolverino: busto e maniche fino al polso, bavero alzato
    top = srcs["tights"]
    top.name = top.data.name = f"{key}_spolverino_busto"
    wrist_x = bones["wrist.L"].head_local.x - 0.03
    A._cut(top, lambda co: co.z > hip_z - 0.06 and abs(co.x) < wrist_x)
    A._collar(top, height=0.06, flare=0.03)
    _finish(act, top, coat_mat, 0.017, solid=0.006)

    # falde lunghe, aperte davanti e sul fianco destro (lascia vedere cinturone e fondina)
    skirt = srcs["skirt"]
    skirt.name = skirt.data.name = f"{key}_spolverino_falde"
    ys = [v.co.y for v in skirt.data.vertices]
    yc = sum(ys) / len(ys)
    g0, g1 = W["gap"]
    A._cut(skirt, lambda co: not (co.y < yc + 0.015 and g0 < co.x < g1))
    zlo, zhi = A._z_extent(skirt)
    target_lo = knee_z + W["coat_len"]
    for v in skirt.data.vertices:  # allunga fino all'orlo voluto
        u = (v.co.z - zlo) / max(zhi - zlo, 1e-4)
        v.co.z = target_lo + u * (zhi - target_lo)
    zlo, zhi = A._z_extent(skirt)
    _finish(act, skirt, coat_mat, 0.022, solid=0.006,
            z_gain=lambda z: 1.0 + 2.2 * (1 - (z - zlo) / max(zhi - zlo, 1e-4)) ** 1.3)
    vg = skirt.vertex_groups.new(name="vento")
    for v in skirt.data.vertices:
        w = min(1.0, max(0.0, 1 - (v.co.z - zlo) / max(zhi - zlo, 1e-4))) ** 1.4
        vg.add([v.index], w, "REPLACE")
    act.parts["falde"] = skirt

    # pantaloni e stivali
    legs = A._dup(act.body, f"{key}_pantaloni", col)
    # |x| < 0.3: nella posa di riposo MPFB le punte delle dita scendono fino ai fianchi (erano finite nei pantaloni)
    A._keep_only(legs, [v.index for v in legs.data.vertices if ankle_z + 0.02 < v.co.z < hip_z + 0.07 and abs(v.co.x) < 0.3])
    _finish(act, legs, C.toon_material(f"PANTS_{key}", *W["trousers"]), 0.01)
    boots = A._dup(act.body, f"{key}_stivali", col)
    A._keep_only(boots, [v.index for v in boots.data.vertices if v.co.z < knee_z - 0.1])
    _finish(act, boots, C.toon_material(f"BOOTS_{key}", *W["boots"]), 0.016,
            z_gain=lambda z: 1.0 + 0.6 * _smooth(knee_z - 0.2, knee_z - 0.1, z))

    # cinturone, più basso sul fianco della pistola (destra = -X)
    def belt_z(x):
        return hip_z + 0.015 - 0.055 * _smooth(-0.02, -0.17, x)

    belt = A._dup(act.body, f"{key}_cinturone", col)
    A._keep_only(belt, [v.index for v in belt.data.vertices
                        if abs(v.co.z - belt_z(v.co.x)) < 0.024 and abs(v.co.x) < 0.24])
    belt_mat = C.toon_material(f"BELT_{key}", *W["belt"])
    _finish(act, belt, belt_mat, 0.032, solid=0.004)
    brass = C.toon_material("OTTONE", *BRASS, mid_t=0.25, light_t=0.6)
    # cartucce sul lato sinistro e dietro, fibbia davanti
    me = act.body.data
    band = [v for v in me.vertices if abs(v.co.z - belt_z(v.co.x)) < 0.008 and abs(v.co.x) < 0.24]
    cx = sum(v.co.x for v in band) / len(band)
    cy = sum(v.co.y for v in band) / len(band)
    bm = bmesh.new()
    angles = [math.radians(a) for a in range(-30, 200, 13)]  # 0 = +X (sinistra), 90 = dietro (+Y)
    for a in angles:
        dirv = Vector((math.cos(a), math.sin(a), 0.0))
        best = max(band, key=lambda v: (Vector((v.co.x - cx, v.co.y - cy, 0)).normalized()).dot(dirv))
        p = best.co + best.normal * 0.045
        _cyl(bm, 0.0055, 0.032, Matrix.Translation(p + Vector((0, 0, -0.016))) @ Matrix.Rotation(-math.pi / 2, 4, "Y"), 0, segs=10)
    front = min(band, key=lambda v: v.co.y + 0.5 * abs(v.co.x))
    _box(bm, (0.05, 0.012, 0.038), Matrix.Translation(front.co + front.normal * 0.04), 0)
    cart = _mesh_obj(f"{key}_cartucce", bm, col, [brass])
    A.parent_to_bone(cart, rig, "root" if "root" in bones else "spine05")
    act.parts["cartucce"] = cart

    # fondina sulla coscia destra
    zc = belt_z(-0.2) - 0.02
    thigh = [v.co for v in me.vertices if abs(v.co.z - (zc - 0.12)) < 0.02 and v.co.x < -0.04]
    outer_x = min(c.x for c in thigh)
    ym = sum(c.y for c in thigh if c.x < outer_x + 0.03) / max(1, len([c for c in thigh if c.x < outer_x + 0.03]))
    hx, hy = outer_x - 0.03, ym - 0.012
    bm = bmesh.new()
    rings = []
    prof = [(0.0, 0.040, 0.022), (-0.05, 0.039, 0.021), (-0.12, 0.031, 0.017), (-0.19, 0.022, 0.013),
            (-0.215, 0.012, 0.009), (-0.222, 0.002, 0.004)]
    for z, wy, wx in prof:
        ring = []
        for i in range(16):
            a = 2 * math.pi * i / 16
            ring.append(bm.verts.new((wx * math.cos(a), wy * math.sin(a), z)))
        rings.append(ring)
    for ra, rb in zip(rings, rings[1:]):
        for i in range(16):
            j = (i + 1) % 16
            bm.faces.new((ra[i], ra[j], rb[j], rb[i]))
    bm.faces.new(list(reversed(rings[-1])))
    holster = _mesh_obj(f"{key}_fondina", bm, col, [belt_mat])
    for p in holster.data.polygons:
        p.use_smooth = True
    sol = holster.modifiers.new("Spessore", "SOLIDIFY")
    sol.thickness = 0.004
    sub = holster.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = sub.render_levels = 1
    holster.location = (hx, hy, zc)
    holster.rotation_euler = (math.radians(-8), 0.0, 0.0)
    bpy.context.view_layer.update()
    A.parent_to_bone(holster, rig, "upperleg01.R")
    act.parts["fondina"] = holster
    act.parts["fondina_top"] = Vector((hx, hy, zc))

    # sciarpa/bandana al collo
    if W.get("scarf"):
        nz = bones["neck01"].head_local.z
        sc = A._dup(act.body, f"{key}_bandana", col)
        A._keep_only(sc, [v.index for v in sc.data.vertices if nz - 0.005 < v.co.z < nz + 0.05 and abs(v.co.x) < 0.075])
        _finish(act, sc, C.toon_material(f"SCARF_{key}", *W["scarf"]), 0.02, solid=0.004)

    # capelli corti (calotta dallo scalpo), sotto il cappello
    hair = A._dup(act.body, f"{key}_capelli", col)
    ey, ez = act.eye_center["L"].y, act.eye_center["L"].z
    _style = d["hair_style"]
    A._keep_only(hair, [v.index for v in hair.data.vertices
                        if (v.co.z - ez) > A.hairline_py(abs(v.co.x), v.co.y - ey, _style) + 0.003 and v.co.z > ez - 0.08])
    hair_mat = C.toon_material(f"HAIR_{key}", *d["hair"], mid_t=0.2, light_t=0.55)
    hair.data.update()
    for v in hair.data.vertices:
        above = (v.co.z - ez) - A.hairline_py(abs(v.co.x), v.co.y - ey, _style)
        v.co += v.normal * 0.007 * (0.15 + 0.85 * A._ss(0.004, 0.035, above))
    _finish(act, hair, hair_mat, 0.0, sub=1)

    # cappello da cowboy
    cowboy_hat(act, W)

    # mani nude (le sorgenti mani/piedi non servono)
    for k in ("hands", "feet"):
        o = srcs.pop(k, None)
        if o and o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)


def cowboy_hat(act, W):
    key, col = act.name, act.col
    top_z = max(v.co.z for v in act.body.data.vertices)
    style = W["hat_style"]
    if style == "cattleman":
        crown_p = [(0.0, 0.0), (0.104, 0.0), (0.107, 0.03), (0.1, 0.1), (0.09, 0.14), (0.055, 0.152), (0.0, 0.146)]
        brim_p = [(0.1, 0.0), (0.15, -0.002), (0.205, 0.003), (0.214, 0.011), (0.206, 0.012), (0.15, 0.007), (0.1, 0.009)]
    else:  # gambler: corona bassa e piatta, tesa larga e dritta
        crown_p = [(0.0, 0.0), (0.104, 0.0), (0.106, 0.05), (0.104, 0.092), (0.09, 0.1), (0.0, 0.1)]
        brim_p = [(0.1, 0.0), (0.16, -0.003), (0.2, -0.004), (0.205, 0.004), (0.198, 0.006), (0.15, 0.005), (0.1, 0.008)]
    crown = A._lathe(f"{key}_cappello", crown_p, col, segs=64)
    brim = A._lathe(f"{key}_cappello_tesa", brim_p, col, segs=64)
    for v in crown.data.vertices:
        if style == "cattleman" and v.co.z > 0.085:
            k = _smooth(0.085, 0.14, v.co.z)
            v.co.z -= 0.03 * math.exp(-(v.co.x / 0.032) ** 2) * k          # piega centrale
            if v.co.y < 0:
                v.co.x *= 1.0 - 0.28 * k * _smooth(0.0, 0.08, -v.co.y)     # pizzicata davanti
    for v in brim.data.vertices:
        r = math.hypot(v.co.x, v.co.y)
        u = _smooth(0.12, 0.21, r)
        if style == "cattleman":
            v.co.z += 0.055 * (v.co.x / max(r, 1e-4)) ** 2 * u           # ali rialzate ai lati
            v.co.z -= 0.012 * (v.co.y / max(r, 1e-4)) ** 2 * u           # davanti e dietro in giù
        else:
            v.co.z -= 0.006 * u
    mat = C.toon_material(f"HAT_{key}", *W["hat"])
    band = C.toon_material(f"HATBAND_{key}", "#2a2020", "#1a1414", "#0a0808")
    A._hat_place(act, [crown, brim], top_z - 0.09, mat, band=band, scale_y=1.17)
    act.parts["cappello"] = crown
    act.parts["cappello_tesa"] = brim


# --------------------------------------------------------------------------- revolver
def revolver(name, col):
    """Revolver a singola azione: canna lungo +X locale, alto +Z, calcio verso il basso e indietro."""
    steel = C.toon_material("ACCIAIO", *GUN_STEEL, mid_t=0.22, light_t=0.62)
    wood = C.toon_material("CALCIO", *GUN_WOOD)
    bm = bmesh.new()
    I = Matrix.Identity(4)
    _cyl(bm, 0.0085, 0.145, Matrix.Translation((0.035, 0, 0.0)), 0)                       # canna
    _cyl(bm, 0.0045, 0.1, Matrix.Translation((0.05, 0, -0.0125)), 0, segs=12)              # astina dell'estrattore
    _cyl(bm, 0.0195, 0.043, Matrix.Translation((-0.006, 0, -0.004)), 0, segs=12)           # tamburo (12 facce: scanalature)
    _box(bm, (0.072, 0.022, 0.034), Matrix.Translation((-0.002, 0, 0.0)), 0)               # telaio
    _box(bm, (0.004, 0.003, 0.006), Matrix.Translation((0.176, 0, 0.0105)), 0)             # mirino
    _box(bm, (0.014, 0.008, 0.024), Matrix.Translation((-0.04, 0, 0.022)) @ Matrix.Rotation(math.radians(-25), 4, "Y"), 0)  # cane
    _torus(bm, 0.015, 0.0025, Matrix.Translation((0.0, 0, -0.03)), 0, arc=(math.radians(180), math.radians(360)))  # ponticello
    _box(bm, (0.004, 0.004, 0.018), Matrix.Translation((-0.003, 0, -0.026)) @ Matrix.Rotation(math.radians(15), 4, "Y"), 0)  # grilletto
    _plow_grip(bm)                                                                          # calcio a manico d'aratro
    o = _mesh_obj(name, bm, col, [steel, wood])
    for p in o.data.polygons:
        p.use_smooth = p.material_index == 1
    bev = o.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.0025
    bev.segments = 2
    bev.limit_method = "ANGLE"
    return o


def _plow_grip(bm, rings=10, segs=14):
    """Calcio curvo a «manico d'aratro» (come i revolver a singola azione): sezione ovale che si
    allarga verso il fondo e piega all'indietro, con il tacco arrotondato."""
    from mathutils import Vector as V
    pts = []
    for i in range(rings + 1):
        u = i / rings
        c = V((-0.028 - 0.030 * u - 0.016 * u * u, 0.0, -0.008 - 0.086 * u))
        pts.append((u, c))
    loops = []
    for i, (u, c) in enumerate(pts):
        nxt = pts[min(i + 1, rings)][1] if i < rings else c + (c - pts[i - 1][1])
        prv = pts[max(i - 1, 0)][1] if i > 0 else c - (pts[1][1] - c)
        tng = (nxt - prv).normalized()
        nrm = V((tng.z, 0.0, -tng.x))            # perpendicolare nel piano XZ, verso il davanti
        half_d = 0.0145 + 0.004 * u + 0.004 * max(0.0, u - 0.75) / 0.25   # pancia in basso
        half_w = 0.0125 + 0.0015 * u
        ring = []
        for k in range(segs):
            a = 2 * math.pi * k / segs
            ring.append(bm.verts.new(c + nrm * (half_d * math.cos(a)) + V((0, half_w * math.sin(a), 0))))
        loops.append(ring)
    faces = []
    for ra, rb in zip(loops, loops[1:]):
        for k in range(segs):
            j = (k + 1) % segs
            faces.append(bm.faces.new((ra[k], ra[j], rb[j], rb[k])))
    tip = bm.verts.new(pts[-1][1] + V((-0.002, 0, -0.006)))
    for k in range(segs):
        faces.append(bm.faces.new((loops[-1][k], loops[-1][(k + 1) % segs], tip)))
    for f in faces:
        f.material_index = 1


GRIP_LOCAL = Vector((-0.048, 0.0, -0.052))
MUZZLE_LOCAL = Vector((0.18, 0.0, 0.0))


# --------------------------------------------------------------------------- volto
def facial_hair(act, kind):
    """Barba di qualche giorno (puntinato) o baffi, dipinti sulla pelle in coordinate di riposo."""
    mat = bpy.data.materials.get(f"SKIN_{act.name}")
    if not mat or not kind:
        return
    nt = mat.node_tree
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_type = "GEOMETRY"
    attr.attribute_name = "rest_position"
    x, y, z = C.xyz(nt, attr.outputs["Vector"])
    lc, lw, lh = act.lips
    ax = abs(x)
    front = 1.0 - y.smoothstep(lc.y + 0.035, lc.y + 0.07)
    if kind == "stubble":
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 950.0
        noise.inputs["Detail"].default_value = 0.0
        nt.links.new(attr.outputs["Vector"], noise.inputs["Vector"])
        dots = C.X(nt, noise.outputs["Fac"]).smoothstep(0.56, 0.62)
        below_cheek = 1.0 - z.smoothstep(lc.z + 0.018, lc.z + 0.04)
        upper_lip = (1.0 - abs(z - (lc.z + lh + 0.006)).smoothstep(0.004, 0.009)) * (1.0 - ax.smoothstep(lw * 0.9, lw * 1.2))
        jaw = (below_cheek + upper_lip).clamp() * z.smoothstep(lc.z - 0.085, lc.z - 0.06)
        lx, lz = x / (lw * 1.05), (z - lc.z) / (lh * 1.25)
        lips = (lx * lx + lz * lz).sqrt().smoothstep(0.9, 1.15)
        mask = jaw * lips * front * dots
        C.overlay_tone(mat, mask * 0.85, "#3c2a22", mid="#2a1d18", shadow="#140d0b")
    else:
        mz = lc.z + lh + 0.009
        thick = 0.0075 - 0.0035 * ax.smoothstep(0.0, lw * 1.3)
        band = 1.0 - abs((z - mz) / thick).smoothstep(0.75, 1.0)
        span = 1.0 - ax.smoothstep(lw * 1.0, lw * 1.35)
        droop = (1.0 - abs((z - (mz - 0.014 * ax.smoothstep(lw * 0.7, lw * 1.3))) / 0.005).smoothstep(0.75, 1.0)) \
            * ax.smoothstep(lw * 0.6, lw * 1.0) * (1.0 - ax.smoothstep(lw * 1.25, lw * 1.45))
        mask = (band * span + droop).clamp() * front
        C.overlay_tone(mat, mask, "#1c1512", mid="#140f0d", shadow="#080606")


# --------------------------------------------------------------------------- costruzione
def drop_lower_lashes(act):
    """Le ciglia inferiori MPFB sono una lamina che il toon rende come una mezzaluna nera: via."""
    me = act.body.data
    ez = (act.eye_center["L"].z + act.eye_center["R"].z) / 2
    bm = bmesh.new()
    bm.from_mesh(me)
    faces = [f for f in bm.faces if f.material_index == 1 and f.calc_center_median().z < ez - 0.001]
    bmesh.ops.delete(bm, geom=faces, context="FACES_ONLY")
    bm.to_mesh(me)
    bm.free()
    me.update()


def build(key, col_parent=None):
    A._build_costume = western_costume
    act = A.build_actor(key, col_parent)
    drop_lower_lashes(act)
    facial_hair(act, DESIGNS[key].get("beard"))
    gun = revolver(f"{key}_revolver_fondina", act.col)
    act.parts["revolver_fondina"] = gun
    hand_gun = revolver(f"{key}_revolver_mano", act.col)
    act.parts["revolver_mano"] = hand_gun
    # nella fondina: volata in giù, calcio in alto e indietro
    # colonne: X'->(0,0,-1), Y'->(1,0,0), Z'->(0,-1,0)
    R = Matrix((Vector((0, 0, -1)), Vector((1, 0, 0)), Vector((0, -1, 0)))).transposed()
    top = act.parts["fondina_top"]
    gun.matrix_world = Matrix.Translation(top + Vector((0.0, 0.0, 0.026))) @ R.to_4x4()
    bpy.context.view_layer.update()
    A.parent_to_bone(gun, act.rig, "upperleg01.R")
    return act


def shape_key(act, name):
    kb = act.body.data.shape_keys.key_blocks if act.body.data.shape_keys else None
    return kb.get(name) if kb else None


def set_expr(act, values, frame):
    for n, v in values.items():
        k = shape_key(act, n)
        if k is None:
            continue
        k.slider_max = max(k.slider_max, 1.5)
        k.value = v
        k.keyframe_insert("value", frame=frame)


def hand_gun_attach(act, frame, aim_dir_arm):
    """Mette il revolver nel palmo destro al frame dato (posa già applicata) e lo lega al polso."""
    rig = act.rig
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    mw = rig.matrix_world
    pb = rig.pose.bones
    wrist_t = mw @ pb["wrist.R"].tail
    knuck = mw @ pb["finger3-1.R"].head if "finger3-1.R" in pb else wrist_t
    palm = (mw @ pb["wrist.R"].head) * 0.35 + knuck * 0.65
    X = (mw.to_3x3() @ Vector(aim_dir_arm)).normalized()
    Z = Vector((0, 0, 1))
    Z = (Z - X * Z.dot(X)).normalized()
    Y = Z.cross(X)
    R = Matrix((X, Y, Z)).transposed().to_4x4()
    g = act.parts["revolver_mano"]
    origin = palm - (R.to_3x3() @ GRIP_LOCAL) + Z * 0.012
    g.matrix_world = Matrix.Translation(origin) @ R
    bpy.context.view_layer.update()
    A.parent_to_bone(g, rig, "wrist.R")
    return g


def world_point(act, bone, tail=False, frame=None):
    if frame is not None:
        bpy.context.scene.frame_set(frame)
    pb = act.rig.pose.bones[bone]
    return act.rig.matrix_world @ (pb.tail if tail else pb.head)


def eyes_mid(act, frame=None):
    return (world_point(act, "eye.L", frame=frame) + world_point(act, "eye.R")) / 2


__all__ = ["DESIGNS", "build", "arm_to", "fingers", "spine_twist", "stance", "set_expr", "hand_gun_attach",
           "world_point", "eyes_mid", "MUZZLE_LOCAL", "P", "A", "C", "random"]
