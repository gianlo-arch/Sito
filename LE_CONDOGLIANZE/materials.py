"""Procedural physically based materials. All colours are linear Rec.709."""
import bpy
import numpy as np
from config import MPFB, TEXTURES

def srgb(h):
    c = np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255
    return tuple(np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)) + (1.0,)

class G:
    """Tiny node-graph builder: g.new('ShaderNodeX', input=value_or_socket, ...)"""
    def __init__(s, name):
        m = bpy.data.materials.get(name)
        s.fresh = m is None
        s.m = m or bpy.data.materials.new(name)
        if s.fresh:
            s.t = s.m.node_tree; s.t.nodes.clear()
            s.out = s.t.nodes.new("ShaderNodeOutputMaterial")
    def new(s, kind, _out=0, _props=None, **kw):
        n = s.t.nodes.new(kind)
        for k, v in (_props or {}).items(): setattr(n, k, v)
        for k, v in kw.items():
            k = k.replace("_", " ")
            i = n.inputs[int(k[1:])] if k[0] == "i" and k[1:].isdigit() else n.inputs[k]
            s.set(i, v)
        return n if _out is None else n.outputs[_out]
    def set(s, i, v):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, i)
        else:
            if isinstance(v, (int, float)) and hasattr(i.default_value, "__len__"): v = [v] * 3 + ([1.0] if len(i.default_value) == 4 else [])
            i.default_value = v
    def math(s, op, a, b=0.0, c=None, clamp=False):
        n = s.t.nodes.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        s.set(n.inputs[0], a); s.set(n.inputs[1], b)
        if c is not None: s.set(n.inputs[2], c)
        return n.outputs[0]
    def mix(s, f, a, b, mode="MIX"):
        n = s.t.nodes.new("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = mode
        s.set(n.inputs[0], f); s.set(n.inputs[6], a); s.set(n.inputs[7], b); return n.outputs[2]
    def ramp(s, f, stops, interp="EASE"):
        n = s.t.nodes.new("ShaderNodeValToRGB"); n.color_ramp.interpolation = interp; e = n.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for x, (p, c) in zip(e, stops):
            x.position = p; x.color = c if len(c) == 4 else (*c, 1) if len(c) == 3 else (c[0],) * 3 + (1,)
        s.set(n.inputs[0], f); return n.outputs[0]
    def step(s, f, a, b):                         # smoothstep a..b
        n = s.t.nodes.new("ShaderNodeMapRange"); n.interpolation_type = "SMOOTHSTEP"
        s.set(n.inputs[0], f); s.set(n.inputs[1], a); s.set(n.inputs[2], b); return n.outputs[0]
    def attr(s, name, out="Fac"):
        n = s.t.nodes.new("ShaderNodeAttribute"); n.attribute_name = name; return n.outputs[out]
    def noise(s, vec, scale, detail=3, rough=.55, dist=0., out=0):
        return s.new("ShaderNodeTexNoise", out, Vector=vec, Scale=scale, Detail=detail, Roughness=rough, Distortion=dist)
    def scale(s, vec, xyz):
        return s.new("ShaderNodeVectorMath", 0, {"operation": "MULTIPLY"}, i0=vec, i1=xyz)
    def img(s, path, vec=None, nc=True, interp="Cubic"):
        n = s.t.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(str(path), check_existing=True)
        if nc: n.image.colorspace_settings.name = "Non-Color"
        n.interpolation = interp
        if vec is not None: s.set(n.inputs[0], vec)
        return n
    def bump(s, h, strength=.3, dist=.001, normal=None):
        n = s.t.nodes.new("ShaderNodeBump"); s.set(n.inputs["Strength"], strength); s.set(n.inputs["Distance"], dist)
        s.set(n.inputs["Height"], h)
        if normal is not None: s.set(n.inputs["Normal"], normal)
        return n.outputs[0]
    def bsdf(s, **kw): return s.new("ShaderNodeBsdfPrincipled", 0, **kw)
    def done(s, shader, disp=None):
        s.t.links.new(shader, s.out.inputs[0])
        if disp is not None: s.t.links.new(disp, s.out.inputs[2])
        return s.m

def sharpen_masks():
    """Turn the soft low-resolution lip mask into a smooth high-resolution distance field."""
    import cv2
    f = TEXTURES / "lips_sdf.png"
    if f.exists(): return f
    a = cv2.imread(str(MPFB / "textures/mpfb_lips.jpg"), 0)
    a = cv2.resize(a, (4096, 4096), interpolation=cv2.INTER_CUBIC); b = (a > 127).astype(np.uint8)
    d = cv2.distanceTransform(b, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - b, cv2.DIST_L2, 5)
    d = cv2.GaussianBlur(np.clip(d, -40, 40), (0, 0), 3.0)
    cv2.imwrite(str(f), np.clip((d / 40 * .5 + .5) * 65535, 0, 65535).astype(np.uint16)); return f

# ------------------------------------------------------------------ people
def skin(name, tone="e6bfa4", blush="c7705c", lips=None, lip_gloss=.35, age=.3, lids=None, smudge=0., freckle=0., sss=.12, scalp=None):
    g = G(name)
    if not g.fresh: return g.m
    uv = g.new("ShaderNodeUVMap", 0, {"uv_map": "UVMap"}); p = g.attr("rest", "Vector")
    base = srgb(tone); red = srgb(blush)
    big, mid, fine = g.noise(p, 14, 3), g.noise(p, 70, 4), g.noise(p, 420, 3)
    c = g.mix(g.math("MULTIPLY", g.step(big, .30, .80), .16), base, red)
    c = g.mix(g.math("MULTIPLY", g.step(mid, .42, .85), .06 + .08 * age), c, tuple(x * .85 for x in red[:3]) + (1,))
    c = g.mix(g.math("MULTIPLY", g.attr("blush"), .42), c, red)                       # cheeks, nose, ears, knuckles
    c = g.mix(g.math("MULTIPLY", g.attr("socket"), .30 + .35 * age), c, srgb("8a5a55"))      # around the eyes
    if lids: c = g.mix(g.math("MULTIPLY", g.attr("lid"), .75), c, srgb(lids))
    if freckle: c = g.mix(g.math("MULTIPLY", g.step(g.noise(p, 260, 2), .64, .72), freckle), c, srgb("8f5a3c"))
    if age > .5: c = g.mix(g.math("MULTIPLY", g.step(g.noise(p, 110, 2, .4), .70, .76), .22), c, srgb("9a6748"))   # sun spots
    c = g.mix(g.math("MULTIPLY", g.attr("beard"), .38), c, srgb("6c5a52"))
    inside = g.img(MPFB / "textures/mpfb_inside-mouth.jpg", uv).outputs[0]; c = g.mix(inside, c, srgb("5a1f1c"))
    if scalp: c = g.mix(g.math("MULTIPLY", g.attr("scalp"), .93), c, srgb(scalp))
    sd = g.img(sharpen_masks(), uv).outputs[0]
    # lip edge wavers slightly: painted by hand, with one small slip at the corner
    wob = g.math("MULTIPLY", g.math("SUBTRACT", g.noise(p, 300, 2), .5), .035 if lips else .15)
    m = g.step(g.math("ADD", sd, wob), .485 if lips else .42, .515 if lips else .60)
    if smudge: m = g.math("MAXIMUM", m, g.math("MULTIPLY", g.attr("smudge"), smudge))
    crease = g.noise(g.scale(p, (900, 60, 90)), 1.0, 3, .6)                 # vertical lip folds
    lc = srgb(lips) if lips else tuple(np.array(red) * (.86, .72, .74, 1))
    lipc = g.mix(g.math("MULTIPLY", g.step(crease, .35, .7), .35), lc, tuple(np.array(lc) * (.55, .45, .45, 1)))
    c = g.mix(m if lips else g.math("MULTIPLY", m, .62), c, lipc)
    pore = g.new("ShaderNodeTexVoronoi", 0, Vector=p, Scale=1700.0)
    line = g.noise(g.scale(p, (50, 50, 520)), 1.0, 3, .6)                   # horizontal expression lines
    h = g.math("ADD", g.math("MULTIPLY", pore, .5), g.math("MULTIPLY", fine, .6))
    h = g.math("ADD", h, g.math("MULTIPLY", g.math("MULTIPLY", line, g.attr("lines")), 2.2 * age))
    h = g.mix(m, h, g.math("MULTIPLY", crease, 2.6))
    n = g.bump(h, .16 + .16 * age, .0005)
    r = g.math("ADD", .40, g.math("MULTIPLY", mid, .20)); r = g.math("SUBTRACT", r, g.math("MULTIPLY", g.attr("oily"), .10))
    r = g.mix(m, r, lip_gloss if lips else .42)
    return g.done(g.bsdf(Base_Color=c, Roughness=r, Subsurface_Weight=sss, Subsurface_Radius=(1.0, .32, .16),
                         Subsurface_Scale=.012, Specular_IOR_Level=.42, Normal=n))

def eye(name, iris="3b2413", ring="140b06"):
    g = G(name)
    if not g.fresh: return g.m
    p = g.attr("eyeco", "Vector")                                # unit-sphere coordinates, -Y is forward
    s = g.new("ShaderNodeSeparateXYZ", None, Vector=p)
    r = g.math("SQRT", g.math("ADD", g.math("POWER", s.outputs[0], 2), g.math("POWER", s.outputs[2], 2)))
    front = g.step(g.math("MULTIPLY", s.outputs[1], -1), 0, .1)
    ang = g.math("ARCTAN2", s.outputs[2], s.outputs[0])
    fib = g.noise(g.new("ShaderNodeCombineXYZ", 0, X=g.math("MULTIPLY", ang, 7), Y=g.math("MULTIPLY", r, 5)), 2.2, 4, .65)
    ir = g.mix(fib, srgb(ring), tuple(min(1, x * 1.7) for x in srgb(iris)[:3]) + (1,))
    ir = g.mix(g.step(r, .20, .14), ir, tuple(min(1, x * 1.9) for x in srgb(iris)[:3]) + (1,)); ir = g.mix(g.step(r, .40, .47), ir, srgb(ring))
    vein = g.step(g.noise(g.scale(p, (4, 4, 14)), 2.4, 5, .7, 1.2), .60, .72)
    scl = g.mix(g.math("MULTIPLY", vein, g.math("MULTIPLY", g.step(r, .45, .95), .35)), srgb("e2d8cc"), srgb("b4584a"))
    scl = g.mix(g.step(r, .62, 1.0), scl, srgb("b98878"))
    c = g.mix(g.math("MULTIPLY", g.step(r, .50, .455), front), scl, ir)
    c = g.mix(g.math("MULTIPLY", g.step(r, .185, .165), front), c, (.002, .002, .002, 1))
    return g.done(g.bsdf(Base_Color=c, Roughness=.28, Coat_Weight=1.0, Coat_Roughness=.03, Coat_IOR=1.376, Subsurface_Weight=.05,
                         Subsurface_Scale=.004))

def hair(name, colour="1c100a", tip=None, rough=.32, grey=0.):
    g = G(name)
    if not g.fresh: return g.m
    info = g.new("ShaderNodeHairInfo", None)
    c = g.mix(g.math("MULTIPLY", info.outputs["Random"], .55), srgb(colour), tuple(min(1, x * 1.5) for x in srgb(colour)[:3]) + (1,))
    if grey: c = g.mix(g.step(info.outputs["Random"], 1 - grey, 1 - grey + .02), c, srgb("8f8b86"))
    h = g.new("ShaderNodeBsdfHairPrincipled", 0, {"model": "CHIANG", "parametrization": "COLOR"}, Color=c, Roughness=rough,
              Radial_Roughness=.45, Coat=.12)
    return g.done(h)

def strand(name, colour):                                       # brows and lashes (mesh ribbons)
    g = G(name)
    return g.m if not g.fresh else g.done(g.bsdf(Base_Color=srgb(colour), Roughness=.5, Specular_IOR_Level=.25))

def cloth(name, colour, colour2=None, weave=900, rough=.8, sheen=.35, folds=1.0, spec=.25, twill=False, coat=0.):
    """Woven fabric with thread bump, twill or silk response and long gravity folds."""
    g = G(name)
    if not g.fresh: return g.m
    p = g.attr("rest", "Vector"); c1 = srgb(colour); c2 = srgb(colour2) if colour2 else tuple(x * .72 for x in c1[:3]) + (1,)
    s = g.new("ShaderNodeSeparateXYZ", None, Vector=p)
    u = g.math("ADD", s.outputs[0], g.math("MULTIPLY", s.outputs[1], .8)); z = s.outputs[2]
    a = g.math("SINE", g.math("MULTIPLY", g.math("ADD", u, z if twill else 0.0), weave * 3))
    b = g.math("SINE", g.math("MULTIPLY", g.math("SUBTRACT", z, u if twill else 0.0), weave * 3))
    th = g.math("MULTIPLY_ADD", g.math("MULTIPLY", a, b), .5, .5)
    slub = g.noise(g.scale(p, (180, 180, 18)), 1.0, 3, .6)
    c = g.mix(g.math("MULTIPLY", g.math("ADD", th, slub), .5), c2, c1)
    c = g.mix(g.math("MULTIPLY", g.step(g.noise(p, 6, 3), .45, .8), .18), c, tuple(x * .6 for x in c1[:3]) + (1,))
    fold = g.noise(g.scale(p, (20, 20, 2.0)), 1.0, 2, .4, .5); fold2 = g.noise(g.scale(p, (22, 22, 30)), 1.0, 1, .3, .6)
    f = g.math("ADD", g.math("MULTIPLY", fold, 1.0), g.math("MULTIPLY", fold2, g.math("ADD", .06, g.math("MULTIPLY", g.attr("crease"), 1.0))))
    n = g.bump(f, min(1, .60 * folds), .022 * folds); n = g.bump(th, .22, .0004, n)
    return g.done(g.bsdf(Base_Color=c, Roughness=rough, Sheen_Weight=sheen, Sheen_Roughness=.4, Specular_IOR_Level=spec,
                         Coat_Weight=coat, Coat_Roughness=.35, Normal=n))

def leather(name, colour, rough=.38, grain=1.0, crease=.5, coat=.25):
    g = G(name)
    if not g.fresh: return g.m
    p = g.attr("rest", "Vector"); c = srgb(colour)
    v = g.new("ShaderNodeTexVoronoi", 0, {"feature": "F1"}, Vector=p, Scale=700.0 * grain)
    wr = g.noise(p, 45, 5, .6, 1.5); wear = g.step(g.noise(p, 18, 5, .65), .5, .75)
    col = g.mix(g.math("MULTIPLY", wear, .35), c, tuple(min(1, x * 1.7 + .01) for x in c[:3]) + (1,))
    n = g.bump(wr, .4 * crease, .003); n = g.bump(v, .3, .0004, n)
    return g.done(g.bsdf(Base_Color=col, Roughness=g.math("ADD", rough, g.math("MULTIPLY", wear, .2)), Coat_Weight=coat, Coat_Roughness=.2,
                         Specular_IOR_Level=.5, Normal=n))

def stocking(name, colour="2a1d18", skin_c="d9ab8e"):
    g = G(name)
    if not g.fresh: return g.m
    lw = g.new("ShaderNodeLayerWeight", 1, Blend=.35)            # denser towards the silhouette
    c = g.mix(g.math("MULTIPLY_ADD", lw, .55, .38), srgb(skin_c), srgb(colour))
    return g.done(g.bsdf(Base_Color=c, Roughness=.42, Sheen_Weight=.5, Subsurface_Weight=.05, Subsurface_Scale=.01))

def metal(name, colour="cfcfcf", rough=.12, brushed=0., dirt=.15):
    g = G(name)
    if not g.fresh: return g.m
    p = g.new("ShaderNodeTexCoord", 3); n = g.noise(p, 30, 4)
    r = g.math("ADD", rough, g.math("MULTIPLY", g.step(n, .4, .8), dirt))
    return g.done(g.bsdf(Base_Color=srgb(colour), Metallic=1.0, Roughness=r))

def simple(name, colour, rough=.5, metallic=0., spec=.5, coat=0., emit=None, estr=0., trans=0., ior=1.45, alpha=1.):
    g = G(name)
    if not g.fresh: return g.m
    kw = dict(Base_Color=srgb(colour), Roughness=rough, Metallic=metallic, Specular_IOR_Level=spec, Coat_Weight=coat,
              Transmission_Weight=trans, IOR=ior, Alpha=alpha)
    if emit: kw.update(Emission_Color=srgb(emit), Emission_Strength=estr)
    return g.done(g.bsdf(**kw))
