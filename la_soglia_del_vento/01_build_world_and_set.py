"""AGENTE 1 — Scenografia, luce crepuscolare, shader toon/tempera, line art. Salva cache/set.blend.

Uso: .venv/bin/python 01_build_world_and_set.py [--test]
"""
import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import bpy  # noqa: E402,F811
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

from lib import common as C  # noqa: E402
from lib.common import X  # noqa: E402

CFG = C.CFG
S = CFG["set"]
F_END = CFG["format"]["frame_end"]
RNG = random.Random(CFG["seeds"]["global"])
FRZ0, FRZ1 = C.FRZ0, C.FRZ1
warp, wind_clock, fx_frames = C.warp, C.wind_clock, C.fx_frames


def hold_freeze(idblock):
    """Valore costante tra FRZ0 e FRZ1 (niente rigonfiamenti Bezier durante il tempo fermo)."""
    for fc in _fcurves(idblock):
        for kp in fc.keyframe_points:
            if abs(kp.co.x - FRZ0) < 0.5:
                kp.interpolation = "CONSTANT"


# ------------------------------------------------------------------ mesh helpers
def mesh_obj(name, verts, faces, col, mat=None, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    if mat:
        C.set_material(o, mat)
    for p in me.polygons:
        p.use_smooth = smooth
    return o


def box(name, xmin, xmax, ymin, ymax, zmin, zmax, col, mat=None):
    v = [(xmin, ymin, zmin), (xmax, ymin, zmin), (xmax, ymax, zmin), (xmin, ymax, zmin),
         (xmin, ymin, zmax), (xmax, ymin, zmax), (xmax, ymax, zmax), (xmin, ymax, zmax)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return mesh_obj(name, v, f, col, mat)


def arch(name, center, a, b, band, depth, axis, col, mat, n=20):
    """Arco ellittico (semiasse orizzontale a, verticale b) di spessore band, profondità depth.
    axis='X': arco nel piano XZ (attraversa un corridoio lungo Y); 'Y': nel piano YZ."""
    cx, cy, cz = center
    verts, faces = [], []
    for i in range(n + 1):
        t = math.pi * i / n
        for rr in (0.0, band):
            h, v = (a + rr) * math.cos(t), (b + rr) * math.sin(t)
            for d in (-depth / 2, depth / 2):
                verts.append((cx + h, cy + d, cz + v) if axis == "X" else (cx + d, cy + h, cz + v))
    for i in range(n):
        q = lambda k, r, d: (k * 4) + r * 2 + d  # noqa: E731
        for (r0, d0), (r1, d1) in (((0, 0), (0, 1)), ((1, 1), (1, 0)), ((0, 1), (1, 1)), ((1, 0), (0, 0))):
            faces.append((q(i, r0, d0), q(i, r1, d1), q(i + 1, r1, d1), q(i + 1, r0, d0)))
    return mesh_obj(name, verts, faces, col, mat)


def lathe(name, profile, col, mat=None, segs=24, loc=(0, 0, 0)):
    verts, faces = [], []
    for r, z in profile:
        for i in range(segs):
            a = 2 * math.pi * i / segs
            verts.append((r * math.cos(a), r * math.sin(a), z))
    for k in range(len(profile) - 1):
        for i in range(segs):
            j = (i + 1) % segs
            faces.append((k * segs + i, k * segs + j, (k + 1) * segs + j, (k + 1) * segs + i))
    o = mesh_obj(name, verts, faces, col, mat, smooth=True)
    o.location = loc
    return o


def instance(src, name, loc, col, rot=(0, 0, 0)):
    o = bpy.data.objects.new(name, src.data)
    o.location = loc
    o.rotation_euler = rot
    col.objects.link(o)
    return o


def key_value_linear(socket_owner, path, v0, v1, f0=1, f1=F_END + 1):
    socket_owner.default_value = v0
    socket_owner.keyframe_insert("default_value", frame=f0)
    socket_owner.default_value = v1
    socket_owner.keyframe_insert("default_value", frame=f1)


def time_node(nt):
    """Nodo Value animato linearmente: secondi di film (0 -> 120)."""
    v = nt.nodes.new("ShaderNodeValue")
    v.label = "tempo_s"
    o = v.outputs[0]
    for f in (1, FRZ0, FRZ1, F_END + 1):
        o.default_value = (warp(f) - 1) / C.FPS
        o.keyframe_insert("default_value", frame=f)
    for fc in _fcurves(nt):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    return X(nt, o)


def _fcurves(idblock):
    ad = idblock.animation_data
    if not ad or not ad.action:
        return []
    act = ad.action
    if hasattr(act, "fcurves") and len(getattr(act, "fcurves", [])):
        return list(act.fcurves)
    out = []
    for layer in getattr(act, "layers", []):
        for strip in layer.strips:
            for bag in strip.channelbags:
                out.extend(bag.fcurves)
    return out


def set_interp(idblock, interp="LINEAR"):
    for fc in _fcurves(idblock):
        for kp in fc.keyframe_points:
            kp.interpolation = interp


def coords(nt, kind="Object"):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    return C.xyz(nt, tc.outputs[kind])


# ------------------------------------------------------------------ materiali del set
def paving_material(name, light, mid, shadow, inlay, tile=1.2, rose=None):
    mat = C.toon_material(name, light, mid, shadow, mid_t=0.14, light_t=0.38)
    nt = mat.node_tree
    x, y, z = coords(nt)
    # piastrelle a scacchiera tenue + fughe
    cx, cy = (x / tile).floor(), (y / tile).floor()
    chk = ((cx + cy) * 0.5).fract() * 2.0
    C.overlay_tone(mat, chk, mid, shadow=shadow, strength=0.18)
    jx = abs((x / tile).fract() - 0.5)
    jy = abs((y / tile).fract() - 0.5)
    joint = jx.max(jy).smoothstep(0.472, 0.49)
    C.overlay_tone(mat, joint, inlay, strength=0.55)
    if rose:
        rx, ry, rmax = rose
        dx, dy = x - rx, y - ry
        r = (dx * dx + dy * dy).sqrt()
        rings = None
        for R, w in ((1.6, 0.1), (3.6, 0.14), (6.4, 0.18), (rmax, 0.24)):
            band = 1.0 - abs(r - R).smoothstep(w * 0.75, w)
            rings = band if rings is None else (rings + band)
        ang = dy.atan2(dx)
        ray_d = r * abs((ang * 8.0).sin()) / 8.0
        rays = (1.0 - ray_d.smoothstep(0.05, 0.08)) * r.smoothstep(1.5, 1.7) * (1.0 - r.smoothstep(6.3, 6.5))
        # stella a 8 punte (rombi alternati)
        star_d = r * abs((ang * 4.0).sin()) / 4.0
        star = (1.0 - star_d.smoothstep(0.32 * (1 - r / 3.6), 0.34 * (1 - r / 3.6) + 0.02)) * (1.0 - r.smoothstep(3.4, 3.6))
        inl = (rings + rays + star * 0.85).clamp()
        C.overlay_tone(mat, inl, inlay)
        # tessere oro sull'anello interno (lumeggiatura)
        gold = (1.0 - abs(r - 1.6).smoothstep(0.03, 0.05))
        C.overlay_tone(mat, gold, "#d9a845", "#a87a2c", "#5a3c1a")
        # piastrelle radiali (lastricato) dentro la rosa
        joint_r = (1.0 - (abs(((r / 0.8).fract()) - 0.5)).smoothstep(0.0, 0.04)) * 0.0
        _ = joint_r
    return mat


def sea_material():
    mat = C.toon_material("MARE", "#4a7c88", "#2f5866", "#1b3440", mid_t=0.05, light_t=0.12, tone=0.25)
    nt = mat.node_tree
    x, y, z = coords(nt)
    t = time_node(nt)
    # foschia verso l'orizzonte (prospettiva aerea)
    haze = y.smoothstep(120.0, 1400.0)
    C.overlay_tone(mat, haze, "#c9a49c", "#a7868b", "#6d5a6e", strength=0.9)
    # onde alla Botticelli: segni a V sparsi che avanzano verso riva
    for scale, sp, alpha in ((1.0, 0.14, 1.0), (2.3, 0.08, 0.6)):
        rowh = 0.9 * scale
        v = (y + t * sp * 1.3) / rowh
        row = v.floor()
        fv = v.fract()
        u = x / (2.0 * scale) + row * 0.618 + t * 0.02
        fu = u.fract()
        center = 0.32 + abs(fu - 0.5) * 0.7
        th = 0.045
        mark = 1.0 - abs(fv - center).smoothstep(th, th * 1.8)
        width = 1.0 - abs(fu - 0.5).smoothstep(0.22, 0.3)
        sparse = ((row * 12.9898).sin() * 43758.5453).fract().smoothstep(0.35, 0.4)
        fade = 1.0 - y.smoothstep(22.0 * scale, 80.0 * scale)
        m = mark * width * sparse * fade * alpha
        C.overlay_tone(mat, m, "#efe3cf", "#c8bba8", "#7d7f86")
        # riflessi d'oro lungo la scia del sole
        path = 1.0 - abs(x - (y - 0.0) * 0.35).smoothstep(2.0 + y * 0.05, 6.0 + y * 0.12)
        C.overlay_tone(mat, m * path, "#f6c86c", "#d89a48", "#8a5a2a")
    return mat


def sky_world():
    w = bpy.data.worlds.new("Cielo_crepuscolare")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cols = CFG["look"]["sky_gradient"]
    cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.0, C.hexrgb(cols[0])
    cr.elements[1].position, cr.elements[1].color = 0.75, C.hexrgb(cols[3])
    e = cr.elements.new(0.09); e.color = C.hexrgb(cols[1])
    e = cr.elements.new(0.3); e.color = C.hexrgb(cols[2])
    e = cr.elements.new(0.025); e.color = C.hexrgb("#f3c27a")
    nt.links.new(sep.outputs[2], ramp.inputs[0])
    dz = X(nt, sep.outputs[2])
    dx, dy = X(nt, sep.outputs[0]), X(nt, sep.outputs[1])
    # nuvole pittoriche: proiezione su uno strato, rumore a bande costanti
    tt = time_node(nt)
    zz = dz.max(0.03)
    px, py = dx / zz * 0.35 + tt * 0.004, dy / zz * 0.35
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(px.s, comb.inputs[0]); nt.links.new(py.s, comb.inputs[1])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1.6
    noise.inputs["Detail"].default_value = 3.0
    noise.inputs["Roughness"].default_value = 0.55
    nt.links.new(comb.outputs[0], noise.inputs["Vector"])
    nv = X(nt, noise.outputs["Fac"])
    band = dz.smoothstep(0.015, 0.05) * (1.0 - dz.smoothstep(0.22, 0.42))
    c1 = nv.smoothstep(0.56, 0.58) * band
    c2 = nv.smoothstep(0.64, 0.655) * band
    sky = C.mix_color(nt, c1, ramp.outputs[0], C.hexrgb("#d9879a"))
    sky = C.mix_color(nt, c2, sky, C.hexrgb("#ffd59a"))
    # disco del sole (basso sul mare, verso +Y)
    sd = _sun_dir(S_ELEV0)
    dot = dx * sd.x + dy * sd.y + dz * sd.z
    disc = dot.smoothstep(0.99955, 0.9997)
    halo = dot.smoothstep(0.985, 0.9997) * 0.55
    sky = C.mix_color(nt, halo, sky, C.hexrgb("#ffd08a"))
    sky = C.mix_color(nt, disc, sky, C.hexrgb("#fff1d0"))
    # la camera vede il cielo pieno, l'illuminazione riceve un ambiente tenue (toni toon leggibili)
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(sky, bg_cam.inputs[0])
    bg_cam.inputs[1].default_value = 1.0
    bg_amb = nt.nodes.new("ShaderNodeBackground")
    bg_amb.inputs[0].default_value = C.hexrgb("#6f6078")
    bg_amb.inputs[1].default_value = 0.35
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
    nt.links.new(bg_amb.outputs[0], mix.inputs[1])
    nt.links.new(bg_cam.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return w


S_ELEV0 = CFG["look"]["sun"]["elevation_deg_start"]
S_ELEV1 = CFG["look"]["sun"]["elevation_deg_end"]
SUN_AZ = Vector((0.35, 1.0, 0.0)).normalized()


def _sun_dir(elev_deg):
    e = math.radians(elev_deg)
    return Vector((SUN_AZ.x * math.cos(e), SUN_AZ.y * math.cos(e), math.sin(e))).normalized()


def aim_light(obj, to_light_dir):
    obj.rotation_euler = (-Vector(to_light_dir)).to_track_quat("-Z", "Y").to_euler()


# ------------------------------------------------------------------ costruzione
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.enable_addons()
    sc = C.setup_render(samples=8)
    sc.frame_set(1)

    ink = C.collection("INK")
    noink = C.collection("NOINK")
    c_corr = C.collection("SET_corridoio", ink)
    c_piaz = C.collection("SET_piazza", ink)
    c_gio = C.collection("SET_giostra", ink)
    c_mare = C.collection("SET_mare", noink)
    c_fx = C.collection("FX_vento", noink)
    c_luci = C.collection("LUCI", noink)

    # materiali
    m_stone_dark = C.toon_material("PIETRA_SCURA", "#8c7766", "#5e4e43", "#2c2222", mid_t=0.06, light_t=0.25)
    m_stone_arch = C.toon_material("PIETRA_ARCHI", "#a88f79", "#6e5b4f", "#322727", mid_t=0.06, light_t=0.25)
    m_plaster = C.toon_material("INTONACO_OCRA", "#d9a46c", "#a8714c", "#5a3a34")
    m_plaster2 = C.toon_material("INTONACO_TERRA", "#c9805a", "#94573f", "#4a2a2a")
    m_void = C.toon_material("BUIO", "#2a2026", "#1c151a", "#0e0b0e", tone=0.0)
    m_iron = C.toon_material("FERRO", "#3a3436", "#242022", "#0f0d0f")
    m_wood = C.toon_material("LEGNO", "#7a5236", "#523523", "#221512")
    m_door = C.toon_material("PORTONE", "#5d3a26", "#3c2418", "#170d0b")
    m_marble = C.toon_material("MARMO", "#efe4d2", "#c4b39f", "#6e6066")
    m_gold = C.toon_material("ORO", "#f0c45e", "#b8873a", "#5c3b1c")

    # ---------------- corridoio (Polanski)
    cor = S["corridor"]
    y0, y1 = cor["y"]
    hw, H = cor["width"] / 2, cor["height"]
    floor_c = paving_material("PAV_CORRIDOIO", "#6e625a", "#4b413c", "#221b1c", "#2a2224", tile=0.8)
    box("corr_pavimento", -hw, hw, y0, y1, -0.1, 0.0, c_corr, floor_c)
    box("corr_muro_sx", -hw - 0.3, -hw, y0, y1, 0, H, c_corr, m_stone_dark)
    box("corr_muro_dx", hw, hw + 0.3, y0, y1, 0, H, c_corr, m_stone_dark)
    box("corr_soffitto", -hw - 0.3, hw + 0.3, y0, y1, H, H + 0.3, c_corr, m_stone_dark)
    box("corr_fondo", -hw, hw, y0 - 0.3, y0, 0, H, c_corr, m_stone_dark)
    sp = cor["arch_spacing"]
    y = y0 + 1.0
    i = 0
    while y < y1 - 0.5:
        arch(f"corr_arco_{i}", (0, y, 2.45), hw - 0.05, 0.95, 0.22, 0.4, "X", c_corr, m_stone_arch)
        for sx in (-1, 1):
            box(f"corr_lesena_{i}_{sx}", sx * hw - 0.17 if sx > 0 else -hw, sx * hw if sx > 0 else -hw + 0.17,
                y - 0.2, y + 0.2, 0, 2.45, c_corr, m_stone_arch)
        box(f"corr_trave_{i}", -hw, hw, y + sp / 2 - 0.12, y + sp / 2 + 0.12, H - 0.22, H, c_corr, m_wood)
        y += sp
        i += 1
    # lampadina oscillante (pendolo smorzato)
    b = S["bulb"]
    piv = bpy.data.objects.new("lampadina_perno", None)
    piv.location = (b["pos"][0], b["pos"][1], H)
    c_corr.objects.link(piv)
    wire = box("lampadina_filo", -0.006, 0.006, -0.006, 0.006, -(H - b["pos"][2]), 0, c_corr, m_iron)
    wire.parent = piv
    bulb = lathe("lampadina", [(0.0, -0.13), (0.045, -0.115), (0.06, -0.07), (0.035, -0.03), (0.02, 0.0)],
                 c_corr, C.flat_emission("VETRO_TUNGSTENO", "#ffd49a", 6.0), loc=(0, 0, -(H - b["pos"][2])))
    bulb.parent = piv
    kel = C.hexrgb("#ffb46b")
    pl = bpy.data.objects.new("luce_lampadina", bpy.data.lights.new("luce_lampadina", "POINT"))
    pl.data.energy = 2600
    pl.data.color = kel[:3]
    pl.data.shadow_soft_size = 0.05
    pl.location = (0, 0, -(H - b["pos"][2]) - 0.08)
    pl.parent = piv
    c_luci.objects.link(pl)
    cf = bpy.data.objects.new("riempimento_corridoio", bpy.data.lights.new("riempimento_corridoio", "POINT"))
    cf.data.energy = 450
    cf.data.color = C.hexrgb("#c7a2a0")[:3]
    cf.data.use_shadow = False
    cf.data.shadow_soft_size = 1.0
    cf.location = (0.4, -2.2, 2.9)
    c_luci.objects.link(cf)
    per, amp, damp = b["pendulum_period_s"], math.radians(b["amplitude_deg"]), b["damping"]
    for f in range(1, F_END + 1, 3):
        t = (f - 1) / C.FPS
        piv.rotation_euler = (amp * math.exp(-damp * t * 0.15) * math.sin(2 * math.pi * t / per),
                              amp * 0.25 * math.sin(2 * math.pi * t / (per * 1.7)), 0)
        piv.keyframe_insert("rotation_euler", frame=f)

    # ---------------- facciata con portale
    po = S["portal"]
    hx = po["hinge_x"]
    box("facciata_sx", -12, hx, -0.4, 0.2, 0, 9, c_piaz, m_plaster)
    box("facciata_dx", -hx, 12, -0.4, 0.2, 0, 9, c_piaz, m_plaster)
    box("facciata_sopra", hx, -hx, -0.4, 0.2, 2.8, 9, c_piaz, m_plaster)
    box("cornicione", -12.3, 12.3, -0.6, 0.45, 8.7, 9.1, c_piaz, m_marble)
    for sx in (-1, 1):
        box(f"stipite_{sx}", sx * 1.1 - (0.25 if sx < 0 else 0), sx * 1.1 + (0.25 if sx > 0 else 0), 0.2, 0.32, 0,
            3.05, c_piaz, m_marble)
    box("architrave", -1.35, 1.35, 0.2, 0.34, 2.8, 3.1, c_piaz, m_marble)
    leaf = box("portone", 0.0, -2 * hx, -0.06, 0.06, 0.0, 2.78, c_piaz, m_door)
    leaf.location = (hx, 0, 0)
    for k in range(3):
        bx = box(f"portone_borchie_{k}", 0.25, -2 * hx - 0.25, 0.06, 0.08, 0.5 + k * 0.85, 0.56 + k * 0.85, c_piaz, m_iron)
        bx.parent = leaf
    f0, f1 = po["open_frames"]
    leaf.rotation_euler = (0, 0, 0)
    leaf.keyframe_insert("rotation_euler", frame=f0)
    leaf.rotation_euler = (0, 0, math.radians(po["open_deg"]))
    leaf.keyframe_insert("rotation_euler", frame=f1)
    for fc in _fcurves(leaf):
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.easing = "EASE_IN_OUT"

    # ---------------- piazza metafisica
    pz = S["piazza"]
    rose = (0.0, 17.0, 8.4)
    pav = paving_material("PAV_PIAZZA", "#e2cfb0", "#b49a80", "#5c4848", "#4b3532", tile=1.2, rose=rose)
    box("piazza_lastricato", pz["x"][0] - 3, pz["x"][1] + 3, 0.0, S["balustrade"]["y"], -0.15, 0.0, c_piaz, pav)
    # portici laterali (de Chirico)
    for sx in (-1, 1):
        xw = sx * 12.0
        for k, yy in enumerate(range(3, 31, 3)):
            box(f"portico_pilastro_{sx}_{k}", xw - 0.3, xw + 0.3, yy - 0.3, yy + 0.3, 0, 3.3, c_piaz, m_plaster2)
            if yy + 3 <= 30:
                arch(f"portico_arco_{sx}_{k}", (xw, yy + 1.5, 3.3), 1.2, 1.2, 0.25, 0.6, "Y", c_piaz, m_plaster2)
        box(f"portico_muro_{sx}", xw - 0.3, xw + 0.3, 1.5, 30.3, 4.5, 10.5, c_piaz, m_plaster)
        box(f"portico_fondo_{sx}", xw + sx * 2.5 - 0.2, xw + sx * 2.5 + 0.2, 1.5, 30.3, 0, 10.5, c_piaz, m_void)
        box(f"portico_tetto_{sx}", min(xw, xw + sx * 2.7), max(xw, xw + sx * 2.7), 1.5, 30.3, 10.5, 10.8, c_piaz,
            m_marble)
        # fasce tra archi e muro superiore
        box(f"portico_fascia_{sx}", xw - 0.32, xw + 0.32, 1.5, 30.3, 3.3, 4.55, c_piaz, m_plaster2)
    # lampione in ferro battuto
    lp = S["lamp_post"]
    lx, ly, _ = lp["pos"]
    h = lp["height"]
    lathe("lampione_palo", [(0.22, 0.0), (0.2, 0.25), (0.09, 0.4), (0.06, 1.2), (0.045, h - 0.5), (0.07, h - 0.4),
                             (0.05, h - 0.3)], c_piaz, m_iron, 16, (lx, ly, 0))
    lathe("lampione_lanterna", [(0.05, h - 0.3), (0.2, h - 0.2), (0.17, h + 0.25), (0.25, h + 0.3), (0.0, h + 0.55)],
          c_piaz, m_iron, 8, (lx, ly, 0))
    lathe("lampione_vetro", [(0.0, h - 0.18), (0.15, h - 0.17), (0.13, h + 0.22), (0.0, h + 0.23)], c_piaz,
          C.flat_emission("VETRO_LAMPIONE", "#ffcf87", 4.0), 8, (lx, ly, 0))
    ll = bpy.data.objects.new("luce_lampione", bpy.data.lights.new("luce_lampione", "POINT"))
    ll.data.energy = 220
    ll.data.color = C.hexrgb("#ffc078")[:3]
    ll.data.shadow_soft_size = 0.1
    ll.location = (lx, ly, h)
    c_luci.objects.link(ll)
    # panchina inclinata
    bn = S["bench"]
    bnx, bny, _ = bn["pos"]
    bench = bpy.data.objects.new("panchina", None)
    bench.location = (bnx, bny, 0)
    bench.rotation_euler = (0, math.radians(bn["tilt_deg"]), math.radians(15))
    c_piaz.objects.link(bench)
    parts = [box("panchina_seduta", -0.9, 0.9, -0.22, 0.22, 0.42, 0.48, c_piaz, m_wood),
             box("panchina_schienale", -0.9, 0.9, 0.2, 0.26, 0.55, 0.9, c_piaz, m_wood)]
    for sx in (-0.8, 0.8):
        parts.append(box(f"panchina_gamba_{sx}", sx - 0.04, sx + 0.04, -0.2, 0.25, 0.0, 0.9, c_piaz, m_iron))
    for p in parts:
        p.parent = bench

    # ---------------- balaustra e molo
    ba = S["balustrade"]
    by = ba["y"]
    gx0, gx1 = ba["pier_gap_x"]
    baluster = lathe("colonnina_master", [(0.07, 0.0), (0.09, 0.08), (0.05, 0.2), (0.1, 0.45), (0.05, 0.72),
                                          (0.08, 0.8), (0.0, 0.82)], c_piaz, m_marble, 12, (gx0 - 0.3, by, 0.15))
    for seg, (xa, xb) in enumerate(((ba["x"][0], gx0), (gx1, ba["x"][1]))):
        box(f"balaustra_base_{seg}", xa, xb, by - 0.22, by + 0.22, 0.0, 0.15, c_piaz, m_marble)
        box(f"balaustra_corrimano_{seg}", xa - 0.05, xb + 0.05, by - 0.2, by + 0.2, 0.97, 1.1, c_piaz, m_marble)
        n = int((xb - xa) / 0.32)
        for k in range(n):
            xx = xa + 0.16 + k * (xb - xa - 0.32) / max(n - 1, 1)
            if abs(xx - baluster.location.x) > 0.01:
                instance(baluster, f"colonnina_{seg}_{k}", (xx, by, 0.15), c_piaz)
    pr = S["pier"]
    box("molo_impalcato", pr["x"][0], pr["x"][1], pr["y"][0], pr["y"][1], -0.25, -0.1, c_piaz, m_wood)
    post = lathe("molo_palo_master", [(0.14, -3.0), (0.14, 0.25), (0.0, 0.3)], c_piaz, m_wood, 10,
                 (pr["x"][0] + 0.1, pr["y"][0] + 1, 0))
    k = 0
    for yy in range(int(pr["y"][0]) + 1, int(pr["y"][1]) + 1, 2):
        for xx in (pr["x"][0] + 0.1, pr["x"][1] - 0.1):
            if k:
                instance(post, f"molo_palo_{k}", (xx, yy, 0), c_piaz)
            k += 1

    # ---------------- mare + orizzonte
    sea = box("mare", -900, 900, by - 1, 2200, -0.35, -0.3, c_mare, sea_material())
    sea.visible_shadow = False
    hills = [(-950, 1500, 0), (-650, 1500, 26), (-430, 1500, 14), (-300, 1500, 31), (-170, 1500, 9), (-90, 1500, 0)]
    m_hill = C.toon_material("COLLINE", "#8a7088", "#6e5a74", "#4c3f57", tone=0.0)
    mesh_obj("colline_lontane", [(x, yv, z - 0.3) for x, yv, z in hills], [tuple(range(len(hills)))], c_mare, m_hill)
    # bruma: veli trasparenti (strati), la densità vicino alla giostra cala durante l'emersione
    car = S["carousel"]
    mists = []
    for k, (yy, hh, alpha) in enumerate(((52, 4.0, 0.55), (60, 6.0, 0.7), (64, 7.0, 0.75), (70, 7.0, 0.6),
                                         (120, 12.0, 0.5), (260, 20.0, 0.45))):
        m = bpy.data.materials.new(f"BRUMA_{k}")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        x, yv, z = coords(nt, "Generated")
        tt = time_node(nt)
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 3.0
        cmb = nt.nodes.new("ShaderNodeCombineXYZ")
        nt.links.new((x * 4.0 + tt * 0.01 * (k + 1)).s, cmb.inputs[0])
        nt.links.new((z * 1.5).s, cmb.inputs[1])
        nt.links.new(cmb.outputs[0], nz.inputs["Vector"])
        dens_node = nt.nodes.new("ShaderNodeValue")
        dens_node.label = "densita"
        dens_node.outputs[0].default_value = 1.0
        dens = X(nt, dens_node.outputs[0])
        a = (1.0 - z.smoothstep(0.0, 1.0)) * (X(nt, nz.outputs["Fac"]) * 0.8 + 0.4) * alpha * dens
        a = a * x.smoothstep(0.0, 0.08) * (1.0 - x.smoothstep(0.92, 1.0))
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = C.hexrgb("#c7a3a6")
        em.inputs["Strength"].default_value = 1.0
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mx = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(a.s, mx.inputs[0])
        nt.links.new(tr.outputs[0], mx.inputs[1])
        nt.links.new(em.outputs[0], mx.inputs[2])
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(mx.outputs[0], out.inputs["Surface"])
        try:
            m.surface_render_method = "BLENDED"
        except Exception:  # noqa: BLE001
            m.blend_method = "BLEND"
        w = 40 + yy * 1.2
        o = mesh_obj(f"bruma_{k}", [(-w, yy, -0.4), (w, yy, -0.4), (w, yy, hh), (-w, yy, hh)], [(0, 1, 2, 3)], c_mare, m)
        o.visible_shadow = False
        uv = o.data.uv_layers.new()
        if 60 <= yy <= 70:
            r0, r1 = car["rise_frames"]
            dens_node.outputs[0].default_value = 1.0
            dens_node.outputs[0].keyframe_insert("default_value", frame=r0)
            dens_node.outputs[0].default_value = 0.35
            dens_node.outputs[0].keyframe_insert("default_value", frame=r1)
        mists.append(o)

    # ---------------- giostra fantasma (Fellini)
    gx, gy, _ = car["pos"]
    R = car["diameter"] / 2
    root = bpy.data.objects.new("giostra_radice", None)
    root.location = (gx, gy, car["rise_z"][0])
    c_gio.objects.link(root)
    r0, r1 = car["rise_frames"]
    root.keyframe_insert("location", frame=1)
    root.keyframe_insert("location", frame=r0)
    root.location.z = car["rise_z"][1]
    root.keyframe_insert("location", frame=r1)
    spin = bpy.data.objects.new("giostra_rotazione", None)
    spin.parent = root
    c_gio.objects.link(spin)
    spin.rotation_euler = (0, 0, 0)
    spin.keyframe_insert("rotation_euler", frame=1)
    for f in (FRZ0, FRZ1, F_END + 1):
        spin.rotation_euler = (0, 0, 2 * math.pi * ((warp(f) - 1) / C.FPS) / car["rotation_period_s"])
        spin.keyframe_insert("rotation_euler", frame=f)
    set_interp(spin, "LINEAR")
    m_canopy = C.toon_material("TENDONE", "#e9d9bf", "#b7a48f", "#5e4c52")
    # strisce rosse/crema sul tendone
    ntc = m_canopy.node_tree
    xc, yc, zc = coords(ntc)
    stripes = ((yc.atan2(xc) * (12 / math.pi)).fract()).smoothstep(0.48, 0.52)
    C.overlay_tone(m_canopy, stripes, "#b8303a", "#86222c", "#3e1018")
    m_red = C.toon_material("ROSSO_GIOSTRA", "#b8303a", "#86222c", "#3e1018")
    parts = [lathe("giostra_piattaforma", [(0.0, 0.0), (R, 0.0), (R + 0.1, 0.12), (R, 0.35), (0.0, 0.35)], c_gio,
                   m_red, 48),
             lathe("giostra_palo", [(0.35, 0.35), (0.25, 0.6), (0.22, 4.4), (0.3, 4.5)], c_gio, m_gold, 16),
             lathe("giostra_tendone", [(0.2, 6.6), (1.6, 6.0), (R + 0.3, 4.55), (R + 0.35, 4.3), (R + 0.25, 4.3)],
                   c_gio, m_canopy, 48),
             lathe("giostra_bordo_oro", [(R + 0.36, 4.33), (R + 0.37, 4.5)], c_gio, m_gold, 48),
             lathe("giostra_pinnacolo", [(0.25, 6.55), (0.12, 6.9), (0.02, 7.4)], c_gio, m_gold, 12)]
    for p in parts:
        p.parent = spin
    # palafitte nel mare
    pile = lathe("giostra_palafitta_master", [(0.18, -4.0), (0.18, 0.0)], c_gio, m_wood, 10, (R * 0.8, 0, 0))
    pile.parent = root
    for k in range(1, 8):
        a = 2 * math.pi * k / 8
        p = instance(pile, f"giostra_palafitta_{k}", (R * 0.8 * math.cos(a), R * 0.8 * math.sin(a), 0), c_gio)
        p.parent = root
    # cavallini stilizzati (silhouette estrusa)
    outline = [(-0.55, 0.0), (-0.35, 0.05), (-0.25, -0.35), (-0.18, -0.35), (-0.15, 0.0), (0.2, 0.0), (0.25, -0.35),
               (0.32, -0.35), (0.35, 0.05), (0.45, 0.25), (0.62, 0.5), (0.58, 0.62), (0.42, 0.58), (0.3, 0.32),
               (-0.35, 0.35), (-0.6, 0.45), (-0.65, 0.3)]
    m_horse = C.toon_material("CAVALLINO", "#f2e8d8", "#c8b9a6", "#6c5d62")
    horses = []
    for k in range(8):
        bm = bmesh.new()
        vs = [bm.verts.new((x, -0.07, z)) for x, z in outline]
        f = bm.faces.new(vs)
        ext = bmesh.ops.extrude_face_region(bm, geom=[f])
        for v in ext["geom"]:
            if isinstance(v, bmesh.types.BMVert):
                v.co.y += 0.14
        me = bpy.data.meshes.new(f"cavallino_{k}")
        bm.to_mesh(me)
        bm.free()
        hobj = bpy.data.objects.new(f"cavallino_{k}", me)
        c_gio.objects.link(hobj)
        C.set_material(hobj, m_horse)
        a = 2 * math.pi * k / 8
        rr = R * 0.72
        hobj.parent = spin
        hobj.location = (rr * math.cos(a), rr * math.sin(a), 1.4)
        hobj.rotation_euler = (0, 0, a + math.pi / 2)
        pole = lathe(f"cavallino_palo_{k}", [(0.035, 0.35), (0.035, 4.3)], c_gio, m_gold, 8,
                     (rr * math.cos(a), rr * math.sin(a), 0))
        pole.parent = spin
        horses.append((hobj, k))
    for f in fx_frames(1, F_END, 6):
        t = (warp(f) - 1) / C.FPS
        for hobj, k in horses:
            hobj.location.z = 1.4 + 0.22 * math.sin(2 * math.pi * t / 2.6 + k * math.pi / 4)
            hobj.keyframe_insert("location", index=2, frame=f)
    for hobj, k in horses:
        hold_freeze(hobj)
    # 12 lanterne ambrate che si accendono una alla volta
    i0, i1 = car["lantern_ignite_frames"]
    n_l = car["lanterns"]
    for k in range(n_l):
        a = 2 * math.pi * k / n_l
        mat = C.flat_emission(f"LANTERNA_{k}", "#ffc46a", 0.0)
        em = next(n for n in mat.node_tree.nodes if n.type == "EMISSION")
        lan = lathe(f"lanterna_{k}", [(0.0, -0.32), (0.1, -0.28), (0.13, -0.12), (0.09, 0.0), (0.0, 0.03)], c_gio, mat,
                    10, ((R + 0.2) * math.cos(a), (R + 0.2) * math.sin(a), 4.25))
        lan.parent = spin
        fk = int(i0 + (i1 - i0) * k / (n_l - 1))
        s_in = em.inputs["Strength"]
        s_in.default_value = 0.15
        s_in.keyframe_insert("default_value", frame=fk - 3)
        s_in.default_value = 9.0
        s_in.keyframe_insert("default_value", frame=fk + 4)
    glow = bpy.data.objects.new("luce_giostra", bpy.data.lights.new("luce_giostra", "POINT"))
    glow.data.color = C.hexrgb("#ffb860")[:3]
    glow.data.shadow_soft_size = 2.0
    glow.location = (0, 0, 3.6)
    glow.parent = spin
    c_luci.objects.link(glow)
    glow.data.energy = 0.0
    glow.data.keyframe_insert("energy", frame=i0)
    glow.data.energy = 9000.0
    glow.data.keyframe_insert("energy", frame=i1 + 10)

    # ---------------- vento: fogli bianchi e pulviscolo
    wcfg = S["wind"]
    rng = random.Random(CFG["seeds"]["papers"])
    paper_mat = C.toon_material("CARTA", "#fbf6ec", "#d8cfc4", "#837a83", tone=0.0)
    m_mote = C.flat_emission("PULVISCOLO", "#ffe2a8", 2.5)
    pm = bpy.data.meshes.new("foglio")
    bmp = bmesh.new()
    nx, ny = 4, 3
    vv = [[bmp.verts.new(((i / nx - 0.5) * 0.21, (j / ny - 0.5) * 0.15,
                          0.012 * math.sin(i / nx * math.pi) + 0.006 * (j / ny))) for j in range(ny + 1)]
          for i in range(nx + 1)]
    for i in range(nx):
        for j in range(ny):
            bmp.faces.new((vv[i][j], vv[i + 1][j], vv[i + 1][j + 1], vv[i][j + 1]))
    bmp.to_mesh(pm)
    bmp.free()
    pm.materials.append(paper_mat)
    mote_me = bpy.data.meshes.new("granello")
    bmm = bmesh.new()
    bmesh.ops.create_icosphere(bmm, subdivisions=1, radius=0.012)
    bmm.to_mesh(mote_me)
    bmm.free()
    mote_me.materials.append(m_mote)
    f_start = 380
    def flow(seed, t):
        r2 = random.Random(seed)
        x0, y0, z0 = r2.uniform(-14, 14), r2.uniform(2, 33), r2.uniform(0.2, 3.5)
        v = r2.uniform(1.6, 3.2)
        span = 30.0
        x = ((x0 + 14 + v * t) % span) - 15
        ph = [r2.uniform(0, 6.28) for _ in range(6)]
        y = y0 + 0.9 * math.sin(0.37 * t + ph[0]) + 0.4 * math.sin(1.1 * t + ph[1])
        z = max(0.03, z0 + 0.7 * math.sin(0.53 * t + ph[2]) + 0.25 * math.sin(1.7 * t + ph[3]))
        rot = (2.1 * t + ph[4], 1.3 * t + ph[5], 0.8 * t)
        return (x, y, z), rot, x0
    for k in range(wcfg["papers"]):
        o = bpy.data.objects.new(f"foglio_{k:02d}", pm)
        c_fx.objects.link(o)
        prev_x = None
        for f in fx_frames(f_start, F_END, 4):
            t = (wind_clock(f) - 1) / C.FPS
            loc, rot, _ = flow(CFG["seeds"]["papers"] + k, t)
            o.location = loc
            o.rotation_euler = rot
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
            if prev_x is not None and loc[0] < prev_x:  # rientro dal lato opposto: salto netto
                for fc in _fcurves(o):
                    for kp in fc.keyframe_points:
                        if 0 < f - kp.co.x <= 4.5 and kp.co.x == max(
                                q.co.x for q in fc.keyframe_points if q.co.x < f):
                            kp.interpolation = "CONSTANT"
            prev_x = loc[0]
        hold_freeze(o)
        o.hide_render = True
        o.keyframe_insert("hide_render", frame=1)
        o.hide_render = False
        o.keyframe_insert("hide_render", frame=f_start)
    for k in range(120):
        o = bpy.data.objects.new(f"granello_{k:03d}", mote_me)
        c_fx.objects.link(o)
        o.visible_shadow = False
        for f in fx_frames(f_start, F_END, 8):
            t = (wind_clock(f) - 1) / C.FPS
            loc, _, _ = flow(CFG["seeds"]["dust"] + k, t * 0.8)
            o.location = loc
            o.keyframe_insert("location", frame=f)
        hold_freeze(o)
        o.hide_render = True
        o.keyframe_insert("hide_render", frame=1)
        o.hide_render = False
        o.keyframe_insert("hide_render", frame=f_start)

    # ---------------- luci
    sun = bpy.data.objects.new("Sole", bpy.data.lights.new("Sole", "SUN"))
    sun.data.energy = 4.2
    sun.data.color = C.hexrgb("#ffcf94")[:3]
    sun.data.angle = math.radians(0.6)
    c_luci.objects.link(sun)
    for f, e in ((1, S_ELEV0), (F_END, S_ELEV1)):
        aim_light(sun, _sun_dir(e))
        sun.keyframe_insert("rotation_euler", frame=f)
    rim = bpy.data.objects.new("Controluce_mare", bpy.data.lights.new("Controluce_mare", "SUN"))
    rim.data.energy = 1.3
    rim.data.color = C.hexrgb("#9cc6ff")[:3]
    aim_light(rim, Vector((-0.45, 1.0, 0.55)))
    c_luci.objects.link(rim)
    fill = bpy.data.objects.new("Riempimento", bpy.data.lights.new("Riempimento", "SUN"))
    fill.data.energy = 0.55
    fill.data.color = C.hexrgb("#c9a7c9")[:3]
    aim_light(fill, Vector((0.3, -1.0, 0.8)))
    c_luci.objects.link(fill)
    for lo in (sun, rim, fill):
        for attr, val in (("use_shadow_jitter", False), ("shadow_filter_radius", 0.5),
                          ("shadow_maximum_resolution", 0.0005)):
            try:
                setattr(lo.data, attr, val)
            except Exception:  # noqa: BLE001
                pass
    rim.data.use_shadow = False
    fill.data.use_shadow = False

    # ---------------- world, line art, compositing
    sky_world()
    la, lam = C.setup_lineart(source_collection=ink)
    C.link_to(la, C.collection("LINEART"))
    _compositor(sc)
    return sc


def _compositor(sc):
    """Fog Glow morbido (Blender 5: node group di compositing). Grana/vignetta/fade in FFmpeg."""
    try:
        ng = bpy.data.node_groups.new("Compositing_Soglia", "CompositorNodeTree")
        sc.compositing_node_group = ng
        rl = ng.nodes.new("CompositorNodeRLayers")
        gl = ng.nodes.new("CompositorNodeGlare")
        for k, v in (("Type", "Fog Glow"), ("Quality", "Medium")):
            try:
                gl.inputs[k].default_value = v
            except Exception:  # noqa: BLE001
                pass
        for k, v in (("Threshold", 1.1), ("Strength", 0.35), ("Size", 0.6), ("Mix", -0.6)):
            if k in gl.inputs:
                gl.inputs[k].default_value = v
        ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        out = ng.nodes.new("NodeGroupOutput")
        ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
        ng.links.new(gl.outputs["Image"], out.inputs[0])
        print("compositor: fog glow attivo")
    except Exception as e:  # noqa: BLE001
        print("WARN compositor non configurato:", e)


TEST_VIEWS = {
    # nome: (frame, posizione camera, target, lente)
    "corridoio": (300, (0.25, -1.5, 1.6), (0.0, -12.0, 1.7), 24),
    "piazza": (900, (1.5, 3.0, 1.2), (0.0, 30.0, 1.4), 18),
    "giostra": (1900, (-3.0, 24.0, 6.0), (0.0, 66.0, 3.0), 32),
    "zenitale": (2650, (0.0, 17.0, 24.0), (0.0, 17.01, 0.0), 28),
}


def test_render(sc):
    cam = bpy.data.objects.new("CAM_TEST", bpy.data.cameras.new("CAM_TEST"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.resolution_percentage = 40
    lam = bpy.data.objects["LineArt_China"].modifiers["LineArt"]
    outs = []
    for name, (f, pos, tgt, lens) in TEST_VIEWS.items():
        sc.frame_set(f)
        cam.location = pos
        cam.data.lens = lens
        cam.data.clip_end = 3000
        cam.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        lam.radius = C.line_radius_for(lens, (Vector(tgt) - Vector(pos)).length * 0.5, 2.5)
        p = ROOT / "cache" / f"set_test_{name}.png"
        sc.render.filepath = str(p)
        import time
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"TEST {name}: {time.time() - t:.1f}s")
        outs.append(p)
    return outs


if __name__ == "__main__":
    sc = build()
    (ROOT / "cache").mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "cache" / "set.blend"))
    print("SET salvato")
    if "--test" in sys.argv:
        test_render(sc)
