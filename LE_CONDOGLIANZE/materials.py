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
    def bsdf(s, _props=None, **kw): return s.new("ShaderNodeBsdfPrincipled", 0, _props, **kw)
    def done(s, shader, disp=None):
        s.t.links.new(shader, s.out.inputs[0])
        disp = disp if disp is not None else getattr(s, "disp", None)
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
def skin(name, tone="e6bfa4", blush="c7705c", lips=None, lip_gloss=.35, age=.3, lids=None, crease_lines=(), smudge=0., freckle=0., sss=.12, scalp=None, who="OCCHIALI", male=False):
    """Skin built on scanned detail: pores and wrinkles (mm of relief), regional tone, gloss map, hands with tendons and veins."""
    import skinmaps as K
    g = G(name)
    if not g.fresh: return g.m
    K.tone_maps(); uv = g.new("ShaderNodeUVMap", 0, {"uv_map": "UVMap"}); suv = g.new("ShaderNodeUVMap", 0, {"uv_map": "scan"}); huv = g.new("ShaderNodeUVMap", 0, {"uv_map": "hand"}); p = g.attr("rest", "Vector"); sw, hw = g.attr("scanw"), g.attr("handw"); k = "m" if male else "f"
    base = srgb(tone); red = srgb(blush); X2 = lambda c: g.new("ShaderNodeVectorMath", 0, {"operation": "SCALE"}, i0=c, Scale=2.0)
    big, mid, fine = g.noise(p, 14, 3), g.noise(p, 70, 4), g.noise(p, 420, 3)
    c = g.mix(g.math("MULTIPLY", g.step(big, .30, .80), .14), base, red); c = g.mix(g.math("MULTIPLY", g.step(mid, .42, .85), .05 + .06 * age), c, tuple(x * .85 for x in red[:3]) + (1,))
    T = g.img(K.TEXTURES / f"skin_tone_{k}.png", suv).outputs[0]; c = g.mix(g.math("MULTIPLY", sw, .78 if male else .62), c, X2(T), "MULTIPLY")                             # scanned colour variation
    hold = 0 if age < .25 else 2 if age > .7 else 1; hh, hc = K.hand_maps(hold); HT = g.img(hc, huv); HT.image.alpha_mode = "CHANNEL_PACKED"; c = g.mix(hw, c, X2(HT.outputs[0]), "MULTIPLY"); nail = g.math("MULTIPLY", HT.outputs[1], hw)
    c = g.mix(g.math("MULTIPLY", g.attr("blush"), .26 if not lips else .32), c, red)
    c = g.mix(g.math("MULTIPLY", g.attr("socket"), .16 + .30 * age), c, srgb("8a5550"))
    if lids: c = g.mix(g.math("MULTIPLY", g.attr("lid"), .62), c, srgb(lids))
    if freckle: c = g.mix(g.math("MULTIPLY", g.step(g.noise(p, 260, 2), .64, .72), freckle), c, srgb("8f5a3c"))
    if age > .5: c = g.mix(g.math("MULTIPLY", g.step(g.noise(p, 90, 2, .4), .69, .76), .26), c, srgb("8f5f42"))
    inside = g.img(MPFB / "textures/mpfb_inside-mouth.jpg", uv).outputs[0]; c = g.mix(inside, c, srgb("5a1f1c"))
    if scalp: c = g.mix(g.math("MULTIPLY", g.attr("scalp"), .90), c, srgb(scalp))
    sd = g.img(sharpen_masks(), uv).outputs[0]
    wob = g.math("MULTIPLY", g.math("SUBTRACT", g.noise(p, 300, 2), .5), .035 if lips else .15); m = g.step(g.math("ADD", sd, wob), .485 if lips else .42, .515 if lips else .60)
    if smudge: m = g.math("MAXIMUM", m, g.math("MULTIPLY", g.attr("smudge"), smudge))
    crease = g.noise(g.scale(p, (1100, 60, 110)), 1.0, 4, .6); lc = srgb(lips) if lips else tuple(np.array(red) * (.86, .72, .74, 1))
    lipc = g.mix(g.math("MULTIPLY", g.step(crease, .35, .7), .30), lc, tuple(np.array(lc) * (.55, .45, .45, 1))); c = g.mix(g.math("MULTIPLY", m, .84) if lips else g.math("MULTIPLY", m, .62), c, lipc)
    pore = g.new("ShaderNodeTexVoronoi", 0, Vector=p, Scale=1500.0); h0 = g.math("ADD", g.math("MULTIPLY", pore, .5), g.math("MULTIPLY", fine, .7)); inv = g.math("SUBTRACT", 1.0, g.math("MAXIMUM", sw, hw)); n = g.bump(h0, g.math("MULTIPLY", inv, .30), .0005)
    n = g.bump(g.img(K.relief(who, crease_lines), suv).outputs[0], sw, K.RANGE / 1000, n); n = g.bump(g.img(hh, huv).outputs[0], hw, K.RANGE / 1000, n); n = g.bump(crease, g.math("MULTIPLY", m, .45), .0004, n)
    gl = g.img(K.TEXTURES / f"skin_gloss_{k}.png", suv).outputs[0]; r = g.math("SUBTRACT", .56, g.math("MULTIPLY", g.math("MULTIPLY", gl, sw), .24 if not lips else .17)); r = g.math("ADD", r, g.math("MULTIPLY", g.math("SUBTRACT", mid, .5), .12)); r = g.mix(m, r, lip_gloss if lips else .44); r = g.mix(nail, r, .26)
    return g.done(g.bsdf(_props=dict(subsurface_method="RANDOM_WALK_SKIN"), Base_Color=c, Roughness=r, Subsurface_Weight=min(1., sss * 6.5), Subsurface_Radius=(1.0, .30, .14), Subsurface_Scale=.0030, Subsurface_Anisotropy=.75, Subsurface_IOR=1.4, Specular_IOR_Level=.46, Sheen_Weight=.06, Sheen_Roughness=.35, Normal=n))

def eye(name, iris="3b2413", ring="140b06"):
    """Iris with stroma, collarette and limbal ring; sclera with vessels that thicken towards the corners."""
    g = G(name)
    if not g.fresh: return g.m
    p = g.attr("eyeco", "Vector"); s = g.new("ShaderNodeSeparateXYZ", None, Vector=p); X, Z = s.outputs[0], s.outputs[2]                                 # unit-sphere coordinates, -Y is forward
    r = g.math("SQRT", g.math("ADD", g.math("POWER", X, 2), g.math("POWER", Z, 2))); front = g.step(g.math("MULTIPLY", s.outputs[1], -1), 0, .1); nrm = g.new("ShaderNodeVectorMath", 0, {"operation": "NORMALIZE"}, i0=g.new("ShaderNodeCombineXYZ", 0, X=X, Y=Z))
    ring_ = lambda sc, rad, det, seed: g.noise(g.new("ShaderNodeVectorMath", 0, {"operation": "ADD"}, i0=g.scale(nrm, (sc, sc, 0)), i1=g.new("ShaderNodeCombineXYZ", 0, X=seed, Z=g.math("MULTIPLY", r, rad))), 1.0, det, .6, .25)
    fib, fur = ring_(26., 3.0, 4, 0.), ring_(9., 7., 3, 7.); I = np.array(srgb(iris)[:3]); mul = lambda k: tuple(np.clip(I * k, 0, 1)) + (1,)
    ir = g.mix(g.step(fib, .34, .66), mul(.42), mul(1.9)); ir = g.mix(g.math("MULTIPLY", g.step(fur, .52, .68), .55), ir, mul(.35)); ir = g.mix(g.math("MULTIPLY", g.math("MULTIPLY", g.step(r, .15, .20), g.step(r, .30, .23)), .55), ir, tuple(np.clip(I * np.array([2.7, 2.2, 1.5]), 0, 1)) + (1,))
    ir = g.mix(g.step(r, .375, .47), ir, srgb(ring)); vein = g.step(g.noise(g.scale(p, (4, 4, 15)), 2.6, 6, .72, 1.4), .56, .66); scl = g.mix(g.math("MULTIPLY", vein, g.math("MULTIPLY", g.step(r, .50, .92), .42)), srgb("d8cdc0"), srgb("ab4a3e")); scl = g.mix(g.step(r, .60, .96), scl, srgb("b98474"))
    c = g.mix(g.math("MULTIPLY", g.step(r, .505, .455), front), scl, ir); c = g.mix(g.math("MULTIPLY", g.step(r, .158, .143), front), c, (.0015, .0015, .0015, 1))
    return g.done(g.bsdf(Base_Color=c, Roughness=g.mix(g.step(r, .50, .46), .30, .6), Specular_IOR_Level=.3, Coat_Weight=1.0, Coat_Roughness=.02, Coat_IOR=1.376, Subsurface_Weight=.12, Subsurface_Scale=.0012, Normal=g.bump(g.noise(p, 9, 3), .08, .0004)))

def tear(name="LC.tear"):
    """The film of water along the lower lid: nothing but its reflection."""
    g = G(name)
    if not g.fresh: return g.m
    return g.done(g.new("ShaderNodeMixShader", 0, i0=g.math("MULTIPLY_ADD", g.math("POWER", g.new("ShaderNodeLayerWeight", 1, Blend=.5), 3.0), .75, .10), i1=g.new("ShaderNodeBsdfTransparent", 0), i2=g.new("ShaderNodeBsdfAnisotropic", 0, Roughness=.04, Color=(1, 1, 1, 1))))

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
    """Woven fabric: irregular yarns (never a periodic pattern, so no moire), melange, and gravity folds. The sheen takes the colour of the cloth."""
    g = G(name)
    if not g.fresh: return g.m
    p = g.attr("rest", "Vector"); c1 = srgb(colour); c2 = srgb(colour2) if colour2 else tuple(x * .72 for x in c1[:3]) + (1,)
    s = g.new("ShaderNodeSeparateXYZ", None, Vector=p); u = g.math("ADD", s.outputs[0], g.math("MULTIPLY", s.outputs[1], .8)); z = s.outputs[2]; k = weave / 900
    a = g.new("ShaderNodeCombineXYZ", 0, X=g.math("MULTIPLY", g.math("ADD", u, z if twill else 0.0), 1500. * k), Y=g.math("MULTIPLY", g.math("SUBTRACT", z, u if twill else 0.0), (170. if twill else 260.) * k)); b = g.new("ShaderNodeCombineXYZ", 0, X=g.math("MULTIPLY", u, 210. * k), Y=g.math("MULTIPLY", z, 1500. * k), Z=5.)
    yarn = g.math("MULTIPLY_ADD", g.noise(a, 1., 2, .5), .65, g.math("MULTIPLY", g.noise(b, 1., 2, .5), .35)); slub = g.noise(g.scale(p, (180, 180, 18)), 1.0, 3, .6)
    c = g.mix(g.step(g.math("MULTIPLY_ADD", yarn, .75, g.math("MULTIPLY", slub, .25)), .36, .64), c2, c1); c = g.mix(g.math("MULTIPLY", g.step(g.noise(p, 6, 3), .45, .8), .14), c, tuple(x * .62 for x in c1[:3]) + (1,))
    q = g.attr("fq", "Vector"); e = g.new("ShaderNodeSeparateXYZ", None, Vector=g.attr("fe", "Vector")); ridge = lambda v, d=1.2: g.step(g.noise(v, 1.0, d, .45, .35), .44, .72)
    H = g.math("MULTIPLY_ADD", ridge(q), g.math("MULTIPLY", e.outputs[0], .0068), g.math("MULTIPLY_ADD", ridge(q, 1.), g.math("MULTIPLY", e.outputs[1], .0065), g.math("MULTIPLY", ridge(g.scale(p, (9, 9, 34))), g.math("MULTIPLY", e.outputs[2], .0050)))); H = g.math("MULTIPLY", H, 1.0 if rough > .5 else .4); H = g.math("SUBTRACT", H, g.math("MULTIPLY", g.attr("seam"), .0022))
    dn = g.new("ShaderNodeDisplacement", 0, Height=H, Midlevel=0., Scale=1.); fold = g.noise(g.scale(p, (20, 20, 2.0)), 1.0, 2, .4, .5); fold2 = g.noise(g.scale(p, (22, 22, 30)), 1.0, 1, .3, .6); wool = rough > .7; fold3 = g.noise(g.scale(p, (34, 34, 60)), 1., 3, .55, 1.2)
    f = g.math("ADD", fold, g.math("MULTIPLY", fold2, g.math("ADD", .06, g.math("MULTIPLY", g.attr("crease"), 1.0)))); f = g.math("MULTIPLY_ADD", g.math("MULTIPLY", fold3, g.attr("crease")), .10 if wool else .02, f)
    n = g.bump(f, min(1, .60 * folds) * .55, .022 * folds); n = g.bump(yarn, .35 if wool else .15, .00035, n)
    g.m.displacement_method = "BOTH"; g.disp = dn; return g.done(g.bsdf(Base_Color=c, Roughness=max(rough, .82) if wool else rough, Sheen_Weight=sheen * (.30 if wool else .55), Sheen_Roughness=.55, Sheen_Tint=tuple(min(1., x * 3 + .04) for x in c1[:3]) + (1,), Specular_IOR_Level=spec * (.55 if wool else 1.), Coat_Weight=coat, Coat_Roughness=.35, Normal=n))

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
    c = g.mix(g.math("MULTIPLY_ADD", lw, .46, .54), srgb(skin_c), srgb(colour))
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
