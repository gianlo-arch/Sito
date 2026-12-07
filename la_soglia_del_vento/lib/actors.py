"""Costruzione degli attori: mesh anatomiche MPFB2 (CC0) riggate + volto, occhi, capelli, costumi."""
import math
from dataclasses import dataclass, field
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

from . import common as C

TARGETS = C.ROOT / "assets/mpfb2/src/mpfb/data/targets"

# ------------------------------------------------------------------ design dei personaggi
DESIGNS = {
    "uomo": {
        "macro": {"gender": 1.0, "age": 0.62, "muscle": 0.62, "weight": 0.42, "proportions": 0.8,
                  "height": 0.68, "cupsize": 0.5, "firmness": 0.5,
                  "race": {"asian": 0.0, "caucasian": 0.92, "african": 0.08}},
        "face": {"chin/chin-prominent-incr": 0.3, "head/head-rectangular": 0.35,
                 "cheek/l-cheek-volume-decr": 0.45, "cheek/r-cheek-volume-decr": 0.45,
                 "eyebrows/eyebrows-trans-down": 0.35, "eyebrows/eyebrows-trans-forward": 0.4,
                 "forehead/forehead-temple-decr": 0.3, "mouth/mouth-lowerlip-volume-decr": 0.2,
                 "neck/neck-scale-horiz-incr": 0.2},
        "skin": ("#f0c6a4", "#d39a7c", "#8c5a5c"), "lips": "#b9746a", "blush": 0.0,
        "brow": "#2b211d", "hair": ("#2f2621", "#1f1816", "#120d10"), "iris": ("#5b7186", "#2c3a4a"),
        "hair_style": "short", "hat": "fedora",
    },
    "donna": {
        "macro": {"gender": 0.0, "age": 0.48, "muscle": 0.45, "weight": 0.4, "proportions": 0.85,
                  "height": 0.55, "cupsize": 0.45, "firmness": 0.6,
                  "race": {"asian": 0.1, "caucasian": 0.85, "african": 0.05}},
        "face": {"nose/nose-point-up": 0.35, "head/head-oval": 0.6, "mouth/mouth-cupidsbow-incr": 0.4,
                 "eyebrows/eyebrows-angle-up": 0.2, "neck/neck-scale-horiz-decr": 0.25},
        "skin": ("#f7d5bc", "#dda58c", "#946166"), "lips": "#b23a48", "blush": 0.22,
        "brow": "#3a2620", "hair": ("#4a2c22", "#2e1a16", "#160d10"), "iris": ("#6b5236", "#2f2116"),
        "hair_style": "chignon", "hat": None,
    },
    "trombettiere": {
        "macro": {"gender": 1.0, "age": 0.8, "muscle": 0.45, "weight": 0.62, "proportions": 0.6,
                  "height": 0.42, "cupsize": 0.5, "firmness": 0.5,
                  "race": {"asian": 0.0, "caucasian": 0.95, "african": 0.05}},
        "face": {"nose/nose-point-down": 0.3, "head/head-round": 0.5,
                 "cheek/l-cheek-volume-incr": 0.4, "cheek/r-cheek-volume-incr": 0.4},
        "skin": ("#e6b898", "#c48a70", "#80524f"), "lips": "#a3695e", "blush": 0.15,
        "brow": "#8d8580", "hair": ("#9a938e", "#5d5753", "#2a2629"), "iris": ("#55606a", "#272d33"),
        "hair_style": "short", "hat": "bowler",
    },
}

# tutte le unità d'espressione MPFB (FACS): il volto recita
EXPRESSIONS = ["eye-left-closure", "eye-right-closure", "eye-left-opened-up", "eye-right-opened-up",
               "eye-left-slit", "eye-right-slit", "eyebrows-left-down", "eyebrows-right-down",
               "eyebrows-left-extern-up", "eyebrows-right-extern-up", "eyebrows-left-inner-up",
               "eyebrows-right-inner-up", "eyebrows-left-up", "eyebrows-right-up", "mouth-compression",
               "mouth-corner-puller", "mouth-depression-retraction", "mouth-depression", "mouth-elevation",
               "mouth-eversion", "mouth-open", "mouth-parling", "mouth-part-later", "mouth-protusion",
               "mouth-pursing", "mouth-retraction", "mouth-upward-retraction", "neck-platysma",
               "nose-compression", "nose-depression", "nose-left-dilatation", "nose-left-elevation",
               "nose-right-dilatation", "nose-right-elevation"]
# v6, disegno da anime: occhi grandi e un po' più bassi nel viso, naso e bocca piccoli, mento a punta,
# zigomi lisci, fronte più alta, gambe più lunghe. Il carattere resta nella forma della testa, nell'età,
# nei colori, nelle ciocche e nel cappello.
EYE_SCALE = {"uomo": 0.8, "donna": 1.0, "trombettiere": 0.55}
ANIME_FACE = {
    "eyes/{s}-eye-height2-incr": 0.6, "eyes/{s}-eye-trans-down": 0.3,
    "nose/nose-scale-horiz-decr": 0.6, "nose/nose-scale-vert-decr": 0.35, "nose/nose-volume-decr": 0.7,
    "nose/nose-flaring-decr": 0.6, "nose/nose-scale-depth-decr": 0.35, "nose/nose-point-width-decr": 0.5,
    "mouth/mouth-scale-horiz-decr": 0.4, "mouth/mouth-lowerlip-volume-decr": 0.3,
    "chin/chin-width-decr": 0.45, "chin/chin-triangle": 0.5,
    "cheek/{s}-cheek-bones-decr": 0.5, "forehead/forehead-scale-vert-incr": 0.3,
    "legs/lowerlegs-height-incr": 0.35, "legs/{s}-upperleg-scale-vert-incr": 0.3,
}
ANIME_AMT = {"uomo": 1.0, "donna": 1.1, "trombettiere": 0.6}

HAND_PREFIX = ("wrist", "finger", "metacarpal")
FOOT_PREFIX = ("foot", "toe")


@dataclass
class Actor:
    name: str
    rig: bpy.types.Object
    body: bpy.types.Object
    col: bpy.types.Collection
    eye_center: dict = field(default_factory=dict)
    eye_radius: float = 0.012
    parts: dict = field(default_factory=dict)
    lips: tuple = None


# ------------------------------------------------------------------ utility mesh
def _group_verts(obj, names, thr=0.5):
    idx = {obj.vertex_groups[n].index for n in names if n in obj.vertex_groups}
    return [v.index for v in obj.data.vertices if any(g.group in idx and g.weight > thr for g in v.groups)]


def _centroid(obj, names):
    ids = _group_verts(obj, names)
    co = [obj.data.vertices[i].co for i in ids]
    c = sum(co, Vector()) / len(co)
    return c, co


def _dominant_bone_verts(obj, prefixes, thr=0.5):
    """Vertici il cui peso maggiore va a ossa con i prefissi dati."""
    names = {g.index: g.name for g in obj.vertex_groups}
    out = []
    for v in obj.data.vertices:
        best, bw = None, 0.0
        for g in v.groups:
            n = names[g.group]
            if n.startswith(("helper", "joint", "body", "Left", "Right", "Mid", "HelperGeometry", "JointCubes")):
                continue
            if g.weight > bw:
                best, bw = n, g.weight
        if best and best.startswith(prefixes) and bw >= thr * 0.6:
            out.append(v.index)
    return out


def _dup(obj, name, col):
    o = obj.copy()
    o.data = obj.data.copy()
    o.name = o.data.name = name
    col.objects.link(o)
    if o.data.shape_keys:
        o.shape_key_clear()
    for m in list(o.modifiers):
        if m.type == "MASK":
            o.modifiers.remove(m)
    return o


def _keep_only(obj, keep_ids):
    keep = set(keep_ids)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in keep], context="VERTS")
    bm.to_mesh(obj.data)
    bm.free()


def _inflate(obj, offset, z_gain=None):
    """Sposta i vertici lungo la normale (abito sopra il corpo). z_gain: funzione z->moltiplicatore."""
    me = obj.data
    me.update()
    for v in me.vertices:
        k = z_gain(v.co.z) if z_gain else 1.0
        v.co += v.normal * offset * k


def _add_mods(obj, subsurf=1, solid=0.0):
    if solid:
        s = obj.modifiers.new("Spessore", "SOLIDIFY")
        s.thickness = solid
        s.offset = 1.0
        s.use_rim = True
    if subsurf:
        ss = obj.modifiers.new("Subsurf", "SUBSURF")
        ss.levels = subsurf
        ss.render_levels = subsurf
    # l'armatura deve essere prima
    arm = next((m for m in obj.modifiers if m.type == "ARMATURE"), None)
    if arm:
        while obj.modifiers[0] != arm:
            bpy.context.view_layer.objects.active = obj
            with bpy.context.temp_override(object=obj):
                bpy.ops.object.modifier_move_up(modifier=arm.name)


def _lathe(name, profile, col, segs=48):
    """Solido di rivoluzione attorno a Z da un profilo [(r, z), ...] — per cappelli, tromba, orologio."""
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        ring = []
        for i in range(segs):
            a = 2 * math.pi * i / segs
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((a[i], a[j], b[j], b[i]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    return o


def parent_to_bone(obj, rig, bone):
    mw = obj.matrix_world.copy()
    obj.parent = rig
    obj.parent_type = "BONE"
    obj.parent_bone = bone
    bpy.context.view_layer.update()
    pb = rig.pose.bones[bone]
    bone_world = rig.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.bone.length, 0))
    obj.matrix_parent_inverse = bone_world.inverted()
    obj.matrix_world = mw


# ------------------------------------------------------------------ attaccatura capelli
def _ss(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


HAIRLINE = {"short": (0.056, 2.2, 0.012), "chignon": (0.045, 1.6, 0.012)}


def hairline_py(ax, back, style):
    f0, curv, side = HAIRLINE[style]
    h = f0 + curv * ax * ax
    h = h + (side - h) * _ss(0.03, 0.085, back)
    return h + (-0.10 - h) * _ss(0.10, 0.145, back)


def hairline_x(ax, back, style):
    f0, curv, side = HAIRLINE[style]
    h = f0 + curv * ax * ax
    h = h + (side - h) * back.smoothstep(0.03, 0.085)
    return h + (-0.10 - h) * back.smoothstep(0.10, 0.145)


# ------------------------------------------------------------------ materiali specifici
def skin_material(name, d, eye_c, eye_r, lips):
    mat = C.toon_material(f"SKIN_{name}", d["skin"][0], d["skin"][1], d["skin"][2], mid_t=0.16, light_t=0.42, tone=0.35)
    nt = mat.node_tree
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_type = "GEOMETRY"
    attr.attribute_name = "rest_position"
    x, y, z = C.xyz(nt, attr.outputs["Vector"])
    ax = abs(x)
    ex, ey, ez = abs(eye_c.x), eye_c.y, eye_c.z
    r = eye_r
    # sopracciglia: arco sopra l'occhio (u verso l'esterno, v verso l'alto, in raggi oculari)
    u = (ax - ex) / r
    v = (z - ez) / r
    arch = 1.62 + 0.42 * (1.0 - ((u + 0.15) / 1.55) ** 2.0)
    if name == "donna":
        arch = 1.72 + 0.5 * (1.0 - ((u + 0.05) / 1.6) ** 2.0)
    tpos = ((u + 1.2) / 2.85).clamp()
    thick = 0.34 * (1.0 - 0.75 * tpos ** 1.6)
    if name == "donna":
        thick = 0.25 * (1.0 - 0.8 * tpos ** 1.4)
    dist = abs(v - arch)
    band = 1.0 - dist.smoothstep(thick * 0.7, thick)
    span = (u.smoothstep(-1.3, -1.0)) * (1.0 - u.smoothstep(1.35, 1.65))
    front = 1.0 - y.smoothstep(ey + 0.6 * r, ey + 1.2 * r)
    C.overlay_tone(mat, band * span * front, d["brow"], strength=0.92)
    # capelli dipinti sopra un'attaccatura morbida (raccordo con la calotta 3D)
    hl = hairline_x(ax, y - ey, d["hair_style"])
    hmask = (z - ez).smoothstep(hl - 0.0015, hl + 0.0015)
    C.overlay_tone(mat, hmask, *d["hair"])
    # labbra
    lc, lw, lh = lips
    lx = x / (lw * (0.85 if name == "donna" else 0.75))
    lz = (z - lc.z) / (lh * (1.0 if name == "donna" else 0.8))
    ell = (lx * lx + lz * lz).sqrt()
    lm = (1.0 - ell.smoothstep(0.7, 1.0)) * (1.0 - y.smoothstep(lc.y + 0.006, lc.y + 0.02))
    C.overlay_tone(mat, lm, d["lips"], strength=0.45 if name != "donna" else 0.8)
    # rossore sulle guance (Ghibli)
    if d["blush"] > 0:
        bx = (ax - (ex + 0.4 * r)) / (1.6 * r)
        bz = (z - (ez - 2.2 * r)) / (1.0 * r)
        bl = (bx * bx + bz * bz).sqrt()
        blush = (1.0 - bl.smoothstep(0.3, 1.0)) * front
        C.overlay_tone(mat, blush, "#e8877f", strength=d["blush"])
    return mat


def eye_material(name, iris_light, iris_dark):
    """Occhio a 3 strati: sclera, iride con anelli radiali + striature, pupilla, anello limbare, catchlight."""
    mat = C.toon_material(f"EYE_{name}", "#f4efe8", "#cfc6c4", "#6d6377", mid_t=0.1, light_t=0.3, tone=0.0)
    nt = mat.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord")
    x, y, z = C.xyz(nt, tc.outputs["Object"])
    rr = (x * x + z * z).sqrt()  # raggio dal centro (oggetto di raggio 1)
    front = -y > 0.0
    ang = x.atan2(z)
    streak = ((ang * 23.0).sin() * 0.5 + 0.5) * 0.35 + ((ang * 57.0).sin() * 0.5 + 0.5) * 0.25
    iris_m = (1.0 - rr.smoothstep(0.43, 0.47)) * front
    C.overlay_tone(mat, iris_m, iris_light, mid=iris_dark, shadow="#1b1720")
    # gradiente/striature dell'iride
    C.overlay_tone(mat, iris_m * (rr.smoothstep(0.2, 0.42) * 0.6 + streak * 0.4) * 0.65, iris_dark,
                   mid=iris_dark, shadow="#120f16")
    limb = (1.0 - abs(rr - 0.445).smoothstep(0.012, 0.03)) * front
    C.overlay_tone(mat, limb, "#1a151c", mid="#140f16", shadow="#0d0a10")
    pupil = (1.0 - rr.smoothstep(0.17, 0.19)) * front
    C.overlay_tone(mat, pupil, "#0b080c", mid="#0b080c", shadow="#050406")
    # catchlight fisso in alto a sinistra (convenzione anime), emissivo
    cx, cz = x - (-0.15), z - 0.07
    cl = (cx * cx + cz * cz).sqrt()
    cx2, cz2 = x - 0.12, z + 0.1
    cl2 = (cx2 * cx2 + cz2 * cz2).sqrt()
    catch = ((1.0 - cl.smoothstep(0.06, 0.08)) + (1.0 - cl2.smoothstep(0.025, 0.035))).clamp() * front
    C.overlay_tone(mat, catch, "#ffffff", mid="#ffffff", shadow="#f4f0ea")
    return mat


# ------------------------------------------------------------------ costruzione
def build_actor(key, col_parent=None):
    from bl_ext.user_default.mpfb.services.humanservice import HumanService  # noqa: E402
    from bl_ext.user_default.mpfb.services.targetservice import TargetService  # noqa: E402

    d = DESIGNS[key]
    col = C.collection(f"ACT_{key}", col_parent)
    for o in list(col.objects):
        bpy.data.objects.remove(o, do_unlink=True)

    bpy.ops.object.select_all(action="DESELECT")
    base = HumanService.create_human(macro_detail_dict=d["macro"])
    face = dict(d["face"])
    for sd in ("l", "r"):
        face[f"eyes/{sd}-eye-scale-incr"] = EYE_SCALE.get(key, 0.0)
    for t, w in ANIME_FACE.items():
        for sd in (("l", "r") if "{s}" in t else (None,)):
            n = t.format(s=sd) if sd else t
            face[n] = min(1.0, face.get(n, 0.0) + w * ANIME_AMT[key])
    for t, w in face.items():
        if w > 0.0:
            TargetService.load_target(base, str(TARGETS / f"{t}.target.gz"), weight=w)
    TargetService.bake_targets(base)
    rig = HumanService.add_builtin_rig(base, "default")
    base.name = base.data.name = f"{key}_corpo"
    rig.name = rig.data.name = f"{key}_rig"
    for o in (base, rig):
        C.link_to(o, col)

    # punti di riferimento del volto (dopo il bake)
    eye_l, eye_l_pts = _centroid(base, ["helper-l-eye"])
    eye_r, _ = _centroid(base, ["helper-r-eye"])
    eye_rad = max((p - eye_l).length for p in eye_l_pts) * 0.98
    mouth_c, _ = _centroid(base, ["joint-mouth"])
    act = Actor(key, rig, base, col, {"L": eye_l, "R": eye_r}, eye_rad)

    # espressioni come shape key (blink, sopracciglia)
    race = max(d["macro"]["race"], key=d["macro"]["race"].get)
    for e in EXPRESSIONS:
        p = TARGETS / "expression/units" / race / f"{e}.target.gz"
        if p.exists():
            TargetService.load_target(base, str(p), weight=0.0, name=e)

    # labbra: vertici spostati dal target mouth-compression
    kb = base.data.shape_keys.key_blocks if base.data.shape_keys else None
    if kb and "mouth-compression" in kb:
        basis, mc = kb[0], kb["mouth-compression"]
        disp = [(mc.data[i].co - basis.data[i].co).length for i in range(len(basis.data))]
        mx_d = max(disp)
        pts = [basis.data[i].co.copy() for i, dd in enumerate(disp) if dd > 0.6 * mx_d]
        lip_c = sum(pts, Vector()) / len(pts)
        act.lips = (lip_c, max(abs(p.x - lip_c.x) for p in pts), (max(p.z for p in pts) - min(p.z for p in pts)) / 2)
    else:
        act.lips = (mouth_c + Vector((0, -0.01, -0.025)), 0.025, 0.01)
    skin = skin_material(key, d, eye_l, eye_rad, act.lips)
    C.set_material(base, skin, 0)

    # sorgenti per abiti/capelli (prima di eliminare gli helper)
    srcs = {}
    for part, groups in (("tights", ["helper-tights"]), ("skirt", ["helper-skirt"])):
        o = _dup(base, f"{key}_{part}", col)
        _keep_only(o, _group_verts(o, groups))
        srcs[part] = o
    for part, prefixes in (("hands", HAND_PREFIX), ("feet", FOOT_PREFIX)):
        o = _dup(base, f"{key}_{part}", col)
        body_ids = set(_group_verts(o, ["body"]))
        _keep_only(o, [i for i in _dominant_bone_verts(o, prefixes) if i in body_ids])
        srcs[part] = o

    # corpo: solo pelle + ciglia
    keep = _group_verts(base, ["body", "helper-l-eyelashes-1", "helper-l-eyelashes-2",
                               "helper-r-eyelashes-1", "helper-r-eyelashes-2"])
    lash_ids = set(_group_verts(base, ["helper-l-eyelashes-1", "helper-l-eyelashes-2",
                                       "helper-r-eyelashes-1", "helper-r-eyelashes-2"]))
    me = base.data
    lash_attr = me.attributes.new("is_lash", "BOOLEAN", "POINT")
    for i in lash_ids:
        lash_attr.data[i].value = True
    _keep_only(base, keep)
    for m in list(base.modifiers):
        if m.type == "MASK":
            base.modifiers.remove(m)
    base.add_rest_position_attribute = True
    lash = C.toon_material("LASH", "#1d1619", "#140f12", "#0b080b", tone=0.0)
    C.set_material(base, lash, 1)
    la = base.data.attributes.get("is_lash")
    for p in base.data.polygons:
        if la and all(la.data[v].value for v in p.vertices):
            p.material_index = 1
        p.use_smooth = True
    _add_mods(base, subsurf=2)
    # china da anime sul corpo: solo sagoma e intersezioni, niente pieghe "anatomiche" sul viso
    try:
        base.lineart.use_crease_override = True
        base.lineart.crease_threshold = math.radians(70)
    except AttributeError:
        pass

    # occhi
    for side, c in (("L", eye_l), ("R", eye_r)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20, radius=1.0, location=c)
        eye = bpy.context.active_object
        eye.name = f"{key}_occhio_{side}"
        eye.scale = (eye_rad,) * 3
        C.link_to(eye, col)
        for p in eye.data.polygons:
            p.use_smooth = True
        C.set_material(eye, eye_material(key, *d["iris"]))
        bpy.context.view_layer.update()
        parent_to_bone(eye, rig, f"eye.{side}")
        act.parts[f"eye_{side}"] = eye

    _build_costume(act, d, srcs)
    for o in srcs.values():
        if o.name in bpy.data.objects and not o.get("keep"):
            bpy.data.objects.remove(o, do_unlink=True)
    return act


def _z_extent(obj):
    zs = [v.co.z for v in obj.data.vertices]
    return min(zs), max(zs)


def _cut(obj, pred):
    _keep_only(obj, [v.index for v in obj.data.vertices if pred(v.co)])


def _collar(obj, height=0.075, flare=0.03):
    """Estrude il bordo superiore (scollo) verso l'alto e l'esterno: bavero rialzato da noir."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.edges.ensure_lookup_table()
    zmax = max(v.co.z for v in bm.verts)
    edges = [e for e in bm.edges if e.is_boundary and all(v.co.z > zmax - 0.06 for v in e.verts)]
    if edges:
        ret = bmesh.ops.extrude_edge_only(bm, edges=edges)
        nv = [g for g in ret["geom"] if isinstance(g, bmesh.types.BMVert)]
        cx = sum((v.co.x for v in nv)) / len(nv)
        cy = sum((v.co.y for v in nv)) / len(nv)
        for v in nv:
            rad = Vector((v.co.x - cx, v.co.y - cy, 0))
            if rad.length > 1e-6:
                rad.normalize()
            v.co += rad * flare + Vector((0, 0, height))
    bm.to_mesh(obj.data)
    bm.free()


def _build_costume(act, d, srcs):
    key, col, rig = act.name, act.col, act.rig
    head_z = rig.data.bones["head"].head_local.z
    knee_z = rig.data.bones["lowerleg01.L"].head_local.z
    hip_z = rig.data.bones["upperleg01.L"].head_local.z
    ankle_z = rig.data.bones["foot.L"].head_local.z
    sh_z = rig.data.bones["upperarm01.L"].head_local.z

    def finish(o, mat, off, sub=1, solid=0.0, z_gain=None):
        _inflate(o, off, z_gain)
        C.set_material(o, mat)
        for p in o.data.polygons:
            p.use_smooth = True
        _add_mods(o, subsurf=sub, solid=solid)
        o["keep"] = True
        act.parts[o.name] = o
        return o

    if key == "uomo":
        coat_c = ("#7d6a54", "#54463a", "#2a2230")
        trouser_c = ("#3d3a3c", "#28262a", "#141218")
        coat_len_z = knee_z - 0.16
    elif key == "donna":
        coat_c = ("#e8dccb", "#b9a99a", "#6a5d6c")
        trouser_c = ("#4a3f3c", "#2f2829", "#171315")
        coat_len_z = knee_z - 0.1
    else:
        coat_c = ("#3a3436", "#262225", "#121014")
        trouser_c = ("#2e2a2c", "#1e1b1d", "#0f0d10")
        coat_len_z = hip_z - 0.12

    coat_mat = C.toon_material(f"COAT_{key}", *coat_c)
    trouser_mat = C.toon_material(f"PANTS_{key}", *trouser_c)

    # parte superiore del cappotto: tights sopra i fianchi (busto + braccia fino al polso)
    top = srcs["tights"]
    top.name = top.data.name = f"{key}_cappotto_busto"
    wrist_x = rig.data.bones["wrist.L"].head_local.x - 0.025
    _cut(top, lambda co: co.z > hip_z - 0.05 and abs(co.x) < wrist_x)
    _collar(top, height=0.085 if key == "uomo" else 0.05, flare=0.035 if key == "uomo" else 0.02)
    finish(top, coat_mat, 0.016 if key != "donna" else 0.012, solid=0.006)

    # falde: skirt helper tagliato alla lunghezza del cappotto, allargato verso il basso
    skirt = srcs["skirt"]
    skirt.name = skirt.data.name = f"{key}_cappotto_falde"
    _cut(skirt, lambda co: co.z > coat_len_z)
    zlo, zhi = _z_extent(skirt)
    finish(skirt, coat_mat, 0.02, solid=0.006, z_gain=lambda z: 1.0 + 1.6 * (1 - (z - zlo) / max(zhi - zlo, 1e-4)))
    # gruppo "vento": peso crescente verso l'orlo
    vg = skirt.vertex_groups.new(name="vento")
    zlo, zhi = _z_extent(skirt)
    for v in skirt.data.vertices:
        w = min(1.0, max(0.0, 1 - (v.co.z - zlo) / max(zhi - zlo, 1e-4))) ** 1.5
        vg.add([v.index], w, "REPLACE")
    act.parts["falde"] = skirt

    # pantaloni (dal tights sotto i fianchi) — duplicato dalla sorgente originale
    legs = _dup(act.body, f"{key}_pantaloni", col)
    _keep_only(legs, [v.index for v in legs.data.vertices if v.co.z < hip_z + 0.06 and v.co.z > ankle_z + 0.02])
    finish(legs, trouser_mat, 0.009)

    # scarpe e guanti
    shoes = srcs["feet"]
    shoes.name = shoes.data.name = f"{key}_scarpe"
    finish(shoes, C.toon_material("SHOES", "#2a2224", "#1a1517", "#0c0a0c"), 0.007)
    hands = srcs["hands"]
    if key == "uomo":
        hands.name = hands.data.name = f"{key}_guanti"
        finish(hands, C.toon_material("GLOVES", "#3b2c26", "#271d1a", "#120d0e"), 0.0025)
    else:
        srcs.pop("hands")
        bpy.data.objects.remove(hands, do_unlink=True)

    # capelli: calotta ricavata dallo scalpo del corpo (l'helper MPFB è una chioma lunga)
    hair = _dup(act.body, f"{key}_capelli", col)
    ey = act.eye_center["L"].y
    ez = act.eye_center["L"].z
    hcy = act.rig.data.bones["head"].head_local.y
    front_line = ez + (0.062 if key != "donna" else 0.058)
    def scalp(co):
        return (co.z - ez) > hairline_py(abs(co.x), co.y - ey, d["hair_style"]) + 0.003

    _keep_only(hair, [v.index for v in hair.data.vertices if scalp(v.co) and v.co.z > ez - 0.08])
    hair_mat = C.toon_material(f"HAIR_{key}", *d["hair"], mid_t=0.2, light_t=0.55)
    vol = 0.006 if d["hair_style"] == "short" else 0.014
    # spessore nullo sul bordo: l'attaccatura visibile è quella dipinta (morbida) sulla pelle
    hair_gain = {}
    for v in hair.data.vertices:
        above = (v.co.z - ez) - hairline_py(abs(v.co.x), v.co.y - ey, d["hair_style"])
        hair_gain[v.index] = 0.15 + 0.85 * _ss(0.004, 0.035, above)
    hair.data.update()
    for v in hair.data.vertices:
        v.co += v.normal * vol * hair_gain[v.index]
    finish(hair, hair_mat, 0.0, sub=1)
    srcs.pop("hair", None)
    if d["hair_style"] == "chignon":
        _chignon(act, hair_mat)
    _locks(act, hair_mat, LOCKS[key])

    # cappello
    top_z = max(v.co.z for v in act.body.data.vertices)
    if d["hat"] == "fedora":
        prof = [(0.0, 0.0), (0.105, 0.0), (0.112, 0.012), (0.106, 0.10), (0.085, 0.135), (0.04, 0.125), (0.0, 0.118)]
        crown = _lathe(f"{key}_fedora", prof, col)
        brim = _lathe(f"{key}_fedora_tesa", [(0.10, 0.0), (0.15, -0.004), (0.175, 0.012), (0.176, 0.02),
                                              (0.15, 0.006), (0.10, 0.008)], col)
        _hat_place(act, [crown, brim], top_z - 0.085, C.toon_material("FEDORA", "#4a4038", "#2f2824", "#151114"),
                   band=C.toon_material("HATBAND", "#1c1618", "#120e10", "#080607"), scale_y=1.18)
    elif d["hat"] == "bowler":
        prof = [(0.0, 0.0), (0.103, 0.0), (0.106, 0.04), (0.098, 0.09), (0.07, 0.125), (0.0, 0.138)]
        crown = _lathe(f"{key}_bombetta", prof, col)
        brim = _lathe(f"{key}_bombetta_tesa", [(0.10, 0.0), (0.135, 0.004), (0.142, 0.016), (0.125, 0.008),
                                                (0.10, 0.01)], col)
        _hat_place(act, [crown, brim], top_z - 0.075, C.toon_material("BOWLER", "#1f1b1d", "#141113", "#09080a"),
                   band=None, scale_y=1.15)


# ciocche da anime: lame affusolate che spuntano dall'attaccatura (frangia, basette, nuca)
# (gruppo, numero, lunghezza m, larghezza m, arco orizzontale in gradi, altezza della radice rispetto agli occhi)
LOCKS = {
    "uomo": [("frangia", 7, 0.085, 0.030, (-55, 55), 0.060, 0.55),
             ("basette", 4, 0.070, 0.026, (-100, -70, 70, 100), 0.035, 0.2),
             ("nuca", 6, 0.075, 0.034, (130, 230), 0.02, 0.1)],
    "donna": [("frangia", 9, 0.105, 0.030, (-60, 60), 0.062, 0.7),
              ("ciocche_viso", 2, 0.180, 0.052, (-82, 82), 0.045, 0.15)],
    "trombettiere": [("basette", 6, 0.055, 0.026, (-110, -75, 75, 110), 0.03, 0.15),
                     ("nuca", 5, 0.06, 0.03, (140, 220), 0.02, 0.05)],
}


def _locks(act, mat, spec):
    """Ciocche di capelli a lama (sezione a rombo appiattita, punta aguzza) posate su un ellissoide che
    approssima la testa; la frangia scende sulla fronte e si apre ai lati, come nel disegno anime."""
    import random
    rng = random.Random(C.CFG["seeds"]["global"] + len(act.name))
    me0 = act.body.data
    ez = act.eye_center["L"].z
    ey = act.eye_center["L"].y
    # ellissoide misurato sulla fascia della fronte (sopra orecchie e naso), riportato all'equatore
    top = max(v.co.z for v in me0.vertices)
    band = [v.co for v in me0.vertices if ez + 0.03 < v.co.z < ez + 0.08]
    cz = ez + 0.02
    rz = top - cz + 0.008
    zb = ez + 0.055
    kb = max(0.3, 1 - ((zb - cz) / rz) ** 2) ** 0.5
    rx = (max(abs(c.x) for c in band) + 0.008) / kb
    ymin, ymax = min(c.y for c in band), max(c.y for c in band)
    cy = (ymin + ymax) / 2
    ry = ((ymax - ymin) / 2 + 0.008) / kb
    center = Vector((0.0, cy, cz))

    def surf(az, h):
        """Punto sull'ellissoide: az=0 davanti (verso -Y), positivo verso +X; h = quota sopra gli occhi."""
        z = ez + h
        k = max(0.0, 1 - ((z - cz) / rz) ** 2) ** 0.5
        a = math.radians(az)
        p = Vector((rx * k * math.sin(a), cy - ry * k * math.cos(a), z))
        n = Vector(((p.x - center.x) / rx ** 2, (p.y - center.y) / ry ** 2, (p.z - center.z) / rz ** 2)).normalized()
        return p, n

    verts, faces = [], []
    for name, n, L, w, arc, h, splay in spec:
        if len(arc) == 4:   # due archi (lato sinistro e destro)
            azs = [M_lerp(arc[0], arc[1], (i + 0.5) / (n // 2)) for i in range(n // 2)] + \
                  [M_lerp(arc[2], arc[3], (i + 0.5) / (n - n // 2)) for i in range(n - n // 2)]
        else:
            azs = [M_lerp(arc[0], arc[1], (i + 0.5) / n) for i in range(n)]
        for az in azs:
            az += rng.uniform(-4, 4)
            Ll = L * rng.uniform(0.85, 1.15)
            if name == "frangia":   # al centro corta (sopra le sopracciglia), più lunga verso le tempie
                Ll *= 0.5 + 0.5 * abs(az) / max(abs(x) for x in arc)
            ww = w * rng.uniform(0.85, 1.15)
            p0, nrm = surf(az, h + rng.uniform(-0.006, 0.006))
            # giù lungo la testa, aperta verso l'esterno secondo l'azimut (la frangia si divide al centro)
            side = Vector((math.cos(math.radians(az)), math.sin(math.radians(az)), 0.0))
            down = Vector((0, 0, -1))
            tang = (down - nrm * down.dot(nrm)).normalized()
            K = 9
            ring_prev = None
            base_i = len(verts)
            for j in range(K):
                t = j / (K - 1)
                sway = side * (splay * Ll * 0.35 * t * t) * (1 if az >= 0 else -1) * (1 if abs(az) < 120 else 0)
                c = p0 + tang * (Ll * t) + nrm * (0.012 * math.sin(math.pi * min(1.0, t * 1.2)) + 0.004) + sway
                wt = ww * (1 - t) ** 0.75
                th = wt * 0.32
                bt = tang.cross(nrm).normalized()
                if j == K - 1:
                    verts.append(c)
                    tip = len(verts) - 1
                    for q in range(4):
                        faces.append((ring_prev + q, ring_prev + (q + 1) % 4, tip))
                    break
                ring = len(verts)
                verts.extend([c + bt * wt / 2, c + nrm * th, c - bt * wt / 2, c - nrm * th * 0.4])
                if ring_prev is not None:
                    for q in range(4):
                        faces.append((ring_prev + q, ring_prev + (q + 1) % 4, ring + (q + 1) % 4, ring + q))
                else:   # radice chiusa
                    faces.append((ring + 3, ring + 2, ring + 1, ring))
                ring_prev = ring
    me = bpy.data.meshes.new(f"{act.name}_ciocche")
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    ob = bpy.data.objects.new(f"{act.name}_ciocche", me)
    act.col.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = True
    C.set_material(ob, mat)
    ss = ob.modifiers.new("Subsurf", "SUBSURF")
    ss.levels = ss.render_levels = 1
    bpy.context.view_layer.update()
    parent_to_bone(ob, act.rig, "head")
    act.parts["ciocche_anime"] = ob


def M_lerp(a, b, t):
    return a + (b - a) * t


def _hat_place(act, objs, z, mat, band=None, scale_y=1.15):
    head = act.rig.data.bones["head"]
    cy = head.head_local.y - 0.01
    for o in objs:
        o.location = (0.0, cy, z)
        o.scale = (1.0, scale_y, 1.0)
        o.rotation_euler = (math.radians(-5), 0, 0)
        C.set_material(o, mat)
        sub = o.modifiers.new("Subsurf", "SUBSURF")
        sub.levels = sub.render_levels = 1
        sol = o.modifiers.new("Spessore", "SOLIDIFY")
        sol.thickness = 0.004
        bpy.context.view_layer.update()
        parent_to_bone(o, act.rig, "head")
        act.parts[o.name] = o
    if band:
        b = _lathe(f"{act.name}_nastro", [(0.1075, 0.012), (0.109, 0.035)], act.col)
        b.location = (0.0, cy, z)
        b.scale = (1.0, scale_y, 1.0)
        b.rotation_euler = (math.radians(-5), 0, 0)
        C.set_material(b, band)
        bpy.context.view_layer.update()
        parent_to_bone(b, act.rig, "head")


def _chignon(act, mat):
    """Chignon basso sulla nuca + ciocche libere (curve) che il vento muove."""
    head = act.rig.data.bones["head"]
    hz = head.head_local.z
    nape = Vector((0.0, head.head_local.y + 0.085, hz + 0.02))
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=0.055, location=nape)
    bun = bpy.context.active_object
    bun.name = f"{act.name}_chignon"
    bun.scale = (1.15, 0.8, 0.85)
    C.link_to(bun, act.col)
    tex = bpy.data.textures.new("bun_noise", "CLOUDS")
    tex.noise_scale = 0.35
    dp = bun.modifiers.new("Ciocche", "DISPLACE")
    dp.texture = tex
    dp.strength = 0.018
    ss = bun.modifiers.new("Subsurf", "SUBSURF")
    ss.levels = ss.render_levels = 1
    for p in bun.data.polygons:
        p.use_smooth = True
    C.set_material(bun, mat)
    bpy.context.view_layer.update()
    parent_to_bone(bun, act.rig, "head")
    act.parts["chignon"] = bun
    # ciocche libere attorno al viso
    strands = []
    rng = __import__("random").Random(C.CFG["seeds"]["global"])
    ex = abs(act.eye_center["L"].x)
    for i in range(4):  # v6: meno fili sottili, le ciocche anime fanno il lavoro
        side = 1 if i % 2 else -1
        cu = bpy.data.curves.new(f"ciocca_{i}", "CURVE")
        cu.dimensions = "3D"
        cu.bevel_depth = 0.0018 + rng.random() * 0.0012
        cu.bevel_resolution = 1
        sp = cu.splines.new("BEZIER")
        sp.bezier_points.add(2)
        x0 = side * (ex + 0.03 + rng.random() * 0.012)
        y0 = act.eye_center['L'].y + 0.05 + rng.random() * 0.03
        z0 = act.eye_center['L'].z + 0.02 + rng.random() * 0.025
        pts = [(x0, y0, z0), (x0 + side * 0.008, y0 - 0.006, z0 - 0.05), (x0 + side * 0.004, y0 + 0.004, z0 - 0.095)]
        for bp, p in zip(sp.bezier_points, pts):
            bp.co = p
            bp.handle_left_type = bp.handle_right_type = "AUTO"
        sp.bezier_points[0].radius = 1.0
        sp.bezier_points[-1].radius = 0.15
        o = bpy.data.objects.new(cu.name, cu)
        act.col.objects.link(o)
        cu.materials.append(mat)
        bpy.context.view_layer.update()
        parent_to_bone(o, act.rig, "head")
        strands.append(o)
    act.parts["ciocche"] = strands


def place(act, xy, facing_deg=0.0):
    """facing_deg: 0 = guarda verso +Y (mare). Il modello MPFB guarda verso -Y: ruotiamo di 180°."""
    act.rig.location = (xy[0], xy[1], 0.0)
    act.rig.rotation_euler = (0.0, 0.0, math.radians(180 + facing_deg))
