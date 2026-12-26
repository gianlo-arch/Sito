"""Hand props: handbag, banknotes, photograph, cigarette, match, coffin, handkerchief, newspaper."""
import numpy as np, bpy, math
import materials as mt
from materials import G, srgb
from surfaces import Surf, grid_faces
from automobile import rbox, tube
from wardrobe import lathe
from config import TEXTURES
from grooming import smoothstep as ss

def group(name, objs):
    r = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(r)
    for o in objs: o.parent = r
    return r

# ------------------------------------------------------------------ printed matter
def banknote_texture():
    """An invented ten-thousand-lire engraving: guilloches, an architectural vignette, no real portrait."""
    f = TEXTURES / "banconota.png"
    if f.exists(): return f
    from PIL import Image, ImageDraw, ImageFont; W, Hh = 2048, 992; y, x = np.mgrid[0:Hh, 0:W].astype(float); base = np.ones((Hh, W, 3)) * [226, 210, 178]; ink, ink2 = np.array([98, 52, 38.]), np.array([62, 88, 74.]); a = np.zeros((Hh, W)); b = np.zeros((Hh, W))
    line = lambda d, w: np.clip(1.4 - np.abs(d) / w, 0, 1); cx, cy = W * .73, Hh * .5; r, t = np.hypot(x - cx, y - cy), np.arctan2(y - cy, x - cx)
    for k in range(9): a = np.maximum(a, .75 * line(((r - 150 - 26 * k) + 34 * np.sin(12 * t + k * .7)), 1.6) * (r < 440))
    for k in range(26): yy = 60 + k * 35; b = np.maximum(b, .42 * line(y - yy - 13 * np.sin(x / 38 + k) - 8 * np.sin(x / 91 - k * 1.3), 1.3))
    a = np.maximum(a, ((np.minimum.reduce([x, y, W - x, Hh - y]) > 28) & (np.minimum.reduce([x, y, W - x, Hh - y]) < 40)) * 1.); edge = np.minimum.reduce([x, y, W - x, Hh - y]); a = np.maximum(a, (np.abs(edge - 62) < 16) * (.5 + .5 * np.sin((x + y) / 5)) * .9)
    img = base * (1 - b[..., None] * .8) + ink2 * b[..., None] * .8; wash = np.exp(-((x - W * .30) / 420) ** 2 - ((y - cy) / 330) ** 2)[..., None]; img = img * (1 - .45 * wash) + np.array([196, 132, 96.]) * .45 * wash; img = img * (1 - a[..., None]) + ink * a[..., None]
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); F = lambda s, bold=True: ImageFont.truetype("/usr/share/fonts/opentype/didot/GFSDidotBold.otf" if bold else "/usr/share/fonts/opentype/didot/GFSDidot.otf", s); c = tuple(ink.astype(int))
    for i in range(7):                                                    # engraved arcade as vignette
        x0 = 1310 + i * 54; d.rectangle((x0, 360, x0 + 34, 640), outline=c, width=4); d.arc((x0, 340, x0 + 34, 380), 180, 360, fill=c, width=4); [d.line((x0 + 4, q, x0 + 30, q), fill=c, width=1) for q in range(372, 636, 7)]
    d.line((1290, 650, 1710, 650), fill=c, width=8); d.line((1290, 326, 1710, 326), fill=c, width=8)
    d.text((150, 110), "LIRE", font=F(120), fill=c); d.text((150, 235), "DIECIMILA", font=F(150), fill=c); d.text((150, 700), "10000", font=F(190), fill=c); d.text((1560, 780), "10000", font=F(110), fill=c); d.text((880, 120), "PAGABILI A VISTA AL PORTATORE", font=F(38, False), fill=c); d.text((880, 860), "K 041974 R", font=F(52, False), fill=(150, 30, 24)); d.text((160, 440), "K 041974 R", font=F(52, False), fill=(150, 30, 24))
    arr = np.asarray(im).astype(float); n = np.random.default_rng(0).normal(0, 4, (Hh, W, 1)); fold = (np.exp(-((x - W / 2) / 5) ** 2) * 26 + np.exp(-((y - Hh / 2) / 4) ** 2) * 14)[..., None]; Image.fromarray(np.clip(arr + n - fold, 0, 255).astype(np.uint8)).save(f); return f

def paper(name, img, back="e9e0cc", rough=.75, gloss=0., bend=.0):
    g = G(name)
    if not g.fresh: return g.m
    uv = g.new("ShaderNodeUVMap", 0, {"uv_map": "UVMap"}); t = g.img(img, uv, nc=False, interp="Linear").outputs[0]; bf = g.new("ShaderNodeNewGeometry", None).outputs["Backfacing"]; p = g.new("ShaderNodeTexCoord", 2)
    c = g.mix(bf, t, srgb(back)); cr = g.noise(p, 9, 4, .6, .6); return g.done(g.bsdf(Base_Color=c, Roughness=rough, Coat_Weight=g.math("MULTIPLY", gloss, g.math("SUBTRACT", 1.0, bf)), Coat_Roughness=.12, Normal=g.bump(cr, .25, .0015)))

def sheet(name, w, h, mat, shape=None, n=33, m=17, uv=(0, 0, 1, 1), solid=0.):
    """Flat paper in XY facing +Z; shape(x, y)->z displaces it."""
    x, y = np.meshgrid(np.linspace(-w / 2, w / 2, n), np.linspace(-h / 2, h / 2, m), indexing="ij"); z = shape(x, y) if shape else 0 * x; o = Surf(np.stack([x, y, z], -1).reshape(-1, 3), [f[::-1] for f in grid_faces(n, m)][::1]).build(name, None, mat, 0)
    me = o.data; l = me.uv_layers.new(name="UVMap"); co = np.array([me.vertices[k.vertex_index].co for k in me.loops]); q = np.c_[uv[0] + (co[:, 0] / w + .5) * (uv[2] - uv[0]), uv[1] + (co[:, 1] / h + .5) * (uv[3] - uv[1])]; l.data.foreach_set("uv", q.astype(np.float32).ravel())
    if me.polygons[0].normal.z < 0: me.flip_normals()
    if solid: m_ = o.modifiers.new("s", "SOLIDIFY"); m_.thickness = solid
    return o

def banknote(name, seed=0, curl=.010):
    r = np.random.default_rng(seed); k = r.uniform(.6, 1.4, 3); W, Hh = .158, .0765
    return sheet(name, W, Hh, paper("LC.lira", banknote_texture(), "d8c39c", .82), lambda x, y: curl * k[0] * (x / W * 2) ** 2 + .0020 * k[1] * np.abs(x / W * 2) ** .8 * -1 + .0012 * np.sin(y * 90 * k[2] + x * 30), 49, 21)

PHOTO_W, PHOTO_H = .128, .092                                             # the whole print; deckled white border
CUT = .500                                                                  # Vittorio cut himself this fraction of the print
PRINT = "fotografia.png"                                                   # the second cut uses "fotografia_anello.png": the hand on the shoulder wears a ring
def photo(name, cropped=False, curl=.004):
    f = TEXTURES / PRINT; m = paper("LC.photo", f, "efe6d2", .42, .75)
    if cropped:
        w = PHOTO_W * CUT; o = sheet(name, w, PHOTO_H, m, lambda x, y: curl * ((x + w / 2) / w) ** 2 * .6 + .0008 * np.sin(y * 60), 25, 25, (0, 0, CUT, 1), .0003); me = o.data
        for v in me.vertices:                                             # scissors, not a guillotine
            if v.co.x > w / 2 - 1e-5: v.co.x += .0010 * math.sin(v.co.y * 70) + .0005 * math.sin(v.co.y * 190 + 1) - .0006
        o.pass_index = 3; return o                                         # 3: a photograph stays a photograph, the brush does not touch it
    o = sheet(name, PHOTO_W, PHOTO_H, m, lambda x, y: curl * (x / PHOTO_W * 2) ** 2 + .0010 * np.sin(y * 50 + x * 20), 33, 25, solid=.0003); o.pass_index = 3; return o

def signet(human, rig, S="R", k=1.):
    """Alberto's ring: old gold, a dark red stone, worn on the ring finger. It is the only thing the scissors forgot."""
    import grooming as gr; from mathutils import Matrix; nz = lambda v: np.asarray(v, float) / np.linalg.norm(v); a, b = rig.H[f"finger4-1.{S}"], rig.H[f"finger4-2.{S}"]; ax = nz(b - a); up = -rig.palm0[S]; up = nz(up - ax * (up @ ax)); sd = np.cross(up, ax); c = a * .42 + b * .58 + up * .0005; r = .0098 * k
    q = np.linspace(0, 2 * np.pi, 15); hoop = lathe("ring.hoop", [(r + .0013 * math.cos(u), .0021 * math.sin(u)) for u in q], mt.metal("RING.gold", "c99a3e", .22), 40); bez = rbox("ring.bezel", (0, r + .0016, 0), (.0118, .0040, .0100), .0014, mt.metal("RING.gold", "c99a3e", .22), 6, sub=0); stone = rbox("ring.stone", (0, r + .0036, 0), (.0092, .0022, .0076), .0009, mt.simple("RING.stone", "6e0d14", .10, coat=.8), 6, sub=0)
    o = group("ring", [hoop, bez, stone]); o.matrix_world = Matrix(np.vstack([np.c_[np.stack([sd, up, ax], 1), c], [0, 0, 0, 1]]).tolist()); bpy.context.view_layer.update(); gr.bone_parent(o, human.arm, f"finger4-1.{S}"); return o

# ------------------------------------------------------------------ the town band
def band_cap(h):
    """A peaked cap a size too large: navy cloth, gold braid, patent visor."""
    import grooming as gr; cl = mt.cloth("BAND.cap", "14182b", "0c0f1c", rough=.85, sheen=.4); gold = mt.metal("BAND.gold", "c79a3f", .30); pat = mt.simple("BAND.visor", "08080a", .10, coat=1.); z = float(h.eyec[2]); y = float(h.eyec[1]) + .092
    c = lathe("cap.c", [(.0915, .040), (.0925, .078), (.0960, .084), (.1230, .104), (.1240, .109), (.1100, .116), (.0002, .119)], cl, 40); b = lathe("cap.b", [(.0928, .052), (.0940, .053), (.0940, .068), (.0928, .069)], gold, 40); a = np.linspace(-1.15, 1.15, 25); rows = []
    for k in np.linspace(0, 1, 6): rows.append(np.stack([np.sin(a) * (.0925 + .012 * k), -np.cos(a) * (.0925 + .050 * k * np.cos(a * .9) ** .8), np.full(25, .046) - .030 * k * np.cos(a * .9)], 1))
    v = Surf(np.concatenate(rows), grid_faces(6, 25)).build("cap.v", None, pat, 1, .0022); o = group("cap", [c, b, v]); o.location = (0, y, z); o.rotation_euler = (math.radians(5), 0, 0); bpy.context.view_layer.update(); gr.bone_parent(o, h.arm, "head"); return o
DRUM_R, DRUM_W = .335, .30
def bass_drum(name="grancassa"):
    """Axis along X; the two heads look left and right of whoever carries it. The parish paid for the lettering."""
    skin = mt.simple("BAND.skin", "e9dfc6", .55); shell = mt.simple("BAND.shell", "7a1a16", .28, coat=.7); hoop = mt.simple("BAND.hoop", "d8bd84", .40, coat=.4); st = mt.metal("BAND.nickel", "c9c7c0", .22); R, W = DRUM_R, DRUM_W / 2
    q = [lathe(name + ".s", [(R, -W + .02), (R, W - .02)], shell, 72)] + [lathe(name + f".k{s}", [(.0002, s * (W - .004)), (R * .8, s * (W - .003)), (R - .004, s * (W - .006))][::s], skin, 72) for s in (1, -1)]
    for s in (1, -1): q.append(lathe(name + f".h{s}", [(R - .006, s * W), (R + .016, s * W), (R + .018, s * (W - .036)), (R - .002, s * (W - .036)), (R - .006, s * W)][::-s], hoop, 72))
    for i in range(10): a = i * math.pi / 5 + .3; q.append(tube(name + f".r{i}", [(math.cos(a) * (R + .024), math.sin(a) * (R + .024), z) for z in (-W + .012, W - .012)], .0042, st, 8))
    for s in (1, -1):
        for tx, sz, dy in (("SOCIET\u00c0", .074, .115), ("FILARMONICA", .083, -.005), ("1891", .066, -.135)):
            cu = bpy.data.curves.new(name + tx, "FONT"); cu.body = tx; cu.size = sz * 1.25; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.extrude = .0002; cu.materials.append(mt.simple("BAND.letter", "a5281d", .6)); cu.font = bpy.data.fonts.load("/usr/share/fonts/opentype/didot/GFSDidotBold.otf", check_existing=True); o = bpy.data.objects.new(name + tx, cu); bpy.context.scene.collection.objects.link(o); o.location = (0, dy, s * (W + .0002)); o.rotation_euler = (0, 0 if s > 0 else math.pi, 0); q.append(o)
    root = group(name, q); e = group(name + ".root", [root]); root.rotation_euler = (math.radians(90), 0, math.radians(90)); return e
def mallet(name="mazza"):
    """Origin in the fist, the felt at +Y."""
    w = mt.simple("BAND.stick", "6e4524", .45, coat=.4); f = mt.cloth("BAND.felt", "e6ddc8", "cfc4aa", rough=.95, sheen=.6); a = tube(name + ".w", [(0, y, 0) for y in np.linspace(-.07, .24, 6)], .0085, w, 14); u = np.linspace(0, math.pi, 13); b = lathe(name + ".f", [(max(.0003, .046 * math.sin(k)), -.040 * math.cos(k)) for k in u], f, 28); b.rotation_euler = (-math.pi / 2, 0, 0); b.location = (0, .262, 0); return group(name, [a, b])
def _bell(name, L, r0, r1, mat, k=6.):
    u = np.linspace(0, 1, 26); r = r0 + (r1 - r0) * (np.exp(k * (u - 1)) * .82 + .18 * u ** 3); p = [(float(a), float(L * b)) for a, b in zip(r, u)]; return lathe(name, p + [(r1 + .004, L + .001), (r1 - .003, L - .002)] + [(float(a) - .002, float(L * b)) for a, b in zip(r[::-1], u[::-1])], mat, 48)
def tuba(name="tuba"):
    """Carried on the chest, bell to the sky. Origin at the middle of the coils."""
    g = mt.metal("BAND.brass", "c9962f", .17); u = np.linspace(0, 2 * math.pi, 41); q = []
    for i, (a, b, x, r) in enumerate(((.115, .27, .0, .026), (.085, .215, .045, .018), (.070, .17, -.045, .014))): q.append(tube(name + f".c{i}", [(x + a * math.cos(k) * .25, a * math.sin(k) * .95, b * math.cos(k)) for k in u[:-1]], r, g, 14, closed=True))
    b = _bell(name + ".b", .52, .034, .205, g, 5.); b.location = (.02, -.075, .06); b.rotation_euler = (math.radians(6), math.radians(4), 0); q.append(b); q.append(tube(name + ".m", [(.02, .02, .20), (.01, .07, .25), (0, .135, .285), (0, .17, .300)], .0062, g, 10)); m = lathe(name + ".mp", [(.004, 0), (.015, .018), (.0165, .02), (.0140, .021)], g, 20); m.location = (0, .168, .299); m.rotation_euler = (math.radians(-80), 0, 0); q.append(m)
    for i in range(3): v = lathe(name + f".v{i}", [(.0002, -.07), (.014, -.07), (.014, .06), (.004, .062), (.004, .085), (.010, .086), (.010, .090), (.0002, .091)], g, 18); v.location = (.075, -.045 + .034 * i, .03); q.append(v)
    return group(name, q)
def trombone(name="trombone"):
    """Mouthpiece at the origin, slide along -Y."""
    g = mt.metal("BAND.brass", "c9962f", .17); n = mt.metal("BAND.nickel", "c9c7c0", .22); q = [tube(name + ".s1", [(0, 0, 0), (0, -.40, 0)], .0065, n, 12), tube(name + ".s2", [(0, -.18, 0), (0, -.74, 0), (0, -.775, -.012), (0, -.785, -.045), (0, -.775, -.078), (0, -.74, -.09), (0, -.18, -.09)], .0075, g, 12), tube(name + ".t", [(0, -.18, -.09), (0, .14, -.09), (.02, .195, -.075), (.05, .21, -.045), (.08, .195, -.015), (.095, .14, 0), (.095, .02, 0)], .0085, g, 12), tube(name + ".g", [(0, -.17, 0), (0, -.17, -.09)], .005, g, 8), tube(name + ".g2", [(0, -.24, 0), (0, -.24, -.09)], .005, n, 8)]
    b = _bell(name + ".b", .46, .0088, .108, g, 6.5); b.rotation_euler = (math.radians(90), 0, 0); b.location = (.095, .03, 0); q.append(b); m = lathe(name + ".mp", [(.005, .004), (.013, -.014), (.0145, -.016), (.012, -.0165)], n, 20); m.rotation_euler = (math.radians(90), 0, 0); q.append(m); return group(name, q)
def clarinet(name="clarinetto"):
    """Reed at the origin, bell along -Z."""
    w = mt.simple("BAND.ebony", "0d0b0b", .25, coat=.5); n = mt.metal("BAND.nickel", "c9c7c0", .22); q = [lathe(name + ".b", [(.0002, .0), (.0050, -.002), (.0125, -.075), (.0145, -.080), (.0145, -.145), (.0135, -.150), (.0140, -.500), (.0165, -.545), (.0310, -.640), (.0285, -.641)][::-1], w, 28)]
    for z in (-.082, -.148, -.335, -.520): q.append(lathe(name + f".r{z}", [(.0152, z - .004), (.0168, z), (.0152, z + .004)], n, 24))
    for i in range(9): q.append(tube(name + f".k{i}", [(.0165, -.004, -.19 - .036 * i), (.0165, -.004, -.21 - .036 * i)], .0030, n, 8))
    return group(name, q)

# ------------------------------------------------------------------ smoking
def cigarette(name, L=.083, lip=True, burn=0.):
    """Along +Y: filter at the origin, ember at +L."""
    pa = mt.simple("CIG.paper", "ece6d8", .8); fl = mt.simple("CIG.cork", "b77a3d", .75); g = G("CIG.ash")
    if g.fresh: p = g.new("ShaderNodeTexCoord", 3); n = g.noise(p, 700, 4, .7); g.done(g.bsdf(Base_Color=g.mix(n, srgb("4a4541"), srgb("a39d95")), Roughness=.95, Emission_Color=(1, .16, .02, 1), Emission_Strength=g.math("MULTIPLY", g.step(n, .45, .62), 6.0)))
    r = .0040; T = lambda nme, a, b, m: tube(nme, [(0, y, 0) for y in np.linspace(a, b, 6)], r, m, 28); o = [T(name + ".f", 0, .020, fl), T(name + ".p", .0201, L - .001, pa), tube(name + ".band", [(0, .0202, 0), (0, .0212, 0)], .00405, mt.metal("CIG.gold", "c9a04a", .3), 28)]
    e = tube(name + ".e", [(0, L - .0012, 0), (0, L + .0008, 0), (0, L + .0022, 0)], [.0040, .0038, .0026], g.m, 28); o.append(e); return group(name, o)

def match(name, lit=True):
    """Along +Z from the fingers; the head is at the origin."""
    w = mt.simple("MATCH.wood", "c99f63", .8); ch = mt.simple("MATCH.char", "120c09", .9); o = [rbox(name + ".s", (0, 0, -.022), (.0021, .0021, .040), .0004, w, 4, sub=0), rbox(name + ".c", (0, 0, -.004), (.0022, .0022, .010), .0004, ch, 4, sub=0)]
    h = lathe(name + ".h", [(.0002, -.0022), (.0014, -.0012), (.0017, .0004), (.0012, .002), (.0002, .0027)], ch, 16); o.append(h); return group(name, o)

def flame_mat():
    g = G("MATCH.flame")
    if not g.fresh: return g.m
    p = g.new("ShaderNodeTexCoord", 3); z = g.new("ShaderNodeSeparateXYZ", None, Vector=p).outputs[2]; k = g.math("DIVIDE", z, .026); lw = g.new("ShaderNodeLayerWeight", 1, Blend=.5)
    c = g.ramp(k, [(0.0, (.04, .10, .55)), (.16, (.9, .30, .05)), (.40, (1, .62, .22)), (.75, (1, .50, .12)), (1, (.95, .22, .03))]); st = g.math("MULTIPLY", g.ramp(k, [(0, (.10,)), (.25, (.55,)), (.5, (1,)), (.85, (.65,)), (1, (.05,))]), 34.0); a = g.math("MULTIPLY", g.math("SUBTRACT", 1.0, g.math("POWER", lw, 1.4)), g.ramp(k, [(0, (.25,)), (.3, (.8,)), (.9, (.75,)), (1, (.0,))]))
    return g.done(g.new("ShaderNodeMixShader", 0, i0=a, i1=g.new("ShaderNodeBsdfTransparent", 0), i2=g.new("ShaderNodeEmission", 0, Color=c, Strength=st)))

def flame(name):
    t = np.linspace(0, 1, 18); r = .0052 * np.sin(np.pi * np.clip(t, 0, 1) ** .62) ** .9 * (1 - .25 * t) + .0001; o = lathe(name, np.c_[r, t * .026 - .001], flame_mat(), 24); o.visible_shadow = False; return o

# ------------------------------------------------------------------ handbag
def handbag(name, inner_view=False, size=(.27, .105, .185)):
    """Structured black box bag. Opening at z = height, inside is lined in burgundy moire."""
    W, D, Hh = size; L = mt.leather("LC.bag", "0d0b0b", .34, 1.3, .7, coat=.5); I = mt.cloth("LC.baglin", "5a1a20", "3a0f14", rough=.42, sheen=.5, folds=.6, weave=700); GO = mt.metal("LC.brass", "c8a04e", .14); n = 72; a = np.linspace(0, 2 * np.pi, n, endpoint=False); f = lambda v, e: np.sign(v) * np.abs(v) ** e; x, y = f(np.cos(a), .30), f(np.sin(a), .42); o = []
    prof = [(0, .55, .55), (.0, .97, .94), (.006, 1.0, 1.0), (.3, 1.03, 1.10), (.6, 1.02, 1.06), (.92, 1.0, .92), (1.0, 1.0, .88)]; rows = [np.stack([x * W / 2 * kx, y * D / 2 * ky, np.full(n, z * Hh)], 1) for z, kx, ky in prof]; o.append(Surf(np.concatenate(rows), grid_faces(len(prof), n, close=True)).build(name + ".out", None, L, 1))
    rows = [np.stack([x * W / 2 * kx * .965, y * D / 2 * ky * .93, np.full(n, max(z * Hh, .004))], 1) for z, kx, ky in [(0, .01, .01)] + prof[1:]]; o.append(Surf(np.concatenate(rows), [q[::-1] for q in grid_faces(len(prof), n, close=True)]).build(name + ".in", None, I, 1))
    ring = np.stack([x * W / 2 * .985, y * D / 2 * .86, np.full(n, Hh)], 1); o.append(tube(name + ".frame", ring, .0042, GO, 12, True))
    for s_ in (1, -1): b = lathe(f"{name}.clasp{s_}", [(.0002, .009), (.005, .008), (.0072, .004), (.006, 0), (.003, -.003)], GO, 20); b.location = (s_ * .008, s_ * D * .40, Hh + .004); o.append(b)
    t = np.linspace(0, np.pi, 30); hd = np.stack([W * .33 * np.cos(t), np.full(30, D * .42), Hh + .115 * np.sin(t) ** .8], 1); h = tube(name + ".handle", hd, .0062, L, 12); o.append(h)
    return group(name, o)

# ------------------------------------------------------------------ coffin, cloth and paper
def coffin(name):
    """Walnut, tapered, with a carved lid, nickel handles and a spray of flowers."""
    from automobile import wood; WD = wood("LC.walnut"); NK = mt.metal("LC.nickel", "b9b3a4", .2); o = []; L = 2.02
    y = np.linspace(-L / 2, L / 2, 25); w = np.interp((y + L / 2) / L, [0, .30, 1], [.25, .335, .215]); secs = [(.0, .86), (.02, .90), (.30, 1.0), (.315, 1.06), (.335, 1.06), (.345, 1.0), (.42, .80), (.445, .60), (.456, .0)]
    for sg in (1, -1):
        P = np.concatenate([np.stack([sg * w * k, y * (1 + .015 * (k - 1)), np.full(25, z)], 1) for z, k in secs]); F = grid_faces(len(secs), 25); o.append(Surf(P, F if sg < 0 else [f[::-1] for f in F]).build(f"{name}.s{sg}", None, WD, 1))
    for e in (0, 24):
        P = np.array([[sg * w[e] * k, y[e] * (1 + .015 * (k - 1)), z] for z, k in secs for sg in (1, -1)]); F = [[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(len(secs) - 1)]; o.append(Surf(P, F if e else [f[::-1] for f in F]).build(f"{name}.e{e}", None, WD, 0))
    for sg in (1, -1):
        for yy in (-.62, 0, .62): ww = np.interp(yy, y, w); o.append(tube(f"{name}.h{sg}{yy}", [(sg * (ww + .01), yy - .09, .22), (sg * (ww + .05), yy - .075, .20), (sg * (ww + .05), yy + .075, .20), (sg * (ww + .01), yy + .09, .22)], .009, NK, 10))
    r = np.random.default_rng(3); pet = mt.simple("LC.petal", "efe6d6", .7); red = mt.simple("LC.petalr", "9b1a1c", .65); lf = mt.simple("LC.leafy", "26371a", .6)
    P, F, k = {0: [], 1: [], 2: []}, {0: [], 1: [], 2: []}, None                       # carnations: crumpled petal discs
    lid = lambda x, y_: np.interp(abs(x) / np.interp(y_, y, w), [0, .60, .80, 1.0], [.455, .445, .42, .345])
    for i in range(170):
        c = np.array([np.clip(r.normal(0, .085), -.2, .2), np.clip(r.normal(.05, .27), -.62, .68), 0.]); c[2] = lid(c[0], c[1]) + .015 + .13 * r.random() * np.exp(-(c[0] / .11) ** 2 - ((c[1] - .05) / .42) ** 2); m = 0 if r.random() < .72 else 1; q = np.linspace(0, 2 * np.pi, 26, endpoint=False); R0 = r.uniform(.026, .036); tl = r.normal(0, .25, 2)
        for l in range(7):                                                  # carnation: seven frilled skirts, the inner ones nearly upright
            rr, up, ph_ = R0 * (1 - .115 * l), .004 + .0042 * l, r.uniform(0, 6.28); rows = [np.stack([.12 * rr * np.cos(q), .12 * rr * np.sin(q), 0 * q + up], 1)]
            for k_, e_ in ((.55, .0), (.85, .5), (1., 1.)): f_ = 1 + e_ * (.10 * np.sin(5 * q + ph_) + .07 * np.sin(11 * q + 2 * ph_)); z_ = up + rr * (.10 + .13 * l) * k_ ** 2 + e_ * .0045 * np.sin(9 * q + ph_ * 3); rows.append(np.stack([rr * k_ * f_ * np.cos(q), rr * k_ * f_ * np.sin(q), z_], 1))
            V = np.concatenate(rows); V[:, 2] += V[:, 0] * tl[0] + V[:, 1] * tl[1]; b = len(P[m]); P[m] += (V + c).tolist(); F[m] += grid_faces(4, 26, b, close=True)
    for i in range(520):
        c = np.array([np.clip(r.normal(0, .11), -.22, .22), np.clip(r.normal(.05, .31), -.7, .76), 0.]); c[2] = lid(c[0], c[1]) + .004 + .08 * r.random() * np.exp(-(c[0] / .10) ** 2 - ((c[1] - .05) / .4) ** 2); d = np.array([r.normal(), r.normal(), .35]); d /= np.linalg.norm(d); s = np.cross(d, [0, 0, 1.]) * .010; b = len(P[2]); P[2] += [(c - s * .3).tolist(), (c + d * .05 - s).tolist(), (c + d * .11).tolist(), (c + d * .05 + s).tolist()]; F[2].append([b, b + 1, b + 2, b + 3])
    for m, mat in ((0, pet), (1, red), (2, lf)): o.append(Surf(np.array(P[m]), F[m]).build(f"{name}.fl{m}", None, mat, 0))
    return group(name, o)

def handkerchief(name, seed=0, open_=1.0):
    """White cotton gathered in a fist, corners falling."""
    n = 60; u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n), indexing="ij"); r = np.maximum(np.abs(u), np.abs(v)); a = np.arctan2(v, u); q = r * .15 * open_
    rad = .012 + .060 * ss(.15, 1, r) * (1 + .35 * np.cos(4 * a)) * open_; ruf = .010 * np.sin(9 * a + 2) * ss(.2, .9, r) + .006 * np.sin(17 * a) * ss(.4, 1, r); z = .018 - .125 * r ** 1.25 * (1 + .18 * np.cos(4 * a + .6)); P = np.stack([(rad + ruf) * np.cos(a), (rad + ruf) * np.sin(a) * .8, z], -1).reshape(-1, 3)
    return Surf(P, grid_faces(n, n)).build(name, None, mt.cloth("LC.cotton", "efece4", "dcd8cd", rough=.85, sheen=.3, folds=.4, weave=1300), 1, .0006)

def newspaper_texture():
    """An invented daily of September 1974."""
    f = TEXTURES / "giornale.png"
    if f.exists(): return f
    from PIL import Image, ImageDraw, ImageFont; W, Hh = 1160, 840; im = Image.new("RGB", (W, Hh), (222, 213, 190)); d = ImageDraw.Draw(im); F = lambda s, b=True: ImageFont.truetype("/usr/share/fonts/truetype/fonts-oldstandard/OldStandard-%s.ttf" % ("Bold" if b else "Regular"), s); r = np.random.default_rng(4); ink = (38, 34, 32)
    for x0, head, sub in ((20, "IL CORRIERE DI MAREMMA", "L'AUSTERITY NON FINISCE CON L'ESTATE"), (600, "CRONACA E NECROLOGI", "CORDOGLIO PER VITTORIO, AMICO DI TUTTI")):
        d.text((x0, 14), head, font=F(40), fill=ink); d.line((x0, 66, x0 + 530, 66), fill=ink, width=3); d.text((x0, 72), "settembre 1974  -  lire 150", font=F(16, False), fill=ink); d.text((x0, 98), sub, font=F(24), fill=ink)
        for c in range(4):
            for y in range(140, 810, 9):
                if (y // 9) % 23 < 21: d.line((x0 + c * 134, y, x0 + c * 134 + int(r.uniform(96, 122)), y), fill=(92, 86, 78), width=4)
        d.rectangle((x0 + 134, 260, x0 + 134 * 3 - 14, 470), fill=(120, 112, 100)); d.ellipse((x0 + 220, 300, x0 + 290, 390), fill=(70, 64, 58))
    im.save(f); return f

def newspaper(name, pts, nx, ny):
    o = Surf(pts, [f[::-1] for f in grid_faces(nx, ny)]).build(name, None, paper("LC.news", newspaper_texture(), "d8ceb4", .9), 1); me = o.data; l = me.uv_layers.new(name="UVMap"); q = [(me.loops[i].vertex_index // ny / (nx - 1), me.loops[i].vertex_index % ny / (ny - 1)) for i in range(len(me.loops))]; l.data.foreach_set("uv", np.array(q, np.float32).ravel()); return o

def bier(name, L=2.12, W=.62, top=.62):
    """Low funeral trolley hidden by a pleated black velvet pall with a gold cord."""
    n = 260; a = np.linspace(0, 2 * np.pi, n, endpoint=False); f = lambda v, e: np.sign(v) * np.abs(v) ** e; x, y = f(np.cos(a), .16), f(np.sin(a), .16); per = np.cumsum(np.hypot(np.diff(x, append=x[0]) * L / 2, np.diff(y, append=y[0]) * W / 2)); rows = []
    for z, o, p in ((top, -.30, 0), (top, -.02, 0), (top - .006, .0, 0), (top - .05, .006, .002), (.38, .020, .010), (.18, .034, .018), (.02, .046, .024)): w = p * np.sin(per * 2 * np.pi / .105 + .6 * np.sin(per * 7)); rows.append(np.stack([y * (W / 2 + o) + np.sign(y) * np.abs(y) ** 8 * w, x * (L / 2 + o) + np.sign(x) * np.abs(x) ** 8 * w, np.full(n, z)], 1))
    V = mt.cloth("LC.velvet", "0b090a", "151113", rough=.85, sheen=.9, folds=.5); G_ = mt.simple("LC.goldcord", "a67c33", .45, .6); P = Surf(np.concatenate(rows), [q[::-1] for q in grid_faces(7, n, close=True)] + [list(range(n))]).build(name + ".pall", None, V, 0); c = rows[3] + [0, 0, -.004]; t = tube(name + ".cord", (c - [0, 0, 0]) * [1.012, 1.006, 1], .007, G_, 8, True); return group(name, [P, t])
