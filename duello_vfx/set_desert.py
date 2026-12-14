"""Set del duello: deserto procedurale (terreno, mesas a strati, cactus, albero secco, rocce,
rotolacampo), cielo a gradiente con il disco del sole tra i due pistoleri, foschia di distanza.
Tutto generato da codice: nessun asset esterno.
"""
import math
import random

import bpy
import bmesh
from mathutils import Matrix, Vector, noise

from cast import C

SUN_ELEV = math.radians(10.5)       # il sole basso, dietro la linea del duello (+Y)
SUN_DIST = 1400.0
SUN_RADIUS = 66.0


def _sm(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def haze(mat, color="#efe2c8", start=120.0, end=1300.0, amount=0.78):
    """Prospettiva aerea: il materiale sfuma verso il colore del cielo con la distanza dalla camera."""
    nt = mat.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    src = out.inputs["Surface"].links[0].from_socket
    cam = nt.nodes.new("ShaderNodeCameraData")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type = "SMOOTHSTEP"
    mr.inputs["From Min"].default_value = start
    mr.inputs["From Max"].default_value = end
    mr.inputs["To Max"].default_value = amount
    nt.links.new(cam.outputs["View Distance"], mr.inputs["Value"])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = C.hexrgb(color)
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mr.outputs["Result"], mix.inputs["Fac"])
    nt.links.new(src, mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return mat


def speckle(mat, color, scale=40.0, lo=0.6, hi=0.66, strength=0.7, coords="Object"):
    """Ciottoli/macchie: rumore a soglia sovrapposto al materiale toon."""
    nt = mat.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = 2.0
    nt.links.new(tc.outputs[coords], nz.inputs["Vector"])
    m = C.X(nt, nz.outputs["Fac"]).smoothstep(lo, hi)
    C.overlay_tone(mat, m * strength, color)


# --------------------------------------------------------------------------- cielo
def world():
    sc = bpy.context.scene
    w = bpy.data.worlds.new("Cielo_deserto")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.0, C.hexrgb("#f3e3c3")
    cr.elements[1].position, cr.elements[1].color = 0.55, C.hexrgb("#8fa3b5")
    e = cr.elements.new(0.12)
    e.color = C.hexrgb("#ead7b2")
    e = cr.elements.new(0.3)
    e.color = C.hexrgb("#c2c3bd")
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    # alone del sole
    sun_dir = Vector((0.0, math.cos(SUN_ELEV), math.sin(SUN_ELEV)))
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = sun_dir
    nt.links.new(tc.outputs["Generated"], dot.inputs[0])
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 60.0
    cl = nt.nodes.new("ShaderNodeMath")
    cl.operation = "MAXIMUM"
    cl.inputs[1].default_value = 0.0
    nt.links.new(dot.outputs["Value"], cl.inputs[0])
    nt.links.new(cl.outputs[0], pw.inputs[0])
    glow = nt.nodes.new("ShaderNodeMix")
    glow.data_type = "RGBA"
    glow.blend_type = "SCREEN"
    glow.inputs["B"].default_value = C.hexrgb("#fff6dc")
    nt.links.new(pw.outputs[0], glow.inputs["Factor"])
    nt.links.new(ramp.outputs["Color"], glow.inputs["A"])
    bg = nt.nodes.new("ShaderNodeBackground")
    # il cielo si vede pieno, ma illumina poco: le ombre restano ombre (soglie toon)
    lp = nt.nodes.new("ShaderNodeLightPath")
    st = nt.nodes.new("ShaderNodeMath")
    st.operation = "MULTIPLY_ADD"
    st.inputs[1].default_value = 0.88
    st.inputs[2].default_value = 0.12
    nt.links.new(lp.outputs["Is Camera Ray"], st.inputs[0])
    nt.links.new(st.outputs[0], bg.inputs["Strength"])
    nt.links.new(glow.outputs["Result"], bg.inputs["Color"])
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs[0], out.inputs["Surface"])
    return w


def sun_disk(col):
    """Il disco del sole del cartone originale: un cerchio emissivo che la china contorna."""
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, segments=96, radius=SUN_RADIUS)
    me = bpy.data.meshes.new("sole_disco")
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("sole_disco", me)
    col.objects.link(o)
    o.location = (0.0, SUN_DIST * math.cos(SUN_ELEV), SUN_DIST * math.sin(SUN_ELEV))
    o.rotation_euler = (math.radians(90) + SUN_ELEV, 0, 0)  # normale verso la camera (-Y), un po' in giù
    C.set_material(o, C.flat_emission("SOLE_DISCO", "#fffaf0", 8.0))
    o.visible_shadow = False
    return o


def sun_light(col):
    l = bpy.data.objects.new("Sole", bpy.data.lights.new("Sole", "SUN"))
    col.objects.link(l)
    l.data.energy = 7.5   # E/pi sulla sabbia radente (sin 10.5°) resta sopra la soglia della luce
    l.data.color = C.hexrgb("#fff0d6")[:3]
    l.data.angle = math.radians(0.6)
    l.data.use_shadow = True
    # la luce arriva da +Y (dietro i pistoleri) e scende di SUN_ELEV: ombre lunghe verso la camera
    d = Vector((0.0, -math.cos(SUN_ELEV), -math.sin(SUN_ELEV)))
    l.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return l


# --------------------------------------------------------------------------- terreno
def terrain(col):
    size, n = 2600.0, 170
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=n, y_segments=n, size=size / 2)
    for v in bm.verts:
        x, y = v.co.x, v.co.y
        r = math.hypot(x, y)
        flat = _sm(45.0, 220.0, r)
        h = noise.fractal(Vector((x / 260.0, y / 260.0, 0.3)), 0.55, 2.1, 4) * 6.0
        h += noise.noise(Vector((x / 60.0, y / 60.0, 1.7))) * 1.2
        v.co.z = h * flat - 0.006 * (1 - flat)
    me = bpy.data.meshes.new("deserto")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new("deserto", me)
    col.objects.link(o)
    mat = C.toon_material("SABBIA", "#e2cda3", "#bfa178", "#6f5a48", mid_t=0.12, light_t=0.3, tone=0.4)
    speckle(mat, "#a88c66", scale=55.0, lo=0.62, hi=0.66, strength=0.75)
    speckle(mat, "#8a7258", scale=9.0, lo=0.66, hi=0.7, strength=0.5)
    haze(mat, start=150.0, end=1300.0, amount=0.7)
    sand_ripples(mat)
    C.set_material(o, mat)
    return o


def sand_ripples(mat, period=0.16, near=22.0, far=80.0):
    """Increspature del vento sulla sabbia: onde sinuose (creste lungo X, il vento soffia lungo Y)
    come bump sulla normale del gruppo toon; svaniscono con la distanza, così non sfarfallano."""
    nt = mat.node_tree
    grp = next(n for n in nt.nodes if n.type == "GROUP" and "Normal" in n.inputs)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Y"
    wave.inputs["Scale"].default_value = 2 * math.pi / (20.0 * period)
    wave.inputs["Distortion"].default_value = 7.0
    wave.inputs["Detail"].default_value = 2.0
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    cam = nt.nodes.new("ShaderNodeCameraData")
    fade = nt.nodes.new("ShaderNodeMapRange")
    fade.inputs["From Min"].default_value = near
    fade.inputs["From Max"].default_value = far
    fade.inputs["To Min"].default_value = 0.22
    fade.inputs["To Max"].default_value = 0.0
    nt.links.new(cam.outputs["View Distance"], fade.inputs["Value"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.02
    nt.links.new(fade.outputs["Result"], bump.inputs["Strength"])
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], grp.inputs["Normal"])


# --------------------------------------------------------------------------- mesas
def mesa(name, center, R, H, seed, col, mat):
    rng = random.Random(seed)
    segs = 144
    ph = [rng.uniform(0, 6.28) for _ in range(4)]

    def foot(a):
        return (1.0 + 0.16 * noise.noise(Vector((math.cos(a) * 1.3, math.sin(a) * 1.3, seed * 0.37)))
                + 0.07 * math.sin(3 * a + ph[0]) + 0.05 * math.sin(5 * a + ph[1]))

    # profilo (z/H, r/R): talus di detriti, pareti a strati con cenge, cima piatta
    prof = [(0.0, 1.75), (0.08, 1.5), (0.2, 1.18), (0.26, 1.04)]
    z = 0.26
    k = 0
    while z < 0.93:
        dz = rng.uniform(0.09, 0.16)
        r_top = 1.0 - 0.02 * k - rng.uniform(0.0, 0.04)
        prof.append((min(0.95, z + dz), r_top))
        prof.append((min(0.955, z + dz + 0.004), r_top - rng.uniform(0.03, 0.06)))   # cengia: spigolo vivo
        z += dz
        k += 1
    prof.append((1.0, prof[-1][1] - 0.02))
    bm = bmesh.new()
    rings = []
    for zf, rf in prof:
        ring = []
        for i in range(segs):
            a = 2 * math.pi * i / segs
            gully = 0.05 * noise.noise(Vector((a * 17.0, zf * 2.2, seed * 1.3))) * _sm(0.2, 0.3, zf)
            rr = R * rf * foot(a) * (1.0 + 0.035 * noise.noise(Vector((a * 3.0, zf * 9.0, seed))) + gully)
            ring.append(bm.verts.new((center[0] + rr * math.cos(a), center[1] + rr * math.sin(a), zf * H - 2.0)))
        rings.append(ring)
    for ra, rb in zip(rings, rings[1:]):
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((ra[i], ra[j], rb[j], rb[i]))
    bm.faces.new(rings[-1])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    C.set_material(o, mat)
    return o


def mesas(col):
    mat = C.toon_material("ROCCIA", "#c2805a", "#8f553b", "#4a2a25", mid_t=0.1, light_t=0.32, tone=0.5)
    speckle(mat, "#7a4632", scale=0.08, lo=0.55, hi=0.6, strength=0.35, coords="Generated")
    haze(mat, start=200.0, end=1400.0, amount=0.72)
    spec = [  # (nome, centro, raggio, altezza) — lasciano libero il centro, dove sta il sole
        ("mesa_sx", (-420.0, 700.0), 120.0, 95.0),
        ("butte_sx", (-230.0, 520.0), 34.0, 78.0),
        ("mesa_dx", (380.0, 820.0), 150.0, 110.0),
        ("butte_dx", (210.0, 600.0), 30.0, 92.0),
        ("mesa_lontana", (-80.0, 1250.0), 220.0, 70.0),
        ("mesa_fianco_sx", (-900.0, 150.0), 160.0, 85.0),
        ("mesa_fianco_dx", (950.0, 250.0), 170.0, 75.0),
        ("mesa_dietro", (120.0, -900.0), 260.0, 90.0),
    ]
    return [mesa(n, c, R, H, i * 17 + 3, col, mat) for i, (n, c, R, H) in enumerate(spec)]


# --------------------------------------------------------------------------- vegetazione e oggetti
def _scatter(rng, n, xr=(-34.0, 34.0), yr=(-24.0, 40.0)):
    """punti sparsi attorno al duello, fuori dalla striscia dove stanno i piedi dei due"""
    pts = []
    while len(pts) < n:
        x, y = rng.uniform(*xr), rng.uniform(*yr)
        if abs(y) < 1.4 and abs(x) < 11.5:
            continue
        pts.append((x, y))
    return pts


def grass_tufts(col, mat, n=120, seed=8):
    """ciuffi d'erba secca: 14-26 fili ricurvi, larghi alla base, aperti a ventaglio"""
    rng = random.Random(seed)
    out = []
    for i, (x, y) in enumerate(_scatter(rng, n)):
        bm = bmesh.new()
        size = rng.uniform(0.6, 1.25)
        for _ in range(rng.randint(14, 26)):
            a = rng.uniform(0, 2 * math.pi)
            lean = math.radians(rng.uniform(8, 42))
            h = rng.uniform(0.12, 0.38) * size
            w = rng.uniform(0.004, 0.008) * size
            b0 = Vector((math.cos(a), math.sin(a), 0.0)) * rng.uniform(0.0, 0.06) * size
            d = Vector((math.cos(a) * math.sin(lean), math.sin(a) * math.sin(lean), math.cos(lean)))
            side = Vector((-math.sin(a), math.cos(a), 0.0))
            prev = None
            for k in range(4):
                u = k / 3
                c = b0 + d * h * u + Vector((math.cos(a), math.sin(a), 0)) * (0.35 * h * u * u)  # si piega
                c.z -= 0.25 * h * u * u * math.sin(lean)
                ww = w * (1 - u)
                pair = (bm.verts.new(c - side * ww), bm.verts.new(c + side * ww))
                if prev:
                    bm.faces.new((prev[0], prev[1], pair[1], pair[0]))
                prev = pair
        me = bpy.data.meshes.new(f"ciuffo_{i}")
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(f"ciuffo_{i}", me)
        col.objects.link(o)
        o.location = (x, y, -0.01)
        o.rotation_euler.z = rng.uniform(0, 6.28)
        C.set_material(o, mat)
        out.append(o)
    return out


def pebbles(col, mat, n=170, seed=12):
    """sassolini schiacciati e irregolari, tanti piccoli e qualcuno più grosso"""
    rng = random.Random(seed)
    out = []
    for i, (x, y) in enumerate(_scatter(rng, n, (-26.0, 26.0), (-20.0, 30.0))):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
        for v in bm.verts:
            v.co *= 1.0 + 0.3 * noise.noise(v.co * 1.7 + Vector((i, 0, 0)))
        r = rng.uniform(0.025, 0.07) * (2.2 if rng.random() < 0.12 else 1.0)
        me = bpy.data.meshes.new(f"sassolino_{i}")
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(f"sassolino_{i}", me)
        col.objects.link(o)
        o.location = (x, y, -0.25 * r)
        o.scale = (r * rng.uniform(0.9, 1.4), r, r * rng.uniform(0.45, 0.7))
        o.rotation_euler = (rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), rng.uniform(0, 6.28))
        C.set_material(o, mat)
        out.append(o)
    return out


def _tube(bm, pts, r0, r1, segs=10):
    """Tubo lungo una polilinea con raggio da r0 a r1."""
    rings = []
    n = len(pts)
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        a = t.orthogonal().normalized()
        b = t.cross(a)
        r = r0 + (r1 - r0) * i / max(1, n - 1)
        rings.append([bm.verts.new(p + (a * math.cos(2 * math.pi * k / segs) + b * math.sin(2 * math.pi * k / segs)) * r)
                      for k in range(segs)])
    for ra, rb in zip(rings, rings[1:]):
        for k in range(segs):
            j = (k + 1) % segs
            bm.faces.new((ra[k], ra[j], rb[j], rb[k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])


def saguaro(name, loc, h, seed, col, mat):
    rng = random.Random(seed)
    bm = bmesh.new()
    base = Vector(loc)
    _tube(bm, [base + Vector((0, 0, z)) for z in (0.0, h * 0.5, h * 0.92, h)], 0.22 * h / 5, 0.16 * h / 5, 14)
    for side in (-1, 1):
        if rng.random() < 0.85:
            z0 = h * rng.uniform(0.35, 0.55)
            out = rng.uniform(0.45, 0.7) * h / 5
            up = rng.uniform(0.25, 0.4) * h
            a = rng.uniform(-0.6, 0.6)
            d = Vector((math.cos(a) * side, math.sin(a) * side, 0))
            p0 = base + Vector((0, 0, z0))
            pts = [p0, p0 + d * out * 0.6 + Vector((0, 0, 0.05)), p0 + d * out + Vector((0, 0, 0.25)),
                   p0 + d * out + Vector((0, 0, up))]
            _tube(bm, pts, 0.13 * h / 5, 0.11 * h / 5, 12)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    C.set_material(o, mat)
    sub = o.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = sub.render_levels = 1
    return o


def dead_tree(name, loc, h, seed, col, mat):
    rng = random.Random(seed)
    bm = bmesh.new()

    def branch(p, d, length, r, depth):
        pts = [p]
        q = p.copy()
        for _ in range(5):
            d = (d + Vector((rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), rng.uniform(-0.05, 0.15)))).normalized()
            q = q + d * length / 5
            pts.append(q.copy())
        _tube(bm, pts, r, r * 0.45, 8)
        if depth > 0:
            for _ in range(rng.randint(2, 3)):
                k = rng.randint(2, 4)
                nd = (d + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(0.1, 0.6)))).normalized()
                branch(pts[k], nd, length * rng.uniform(0.45, 0.65), r * 0.5, depth - 1)

    branch(Vector(loc), Vector((0.1, 0.05, 1)).normalized(), h, 0.16 * h / 5, 3)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    C.set_material(o, mat)
    return o


def rock(name, loc, size, seed, col, mat):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in bm.verts:
        k = 1.0 + 0.35 * noise.noise(v.co * 1.4 + Vector((seed, 0, 0)))
        v.co = Vector((v.co.x * k * size, v.co.y * k * size * 0.8, max(-0.3, v.co.z) * k * size * 0.55))
    bmesh.ops.translate(bm, verts=bm.verts, vec=Vector(loc))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    C.set_material(o, mat)
    return o


def tumbleweed(name, radius, seed, col, mat):
    """Rotolacampo: un groviglio di rametti curvi dentro una sfera (curve con spessore)."""
    rng = random.Random(seed)
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius * 0.018
    cu.bevel_resolution = 1
    for _ in range(46):
        sp = cu.splines.new("POLY")
        a0 = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
        axis = a0.orthogonal().normalized()
        span = rng.uniform(1.4, 3.2)
        npt = 9
        sp.points.add(npt - 1)
        rr = radius * rng.uniform(0.6, 1.0)
        for i in range(npt):
            p = Matrix.Rotation(span * i / (npt - 1), 3, axis) @ a0
            p = p * rr * (1.0 + 0.12 * math.sin(i * 1.7 + rng.random() * 6))
            sp.points[i].co = (p.x, p.y, p.z * 0.85, 1.0)
    o = bpy.data.objects.new(name, cu)
    col.objects.link(o)
    cu.materials.append(mat)
    return o


def props(col):
    cact = C.toon_material("CACTUS", "#8d9566", "#5d6541", "#2a2d22", tone=0.5)
    haze(cact, start=60.0, end=900.0, amount=0.6)
    wood = C.toon_material("LEGNO_SECCO", "#9a8670", "#655546", "#2b231f", tone=0.5)
    haze(wood, start=60.0, end=900.0, amount=0.6)
    stone = C.toon_material("SASSI", "#b9a184", "#8a7459", "#40332b", tone=0.45)
    haze(stone, start=80.0, end=900.0, amount=0.6)
    out = []
    for i, (x, y, h) in enumerate([(-34, 30, 5.2), (22, 52, 6.0), (-58, 95, 5.5), (64, 120, 6.5), (-110, 60, 4.8),
                                   (15, 160, 5.8), (-38, -48, 4.6), (47, -60, 5.0), (140, 30, 6.2), (-160, 140, 5.5)]):
        out.append(saguaro(f"saguaro_{i}", (x, y, 0.0), h, 40 + i, col, cact))
    out.append(dead_tree("albero_secco", (9.0, 24.0, 0.0), 5.5, 7, col, wood))
    out.append(dead_tree("albero_secco_2", (-70.0, 210.0, 0.0), 6.5, 11, col, wood))
    straw = C.toon_material("ERBA_SECCA", "#d1bc8e", "#a48c62", "#4f4232", tone=0.4)
    haze(straw, start=40.0, end=600.0, amount=0.6)
    out += grass_tufts(col, straw)
    out += pebbles(col, stone)
    rng = random.Random(5)
    for i in range(60):
        r = rng.uniform(6, 160)
        a = rng.uniform(0, 2 * math.pi)
        x, y = r * math.cos(a), r * math.sin(a)
        if abs(y) < 4 and abs(x) < 16:
            continue
        out.append(rock(f"sasso_{i}", (x, y, -0.05), rng.uniform(0.15, 0.9), i, col, stone))
    return out


def build(col_parent=None):
    col = C.collection("SET", col_parent)
    world()
    sky = C.collection("CIELO", col)
    disk = sun_disk(sky)
    sun = sun_light(col)
    ground = terrain(col)
    ms = mesas(col)
    pr = props(col)
    weed = C.toon_material("ROTOLACAMPO", "#9b8a6a", "#6b5c44", "#2e261c", tone=0.3)
    tws = [tumbleweed(f"rotolacampo_{i}", 0.38 + 0.08 * i, 70 + i, col, weed) for i in range(2)]
    return {"col": col, "disk": disk, "sun": sun, "ground": ground, "mesas": ms, "props": pr, "tumbleweeds": tws}
