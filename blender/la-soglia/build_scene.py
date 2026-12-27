"""
LA SOGLIA - scena originale, interamente procedurale (Blender 5.x, Cycles).

Uso:
  blender --background --python build_scene.py            -> crea la-soglia.blend
  python build_scene.py [out.blend]                       -> idem, con il modulo bpy
"""
import math, os, sys
import bpy, bmesh, addon_utils
import numpy as np
from mathutils import Vector

addon_utils.enable("cycles", default_set=True)
HERE = os.path.dirname(os.path.abspath(__file__))
FPS, SECONDS = 24, 10
FRAMES = FPS * SECONDS
rng = np.random.default_rng(11)

# ------------------------------------------------------------------ layout
YAW = math.radians(38)                                   # rotazione dell'anello
N = Vector((-math.sin(YAW), -math.cos(YAW), 0))          # asse dell'anello (verso camera)
T = Vector((math.cos(YAW), -math.sin(YAW), 0))           # laterale
RING_XY = Vector((1.6, 2.0, 0))
R_OUT, R_IN, DEPTH = 13.0, 9.3, 3.4
STEP_H, STEP_D, STEPS, STAIR_W = 0.25, 0.42, 55, 2.1
STAIR_FRONT = 18.5
WIND = Vector((0.93, 0.36, 0)).normalized()
CAM_Y = -62.0


def terrain(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    t = np.clip((y + 64) / 62, 0, 1)
    rise = 6.6 * (t * t * (3 - 2 * t))
    back = -0.035 * np.clip(y - 6, 0, None) ** 1.5
    roll = 0.55 * np.sin(x * 0.11 + 0.6) * t + 0.35 * np.sin(y * 0.16 + x * 0.07) + 0.05 * x * t
    return rise + back + roll


BASE_Z = float(terrain(RING_XY.x, RING_XY.y))
RING_C = Vector((RING_XY.x, RING_XY.y, BASE_Z + 11.4))
STAIR_START = RING_XY + N * STAIR_FRONT
STAIR_Z0 = float(terrain(STAIR_START.x, STAIR_START.y)) - 0.1

# ------------------------------------------------------------------ helpers
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
scene = bpy.context.scene
scene.name = "La Soglia"


def collection(name, hidden=False):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    c.hide_render = c.hide_viewport = hidden
    return c


ARCH, FIELD, FIG, LIGHT = (collection(n) for n in ("Architettura", "Campo", "Figura", "Luce e camera"))
LIB = collection("Libreria istanze", hidden=True)


def mesh_obj(name, verts, faces, col, mat=None, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    if mat:
        me.materials.append(mat)
    if smooth:
        me.shade_smooth()
    return ob


def linear(id_data):
    """Interpolazione lineare su tutte le f-curve del datablock."""
    act = id_data.animation_data.action
    for layer in act.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for k in fc.keyframe_points:
                        k.interpolation = 'LINEAR'


class Nodes:
    """Mini-DSL per costruire node tree."""
    def __init__(self, tree):
        self.t = tree

    def new(self, kind, inputs=None, **props):
        n = self.t.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        for k, v in (inputs or {}).items():
            self.set(n.inputs[k], v)
        return n

    def set(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, sock)
        elif isinstance(v, bpy.types.Node):
            self.t.links.new(next(o for o in v.outputs if o.enabled), sock)
        else:
            sock.default_value = v

    def math(self, op, a, b=None, c=None, clamp=False):
        n = self.t.nodes.new("ShaderNodeMath")
        n.operation, n.use_clamp = op, clamp
        for i, v in enumerate((a, b, c)):
            if v is not None:
                self.set(n.inputs[i], v)
        return n.outputs[0]

    def vmath(self, op, a, b=None, scale=None):
        n = self.t.nodes.new("ShaderNodeVectorMath")
        n.operation = op
        self.set(n.inputs[0], a)
        if b is not None:
            self.set(n.inputs[1], b)
        if scale is not None:
            self.set(n.inputs["Scale"], scale)
        return n.outputs["Value"] if op in ("LENGTH", "DOT_PRODUCT") else n.outputs["Vector"]

    def ramp(self, fac, stops, interp='LINEAR'):
        n = self.t.nodes.new("ShaderNodeValToRGB")
        cr = n.color_ramp
        cr.interpolation = interp
        while len(cr.elements) < len(stops):
            cr.elements.new(0.5)
        for e, (p, c) in zip(cr.elements, stops):
            e.position = p
            e.color = (*c, 1) if len(c) == 3 else c
        self.set(n.inputs[0], fac)
        return n.outputs[0]

    def mix(self, fac, a, b, blend='MIX'):
        n = self.t.nodes.new("ShaderNodeMix")
        n.data_type, n.blend_type = 'RGBA', blend
        self.set(n.inputs[0], fac)
        ca, cb = [s for s in n.inputs if s.type == 'RGBA'][:2]
        self.set(ca, a if not isinstance(a, tuple) else (*a, 1)[:4])
        self.set(cb, b if not isinstance(b, tuple) else (*b, 1)[:4])
        return next(o for o in n.outputs if o.type == 'RGBA')

    def noise(self, vec, scale, detail=3, rough=0.5):
        n = self.new("ShaderNodeTexNoise", {"Vector": vec, "Scale": scale, "Detail": detail, "Roughness": rough})
        return n.outputs[0]


def material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    n = Nodes(m.node_tree)
    out = n.new("ShaderNodeOutputMaterial")
    return m, n, out


# ------------------------------------------------------------------ materiali
def plaster(name, dark, light, joints=False, grain=1.0):
    m, n, out = material(name)
    co = n.new("ShaderNodeTexCoord").outputs["Object"]
    big = n.noise(co, 0.16, 4, 0.6)
    streak = n.noise(n.vmath('MULTIPLY', co, (1.3, 1.3, 0.12)), 1.0, 5, 0.65)
    fine = n.noise(co, 9.0, 6, 0.7)
    v = n.math('ADD', n.math('MULTIPLY', big, 0.55), n.math('MULTIPLY', streak, 0.45))
    col = n.ramp(v, [(0.36, dark), (0.64, light)])
    col = n.mix(0.22, col, n.ramp(fine, [(0.3, (0.35,) * 3), (0.7, (1.0,) * 3)]), 'MULTIPLY')
    height = n.math('MULTIPLY', fine, 0.5)
    if joints:                      # 24 giunti radiali, come le ore di una meridiana
        s = n.new("ShaderNodeSeparateXYZ", {0: co})
        ang = n.math('DIVIDE', n.math('ARCTAN2', s.outputs[2], s.outputs[0]), 2 * math.pi / 24)
        d = n.math('ABSOLUTE', n.math('SUBTRACT', n.math('FRACT', n.math('ADD', ang, 100.5)), 0.5))
        rad = n.math('SQRT', n.math('ADD', n.math('POWER', s.outputs[0], 2.0), n.math('POWER', s.outputs[2], 2.0)))
        dist = n.math('MULTIPLY', n.math('MULTIPLY', d, 2 * math.pi / 24), rad)
        groove = n.math('SUBTRACT', 1.0, n.math('DIVIDE', dist, 0.045, clamp=True), clamp=True)
        col = n.mix(n.math('MULTIPLY', groove, 0.55), col, tuple(c * 0.25 for c in dark))
    bump = n.new("ShaderNodeBump", {"Strength": 0.35 * grain, "Distance": 0.05, "Height": height})
    b = n.new("ShaderNodeBsdfPrincipled", {"Base Color": col, "Roughness": 0.92, "Normal": bump})
    b.inputs["Specular IOR Level"].default_value = 0.15
    n.set(out.inputs[0], b)
    return m


def plant(name, low, mid, high, tip, zmax):
    """Colore per altezza + variazione per chiazza + schiarita dove passa la raffica."""
    m, n, out = material(name)
    geo = n.new("ShaderNodeTexCoord").outputs["Object"]
    z = n.math('DIVIDE', n.new("ShaderNodeSeparateXYZ", {0: geo}).outputs[2], zmax, clamp=True)
    col = n.ramp(z, [(0.0, low), (0.45, mid), (0.74, high), (0.95, tip)])
    tint = n.new("ShaderNodeAttribute", attribute_type='INSTANCER', attribute_name="tint").outputs["Fac"]
    gust = n.new("ShaderNodeAttribute", attribute_type='INSTANCER', attribute_name="gust").outputs["Fac"]
    col = n.mix(n.math('MULTIPLY', tint, 0.55), col, (0.62, 0.44, 0.24), 'MULTIPLY')
    val = n.math('ADD', 0.58, n.math('MULTIPLY', gust, 0.95))
    col = n.new("ShaderNodeHueSaturation", {"Value": val, "Color": col}).outputs[0]
    d = n.new("ShaderNodeBsdfDiffuse", {"Color": col})
    t = n.new("ShaderNodeBsdfTranslucent", {"Color": col})
    n.set(out.inputs[0], n.new("ShaderNodeMixShader", {0: 0.35, 1: d, 2: t}))
    return m


def flat(name, color, rough=0.9, translucent=0.0):
    m, n, out = material(name)
    b = n.new("ShaderNodeBsdfPrincipled", {"Base Color": (*color, 1), "Roughness": rough})
    b.inputs["Specular IOR Level"].default_value = 0.1
    if translucent:
        t = n.new("ShaderNodeBsdfTranslucent", {"Color": (*color, 1)})
        b = n.new("ShaderNodeMixShader", {0: translucent, 1: b, 2: t})
    n.set(out.inputs[0], b)
    return m


M_RING = plaster("Intonaco corallo", (0.50, 0.105, 0.055), (0.74, 0.215, 0.115), joints=True)
M_STAIR = plaster("Pietra rosata", (0.66, 0.47, 0.36), (0.86, 0.68, 0.55), grain=0.7)
M_WHEAT = plant("Grano", (0.075, 0.062, 0.022), (0.34, 0.27, 0.095), (0.66, 0.51, 0.22), (0.88, 0.72, 0.40), 0.95)
M_GREEN = plant("Steli fiore", (0.02, 0.035, 0.012), (0.06, 0.10, 0.03), (0.10, 0.15, 0.05), (0.12, 0.17, 0.06), 0.95)
M_LILAC = plant("Petali lilla", (0.16, 0.07, 0.36), (0.24, 0.11, 0.50), (0.40, 0.22, 0.68), (0.62, 0.45, 0.82), 1.05)
M_WHITE = plant("Petali bianchi", (0.5, 0.42, 0.40), (0.68, 0.6, 0.56), (0.85, 0.78, 0.72), (0.92, 0.88, 0.82), 0.85)
M_SOIL = flat("Terra", (0.055, 0.034, 0.014))


# ------------------------------------------------------------------ anello
def build_ring():
    c, hd = 0.10, DEPTH / 2                          # smusso, mezza profondita'
    prof = [(R_IN + c, -hd), (R_OUT - c, -hd), (R_OUT, -hd + c), (R_OUT, hd - c),
            (R_OUT - c, hd), (R_IN + c, hd), (R_IN, hd - c), (R_IN, -hd + c)]
    seg, k = 256, len(prof)
    v, f = [], []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        v += [(r * math.cos(a), y, r * math.sin(a)) for r, y in prof]
    for i in range(seg):
        j = (i + 1) % seg
        for p in range(k):
            q = (p + 1) % k
            f.append((i * k + p, j * k + p, j * k + q, i * k + q))
    ob = mesh_obj("Anello", v, f, ARCH, M_RING)
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data); bm.free()
    ob.data.shade_smooth_by_angle(angle=math.radians(30)) if hasattr(ob.data, "shade_smooth_by_angle") else None
    ob.data.set_sharp_from_angle(angle=math.radians(30))
    ob.location, ob.rotation_euler = RING_C, (0, 0, -YAW)
    return ob


# ------------------------------------------------------------------ scala
def build_stairs():
    """Una sola rampa a sbalzo, intradosso liscio, che finisce nel vuoto."""
    top, thick = [], 0.55
    for i in range(STEPS):
        top += [(i * STEP_D, i * STEP_H), (i * STEP_D, (i + 1) * STEP_H)]
    top.append((STEPS * STEP_D, STEPS * STEP_H))
    slope = STEP_H / STEP_D
    bottom = [(STEPS * STEP_D, STEPS * STEP_H - thick), (0.0, -thick - 0.6)]
    prof = top + bottom
    n, w = len(prof), STAIR_W / 2
    v = [(x, -w, z) for x, z in prof] + [(x, w, z) for x, z in prof]
    f = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    f += [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    ob = mesh_obj("Scala", v, f, ARCH, M_STAIR)
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data); bm.free()
    bev = ob.modifiers.new("Smusso", 'BEVEL')
    bev.width, bev.segments, bev.limit_method = 0.018, 2, 'ANGLE'
    d = -N
    ob.location = (STAIR_START.x, STAIR_START.y, STAIR_Z0)
    ob.rotation_euler = (0, 0, math.atan2(d.y, d.x))
    return ob


# ------------------------------------------------------------------ campo
def build_terrain():
    xs, ys = np.linspace(-70, 70, 160), np.linspace(-66, 60, 150)
    X, Y = np.meshgrid(xs, ys)
    Z = terrain(X, Y)
    v = np.stack([X, Y, Z], -1).reshape(-1, 3)
    w = len(xs)
    f = [(r * w + c, r * w + c + 1, (r + 1) * w + c + 1, (r + 1) * w + c)
         for r in range(len(ys) - 1) for c in range(w - 1)]
    return mesh_obj("Terreno", v.tolist(), f, FIELD, M_SOIL, smooth=True)


def ribbon(v, f, base, lean, h, w, seg=4):
    """Stelo piatto e curvo. Restituisce punta e direzione finale."""
    side = Vector((-lean.y, lean.x, 0)).normalized() * w if lean.length > 1e-6 else Vector((w, 0, 0))
    i0 = len(v)
    p = base
    for s in range(seg + 1):
        t = s / seg
        p = base + Vector((lean.x * t * t, lean.y * t * t, h * t))
        k = 1 - 0.65 * t
        v += [p - side * k, p + side * k]
    f += [(i0 + 2 * s, i0 + 2 * s + 1, i0 + 2 * s + 3, i0 + 2 * s + 2) for s in range(seg)]
    return p, (Vector((lean.x * 2, lean.y * 2, h))).normalized()


def spindle(v, f, p, d, length, r, sides=5, rings=(0.0, 0.25, 0.7, 1.0), prof=(0.25, 1.0, 0.75, 0.05)):
    a = d.orthogonal().normalized(); b = d.cross(a)
    i0 = len(v)
    for t, k in zip(rings, prof):
        c = p + d * length * t
        v += [c + (a * math.cos(2 * math.pi * s / sides) + b * math.sin(2 * math.pi * s / sides)) * r * k
              for s in range(sides)]
    for q in range(len(rings) - 1):
        for s in range(sides):
            s2 = (s + 1) % sides
            f.append((i0 + q * sides + s, i0 + q * sides + s2, i0 + (q + 1) * sides + s2, i0 + (q + 1) * sides + s))


def build_library():
    out = []
    for k in range(5):                               # ciuffi di grano
        v, f = [], []
        for _ in range(24):
            r, a = 0.24 * math.sqrt(rng.random()), rng.random() * 2 * math.pi
            base = Vector((r * math.cos(a), r * math.sin(a), -0.05))
            la = rng.random() * 2 * math.pi
            lean = Vector((math.cos(la), math.sin(la), 0)) * rng.uniform(0.05, 0.30)
            h = rng.uniform(0.62, 0.86)
            p, d = ribbon(v, f, base, lean, h, 0.0050)
            spindle(v, f, p, (d + lean * 1.2).normalized(), rng.uniform(0.08, 0.12), 0.0095)
            if rng.random() < 0.6:                   # foglia
                la += 1.5
                ribbon(v, f, base, Vector((math.cos(la), math.sin(la), 0)) * rng.uniform(0.2, 0.34),
                       h * rng.uniform(0.45, 0.7), 0.0065, 3)
        out.append(mesh_obj(f"00{k}_grano", v, f, LIB, M_WHEAT))
    for k in range(3):                               # spighe lilla
        v, f, pv, pf = [], [], [], []
        for _ in range(5):
            r, a = 0.22 * math.sqrt(rng.random()), rng.random() * 2 * math.pi
            lean = Vector((rng.normal() * 0.06, rng.normal() * 0.06, 0))
            h = rng.uniform(0.6, 0.85)
            p, d = ribbon(v, f, Vector((r * math.cos(a), r * math.sin(a), -0.05)), lean, h, 0.007)
            for j in range(26):
                t = j / 26
                o = Vector((math.cos(j * 2.4), math.sin(j * 2.4), 0.35)).normalized()
                spindle(pv, pf, p + d * (t * 0.30 - 0.06), o, 0.045 * (1 - 0.65 * t), 0.016 * (1 - 0.5 * t), 4)
        n0 = len(v)
        ob = mesh_obj(f"01{k}_lilla", v + pv, f + [tuple(i + n0 for i in q) for q in pf], LIB, M_GREEN)
        ob.data.materials.append(M_LILAC)
        for i in range(len(f), len(ob.data.polygons)):
            ob.data.polygons[i].material_index = 1
        out.append(ob)
    v, f, pv, pf = [], [], [], []                    # margherite
    for _ in range(9):
        r, a = 0.26 * math.sqrt(rng.random()), rng.random() * 2 * math.pi
        p, d = ribbon(v, f, Vector((r * math.cos(a), r * math.sin(a), -0.05)),
                      Vector((rng.normal() * 0.08, rng.normal() * 0.08, 0)), rng.uniform(0.6, 0.82), 0.005)
        d = (d + Vector((rng.normal() * 0.3, -0.35, 0))).normalized()
        a1 = d.orthogonal().normalized(); b1 = d.cross(a1)
        for j in range(9):
            q = a1 * math.cos(j * 0.698) + b1 * math.sin(j * 0.698)
            s = q.cross(d) * 0.010
            i0 = len(pv)
            pv += [p + q * 0.008, p + q * 0.03 + s + d * 0.004, p + q * 0.046, p + q * 0.03 - s + d * 0.004]
            pf.append((i0, i0 + 1, i0 + 2, i0 + 3))
    n0 = len(v)
    ob = mesh_obj("020_margherite", v + pv, f + [tuple(i + n0 for i in q) for q in pf], LIB, M_GREEN)
    ob.data.materials.append(M_WHITE)
    for i in range(len(f), len(ob.data.polygons)):
        ob.data.polygons[i].material_index = 1
    out.append(ob)
    return out


def value_noise(x, y, s, seed):
    g = np.random.default_rng(seed).random((256, 256))
    u, v = (x * s) % 256, (y * s) % 256
    i, j = u.astype(int), v.astype(int)
    fu, fv = u - i, v - j
    fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
    i2, j2 = (i + 1) % 256, (j + 1) % 256
    return ((g[i, j] * (1 - fu) + g[i2, j] * fu) * (1 - fv) + (g[i, j2] * (1 - fu) + g[i2, j2] * fu) * fv)


def build_field():
    """Punti nel solo cono visivo; densita' maggiore vicino alla camera."""
    n = 350000
    y = rng.uniform(CAM_Y + 1, 16, n)
    x = rng.uniform(-40, 40, n)
    dist = y - CAM_Y
    keep = np.abs(x) < dist * 0.40 + 4
    dens = np.interp(dist, [6, 25, 60, 80], [1.0, 0.8, 0.62, 0.5])
    keep &= rng.random(n) < dens
    sx, sy = x - STAIR_START.x, y - STAIR_START.y     # libera l'attacco della scala
    along, across = sx * -N.x + sy * -N.y, sx * T.x + sy * T.y
    keep &= ~((np.abs(across) < STAIR_W / 2 + 0.12) & (along > -0.1) & (along < 2.0))
    x, y, dist = x[keep], y[keep], dist[keep]
    z = terrain(x, y)
    n = len(x)
    kind = rng.integers(0, 5, n)
    band = value_noise(x + 90, y + 90, 0.16, 3) * 0.6 + value_noise(x + 90, y + 90, 0.5, 4) * 0.4
    p_fl = np.clip((27 + 0.35 * x - dist) / 9, 0, 1) * np.clip((band - 0.30) / 0.14, 0, 1)
    p_fl = np.maximum(p_fl, 0.85 * np.clip((band - 0.66) / 0.05, 0, 1) * (dist < 52))
    r = rng.random(n)
    fl = r < p_fl * 0.8
    kind[fl] = np.where(rng.random(fl.sum()) < 0.72, rng.integers(5, 8, fl.sum()), 8)
    me = bpy.data.meshes.new("Punti campo")
    me.vertices.add(n)
    me.vertices.foreach_set("co", np.stack([x, y, z], -1).astype(np.float32).ravel())
    for name, typ, data in (("kind", 'INT', kind.astype(np.int32)),
                            ("rz", 'FLOAT', (rng.random(n) * 6.2832).astype(np.float32)),
                            ("sc", 'FLOAT', (rng.uniform(0.82, 1.18, n) * (0.9 + 0.25 * band)).astype(np.float32)),
                            ("tint", 'FLOAT', np.clip(value_noise(x + 50, y + 200, 0.09, 8) * 1.3 - 0.25
                                                      + rng.normal(0, 0.12, n), 0, 1).astype(np.float32))):
        me.attributes.new(name, typ, 'POINT').data.foreach_set("value", data)
    me.update()
    ob = bpy.data.objects.new("Campo di grano", me)
    FIELD.objects.link(ob)
    print("ciuffi:", n, "fiori:", int(fl.sum()))

    g = bpy.data.node_groups.new("Vento sul campo", 'GeometryNodeTree')
    g.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
    g.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    k = Nodes(g)
    gi, go = k.new("NodeGroupInput"), k.new("NodeGroupOutput")
    attr = lambda nm, t='FLOAT': k.new("GeometryNodeInputNamedAttribute", {"Name": nm}, data_type=t)
    sec = k.new("GeometryNodeInputSceneTime").outputs["Seconds"]
    pos = k.new("GeometryNodeInputPosition").outputs[0]
    # grandi onde che attraversano il campo + turbolenza fine
    big = k.vmath('SUBTRACT', pos, k.vmath('SCALE', tuple(WIND * 4.6), scale=sec))
    big = k.vmath('MULTIPLY', big, (1.0, 0.55, 0.0))
    small = k.vmath('SUBTRACT', pos, k.vmath('SCALE', tuple(WIND * 1.1), scale=sec))
    nb = k.noise(big, 0.10, 2, 0.45)
    ns = k.noise(small, 0.55, 1, 0.4)
    mr = k.new("ShaderNodeMapRange", {0: nb, 1: 0.36, 2: 0.66, 3: 0.0, 4: 1.0}, interpolation_type='SMOOTHSTEP')
    gust = k.math('ADD', k.math('MULTIPLY', mr.outputs[0], 0.78), k.math('MULTIPLY', ns, 0.24))
    st = k.new("GeometryNodeStoreNamedAttribute", {"Geometry": gi.outputs[0], "Name": "gust", "Value": gust},
               data_type='FLOAT', domain='POINT')
    lib = k.new("GeometryNodeCollectionInfo", {"Collection": LIB, "Separate Children": True, "Reset Children": True})
    # rotazione casuale attorno a Z, poi inclinazione nel vento attorno alla base del ciuffo
    comb = k.new("ShaderNodeCombineXYZ", {2: attr("rz").outputs[0]})
    ang = k.math('ADD', 0.05, k.math('MULTIPLY', gust, 0.62))
    tilt = k.new("FunctionNodeAxisAngleToRotation", {"Axis": (-WIND.y, WIND.x, 0), "Angle": ang})
    rot = k.new("FunctionNodeRotateRotation", {
        "Rotation": k.new("FunctionNodeEulerToRotation", {0: comb.outputs[0]}).outputs[0],
        "Rotate By": tilt.outputs[0]}, rotation_space='GLOBAL')
    inst = k.new("GeometryNodeInstanceOnPoints", {
        "Points": st.outputs[0], "Instance": lib.outputs[0], "Pick Instance": True,
        "Instance Index": attr("kind", 'INT').outputs[0], "Rotation": rot.outputs[0], "Scale": attr("sc").outputs[0]})
    k.set(go.inputs[0], inst.outputs[0])
    ob.modifiers.new("Vento", 'NODES').node_group = g
    return ob


# ------------------------------------------------------------------ figura
def build_figure():
    dark = flat("Cappotto inchiostro", (0.018, 0.022, 0.050))
    skin = flat("Pelle", (0.36, 0.20, 0.13))
    hair = flat("Capelli", (0.012, 0.009, 0.008))
    saffron = flat("Sciarpa zafferano", (0.90, 0.36, 0.02), translucent=0.35)
    root = bpy.data.objects.new("Figura", None)
    FIG.objects.link(root)

    def lathe(name, prof, mat, sx=1.0, sy=1.0, seg=20):
        v = [(r * sx * math.cos(2 * math.pi * s / seg), r * sy * math.sin(2 * math.pi * s / seg), z)
             for r, z in prof for s in range(seg)]
        f = [(q * seg + s, q * seg + (s + 1) % seg, (q + 1) * seg + (s + 1) % seg, (q + 1) * seg + s)
             for q in range(len(prof) - 1) for s in range(seg)]
        ob = mesh_obj(name, v, f, FIG, mat, smooth=True)
        ob.parent = root
        return ob

    # x = direzione di marcia; origini nei punti di rotazione
    coat = lathe("Cappotto", [(0.27, -0.62), (0.245, -0.4), (0.20, -0.1), (0.165, 0.12), (0.19, 0.36),
                              (0.205, 0.50), (0.15, 0.58), (0.07, 0.62), (0.0, 0.63)], dark, 0.78, 1.12)
    head = lathe("Testa", [(0.0, -0.125), (0.06, -0.10), (0.088, -0.03), (0.095, 0.04), (0.075, 0.10), (0.0, 0.135)],
                 skin, 1.05, 0.88)
    cap = lathe("Chioma", [(0.05, -0.12), (0.10, -0.05), (0.108, 0.04), (0.085, 0.11), (0.0, 0.15)], hair, 1.0, 0.95)
    limb = lambda nm, r1, r2, L, mat: lathe(nm, [(0.0, 0.02), (r1, 0.0), (r1, -0.05), (r2, -L + 0.03), (0.0, -L)], mat, seg=12)
    parts = {}
    for s in ("S", "D"):
        parts["thigh" + s] = limb("Coscia " + s, 0.085, 0.06, 0.46, dark)
        parts["shin" + s] = limb("Gamba " + s, 0.06, 0.045, 0.46, dark)
        sh = lathe("Scarpa " + s, [(0.0, 0.0), (0.075, 0.0), (0.07, 0.05), (0.04, 0.09), (0.0, 0.095)], hair, 1.7, 0.75, 12)
        parts["shoe" + s] = sh
        parts["arm" + s] = limb("Braccio " + s, 0.062, 0.045, 0.62, dark)

    # percorso sulla scala
    d = -N
    lane = T * 0.45                                   # lato verso la camera
    s0, rate = 20.0, 1.75                             # gradino iniziale, gradini/secondo
    root.rotation_euler = (0, 0, math.atan2(d.y, d.x))
    hip_h, thigh, shin = 0.90, 0.46, 0.46

    def tread(i):                                     # centro pedata, coordinate (avanti, su)
        return Vector((i * STEP_D + 0.17, (i + 1) * STEP_H))

    def foot(phase, side):
        """Ogni piede fa due gradini alla volta, alternandosi."""
        u = (phase - side) / 2
        k = math.floor(u); t = u - k
        a, b = tread(2 * k + side), tread(2 * k + 2 + side)
        m = min(max((t - 0.5) / 0.5, 0), 1)           # appoggio 50%, volo 50%
        e = m * m * (3 - 2 * m)
        p = a.lerp(b, e)
        p.y += 0.16 * math.sin(math.pi * m) + 0.10 * math.sin(math.pi * m) ** 2
        return p, m

    for fr in range(1, FRAMES + 2):
        ph = s0 + rate * (fr - 1) / FPS
        body = Vector((ph * STEP_D + 0.02, ph * STEP_H + hip_h + 0.06 + 0.022 * math.cos(2 * math.pi * ph)))
        w = STAIR_START + d * body.x + lane
        root.location = (w.x, w.y, STAIR_Z0 + body.y)
        root.keyframe_insert("location", frame=fr)
        swing = math.sin(math.pi * ph)
        key = lambda o, loc, rot: (setattr(o, "location", loc), setattr(o, "rotation_euler", rot),
                                   o.keyframe_insert("location", frame=fr), o.keyframe_insert("rotation_euler", frame=fr))
        sway = 0.03 * math.sin(fr * 0.41) + 0.02 * math.sin(fr * 0.73)
        key(coat, (0, 0, 0), (0.02 * swing, 0.10 + sway, 0.05 * swing))
        key(head, (0.085, 0, 0.75), (0, -0.12, 0.04 * math.sin(fr * 0.05)))
        key(cap, (0.066, 0, 0.765), (0, -0.05, 0.04 * math.sin(fr * 0.05)))
        for i, s in enumerate(("S", "D")):
            y = 0.095 if i == 0 else -0.095
            p, m = foot(ph, i)
            rel = p - body
            ankle = Vector((rel.x - 0.02, rel.y + 0.07))
            L = min(ankle.length, thigh + shin - 0.004)
            base = math.atan2(ankle.x, -ankle.y)      # angolo dalla verticale, + = avanti
            ca = (thigh ** 2 + L * L - shin ** 2) / (2 * thigh * L)
            a1 = base + math.acos(max(-1, min(1, ca)))
            knee = Vector((thigh * math.sin(a1), -thigh * math.cos(a1)))
            v2 = ankle.normalized() * L - knee
            a2 = math.atan2(v2.x, -v2.y)
            key(parts["thigh" + s], (0, y, 0), (0, -a1, 0))
            key(parts["shin" + s], (knee.x, y, knee.y), (0, -a2, 0))
            key(parts["shoe" + s], (rel.x + 0.03, y, rel.y), (0, 0.25 * math.sin(math.pi * m), 0))
            sgn = 1 if i == 0 else -1
            key(parts["arm" + s], (0.0, 0.235 * sgn, 0.50), (0.10 * sgn, -0.05 + 0.38 * swing * sgn, 0))
    for o in [root, coat, head, cap, *parts.values()]:
        linear(o)

    # sciarpa: nastro animato nel vento con Geometry Nodes (in coordinate mondo)
    lathe("Collo sciarpa", [(0.085, 0.555), (0.125, 0.58), (0.125, 0.64), (0.09, 0.665)], saffron)
    nu, nv, L = 60, 5, 2.3
    v = [(L * i / nu, 0, (j / nv - 0.5) * 0.24) for i in range(nu + 1) for j in range(nv + 1)]
    f = [(i * (nv + 1) + j, (i + 1) * (nv + 1) + j, (i + 1) * (nv + 1) + j + 1, i * (nv + 1) + j + 1)
         for i in range(nu) for j in range(nv)]
    sc = mesh_obj("Sciarpa", v, f, FIG, saffron, smooth=True)
    sc.parent, sc.location = root, (-0.03, 0, 0.61)
    sc.rotation_euler = (0, 0, math.atan2(WIND.y, WIND.x) - root.rotation_euler.z - 0.15)
    g = bpy.data.node_groups.new("Sciarpa nel vento", 'GeometryNodeTree')
    g.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
    g.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    k = Nodes(g)
    gi, go = k.new("NodeGroupInput"), k.new("NodeGroupOutput")
    sec = k.new("GeometryNodeInputSceneTime").outputs["Seconds"]
    s = k.new("ShaderNodeSeparateXYZ", {0: k.new("GeometryNodeInputPosition").outputs[0]})
    x, z = s.outputs[0], s.outputs[2]
    wave = lambda fx, ft, amp, off=0.0: k.math('MULTIPLY', k.math('SINE', k.math('ADD', off, k.math(
        'SUBTRACT', k.math('MULTIPLY', x, fx), k.math('MULTIPLY', sec, ft)))), k.math('MULTIPLY', x, amp))
    dy = k.math('ADD', wave(4.2, 8.5, 0.13), wave(8.5, 14.0, 0.045, 1.3))
    dz = k.math('ADD', wave(3.1, 6.3, 0.12, 0.7), k.math('MULTIPLY', x, 0.10))
    dz = k.math('ADD', dz, k.math('MULTIPLY', z, wave(3.6, 7.0, 0.25, 2.1)))
    off = k.new("ShaderNodeCombineXYZ", {0: k.math('MULTIPLY', x, -0.06), 1: dy, 2: dz})
    k.set(go.inputs[0], k.new("GeometryNodeSetPosition", {"Geometry": gi.outputs[0], "Offset": off.outputs[0]}))
    sc.modifiers.new("Vento", 'NODES').node_group = g
    return root


# ------------------------------------------------------------------ luna, cielo, sole
def build_sky():
    w = bpy.data.worlds.new("Cielo giada")
    scene.world = w
    w.use_nodes = True
    w.node_tree.nodes.clear()
    n = Nodes(w.node_tree)
    dirv = n.new("ShaderNodeTexCoord").outputs["Generated"]
    s = n.new("ShaderNodeSeparateXYZ", {0: dirv})
    col = n.ramp(s.outputs[2], [(0.0, (0.92, 0.47, 0.25)), (0.11, (0.86, 0.50, 0.31)), (0.21, (0.46, 0.47, 0.37)),
                                (0.34, (0.12, 0.30, 0.28)), (0.62, (0.016, 0.095, 0.115))], 'EASE')
    # velature alte, stirate, che scorrono piano
    mp = n.new("ShaderNodeMapping", {"Vector": dirv, "Scale": (2.2, 2.2, 15.0), "Rotation": (0.0, 0.16, 0.0)})
    mp.inputs["Location"].default_value = (0, 0, 0)
    mp.inputs["Location"].keyframe_insert("default_value", frame=1)
    mp.inputs["Location"].default_value = (-0.16, 0, 0.05)
    mp.inputs["Location"].keyframe_insert("default_value", frame=FRAMES)
    linear(w.node_tree)
    c = n.noise(mp.outputs[0], 1.7, 7, 0.58)
    cl = n.new("ShaderNodeMapRange", {0: c, 1: 0.52, 2: 0.80, 3: 0.0, 4: 0.42}, interpolation_type='SMOOTHSTEP')
    col = n.mix(cl.outputs[0], col, (0.95, 0.62, 0.44))
    bg = n.new("ShaderNodeBackground", {"Color": col, "Strength": 0.85})
    n.set(n.new("ShaderNodeOutputWorld").inputs[0], bg)


def build_moon(cam_loc):
    m, n, out = material("Luna")
    co = n.new("ShaderNodeTexCoord").outputs["Object"]
    maria = n.noise(co, 1.5, 4, 0.55)
    det = n.noise(co, 7.0, 6, 0.65)
    v = n.math('ADD', n.math('MULTIPLY', maria, 0.8), n.math('MULTIPLY', det, 0.2))
    col = n.ramp(v, [(0.40, (0.66, 0.47, 0.32)), (0.58, (1.0, 0.82, 0.56))])
    lw = n.new("ShaderNodeLayerWeight", {"Blend": 0.25}).outputs["Facing"]
    em = n.new("ShaderNodeEmission", {"Color": col, "Strength": 1.05})
    fac = n.ramp(lw, [(0.0, (0.94,) * 3), (0.90, (0.82,) * 3), (1.0, (0.25,) * 3)])
    n.set(out.inputs[0], n.new("ShaderNodeMixShader", {0: fac, 1: n.new("ShaderNodeBsdfTransparent"), 2: em}))
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=48, radius=1.0)
    me = bpy.data.meshes.new("Luna"); bm.to_mesh(me); bm.free()
    me.materials.append(m); me.shade_smooth()
    ob = bpy.data.objects.new("Luna", me)
    LIGHT.objects.link(ob)
    ob.scale = (52,) * 3
    for a in ("visible_shadow", "visible_diffuse", "visible_glossy"):
        setattr(ob, a, False)
    for fr, target in ((1, RING_C + Vector((0.6, 0, -5.6))), (FRAMES, RING_C + Vector((-0.2, 0, 0.2)))):
        ob.location = cam_loc + (target - cam_loc).normalized() * 1000
        ob.keyframe_insert("location", frame=fr)
    linear(ob)
    return ob


def build_light_camera():
    sd = bpy.data.lights.new("Sole", 'SUN')
    sd.energy, sd.color, sd.angle = 5.2, (1.0, 0.73, 0.48), math.radians(0.7)
    sun = bpy.data.objects.new("Sole", sd)
    LIGHT.objects.link(sun)
    for fr, az, el in ((1, 196, 24), (FRAMES, 226, 33)):          # l'ombra ruota come su una meridiana
        a, e = math.radians(az), math.radians(el)
        to_sun = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
        sun.rotation_mode = 'XYZ'
        sun.rotation_euler = to_sun.to_track_quat('Z', 'Y').to_euler()
        if fr != 1:                                               # evita salti di 360 gradi
            sun.rotation_euler.make_compatible(prev)
        prev = sun.rotation_euler.copy()
        sun.keyframe_insert("rotation_euler", frame=fr)
    linear(sun)

    cd = bpy.data.cameras.new("Camera")
    cam = bpy.data.objects.new("Camera", cd)
    LIGHT.objects.link(cam)
    scene.camera = cam
    cd.sensor_fit, cd.sensor_height = 'VERTICAL', 24
    cd.lens, cd.shift_y, cd.clip_end = 31.5, 0.232, 3000          # decentramento: verticali dritte
    z0 = float(terrain(0, CAM_Y)) + 1.75
    cam.rotation_euler = (math.radians(90), 0, 0)
    for fr, loc in ((1, (0.0, CAM_Y - 1.5, z0)), (FRAMES, (0.5, CAM_Y + 5.5, z0 + 0.75))):
        cam.location = loc
        cam.keyframe_insert("location", frame=fr)                 # Bezier: parte e arriva morbida
    return cam


build_ring(); build_stairs(); build_terrain(); build_library(); build_field(); build_figure()
cam = build_light_camera()
build_sky()
build_moon(Vector((0.2, CAM_Y + 2, cam.location.z)))

# ------------------------------------------------------------------ render
r = scene.render
r.engine = 'CYCLES'
r.fps, scene.frame_start, scene.frame_end = FPS, 1, FRAMES
r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1350, 100
r.use_persistent_data = True
r.image_settings.file_format = 'PNG'
r.filepath = "//render/f_"
cy = scene.cycles
cy.samples, cy.use_adaptive_sampling, cy.adaptive_threshold = 96, True, 0.03
cy.use_denoising = True
cy.max_bounces, cy.diffuse_bounces, cy.transmission_bounces, cy.transparent_max_bounces = 4, 3, 2, 4
cy.sample_clamp_indirect = 4
cy.use_fast_gi, cy.fast_gi_method, cy.ao_bounces_render = True, 'REPLACE', 1
scene.world.light_settings.distance = 6
scene.world.cycles.sampling_method = 'NONE'
cy.use_light_tree = False
cy.denoising_prefilter = 'ACCURATE'
scene.view_settings.view_transform = 'AgX'
try:
    scene.view_settings.look = 'AgX - Medium High Contrast'
except TypeError as e:
    print("look:", e)
scene.view_settings.exposure = 0.25

args = [a for a in sys.argv[1:] if a.endswith(".blend")]
out = os.path.abspath(args[0]) if args else os.path.join(HERE, "la-soglia.blend")
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print("salvato", out)
