"""Utility condivise: config, MPFB, materiali toon manga/Ghibli, line art."""
import json
import math
import os
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "config" / "production.json").read_text(encoding="utf-8"))
FPS = CFG["format"]["fps"]
MPFB_PKG = "bl_ext.user_default.mpfb"


def hexrgb(h, a=1.0):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    # sRGB -> lineare
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return (*c, a)


def enable_addons():
    import addon_utils
    os.environ.setdefault("EGL_PLATFORM", "surfaceless")
    link = Path.home() / ".config/blender" / f"{bpy.app.version[0]}.{bpy.app.version[1]}" / "extensions/user_default/mpfb"
    if not link.exists():
        link.parent.mkdir(parents=True, exist_ok=True)
        link.symlink_to(ROOT / "assets/mpfb2/src/mpfb")
    addon_utils.enable(MPFB_PKG, default_set=True)
    addon_utils.enable("rigify", default_set=True)


def collection(name, parent=None):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(col)
    return col


def link_to(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj


# ---------------------------------------------------------------- materiali
_TONE_GROUP = "NG_ToonTones"


def _toon_group():
    """Node group: Diffuse -> ShaderToRGB -> 3 toni costanti + retino a punti in screen space nelle ombre."""
    ng = bpy.data.node_groups.get(_TONE_GROUP)
    if ng:
        return ng
    ng = bpy.data.node_groups.new(_TONE_GROUP, "ShaderNodeTree")
    iface = ng.interface
    for n, t in (("Light", "NodeSocketColor"), ("Mid", "NodeSocketColor"), ("Shadow", "NodeSocketColor"),
                 ("Normal", "NodeSocketVector")):
        iface.new_socket(n, in_out="INPUT", socket_type=t)
    for n, d in (("MidThreshold", 0.18), ("LightThreshold", 0.48), ("ToneStrength", 0.55), ("Emission", 0.0)):
        s = iface.new_socket(n, in_out="INPUT", socket_type="NodeSocketFloat")
        s.default_value = d
    iface.new_socket("Shader", in_out="OUTPUT", socket_type="NodeSocketShader")
    N, L = ng.nodes, ng.links
    gi = N.new("NodeGroupInput")
    go = N.new("NodeGroupOutput")
    diff = N.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (1, 1, 1, 1)
    L.new(gi.outputs["Normal"], diff.inputs["Normal"])
    s2r = N.new("ShaderNodeShaderToRGB")
    L.new(diff.outputs[0], s2r.inputs[0])
    lum = N.new("ShaderNodeRGBToBW")
    L.new(s2r.outputs["Color"], lum.inputs[0])
    # banda: 0 ombra, 1 mezzatinta, 2 luce
    c_mid = N.new("ShaderNodeMath"); c_mid.operation = "GREATER_THAN"
    L.new(lum.outputs[0], c_mid.inputs[0]); L.new(gi.outputs["MidThreshold"], c_mid.inputs[1])
    c_li = N.new("ShaderNodeMath"); c_li.operation = "GREATER_THAN"
    L.new(lum.outputs[0], c_li.inputs[0]); L.new(gi.outputs["LightThreshold"], c_li.inputs[1])
    mix1 = N.new("ShaderNodeMix"); mix1.data_type = "RGBA"
    L.new(c_mid.outputs[0], mix1.inputs["Factor"])
    L.new(gi.outputs["Shadow"], mix1.inputs["A"]); L.new(gi.outputs["Mid"], mix1.inputs["B"])
    mix2 = N.new("ShaderNodeMix"); mix2.data_type = "RGBA"
    L.new(c_li.outputs[0], mix2.inputs["Factor"])
    L.new(mix1.outputs["Result"], mix2.inputs["A"]); L.new(gi.outputs["Light"], mix2.inputs["B"])
    # retino: punti regolari in screen space (Window coords corrette per aspect), solo ombre profonde
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Window"], sep.inputs[0])
    W, H = CFG["format"]["resolution"]
    sp = CFG["look"]["screentone"]["dot_spacing_px"]
    mx = N.new("ShaderNodeMath"); mx.operation = "MULTIPLY"; mx.inputs[1].default_value = W / sp
    my = N.new("ShaderNodeMath"); my.operation = "MULTIPLY"; my.inputs[1].default_value = H / sp
    L.new(sep.outputs[0], mx.inputs[0]); L.new(sep.outputs[1], my.inputs[0])
    # griglia ruotata a 45° (classico retino)
    add = N.new("ShaderNodeMath"); add.operation = "ADD"
    sub = N.new("ShaderNodeMath"); sub.operation = "SUBTRACT"
    L.new(mx.outputs[0], add.inputs[0]); L.new(my.outputs[0], add.inputs[1])
    L.new(mx.outputs[0], sub.inputs[0]); L.new(my.outputs[0], sub.inputs[1])
    comb = N.new("ShaderNodeCombineXYZ")
    k = 1 / math.sqrt(2)
    for src, dst in ((add, 0), (sub, 1)):
        m = N.new("ShaderNodeMath"); m.operation = "MULTIPLY"; m.inputs[1].default_value = k
        L.new(src.outputs[0], m.inputs[0]); L.new(m.outputs[0], comb.inputs[dst])
    # tratteggio: righe parallele a 45° (solo componente x della griglia ruotata)
    fr = N.new("ShaderNodeVectorMath"); fr.operation = "FRACTION"
    L.new(comb.outputs[0], fr.inputs[0])
    off = N.new("ShaderNodeVectorMath"); off.operation = "SUBTRACT"; off.inputs[1].default_value = (0.5, 0.5, 0)
    L.new(fr.outputs[0], off.inputs[0])
    sepo = N.new("ShaderNodeSeparateXYZ")
    L.new(off.outputs[0], sepo.inputs[0])
    ln = N.new("ShaderNodeMath"); ln.operation = "ABSOLUTE"
    L.new(sepo.outputs[0], ln.inputs[0])
    # raggio del punto cresce con il buio
    dark = N.new("ShaderNodeMath"); dark.operation = "SUBTRACT"; dark.inputs[0].default_value = 1.0
    L.new(lum.outputs[0], dark.inputs[1])
    rad = N.new("ShaderNodeMapRange")
    rad.inputs["From Min"].default_value = 0.8; rad.inputs["From Max"].default_value = 1.0
    rad.inputs["To Min"].default_value = 0.0; rad.inputs["To Max"].default_value = 0.22
    L.new(dark.outputs[0], rad.inputs["Value"])
    dot = N.new("ShaderNodeMath"); dot.operation = "LESS_THAN"
    L.new(ln.outputs[0], dot.inputs[0]); L.new(rad.outputs["Result"], dot.inputs[1])
    tone_k = N.new("ShaderNodeMath"); tone_k.operation = "MULTIPLY"
    L.new(dot.outputs[0], tone_k.inputs[0]); L.new(gi.outputs["ToneStrength"], tone_k.inputs[1])
    darker = N.new("ShaderNodeMix"); darker.data_type = "RGBA"; darker.blend_type = "MULTIPLY"
    darker.inputs["B"].default_value = (0.30, 0.17, 0.09, 1)  # terra d'ombra bruciata
    L.new(tone_k.outputs[0], darker.inputs["Factor"])
    L.new(mix2.outputs["Result"], darker.inputs["A"])
    em = N.new("ShaderNodeEmission")
    L.new(darker.outputs["Result"], em.inputs["Color"])
    # l'emissione extra (lanterne, lampadine) si somma
    em_s = N.new("ShaderNodeMath"); em_s.operation = "ADD"; em_s.inputs[1].default_value = 1.0
    L.new(gi.outputs["Emission"], em_s.inputs[0])
    L.new(em_s.outputs[0], em.inputs["Strength"])
    L.new(em.outputs[0], go.inputs["Shader"])
    return ng


def toon_material(name, light, mid=None, shadow=None, emission=0.0, mid_t=None, light_t=None, tone=0.55):
    """Materiale cel-shading a 3 toni. Colori in hex sRGB; mid/shadow derivati se omessi."""
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    g = nt.nodes.new("ShaderNodeGroup")
    g.node_tree = _toon_group()
    lc = hexrgb(light)
    mc = hexrgb(mid) if mid else tuple(c * 0.55 for c in lc[:3]) + (1,)
    sc = hexrgb(shadow) if shadow else (lc[0] * 0.22, lc[1] * 0.22, lc[2] * 0.34, 1)
    g.inputs["Light"].default_value = lc
    g.inputs["Mid"].default_value = mc
    g.inputs["Shadow"].default_value = sc
    g.inputs["Emission"].default_value = emission
    g.inputs["ToneStrength"].default_value = tone
    if mid_t is not None:
        g.inputs["MidThreshold"].default_value = mid_t
    if light_t is not None:
        g.inputs["LightThreshold"].default_value = light_t
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(g.outputs[0], out.inputs["Surface"])
    mat.diffuse_color = lc
    return mat


def flat_emission(name, color, strength=1.0):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = hexrgb(color) if isinstance(color, str) else color
    em.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    return mat


def set_material(obj, mat, slot=0):
    while len(obj.data.materials) <= slot:
        obj.data.materials.append(None)
    obj.data.materials[slot] = mat


# ---------------------------------------------------------------- line art
def ink_material():
    m = bpy.data.materials.get("INK_china")
    if m:
        return m
    m = bpy.data.materials.new("INK_china")
    bpy.data.materials.create_gpencil_data(m)
    m.grease_pencil.color = hexrgb("#3a2216")  # bistro seppia
    return m


def setup_lineart(source_collection=None, name="LineArt_China", thickness=None, crease_deg=140,
                  include_intersections=True, layer_opacity=1.0):
    """Line Art (Grease Pencil v3) a china: spessore variabile tipo G-pen."""
    old = bpy.data.objects.get(name)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    gp = bpy.data.grease_pencils.new(name)
    obj = bpy.data.objects.new(name, gp)
    bpy.context.scene.collection.objects.link(obj)
    layer = gp.layers.new("ink")
    layer.opacity = layer_opacity
    gp.materials.append(ink_material())
    mod = obj.modifiers.new("LineArt", "LINEART")
    if source_collection is None:
        mod.source_type = "SCENE"
    else:
        mod.source_type = "COLLECTION"
        mod.source_collection = source_collection
    mod.target_layer = layer.name
    mod.target_material = ink_material()
    # GPv3: raggio in unità mondo; lo spessore in pixel si regola per inquadratura (vedi line_radius_for)
    mod.radius = thickness or 0.0018
    mod.use_contour = True
    mod.use_crease = True
    mod.crease_threshold = math.radians(crease_deg)
    mod.use_intersection = include_intersections
    mod.use_material = False
    mod.use_edge_mark = True
    mod.use_loose = False
    mod.use_object_instances = True
    mod.use_clip_plane_boundaries = False
    mod.smooth_tolerance = 0.03
    mod.chaining_image_threshold = 0.002
    try:
        mod.use_back_face_culling = True
    except AttributeError:
        pass
    # spessore variabile: G-pen (rumore + assottigliamento alle estremità)
    try:
        noise = obj.modifiers.new("GPen_Noise", "GREASE_PENCIL_NOISE")
        noise.factor = 0.0
        noise.factor_thickness = 0.55
        noise.noise_scale = 0.35
        noise.seed = CFG["seeds"]["screentone"]
        th = obj.modifiers.new("GPen_Taper", "GREASE_PENCIL_THICKNESS")
        th.use_custom_curve = True
        curve = th.custom_curve
        pts = curve.curves[0].points
        pts[0].location = (0.0, 0.25)
        pts[-1].location = (1.0, 0.3)
        pts.new(0.2, 1.0)
        pts.new(0.75, 0.95)
        curve.update()
        th.thickness_factor = 1.0
    except Exception as e:  # noqa: BLE001
        print("WARN modificatori G-pen:", e)
    return obj, mod


# ---------------------------------------------------------------- render
def setup_render(engine=None, samples=16):
    sc = bpy.context.scene
    f = CFG["format"]
    sc.render.engine = engine or ("BLENDER_EEVEE" if bpy.app.version >= (5, 0, 0) else "BLENDER_EEVEE_NEXT")
    sc.render.resolution_x, sc.render.resolution_y = f["resolution"]
    sc.render.resolution_percentage = 100
    sc.render.fps = f["fps"]
    sc.frame_start, sc.frame_end = f["frame_start"], f["frame_end"]
    sc.render.use_motion_blur = False
    sc.render.film_transparent = False
    try:
        sc.view_settings.view_transform = CFG["render"]["view_transform"]
        looks = [i.identifier for i in sc.view_settings.bl_rna.properties["look"].enum_items_static] \
            if hasattr(sc.view_settings.bl_rna.properties["look"], "enum_items_static") else []
        for cand in ("AgX - Punchy", "Punchy"):
            try:
                sc.view_settings.look = cand
                break
            except TypeError:
                continue
    except Exception as e:  # noqa: BLE001
        print("WARN color management:", e)
    if sc.render.engine.startswith("BLENDER_EEVEE"):
        sc.eevee.taa_render_samples = samples
        for attr, val in (("use_shadows", True), ("shadow_ray_count", 1), ("shadow_step_count", 4),
                          ("use_raytracing", False), ("use_gtao", False), ("use_volumetric_shadows", False),
                          ("volumetric_tile_size", "8"), ("volumetric_samples", 32)):
            try:
                setattr(sc.eevee, attr, val)
            except Exception:  # noqa: BLE001
                pass
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_depth = "8"
    sc.render.use_simplify = False
    return sc


# ---------------------------------------------------------------- espressioni nodali
class X:
    """Mini costruttore di espressioni per nodi Math (operatori Python -> nodi shader)."""

    def __init__(self, nt, sock):
        self.nt, self.s = nt, sock

    @staticmethod
    def const(nt, v):
        n = nt.nodes.new("ShaderNodeValue")
        n.outputs[0].default_value = v
        return X(nt, n.outputs[0])

    def _bin(self, op, o, rev=False):
        n = self.nt.nodes.new("ShaderNodeMath")
        n.operation = op
        a, b = (o, self) if rev else (self, o)
        for i, v in enumerate((a, b)):
            if isinstance(v, X):
                self.nt.links.new(v.s, n.inputs[i])
            else:
                n.inputs[i].default_value = float(v)
        return X(self.nt, n.outputs[0])

    def _un(self, op):
        n = self.nt.nodes.new("ShaderNodeMath")
        n.operation = op
        self.nt.links.new(self.s, n.inputs[0])
        return X(self.nt, n.outputs[0])

    __add__ = lambda s, o: s._bin("ADD", o)
    __radd__ = lambda s, o: s._bin("ADD", o, True)
    __sub__ = lambda s, o: s._bin("SUBTRACT", o)
    __rsub__ = lambda s, o: s._bin("SUBTRACT", o, True)
    __mul__ = lambda s, o: s._bin("MULTIPLY", o)
    __rmul__ = lambda s, o: s._bin("MULTIPLY", o, True)
    __truediv__ = lambda s, o: s._bin("DIVIDE", o)
    __rtruediv__ = lambda s, o: s._bin("DIVIDE", o, True)
    __pow__ = lambda s, o: s._bin("POWER", o)
    __lt__ = lambda s, o: s._bin("LESS_THAN", o)
    __gt__ = lambda s, o: s._bin("GREATER_THAN", o)
    __abs__ = lambda s: s._un("ABSOLUTE")
    __neg__ = lambda s: s._bin("MULTIPLY", -1.0)
    sqrt = lambda s: s._un("SQRT")
    sin = lambda s: s._un("SINE")
    cos = lambda s: s._un("COSINE")
    fract = lambda s: s._un("FRACT")
    floor = lambda s: s._un("FLOOR")
    atan2 = lambda s, o: s._bin("ARCTAN2", o)
    max = lambda s, o: s._bin("MAXIMUM", o)
    min = lambda s, o: s._bin("MINIMUM", o)

    def clamp(self, lo=0.0, hi=1.0):
        return self.max(lo).min(hi)

    def smoothstep(self, e0, e1):
        n = self.nt.nodes.new("ShaderNodeMapRange")
        n.interpolation_type = "SMOOTHSTEP"
        self.nt.links.new(self.s, n.inputs["Value"])
        for k, e in (("From Min", e0), ("From Max", e1)):
            if isinstance(e, X):
                self.nt.links.new(e.s, n.inputs[k])
            else:
                n.inputs[k].default_value = e
        return X(self.nt, n.outputs["Result"])


def xyz(nt, vec_socket):
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec_socket, sep.inputs[0])
    return X(nt, sep.outputs[0]), X(nt, sep.outputs[1]), X(nt, sep.outputs[2])


def mix_color(nt, factor, a, b):
    """a, b: socket o tupla RGBA; factor: X o float. Ritorna socket."""
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    if isinstance(factor, X):
        nt.links.new(factor.s, m.inputs["Factor"])
    else:
        m.inputs["Factor"].default_value = factor
    for key, v in (("A", a), ("B", b)):
        if isinstance(v, tuple):
            m.inputs[key].default_value = v
        else:
            nt.links.new(v, m.inputs[key])
    return m.outputs["Result"]


def toon_group_node(mat):
    return next(n for n in mat.node_tree.nodes if n.type == "GROUP")


def overlay_tone(mat, mask, light, mid=None, shadow=None, strength=1.0):
    """Sovrappone un colore (3 toni) al materiale toon dove mask=1."""
    nt = mat.node_tree
    g = toon_group_node(mat)
    lc = hexrgb(light)
    mc = hexrgb(mid) if mid else tuple(c * 0.55 for c in lc[:3]) + (1,)
    sc = hexrgb(shadow) if shadow else (lc[0] * 0.25, lc[1] * 0.22, lc[2] * 0.3, 1)
    f = mask * strength if strength != 1.0 else mask
    for sock_name, col in (("Light", lc), ("Mid", mc), ("Shadow", sc)):
        inp = g.inputs[sock_name]
        if inp.is_linked:
            prev = inp.links[0].from_socket
        else:
            prev = tuple(inp.default_value)
        out = mix_color(nt, f, prev, col)
        nt.links.new(out, inp)


def line_radius_for(lens_mm, subject_dist_m, target_px=None, sensor_mm=36.0):
    """Raggio (m) del tratto per ottenere target_px di spessore sul soggetto a quella distanza."""
    lo, hi = CFG["look"]["lineart_px_at_1920"]["outer"]
    px = target_px or (lo + hi) / 2
    px_per_m = (lens_mm / sensor_mm) * CFG["format"]["resolution"][0] / max(subject_dist_m, 0.05)
    return (px / 2.0) / px_per_m


# ------------------------------------------------------------------ tempo fermo e raffica (v2 «Il duello»)
FRZ0, FRZ1 = CFG["story"]["freeze"]
F_END = CFG["format"]["frame_end"]


def warp(f):
    """Tempo del mondo in frame: si ferma nel tempo fermo e riparte da dove era rimasto."""
    if f < FRZ0:
        return f
    if f <= FRZ1:
        return FRZ0
    return f - (FRZ1 - FRZ0)


_WIND = []


def wind_clock(f):
    """Orologio del vento: raffica della tromba (fino a x3), fermo nel tempo fermo, poi si placa."""
    if not _WIND:
        b0 = CFG["actors"]["trombettiere"]["trumpet"]["blow_frames"][0]
        acc = 0.0
        _WIND.append(0.0)
        for g in range(1, F_END + 2):
            if FRZ0 <= g <= FRZ1:
                r = 0.0
            elif g < b0:
                r = 1.0
            elif g < FRZ0:
                r = 1.0 + 2.0 * min(1.0, (g - b0) / 30)
            else:
                r = 1.0 + 1.6 * max(0.0, 1 - (g - FRZ1) / 110)
            acc += r
            _WIND.append(acc)
    return _WIND[min(max(f, 0), F_END + 1)]


def fx_frames(a, b, step):
    """Frame di chiave con i bordi del tempo fermo sempre inclusi."""
    return sorted(set(range(a, b + 1, step)) | {f for f in (FRZ0, FRZ1) if a <= f <= b})
