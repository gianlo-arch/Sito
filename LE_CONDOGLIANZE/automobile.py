"""A 1970s Italian flagship saloon in petrol green, inspired by the Fiat 130.

Local axes: forward = -Y, driver (left-hand drive) at +X, ground z = 0.
Every panel hangs from one empty so the car can be parked anywhere.
"""
import numpy as np, bpy, math
import materials as mt
from materials import G, srgb
from surfaces import Surf, grid_faces
from wardrobe import lathe
from grooming import smoothstep as ss, unit

DRIVER, PASS = np.array([.385, .10, .50]), np.array([-.385, .10, .50])      # hip points (above the cushion)

def paint(name="CAR.petrol", colour="0f3f42"):
    g = G(name)
    if not g.fresh: return g.m
    p = g.new("ShaderNodeTexCoord", 3); lw = g.new("ShaderNodeLayerWeight", 1, Blend=.35); z = g.new("ShaderNodeSeparateXYZ", None, Vector=p).outputs[2]
    c = g.mix(g.math("MULTIPLY", lw, .55), srgb(colour), srgb("062023")); dust = g.math("MULTIPLY", g.step(z, .75, .25), g.noise(p, 5, 5, .65)); c = g.mix(g.math("MULTIPLY", dust, .55), c, srgb("a08f70"))
    return g.done(g.bsdf(Base_Color=c, Roughness=g.math("MULTIPLY_ADD", dust, .4, .30), Metallic=.15, Coat_Weight=.9, Coat_Roughness=g.math("MULTIPLY_ADD", dust, .5, .05)))

def wood(name="CAR.wood"):
    g = G(name)
    if not g.fresh: return g.m
    p = g.new("ShaderNodeTexCoord", 3); w = g.new("ShaderNodeTexWave", 1, {"bands_direction": "Z"}, Vector=p, Scale=9.0, Distortion=7.0, Detail=4.0, Detail_Scale=1.6); f = g.noise(g.scale(p, (6, 60, 160)), 1., 4, .6)
    c = g.mix(w, srgb("3a1d0d"), srgb("7b4521")); c = g.mix(g.math("MULTIPLY", f, .45), c, srgb("24110a")); return g.done(g.bsdf(Base_Color=c, Roughness=.32, Coat_Weight=.9, Coat_Roughness=.06))

def glass(name="CAR.glass", tint="dfe9e2", refl=1.0):
    g = G(name)
    if not g.fresh: return g.m
    fr = g.math("MULTIPLY_ADD", g.math("POWER", g.new("ShaderNodeLayerWeight", 1, Blend=.5), 4.6), .94, .05); a = g.new("ShaderNodeBsdfTransparent", 0, Color=srgb(tint)); b = g.new("ShaderNodeBsdfAnisotropic", 0, Roughness=.02); m = g.new("ShaderNodeMixShader", 0, i0=g.math("MULTIPLY", fr, refl), i1=a, i2=b); return g.done(m)

def rbox(name, c, size, r, mat, n=10, disp=None, rot=None, sub=1):
    """Rounded box with an even grid, optional displacement along the normal (u,v,face id)."""
    h = np.array(size, float) / 2; t = np.linspace(-1, 1, n); P, F, Nn, U = [], [], [], []
    for ax in range(3):
        for sg in (-1, 1):
            a, b = np.meshgrid(t, t, indexing="ij"); q = np.zeros((n, n, 3)); q[..., ax] = sg; q[..., (ax + 1) % 3] = a; q[..., (ax + 2) % 3] = b; o = sum(len(x) for x in P); q = q.reshape(-1, 3) * h
            inner = np.clip(q, -(h - r), h - r); d = q - inner; nn = unit(d + 1e-9); P.append(inner + nn * r); Nn.append(nn); f = grid_faces(n, n, o); F += f if sg < 0 else [k[::-1] for k in f]; U.append(np.c_[np.full(n * n, ax * 2 + (sg > 0)), q])
    P, Nn, U = map(np.concatenate, (P, Nn, U)); 
    if disp is not None: P = P + Nn * disp(P, U[:, 0])[:, None]
    if rot is not None: P = P @ np.asarray(rot).T
    S = Surf(P + np.array(c), [f[::-1] for f in F]); o = S.build(name, None, mat, 0)
    import bmesh; bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    if sub: m = o.modifiers.new("Sub", "SUBSURF"); m.levels = m.render_levels = sub
    return o

def tube(name, path, r, mat, k=12, closed=False, sub=0):
    P = np.array(path, float); n = len(P); T = unit(np.gradient(P, axis=0) if not closed else np.roll(P, -1, 0) - np.roll(P, 1, 0)); up = np.array([0, 0, 1.]) if abs(T[:, 2]).max() < .95 else np.array([0, 1., 0])
    A = unit(np.cross(T, up)); B = np.cross(T, A); a = np.linspace(0, 2 * np.pi, k, endpoint=False); rr = np.broadcast_to(r, n)
    V = (P[:, None] + rr[:, None, None] * (A[:, None] * np.cos(a)[None, :, None] + B[:, None] * np.sin(a)[None, :, None])).reshape(-1, 3); F = grid_faces(n, k, close=True)
    if closed: F += [[(n - 1) * k + j, (n - 1) * k + (j + 1) % k, (j + 1) % k, j] for j in range(k)]
    else: F += [list(range(k))[::-1], list(range((n - 1) * k, n * k))]
    return Surf(V, F).build(name, None, mat, sub)

def build(name="CAR", interior=True, exterior=True, glazing=True, wild=False):
    """wild=True removes the passenger-side windscreen pillar, as a crew would do to place the lens."""
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root); before = set(bpy.data.objects)
    PT, CH = paint(), mt.metal("CAR.chrome", "d9dadb", .06, dirt=.10); RB = mt.simple("CAR.rubber", "0e0e0e", .75); BK = mt.simple("CAR.black", "101010", .6); tan = mt.leather("CAR.tan", "9a5c2e", .46, .8, .9, coat=.15); tanv = mt.leather("CAR.tanv", "8a5128", .55, 1.1, .3, coat=.05); HL = mt.cloth("CAR.head", "cdbf9f", rough=.95, sheen=.1, folds=.05); WD = wood()
    # ---------------- lower body: lofted half sections, wheel arches clipped by a scalar field
    ys = np.r_[np.linspace(-2.37, -2.2, 6), np.linspace(-2.1, 2.1, 64), np.linspace(2.2, 2.37, 6)]; sec = np.array([(0, .215), (.70, .215), (.815, .235), (.858, .30), (.893, .45), (.900, .585), (.893, .60), (.897, .62), (.888, .76), (.862, .868), (.815, .915), (.72, .932), (.40, .948), (0, .955)])
    end = lambda y: 1 - .10 * ss(2.12, 2.37, abs(y)) ** 1.6; P = []
    for y in ys:
        s = sec.copy(); e = end(y); s[:, 0] *= e; top = np.interp(y, [-2.37, -2.2, -.85, 1.6, 2.2, 2.37], [-.075, -.045, 0, .0, -.012, -.045]); up = ss(.6, .9, s[:, 1]); s[:, 1] += top * up; s[:, 1] += (.30 - s[:, 1]) * .35 * ss(2.2, 2.37, abs(y)) * (s[:, 1] < .3)
        P.append(np.stack([s[:, 0], np.full(len(s), y), s[:, 1]], 1))
    P = np.concatenate(P); m = len(sec); half = Surf(P, grid_faces(len(ys), m)); arch = lambda Q: np.minimum(*[np.hypot(Q[:, 1] - y0, Q[:, 2] - .315) - .352 for y0 in (-1.40, 1.32)])
    if exterior:
        cock = lambda Q: np.where((Q[:, 2] > .90) & (Q[:, 1] > -.80) & (Q[:, 1] < 1.52) & (np.abs(Q[:, 0]) < .80), -1., 1.)
        h2 = Surf(half.P, half.F).clip(arch(half.P)); c = h2.P; keep = [f for f in h2.F if not (c[f].mean(0)[2] > .905 and -.80 < c[f].mean(0)[1] < 1.52 and abs(c[f].mean(0)[0]) < .80)]; h2.F = keep
        for sg in (1, -1): Surf(h2.P * [sg, 1, 1], h2.F if sg > 0 else [f[::-1] for f in h2.F]).build(f"{name}.side{sg}", None, PT, 1)
        for y, s_ in ((-2.37, -1), (2.37, 1)): rbox(f"{name}.end{s_}", (0, y - s_ * .045, .572), (1.615, .13, .60), .055, PT, 10)
        rbox(f"{name}.mouth", (0, -2.385, .66), (1.66, .035, .235), .016, BK, 6)
        for k in range(46): rbox(f"{name}.gr{k}", ((k - 22.5) * .0205, -2.405, .66), (.006, .02, .19), .0025, CH, 3, sub=0)            # vertical-bar grille
        for z in (.565, .757): rbox(f"{name}.grf{z}", (0, -2.408, z), (1.0, .03, .014), .005, CH, 4)
        for sg in (1, -1):
            hl = mt.simple("CAR.lens", "d6dde0", .05, coat=1, metallic=.6); rbox(f"{name}.hl{sg}", (sg * .665, -2.40, .665), (.30, .035, .165), .02, hl, 6); rbox(f"{name}.hr{sg}", (sg * .665, -2.395, .665), (.325, .03, .19), .02, CH, 6)
            rbox(f"{name}.ind{sg}", (sg * .70, -2.405, .515), (.22, .03, .05), .012, mt.simple("CAR.amber", "c2641a", .15, coat=1), 5); rbox(f"{name}.tl{sg}", (sg * .64, 2.395, .70), (.40, .035, .16), .015, mt.simple("CAR.red", "7e100c", .12, coat=1), 6)
            for y0, y1, z in ((-2.34, 2.34, .603),): tube(f"{name}.trim{sg}", [(sg * .904 * end(y), y, z) for y in np.linspace(y0, y1, 40)], .008, CH, 8)
            for y in (-.86, .27, 1.30): rbox(f"{name}.seam{sg}{y}", (sg * .893, y, .60), (.012, .005, .56), .002, BK, 3, sub=0)
            for y in (.12, 1.16): rbox(f"{name}.handle{sg}{y}", (sg * .904, y, .765), (.025, .13, .022), .008, CH, 5)
            tube(f"{name}.gut{sg}", [(sg * (np.interp(t, [0, .3, .75, 1], [.785, .640, .640, .77]) * .985 + .004), np.interp(t, [0, .3, .75, 1], [-.775, -.090, .945, 1.46]), np.interp(t, [0, .3, .75, 1], [.93, 1.393, 1.393, .95])) for t in np.linspace(.42 if wild and sg < 0 else 0, 1, 60)], .007, CH, 8)
            if not (wild and sg < 0): rbox(f"{name}.wm{sg}", (sg * .955, -.52, 1.00), (.15, .05, .095), .02, CH, 6)
        for y, s_ in ((-2.47, -1), (2.47, 1)):
            t = np.linspace(-1, 1, 30); yy = y - s_ * .16 * np.abs(t) ** 7 - s_ * .02 * t * t; 
            for dz, r in ((.455, .034), (.415, .03), (.375, .022)): tube(f"{name}.bump{s_}{dz}", np.stack([t * .90, yy, np.full(30, dz)], 1), r, CH, 12)
            tube(f"{name}.br{s_}", np.stack([t * .90, yy + s_ * .032, np.full(30, .435)], 1), .013, RB, 8)
        rbox(f"{name}.plate", (0, 2.44, .55), (.50, .012, .11), .004, mt.simple("CAR.plate", "14130f", .5), 4); rbox(f"{name}.platef", (0, -2.52, .425), (.33, .010, .075), .003, mt.simple("CAR.plate", "14130f", .5), 4)
        for y in (-1.40, 1.32):
            for sg in (1, -1):
                a = lathe(f"{name}.tyre{y}{sg}", [(.20, -.09), (.29, -.098), (.312, -.075), (.318, 0), (.312, .075), (.29, .098), (.20, .09)], RB, 40); b = lathe(f"{name}.hub{y}{sg}", [(.001, .070), (.045, .072), (.055, .052), (.12, .058), (.16, .078), (.185, .066), (.200, .095), (.208, .088)], CH, 40)
                for o in (a, b): o.rotation_euler = (0, math.radians(90 * sg), 0); o.location = (sg * .775, y, .318)
        rbox(f"{name}.under", (0, 0, .30), (1.5, 4.3, .18), .03, BK, 5)
    # ---------------- greenhouse: one lofted shell split into pillars and glass
    nl, nr = 48, 420; Ls = []; a = np.linspace(0, 2 * np.pi, nr, endpoint=False)
    for t in np.linspace(0, 1, nl):
        hx = np.interp(t, [0, 1], [.785, .635]); y0, y1 = np.interp(t, [0, 1], [-.80, -.10]), np.interp(t, [0, 1], [1.52, .96]); e = .22; cx, sx = np.cos(a), np.sin(a); f = lambda v: np.sign(v) * np.abs(v) ** e
        x, y = f(cx), f(sx); z = .915 + t * .485; bow = .02 * np.sin(np.pi * t); Ls.append(np.stack([x * (hx + bow), (y0 + y1) / 2 + y * ((y1 - y0) / 2 + bow * .5) - .035 * (1 - x ** 2) * (y < 0) , z + 0 * x], 1))
    V = np.concatenate(Ls); GH = Surf(V, grid_faces(nl, nr, close=True))
    def win(Q):                                                            # > 0 inside a pane
        t = (Q[:, 2] - .915) / .485; hx = .785 - .15 * t; y0, y1 = -.80 + .70 * t, 1.52 - .56 * t; side = hx - np.abs(Q[:, 0]) < .045; fr = Q[:, 1] < y0 + .10; v = np.minimum(t - .035, .925 - t)
        s1 = np.minimum(Q[:, 1] - (y0 + .085), .30 - Q[:, 1]); s2 = np.minimum(Q[:, 1] - .375, (y1 - .115) - Q[:, 1]); sd = np.maximum(s1, s2); fb = hx - .075 - np.abs(Q[:, 0]); return np.where(side & ~fr & (Q[:, 1] < y1 - .06), np.minimum(sd, v), np.minimum(fb, v)) 
    w = win(GH.P); fr = Surf(GH.P, GH.F).clip(-w)
    if wild: fr = fr.clip(lambda Q: np.maximum(np.maximum(Q[:, 0] + .50, Q[:, 1] - .10), Q[:, 2] - 1.375))
    o = fr.build(f"{name}.pillars", None, PT, 0, .022); o.modifiers["Solid"].offset = -1; Surf(fr.P, fr.F).offset(-.026 if False else .0).P
    lin = Surf(fr.P + np.where(True, 1, 1) * 0, fr.F); N = lin.N; ctr = np.array([0, .4, 1.1]); sgn = np.sign(((lin.P - ctr) * N).sum(1, keepdims=True)); Surf(lin.P - N * sgn * .026, fr.F).build(f"{name}.lining", None, HL, 0)
    if glazing: Surf(GH.P, GH.F).clip(w).build(f"{name}.glass", None, glass(), 0)
    n = 22; u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n), indexing="ij"); d = (1 - np.abs(u) ** 6) * (1 - np.abs(v) ** 6); R = np.stack([u * .640, .43 + v * .535, 1.400 + .028 * d], -1).reshape(-1, 3); Surf(R, [f[::-1] for f in grid_faces(n, n)]).build(f"{name}.roof", None, PT, 1); Surf(R - [0, 0, .024], grid_faces(n, n)).build(f"{name}.headliner", None, HL, 1)
    if interior:
        ribs = lambda P, f: np.where((f == 5) & (np.abs(P[:, 0]) < .19), .010 * np.abs(np.sin(np.pi * P[:, 0] / .054)) ** .6, 0) + .012 * (1 - np.clip(np.abs(P[:, 0]) / .25, 0, 1) ** 4)
        ribb = lambda P, f: np.where((f == 2) & (np.abs(P[:, 0]) < .19), .010 * np.abs(np.sin(np.pi * P[:, 0] / .054)) ** .6, 0) + .012 * (1 - np.clip(np.abs(P[:, 0]) / .25, 0, 1) ** 4); tilt = math.radians(16); Rb = np.array([[1, 0, 0], [0, math.cos(tilt), math.sin(tilt)], [0, -math.sin(tilt), math.cos(tilt)]])
        for x in (.385, -.385):
            rbox(f"{name}.cush{x}", (x, -.10, .345), (.56, .58, .20), .07, tan, 34, ribs); rbox(f"{name}.back{x}", (x, .335, .70), (.55, .17, .66), .07, tan, 34, ribb, Rb); rbox(f"{name}.rest{x}", (x, .465, 1.105), (.25, .10, .15), .045, tan, 12, None, Rb)
            for dx in (-.06, .06): tube(f"{name}.rp{x}{dx}", [(x + dx, .42, .98), (x + dx, .455, 1.06)], .006, CH, 8)
        rbox(f"{name}.rcush", (0, .98, .36), (1.40, .50, .20), .07, tan, 20); rbox(f"{name}.rback", (0, 1.30, .72), (1.40, .18, .60), .07, tan, 20, None, Rb); rbox(f"{name}.shelf", (0, 1.46, .925), (1.45, .25, .03), .01, tanv, 5); rbox(f"{name}.floor", (0, .2, .235), (1.55, 2.2, .03), .01, mt.cloth("CAR.carpet", "4a2d1a", rough=.95), 5)
        rbox(f"{name}.tunnel", (0, -.15, .30), (.20, 1.3, .16), .05, tanv, 10); rbox(f"{name}.arm", (0, .16, .47), (.17, .36, .10), .04, tan, 12)
        for sg in (1, -1):                                                 # door cards, armrests, crank handles
            rbox(f"{name}.card{sg}", (sg * .765, .25, .62), (.05, 2.1, .58), .02, tanv, 14); rbox(f"{name}.cardw{sg}", (sg * .735, .25, .845), (.02, 2.05, .055), .008, WD, 8); rbox(f"{name}.darm{sg}", (sg * .715, -.12, .635), (.07, .46, .055), .024, tan, 10); rbox(f"{name}.sill{sg}", (sg * .765, .25, .918), (.06, 2.1, .022), .01, BK, 8); tube(f"{name}.crank{sg}", [(sg * .73, -.42, .56), (sg * .70, -.42, .56), (sg * .695, -.42, .56), (sg * .695, -.33, .54)], .008, CH, 8)
        # dashboard: padded top, full-width walnut, square binnacle, mechanical ashtray
        rbox(f"{name}.dasht", (0, -.70, .875), (1.50, .34, .085), .035, mt.leather("CAR.dash", "2a1a12", .6, 1.2, .4, coat=0), 16); rbox(f"{name}.dashw", (0, -.555, .775), (1.48, .03, .115), .008, WD, 12); rbox(f"{name}.dashb", (0, -.60, .67), (1.48, .12, .13), .03, tanv, 12); rbox(f"{name}.dstr", (0, -.538, .717), (1.48, .008, .008), .002, CH, 4, sub=0); rbox(f"{name}.dstr2", (0, -.538, .834), (1.48, .008, .006), .002, CH, 4, sub=0)
        rbox(f"{name}.binn", (.385, -.60, .880), (.42, .20, .15), .03, mt.leather("CAR.dash", "2a1a12"), 10); dial = mt.simple("CAR.dial", "0a0a0a", .25, coat=.8); wh = mt.simple("CAR.mark", "e8e0c8", .5)
        for dx in (-.10, .10):
            o = lathe(f"{name}.dial{dx}", [(.001, .004), (.055, .004), (.058, .008), (.063, .008), (.063, 0)], dial, 32); o.rotation_euler = (math.radians(-90), 0, 0); o.location = (.385 + dx, -.502, .885)
            for k in range(13): q = math.radians(-120 + k * 20); rbox(f"{name}.mk{dx}{k}", (.385 + dx + .046 * math.sin(q), -.494, .885 + .046 * math.cos(q)), (.002, .001, .008), .0004, wh, 2, None, np.array([[math.cos(q), 0, math.sin(q)], [0, 1, 0], [-math.sin(q), 0, math.cos(q)]]), 0)
            rbox(f"{name}.needle{dx}", (.385 + dx - .012, -.492, .875), (.030, .001, .0022), .0005, mt.simple("CAR.needle", "c23a12", .4), 2, sub=0)
        rbox(f"{name}.radio", (0, -.545, .672), (.19, .02, .055), .005, CH, 5); rbox(f"{name}.radiod", (0, -.533, .678), (.12, .004, .020), .001, dial, 4)
        for dx in (-.078, .078): o = lathe(f"{name}.knob{dx}", [(.001, .016), (.010, .015), (.012, 0)], CH, 20); o.rotation_euler = (math.radians(-90), 0, 0); o.location = (dx, -.535, .670)
        rbox(f"{name}.ash", (0, -.50, .60), (.11, .075, .012), .004, CH, 6); rbox(f"{name}.ashl", (0, -.465, .615), (.114, .006, .035), .002, CH, 5)
        # steering wheel
        c = np.array([.385, -.335, .80]); tl = math.radians(28); ax1, ax2 = np.array([1, 0, 0]), np.array([0, -math.sin(tl), math.cos(tl)]); q = np.linspace(0, 2 * np.pi, 64, endpoint=False); ring = c + .195 * (np.cos(q)[:, None] * ax1 + np.sin(q)[:, None] * ax2); tube(f"{name}.wheel", ring, .0125, mt.simple("CAR.wheel", "17100c", .35, coat=.4), 12, True); nrm = np.cross(ax1, ax2)
        tube(f"{name}.horn", c + .110 * (np.cos(q)[:, None] * ax1 + np.sin(q)[:, None] * ax2) + nrm * -.012, .0035, CH, 8, True)
        for g_ in (200, 340): d = math.cos(math.radians(g_)) * ax1 + math.sin(math.radians(g_)) * ax2; tube(f"{name}.spoke{g_}", [c + d * .03, c + d * .19], .010, CH, 8)
        o = lathe(f"{name}.hubw", [(.001, .02), (.035, .018), (.045, 0), (.03, -.05)], BK, 24); o.rotation_euler = (math.radians(90 - 28) - math.pi / 2 * 0, 0, 0); o.location = c; tube(f"{name}.col", [c, c - np.array([0, .30 * math.cos(tl), .30 * math.sin(tl)]) * [1, 1, 1]], .025, BK, 12)
        for sg in (1, -1): rbox(f"{name}.visor{sg}", (sg * .33, -.125, 1.363), (.42, .14, .018), .008, HL, 8)
    for o in set(bpy.data.objects) - before:
        if o.parent is None and o is not root: o.parent = root
    # rear-view mirror on its own empty: the reflecting face looks along local -Z ... aimed by cinematography
    return root

def mirror(name="CAR.mirror", w=.115, h=.032):                 # its face looks along local +Z
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root); CH = mt.metal("CAR.chrome", "d9dadb", .06)
    n = 56; a = np.linspace(0, 2 * np.pi, n, endpoint=False); f = lambda v, e: np.sign(v) * np.abs(v) ** e; x, y = f(np.cos(a), .32) , f(np.sin(a), .5); g = G("CAR.silver"); m = g.m if not g.fresh else g.done(g.bsdf(Base_Color=(.86, .88, .87, 1), Metallic=1., Roughness=.004))
    P = np.concatenate([np.stack([x * w * k, y * h * k, 0 * x], 1) for k in np.linspace(.001, 1, 5)]); A = Surf(P, grid_faces(5, n, close=True)).build(name + ".face", None, m, 0)
    rows = [np.stack([x * (w + o), y * (h + o), np.full(n, z)], 1) for o, z in ((0, .0005), (.0035, .003), (.0055, -.002), (.004, -.016), (-.02, -.024))]; Bk = Surf(np.concatenate(rows), grid_faces(5, n, close=True)).build(name + ".rim", None, CH, 1)
    for o in (A, Bk): o.parent = root
    return root
