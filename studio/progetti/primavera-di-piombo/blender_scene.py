"""Previs Blender di «Primavera di piombo».

Costruisce il Bar Primavera e l'esterno sul Lungarno, i quattro personaggi (manichini con
colori di costume), la continuità sulla linea del tempo del film e una camera per inquadratura.
Rende per ogni inquadratura:
  previs/<id>/c_####.png   animatic a colori
  previs/<id>/d_####.png   profondità (bianco = vicino) per il controllo VACE di Wan

Uso:  python blender_scene.py [--shots s03,s06] [--res 640x360] [--samples 8] [--save scena.blend]
(richiede il modulo bpy: pip install bpy)
"""
import argparse
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shots import FPS, SHOTS, frames_needed  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
F = lambda t: int(round(t * FPS)) + 1  # secondi del film -> frame Blender

# ------------------------------------------------------------------ utilità
def mat(name, rgb, emit=0.0, rough=0.6, metal=0.0, alpha=1.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Alpha"].default_value = alpha
    if emit:
        b.inputs["Emission Color"].default_value = (*rgb, 1)
        b.inputs["Emission Strength"].default_value = emit
    return m


def put(obj, m, coll):
    if m:
        obj.data.materials.append(m)
    for c in obj.users_collection:
        c.objects.unlink(obj)
    coll.objects.link(obj)
    return obj


def box(coll, name, center, size, m=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center, rotation=rot)
    o = bpy.context.object
    o.name, o.scale = name, size
    if m is not None and m.name == "vetro" and not name.startswith("scheggia"):
        o.visible_camera = False   # i vetri trasparenti sporcano la profondità
    return put(o, m, coll)


def cyl(coll, name, center, r, h, m=None, verts=24, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=center, rotation=rot)
    o = bpy.context.object
    o.name = name
    return put(o, m, coll)


def sphere(coll, name, center, r, m=None, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=r, location=center)
    o = bpy.context.object
    o.name, o.scale = name, scale
    bpy.ops.object.shade_smooth()
    return put(o, m, coll)


def limb(coll, name, p0, p1, r, m=None):
    """Cilindro tra due punti (braccia, gambe, canne)."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    o = cyl(coll, name, (p0 + p1) / 2, r, d.length, m, verts=12)
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = d.to_track_quat("Z", "Y")
    bpy.ops.object.shade_smooth()
    return o


def visible(objs, ranges):
    """Mostra gli oggetti solo negli intervalli [t0, t1) del film."""
    for o in objs:
        o.hide_render = True
        o.keyframe_insert("hide_render", frame=0)
        for t0, t1 in ranges:
            o.hide_render = False
            o.keyframe_insert("hide_render", frame=F(t0))
            o.hide_render = True
            o.keyframe_insert("hide_render", frame=F(t1))
        for fc in o.animation_data.action.fcurves:
            for k in fc.keyframe_points:
                k.interpolation = "CONSTANT"


def new_coll(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


# ------------------------------------------------------------------ materiali
M = {}


def init_materials():
    M.update(dict(
    floor=mat("pavimento", (0.36, 0.62, 0.55), rough=0.3),          # verde schiuma di mare
    wall=mat("muro", (0.82, 0.66, 0.42)),
    mural=mat("aranceto", (0.12, 0.16, 0.06), emit=0.0),
    orange=mat("arance", (0.95, 0.55, 0.08), emit=0.6),
    gold=mat("oro", (0.8, 0.6, 0.2), metal=0.8, rough=0.3),
    wood=mat("legno", (0.32, 0.16, 0.07)),
    counter=mat("bancone", (0.25, 0.12, 0.06), rough=0.35),
    red=mat("rosso", (0.75, 0.05, 0.04), rough=0.4),
    chrome=mat("cromo", (0.85, 0.85, 0.85), metal=1, rough=0.15),
    glass=mat("vetro", (0.7, 0.85, 0.9), rough=0.05, alpha=0.25),
    mirror=mat("specchio", (0.9, 0.9, 0.9), metal=1, rough=0.02),
    bottle=mat("bottiglie", (0.2, 0.5, 0.2), rough=0.1),
    jukebox=mat("jukebox", (1.0, 0.55, 0.15), emit=2.0),
    cup=mat("tazzina", (0.95, 0.95, 0.92)),
    gun=mat("pistola", (0.08, 0.08, 0.09), metal=0.8, rough=0.3),
    petal=mat("petali", (0.8, 0.02, 0.08)),
    skin=mat("pelle", (0.92, 0.75, 0.62)),
    skin_pale=mat("pelle_chiara", (0.96, 0.84, 0.76)),
    black=mat("nero", (0.03, 0.03, 0.03)),
    z_suit=mat("azzurro_polvere", (0.55, 0.7, 0.85)),
    z_shirt=mat("blu_elettrico", (0.05, 0.2, 0.9)),
    m_jacket=mat("bordeaux", (0.42, 0.04, 0.07), rough=0.3),
    m_lens=mat("lenti_fume", (0.6, 0.45, 0.2), metal=1, rough=0.05),
    s_shirt=mat("camicia_bianca", (0.95, 0.95, 0.93)),
    s_grey=mat("grigio", (0.55, 0.55, 0.55)),
    f_dress=mat("crema_fiori", (0.96, 0.9, 0.76)),
    f_hair=mat("rame", (0.72, 0.24, 0.07)),
    sky=mat("cielo", (1.0, 0.55, 0.25), emit=1.5),
    river=mat("arno", (0.35, 0.3, 0.2), metal=0.6, rough=0.1),
    stone=mat("pietra", (0.75, 0.6, 0.38)),
    car=mat("spider_rossa", (0.8, 0.03, 0.03), rough=0.25, metal=0.3),
    ))

# ------------------------------------------------------------------ personaggi
def person(coll, name, root, facing, outfit, pose="stand", seat_h=0.48, aim=None, extras=()):
    """Manichino: root = punto a terra, facing = angolo (gradi) verso cui guarda.
    pose: stand | seated. aim = punto 3D verso cui punta l'arma (braccio destro)."""
    rx, ry = root[0], root[1]
    a = math.radians(facing)
    fwd = Vector((math.cos(a), math.sin(a), 0))
    side = Vector((math.cos(a - math.pi / 2), math.sin(a - math.pi / 2), 0))  # destra
    base = Vector((rx, ry, 0))
    parts = []
    hip = seat_h if pose == "seated" else 0.92
    legs_m, torso_m, shirt_m, skin_m, hair_m = outfit[:5]
    # gambe
    for s in (-1, 1):
        h0 = base + side * (0.1 * s) + Vector((0, 0, hip))
        if pose == "seated":
            knee = h0 + fwd * 0.45
            foot = Vector((knee.x, knee.y, 0.05 if seat_h < 0.6 else 0.35))
            parts += [limb(coll, f"{name}_coscia", h0, knee, 0.075, legs_m),
                      limb(coll, f"{name}_stinco", knee, foot, 0.06, legs_m)]
        else:
            parts.append(limb(coll, f"{name}_gamba", h0, h0 - Vector((0, 0, hip - 0.04)), 0.07, legs_m))
    if "skirt" in extras:  # abito di Flora
        top = base + Vector((0, 0, hip + 0.15))
        o = cyl(coll, f"{name}_gonna", top - Vector((0, 0, 0.35)) + (fwd * 0.12 if pose == "seated" else Vector()),
                0.26, 0.7, legs_m)
        parts.append(o)
    # busto
    sh = base + Vector((0, 0, hip + 0.55))
    torso = cyl(coll, f"{name}_busto", base + Vector((0, 0, hip + 0.28)), 0.17, 0.56, torso_m)
    torso.rotation_euler[2] = a
    torso.scale = (0.75, 1.15, 1)
    parts.append(torso)
    parts.append(box(coll, f"{name}_colletto", sh + fwd * 0.1 + Vector((0, 0, -0.05)), (0.05, 0.2, 0.12),
                     shirt_m, rot=(0, 0, a)))
    # testa
    head_c = sh + Vector((0, 0, 0.17))
    parts.append(sphere(coll, f"{name}_testa", head_c, 0.11, skin_m, scale=(1, 1, 1.15)))
    parts.append(sphere(coll, f"{name}_naso", head_c + fwd * 0.105 + Vector((0, 0, -0.01)), 0.025, skin_m))
    hair_scale = (1.05, 1.05, 0.7)
    if "long_hair" in extras:
        parts.append(sphere(coll, f"{name}_capelli_lunghi", head_c - fwd * 0.14 + Vector((0, 0, -0.15)), 0.12,
                            hair_m, scale=(1, 1, 1.7)))
    if "curls" in extras:
        hair_scale = (1.3, 1.3, 0.9)
    parts.append(sphere(coll, f"{name}_capelli", head_c + Vector((0, 0, 0.05)) - fwd * 0.02, 0.12, hair_m,
                        scale=hair_scale))
    if "glasses" in extras:
        for s in (-1, 1):
            parts.append(sphere(coll, f"{name}_lente", head_c + fwd * 0.1 + side * 0.045 * s + Vector((0, 0, 0.02)),
                                0.032, M["m_lens"], scale=(0.6, 1, 0.8)))
    if "moustache" in extras:
        parts.append(box(coll, f"{name}_baffi", head_c + fwd * 0.105 + Vector((0, 0, -0.045)), (0.03, 0.09, 0.02),
                         M["s_grey"], rot=(0, 0, a)))
    if "apron" in extras:
        parts.append(box(coll, f"{name}_grembiule", base + fwd * 0.2 + Vector((0, 0, 0.75)), (0.02, 0.36, 0.7),
                         M["s_shirt"], rot=(0, 0, a)))
    # braccia
    for s in (-1, 1):
        p0 = sh + side * (0.23 * s)
        if aim is not None and s == 1:
            d = (Vector(aim) - p0).normalized()
            hand = p0 + d * 0.62
            parts.append(limb(coll, f"{name}_braccio_arma", p0, hand, 0.05, torso_m))
            g = limb(coll, f"{name}_arma", hand, hand + d * (0.75 if "shotgun" in extras else 0.22),
                     0.03 if "shotgun" in extras else 0.022, M["gun"])
            parts.append(g)
            if "shotgun" in extras:  # sostegno con la sinistra
                parts.append(limb(coll, f"{name}_braccio_sx", sh - side * 0.23, hand + d * 0.35, 0.05, torso_m))
        elif aim is not None and "shotgun" in extras:
            continue
        else:
            elbow = p0 + Vector((0, 0, -0.3)) + fwd * 0.05
            hand = elbow + fwd * 0.3 + Vector((0, 0, 0.02 if pose == "seated" else -0.1))
            parts += [limb(coll, f"{name}_omero", p0, elbow, 0.05, torso_m),
                      limb(coll, f"{name}_avambraccio", elbow, hand, 0.045, torso_m)]
    return parts


def build_people():
    c = new_coll("Personaggi")
    Z = (M["z_suit"], M["z_suit"], M["z_shirt"], M["skin_pale"], M["black"])
    Me = (M["black"], M["m_jacket"], M["black"], M["skin"], M["black"])
    Sa = (M["black"], M["black"], M["s_shirt"], M["skin"], M["s_grey"])
    Fl = (M["f_dress"], M["f_dress"], M["f_dress"], M["skin_pale"], M["f_hair"])
    flora_chest = (-3.4, 2.5, 1.25)
    sandro_chest = (-4.6, 1.0, 1.4)
    zeff_chest = (3.2, -0.3, 0.95)
    # Zeffiro: destra del tavolo, guarda Mercurio (+y). Dalle 56 s punta Flora.
    visible(person(c, "Zeffiro", (3.2, -0.3), 90, Z, "seated", extras=("curls",)), [(0, 56), (86, 999)])
    visible(person(c, "ZeffiroArma", (3.2, -0.3), 90, Z, "seated", aim=flora_chest, extras=("curls",)), [(56, 86)])
    # Mercurio: sinistra del tavolo, guarda Zeffiro (-y). Dalle 56 s punta Sandro.
    visible(person(c, "Mercurio", (3.2, 1.3), -90, Me, "seated", extras=("glasses",)), [(0, 56), (86, 999)])
    visible(person(c, "MercurioArma", (3.2, 1.3), -90, Me, "seated", aim=sandro_chest, extras=("glasses",)),
            [(56, 86)])
    # Sandro: sempre dietro il bancone. Doppietta su Zeffiro da 52,5 a 86 s.
    sx = ("moustache", "apron", "glasses")
    visible(person(c, "Sandro", (-4.6, 1.0), 0, Sa, "stand", extras=sx), [(0, 52.5), (86, 999)])
    visible(person(c, "SandroArma", (-4.6, 1.0), 0, Sa, "stand", aim=zeff_chest, extras=sx + ("shotgun",)),
            [(52.5, 86)])
    # Flora: entra a 32,5 s, cammina 38,8→43, siede sull'ultimo sgabello fino a 98,5, esce entro 104.
    fx = ("skirt", "long_hair")
    walker = person(c, "FloraInPiedi", (0, 0), 0, Fl, "stand", extras=fx)
    root = bpy.data.objects.new("FloraRadice", None)
    c.objects.link(root)
    for o in walker:
        o.parent = root
    path = [(32.5, (1.5, -3.3), 90), (38.8, (1.5, -3.0), 160), (41.0, (-1.6, -2.2), 120),
            (43.0, (-3.0, 2.5), 90), (98.5, (-3.0, 2.5), -60), (101.0, (-0.5, -1.5), -60), (104.0, (1.5, -4.5), -90)]
    for t, (x, y), ang in path:
        root.location = (x, y, 0)
        root.rotation_euler = (0, 0, math.radians(ang))
        root.keyframe_insert("location", frame=F(t))
        root.keyframe_insert("rotation_euler", frame=F(t))
    visible(walker, [(32.5, 43.0), (98.5, 104.0)])
    visible(person(c, "FloraSeduta", (-3.4, 2.5), 0, Fl, "seated", seat_h=0.78, extras=fx), [(43.0, 98.5)])
    # conchiglia
    sh = sphere(c, "Conchiglia", (-3.05, 2.5, 0.98), 0.09, M["mirror"], scale=(1, 1, 0.35))
    visible([sh], [(43.0, 98.5)])


# ------------------------------------------------------------------ bar
def build_bar():
    c = new_coll("BarPrimavera")
    W, D, H = 10.0, 7.0, 3.2                     # x da -5 a 5, y da -3.5 a 3.5
    box(c, "pavimento", (0, 0, -0.05), (W, D, 0.1), M["floor"])
    box(c, "soffitto", (0, 0, H + 0.05), (W, D, 0.1), M["wall"])
    box(c, "muro_sinistro", (-5.05, 0, H / 2), (0.1, D, H), M["wall"])
    # muro di fondo: aranceto dipinto
    box(c, "muro_fondo", (0, 3.55, H / 2), (W, 0.1, H), M["mural"])
    import random
    rnd = random.Random(1975)
    for i in range(60):
        x, z = rnd.uniform(-1.2, 4.8), rnd.uniform(0.8, 3.0)
        sphere(c, f"arancia_{i}", (x, 3.49, z), rnd.uniform(0.05, 0.09), M["orange"], scale=(1, 0.3, 1))
    # muro destro con finestra sul Lungarno (y -1..2, z 0.9..2.5)
    box(c, "muro_dx_a", (5.05, -2.25, H / 2), (0.1, 2.5, H), M["wall"])
    box(c, "muro_dx_b", (5.05, 2.75, H / 2), (0.1, 1.5, H), M["wall"])
    box(c, "muro_dx_basso", (5.05, 0.5, 0.45), (0.1, 3.0, 0.9), M["wall"])
    box(c, "muro_dx_alto", (5.05, 0.5, 2.85), (0.1, 3.0, 0.7), M["wall"])
    box(c, "vetro_finestra", (5.05, 0.5, 1.7), (0.02, 3.0, 1.6), M["glass"])
    # muro d'ingresso con porta a vetri (x 1..2)
    box(c, "muro_fronte_a", (-2.0, -3.55, H / 2), (6.0, 0.1, H), M["wall"])
    box(c, "muro_fronte_b", (3.5, -3.55, H / 2), (3.0, 0.1, H), M["wall"])
    box(c, "muro_fronte_alto", (1.5, -3.55, 2.85), (1.0, 0.1, 0.7), M["wall"])
    door = [box(c, "porta_vetro", (1.5, -3.55, 1.25), (0.9, 0.03, 2.4), M["glass"]),
            box(c, "porta_telaio", (1.5, -3.55, 2.47), (1.0, 0.06, 0.06), M["gold"])]
    visible(door[:1], [(0, 33.0)])               # il vetro si infrange a 33 s
    shards = []
    for i in range(40):
        x, y = rnd.uniform(0.6, 2.6), rnd.uniform(-3.4, -1.0)
        shards.append(box(c, f"scheggia_{i}", (x, y, 0.005), (rnd.uniform(0.04, 0.15), rnd.uniform(0.03, 0.1), 0.01),
                          M["glass"], rot=(0, 0, rnd.uniform(0, 3.14))))
    visible(shards, [(33.0, 999)])
    # bancone a sinistra, sgabelli rossi, specchi e bottiglie
    box(c, "bancone", (-4.0, 0.5, 0.55), (0.6, 5.0, 1.1), M["counter"])
    box(c, "piano_bancone", (-4.0, 0.5, 1.12), (0.75, 5.1, 0.05), M["chrome"])
    box(c, "specchio", (-4.98, 0.5, 2.1), (0.02, 4.5, 1.2), M["mirror"])
    for j, z in enumerate((1.6, 2.0, 2.4)):
        box(c, f"mensola_{j}", (-4.88, 0.5, z), (0.2, 4.5, 0.03), M["wood"])
        for k in range(14):
            cyl(c, f"bottiglia_{j}_{k}", (-4.88, -1.5 + k * 0.3, z + 0.15), 0.035, 0.28, M["bottle"], verts=10)
    for k, y in enumerate((-1.5, -0.5, 0.5, 1.5, 2.5)):
        cyl(c, f"sgabello_seduta_{k}", (-3.4, y, 0.76), 0.19, 0.06, M["red"])
        cyl(c, f"sgabello_gamba_{k}", (-3.4, y, 0.38), 0.03, 0.76, M["chrome"], verts=8)
    # tavolo vicino alla finestra, due sedie, tazzine, pistole
    cyl(c, "tavolo_piano", (3.2, 0.5, 0.75), 0.45, 0.04, M["wood"])
    cyl(c, "tavolo_gamba", (3.2, 0.5, 0.37), 0.05, 0.74, M["chrome"], verts=8)
    for y in (-0.3, 1.3):
        box(c, f"sedia_{y}", (3.2, y, 0.44), (0.42, 0.42, 0.05), M["wood"])
        box(c, f"schienale_{y}", (3.2, y + (-0.2 if y < 0.5 else 0.2), 0.75), (0.42, 0.04, 0.6), M["wood"])
    for y in (0.15, 0.85):
        cyl(c, f"tazzina_{y}", (3.05, y, 0.8), 0.04, 0.06, M["cup"], verts=12)
    guns = [box(c, "revolver_z", (3.35, 0.2, 0.78), (0.22, 0.05, 0.04), M["gun"], rot=(0, 0, 0.4)),
            box(c, "revolver_m", (3.35, 0.85, 0.78), (0.22, 0.05, 0.04), M["gun"], rot=(0, 0, -0.3))]
    visible(guns, [(0, 56), (86, 999)])
    # juke-box sul muro di fondo
    box(c, "jukebox", (1.5, 3.2, 0.75), (0.9, 0.55, 1.5), M["wood"])
    cyl(c, "jukebox_arco", (1.5, 3.2, 1.5), 0.45, 0.55, M["jukebox"], rot=(math.pi / 2, 0, 0))
    cyl(c, "disco_rosso", (1.5, 2.9, 1.0), 0.17, 0.01, M["red"], rot=(math.pi / 2.6, 0, 0))
    # petali: alcuni dall'ingresso di Flora, tantissimi dopo lo sparo
    p1 = [box(c, f"petalo_a{i}", (rnd.uniform(-1, 3), rnd.uniform(-3.3, 1.5), 0.004), (0.05, 0.035, 0.005),
              M["petal"], rot=(0, 0, rnd.uniform(0, 3.14))) for i in range(40)]
    visible(p1, [(33.0, 999)])
    p2 = []
    for i in range(260):
        x, y = rnd.uniform(-3.8, 4.8), rnd.uniform(-3.3, 3.3)
        z = 0.78 if (abs(x - 3.2) < 0.4 and abs(y - 0.5) < 0.4) else (1.15 if -4.3 < x < -3.7 else 0.004)
        p2.append(box(c, f"petalo_b{i}", (x, y, z), (0.05, 0.035, 0.005), M["petal"],
                      rot=(0, 0, rnd.uniform(0, 3.14))))
    visible(p2, [(77.5, 999)])
    # bicchiere con le perle (dopo il nero)
    gl = cyl(c, "bicchiere_perle", (-4.0, 1.3, 1.2), 0.04, 0.12, M["glass"], verts=12)
    visible([gl], [(86.0, 999)])
    # luci: sole dalla finestra + calde interne
    bpy.ops.object.light_add(type="SUN", location=(8, 0, 6), rotation=(0, math.radians(60), math.radians(10)))
    sun = bpy.context.object
    sun.data.energy, sun.data.color = 4.0, (1.0, 0.78, 0.5)
    for x in (-3.0, 0.5, 3.5):
        bpy.ops.object.light_add(type="POINT", location=(x, 0.5, 2.9))
        l = bpy.context.object
        l.data.energy, l.data.color = 350, (1.0, 0.7, 0.4)


def build_exterior():
    """Lungarno al tramonto, a y=100: strada lungo x, fiume, ponte con le botteghe."""
    c = new_coll("Lungarno")
    box(c, "strada", (20, 100, -0.05), (80, 8, 0.1), M["stone"])
    box(c, "spalletta", (20, 104.2, 0.45), (80, 0.4, 0.9), M["stone"])
    box(c, "arno", (20, 122, -4.0), (80, 36, 0.1), M["river"])
    box(c, "palazzi", (20, 95.5, 6), (80, 1, 12), M["wall"])
    for i in range(3):                                         # tre arcate
        box(c, f"pila_{i}", (40, 108 + i * 10, -2), (4, 2.5, 6), M["stone"])
    box(c, "ponte_impalcato", (40, 122, 1.5), (6, 32, 1.5), M["stone"])
    import random
    rnd = random.Random(7)
    for i in range(14):                                        # botteghe sul ponte
        h = rnd.uniform(2.5, 4.5)
        for s in (-1, 1):
            box(c, f"bottega_{i}_{s}", (40 + s * 2.3, 107 + i * 2.2, 2.25 + h / 2), (1.6, 2.1, h),
                mat(f"bottega_{i % 4}", [(0.85, 0.6, 0.3), (0.9, 0.75, 0.45), (0.75, 0.5, 0.25), (0.95, 0.8, 0.55)][i % 4]))
    box(c, "cielo", (20, 160, 20), (200, 1, 60), M["sky"])
    # Spider rossa con Flora: parte a 104 s, corre lungo x
    car = bpy.data.objects.new("SpiderRadice", None)
    c.objects.link(car)
    parts = [box(c, "spider_scocca", (0, 0, 0.45), (3.9, 1.6, 0.5), M["car"]),
             box(c, "spider_cofano", (1.1, 0, 0.72), (1.6, 1.5, 0.08), M["car"]),
             box(c, "spider_parabrezza", (0.2, 0, 0.95), (0.05, 1.4, 0.4), M["glass"], rot=(0, -0.4, 0))]
    for x in (-1.3, 1.3):
        for y in (-0.8, 0.8):
            parts.append(cyl(c, "ruota", (x, y, 0.32), 0.32, 0.2, M["black"], rot=(math.pi / 2, 0, 0)))
    parts += person(c, "FloraAuto", (-0.3, 0.35), 0, (M["f_dress"],) * 3 + (M["skin_pale"], M["f_hair"]),
                    "seated", seat_h=0.45, extras=("long_hair",))
    for p in parts:
        p.parent = car
    for t, x in ((0, 0.0), (104.0, 0.0), (118.8, 45.0)):
        car.location = (x, 101.5, 0)
        car.keyframe_insert("location", frame=F(t))
    for fc in car.animation_data.action.fcurves:
        for k in fc.keyframe_points:
            k.interpolation = "QUAD" if k.co[0] > F(100) else "CONSTANT"
    return car


# ------------------------------------------------------------------ camere
def look_rot(loc, target, roll_deg):
    d = Vector(target) - Vector(loc)
    if d.normalized().z < -0.999:                     # zenitale
        return (0.0, 0.0, math.radians(roll_deg))
    q = d.to_track_quat("-Z", "Y")
    e = q.to_euler()
    if roll_deg:
        e.rotate_axis("Z", math.radians(roll_deg))
    return e


def car_pos(t):
    if t <= 104:
        return Vector((0, 101.5, 0))
    u = (t - 104) / (118.8 - 104)
    return Vector((45 * u * u, 101.5, 0))


def make_camera(shot):
    cam = shot["cam"]
    data = bpy.data.cameras.new(f"cam_{shot['id']}")
    data.sensor_width = 36
    data.dof.use_dof = False
    o = bpy.data.objects.new(f"cam_{shot['id']}", data)
    bpy.context.scene.collection.objects.link(o)
    f0 = F(shot["t0"])
    f1 = f0 + frames_needed(shot) - 1
    for f, loc, tgt, lens, roll in ((f0, cam["loc0"], cam["target0"], cam["lens0"], cam["roll0"]),
                                    (f1, cam["loc1"], cam["target1"], cam["lens1"], cam["roll1"])):
        if shot["id"] == "s45":                      # primo piano di Flora che guida: segue l'auto
            t = (f - 1) / FPS
            base = car_pos(t)
            loc = base + Vector((1.6, 1.2, 1.25))
            tgt = base + Vector((-0.3, 0.35, 1.05))
        o.location = loc
        o.rotation_euler = look_rot(loc, tgt, roll)
        data.lens = lens
        o.keyframe_insert("location", frame=f)
        o.keyframe_insert("rotation_euler", frame=f)
        data.keyframe_insert("lens", frame=f)
    for fc in list(o.animation_data.action.fcurves) + list(data.animation_data.action.fcurves):
        for k in fc.keyframe_points:
            k.interpolation = "BEZIER"
    return o, f0, f1


# ------------------------------------------------------------------ render
def setup_render(res, samples, gpu=False):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    if gpu:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for kind in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = kind
                prefs.get_devices()
                if any(d.type == kind for d in prefs.devices):
                    for d in prefs.devices:
                        d.use = d.type == kind
                    sc.cycles.device = "GPU"
                    print("[render] GPU", kind, flush=True)
                    break
            except TypeError:
                continue
    sc.render.use_persistent_data = True
    sc.cycles.samples = samples
    sc.cycles.use_denoising = samples > 1
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.fps = FPS
    sc.render.image_settings.file_format = "PNG"
    w = sc.world or bpy.data.worlds.new("mondo")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.9, 0.55, 0.3, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.4
    sc.view_layers[0].use_pass_z = True
    # compositor: Composite = colore, Viewer = profondità grezza (letta da Python)
    sc.use_nodes = True
    nt = sc.node_tree
    nt.nodes.clear()
    rl = nt.nodes.new("CompositorNodeRLayers")
    comp = nt.nodes.new("CompositorNodeComposite")
    out = nt.nodes.new("CompositorNodeOutputFile")
    out.name = "zout"
    out.format.file_format = "OPEN_EXR"
    out.format.color_depth = "32"
    out.format.color_mode = "RGB"
    nt.links.new(rl.outputs["Image"], comp.inputs["Image"])
    nt.links.new(rl.outputs["Depth"], out.inputs[0])


def read_depth(path):
    import numpy as np
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.empty(w * h * img.channels, dtype=np.float32)
    img.pixels.foreach_get(px)
    z = px.reshape(h, w, img.channels)[::-1, :, 0].copy()
    bpy.data.images.remove(img)
    os.remove(path)
    return z


def save_depth_video(frames, d):
    """Profondità inversa normalizzata sull'intera inquadratura: bianco = vicino."""
    import numpy as np
    from PIL import Image
    z = np.stack(frames)
    z = np.where(np.isfinite(z) & (z < 1e4), z, np.nan)
    near = np.nanpercentile(z, 1)
    far = np.nanpercentile(z, 99)
    inv = (1.0 / np.clip(np.nan_to_num(z, nan=1e9), near, None) - 1.0 / far) / (1.0 / near - 1.0 / far)
    inv = (np.clip(inv, 0, 1) * 255).astype(np.uint8)
    for i, f in enumerate(inv):
        Image.fromarray(f).save(os.path.join(d, f"d_{i:04d}.png"))


def render_chiavi(ids, res, samples, gpu=False):
    """Primo fotogramma di ogni inquadratura, pulito, in chiavi/<id>.png (base dei fotogrammi chiave)."""
    setup_render(res, samples, gpu)
    sc = bpy.context.scene
    sc.cycles.use_denoising = True
    out = os.path.join(HERE, "chiavi")
    os.makedirs(out, exist_ok=True)
    sc.node_tree.nodes["zout"].base_path = "/tmp/zscarto"
    for shot in SHOTS:
        if shot["kind"] != "gen" or (ids and shot["id"] not in ids):
            continue
        sc.camera = bpy.data.objects[f"cam_{shot['id']}"]
        sc.frame_set(F(shot["t0"]))
        sc.render.filepath = os.path.join(out, f"{shot['id']}.png")
        bpy.ops.render.render(write_still=True)
        print(f"[chiave] {shot['id']}", flush=True)


def render_shots(ids, res, samples, keyframes_only=False, depth_only=False, gpu=False):
    setup_render(res, samples, gpu)
    sc = bpy.context.scene
    for shot in SHOTS:
        if shot["kind"] != "gen" or (ids and shot["id"] not in ids):
            continue
        if depth_only and not shot["control"]:
            continue
        sc.camera = bpy.data.objects[f"cam_{shot['id']}"]
        f0 = F(shot["t0"])
        f1 = f0 + frames_needed(shot) - 1
        frames = [f0, (f0 + f1) // 2, f1] if keyframes_only else list(range(f0, f1 + 1))
        d = os.path.join(HERE, "previs", shot["id"])
        os.makedirs(d, exist_ok=True)
        if depth_only and len([x for x in os.listdir(d) if x.startswith("d_")]) >= len(frames):
            print(f"[render] {shot['id']} già pronto", flush=True)
            continue
        print(f"[render] {shot['id']} frame {f0}-{f1} ({len(frames)})", flush=True)
        depth = []
        zout = sc.node_tree.nodes["zout"]
        zout.base_path = d
        zout.file_slots[0].path = "z_"
        for i, f in enumerate(frames):
            sc.frame_set(f)
            sc.render.filepath = os.path.join(d, f"c_{i:04d}.png")
            bpy.ops.render.render(write_still=True)
            depth.append(read_depth(os.path.join(d, f"z_{f:04d}.exr")))
        save_depth_video(depth, d)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default="")
    ap.add_argument("--res", default="640x360")
    ap.add_argument("--samples", type=int, default=8)
    ap.add_argument("--save", default="primavera_previs.blend")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--keyframes", action="store_true", help="solo primo, medio e ultimo frame")
    ap.add_argument("--chiavi", action="store_true", help="solo il primo fotogramma pulito di ogni inquadratura")
    ap.add_argument("--depth-only", action="store_true", help="solo le inquadrature guidate dalla profondità")
    ap.add_argument("--gpu", action="store_true", help="Cycles su GPU (CUDA/OptiX)")
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])

    bpy.ops.wm.read_factory_settings(use_empty=True)
    init_materials()
    sc = bpy.context.scene
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 1, F(118.8)
    build_bar()
    build_people()
    build_exterior()
    for shot in SHOTS:
        if shot["kind"] == "gen":
            make_camera(shot)
    if args.save:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, args.save))
    if not args.no_render:
        ids = set(filter(None, args.shots.split(",")))
        if args.chiavi:
            render_chiavi(ids, tuple(map(int, args.res.split("x"))), args.samples, args.gpu)
            return
        render_shots(ids, tuple(map(int, args.res.split("x"))), args.samples, args.keyframes, args.depth_only, args.gpu)


if __name__ == "__main__":
    main()
