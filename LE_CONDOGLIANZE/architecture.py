"""The cemetery: a rationalist complex in travertine and ochre concrete, 1935-1965.

World axes in metres. The piazza is the plane z = 0. The great colonnade wall runs
along X at y = +34; the forecourt with the car lies to the south (negative y).
"""
import numpy as np, bpy, bmesh, math
import materials as mt
from materials import G, srgb

def travertine(name="LC.travertine", tint="d8c7a8", dark="9d8462", scale=1.0, vein=1.0, slab=(1.2, .6), wear=1.0, floor=False):
    """Bedded limestone: long veins, open pores, slab joints, lime wash and rain stains."""
    g = G(name)
    if not g.fresh: return g.m
    geo = g.new("ShaderNodeNewGeometry", None); p = geo.outputs["Position"]; s = g.new("ShaderNodeSeparateXYZ", None, Vector=p); n = g.new("ShaderNodeSeparateXYZ", None, Vector=geo.outputs["True Normal"])
    x, y, z = s.outputs; vert = g.math("LESS_THAN", g.math("ABSOLUTE", n.outputs[2]), .5); facex = g.math("GREATER_THAN", g.math("ABSOLUTE", n.outputs[0]), .5)
    u = g.new("ShaderNodeMix", 0, i0=facex, i2=x, i3=y); v = g.new("ShaderNodeMix", 0, i0=vert, i2=y, i3=z)          # planar projection per face
    U = g.math("DIVIDE", u, slab[0]); V = g.math("DIVIDE", v, slab[1]); row = g.math("FLOOR", V); U = g.math("ADD", U, g.math("MULTIPLY", g.math("MODULO", row, 2.0), .5 if not floor else 0.0)); col = g.math("FLOOR", U)
    fu, fv = g.math("FRACT", U), g.math("FRACT", V); e = lambda f, L: g.math("MULTIPLY", g.math("MINIMUM", f, g.math("SUBTRACT", 1.0, f)), L)
    joint = g.math("MINIMUM", e(fu, slab[0]), e(fv, slab[1])); jm = g.step(joint, .0065, .0015)
    rnd = g.new("ShaderNodeTexWhiteNoise", None, {"noise_dimensions": "2D"}, Vector=g.new("ShaderNodeCombineXYZ", 0, X=col, Y=row)); r = rnd.outputs[0]
    q = g.new("ShaderNodeCombineXYZ", 0, X=g.math("ADD", u, g.math("MULTIPLY", r, 37.0)), Y=g.math("ADD", v, g.math("MULTIPLY", r, 11.0)), Z=g.math("MULTIPLY", r, 5.0))
    bed = g.noise(g.scale(q, (.55 * scale, 9.0 * scale, 1)), 1.0, 5, .62, .35); fine = g.noise(g.scale(q, (3 * scale, 60 * scale, 1)), 1.0, 4, .6, .2)
    pore = g.step(g.noise(g.scale(q, (22, 120, 1)), 1.0, 3, .55, .3), .66, .74); cloud = g.noise(p, .35, 4, .6)
    c = g.mix(g.math("MULTIPLY", g.step(bed, .35, .72), .62 * vein), srgb(tint), srgb(dark)); c = g.mix(g.math("MULTIPLY", fine, .22 * vein), c, srgb("f0e6d0"))
    c = g.mix(g.math("MULTIPLY", g.math("SUBTRACT", r, .5), .9), c, tuple(min(1, k * 1.25) for k in srgb(tint)[:3]) + (1,)); c = g.mix(g.math("MULTIPLY", g.math("LESS_THAN", r, .22), .24), c, srgb(dark))
    c = g.mix(g.math("MULTIPLY", pore, .55), c, srgb("6b5638")); c = g.mix(g.math("MULTIPLY", g.step(cloud, .42, .75), .28 * wear), c, srgb("a99a80"))
    streak = g.noise(g.new("ShaderNodeCombineXYZ", 0, X=g.math("MULTIPLY", u, 2.6), Y=g.math("MULTIPLY", z, .16), Z=0.0), 1.0, 4, .65); c = g.mix(g.math("MULTIPLY", g.math("MULTIPLY", g.step(streak, .56, .78), vert), .38 * wear), c, srgb("5f5342"))
    foot = g.math("MULTIPLY", g.step(z, .9, .0), vert); c = g.mix(g.math("MULTIPLY", foot, g.math("MULTIPLY", g.noise(p, 3, 4), .55 * wear)), c, srgb("7a6a50"))
    c = g.mix(g.math("MULTIPLY", jm, .72), c, srgb("5a4c3a"))
    h = g.math("SUBTRACT", g.math("MULTIPLY", fine, .35), g.math("ADD", g.math("MULTIPLY", pore, .8), g.math("MULTIPLY", jm, 2.4))); nn = g.bump(h, .5, .004)
    rough = g.math("ADD", .46 if floor else .62, g.math("MULTIPLY", g.noise(p, 1.3, 4), .28))
    return g.done(g.bsdf(Base_Color=c, Roughness=rough, Specular_IOR_Level=.35, Normal=nn))

def concrete(name="LC.concrete", tint="bd9462", dark="8c6840", boards=.18):
    """Ochre concrete with board-marked formwork, tie holes and weathering."""
    g = G(name)
    if not g.fresh: return g.m
    geo = g.new("ShaderNodeNewGeometry", None); p = geo.outputs["Position"]; s = g.new("ShaderNodeSeparateXYZ", None, Vector=p); n = g.new("ShaderNodeSeparateXYZ", None, Vector=geo.outputs["True Normal"]); x, y, z = s.outputs
    vert = g.math("LESS_THAN", g.math("ABSOLUTE", n.outputs[2]), .5); u = g.new("ShaderNodeMix", 0, i0=g.math("GREATER_THAN", g.math("ABSOLUTE", n.outputs[0]), .5), i2=x, i3=y)
    b = g.math("DIVIDE", z, boards); br = g.new("ShaderNodeTexWhiteNoise", 0, {"noise_dimensions": "1D"}, W=g.math("FLOOR", b)); fb = g.math("FRACT", b); jm = g.math("MULTIPLY", g.step(g.math("MINIMUM", fb, g.math("SUBTRACT", 1.0, fb)), .05, .0), vert)
    grain = g.noise(g.new("ShaderNodeCombineXYZ", 0, X=g.math("MULTIPLY", u, 1.4), Y=g.math("MULTIPLY", z, 60), Z=g.math("MULTIPLY", br, 20)), 1.0, 4, .6, .4)
    big, mid = g.noise(p, .25, 5, .62), g.noise(p, 2.4, 6, .65); c = g.mix(g.math("MULTIPLY", big, .75), srgb(tint), srgb(dark)); c = g.mix(g.math("MULTIPLY", g.step(mid, .5, .8), .35), c, srgb("d9b27c"))
    c = g.mix(g.math("MULTIPLY", br, .16), c, srgb("7d5c3a")); streak = g.noise(g.new("ShaderNodeCombineXYZ", 0, X=g.math("MULTIPLY", u, 3.1), Y=g.math("MULTIPLY", z, .12), Z=3.0), 1.0, 5, .65)
    c = g.mix(g.math("MULTIPLY", g.math("MULTIPLY", g.step(streak, .52, .78), vert), .5), c, srgb("4d3a27")); c = g.mix(g.math("MULTIPLY", g.step(streak, .30, .18), .35), c, srgb("e6cfa4")); c = g.mix(g.math("MULTIPLY", jm, .30), c, srgb("5c3f24"))
    h = g.math("SUBTRACT", g.math("ADD", g.math("MULTIPLY", grain, .5), g.math("MULTIPLY", mid, .5)), g.math("MULTIPLY", jm, 1.3))
    return g.done(g.bsdf(Base_Color=c, Roughness=.86, Specular_IOR_Level=.22, Normal=g.bump(h, .55, .010)))

def asphalt(name="LC.forecourt"):
    g = G(name)
    if not g.fresh: return g.m
    p = g.new("ShaderNodeNewGeometry", None).outputs["Position"]; b, m, f = g.noise(p, .10, 6, .6), g.noise(p, 1.1, 6, .65), g.noise(p, 90, 3, .7)
    c = g.mix(b, srgb("b7a688"), srgb("978567")); c = g.mix(g.math("MULTIPLY", g.step(m, .5, .85), .35), c, srgb("7c6c54")); c = g.mix(g.math("MULTIPLY", f, .30), c, srgb("cdbd9e"))
    s = g.new("ShaderNodeSeparateXYZ", None, Vector=p); e = lambda k, L: (lambda f_: g.math("MULTIPLY", g.math("MINIMUM", f_, g.math("SUBTRACT", 1.0, f_)), L))(g.math("FRACT", g.math("DIVIDE", k, L)))
    j = g.step(g.math("MINIMUM", e(s.outputs[0], 6.), e(s.outputs[1], 6.)), .022, .008); cr = g.new("ShaderNodeTexVoronoi", 0, {"feature": "DISTANCE_TO_EDGE"}, Vector=g.new("ShaderNodeVectorMath", 0, i0=p, i1=g.new("ShaderNodeTexNoise", 1, Vector=p, Scale=1.5)), Scale=.22); cr = g.math("MULTIPLY", g.step(cr, .0035, .0005), g.step(b, .45, .6))
    c = g.mix(g.math("MAXIMUM", g.math("MULTIPLY", j, .7), g.math("MULTIPLY", cr, .65)), c, srgb("4a4032"))
    return g.done(g.bsdf(Base_Color=c, Roughness=.88, Specular_IOR_Level=.25, Normal=g.bump(g.math("SUBTRACT", f, g.math("ADD", j, cr)), .5, .004)))

def box(name, lo, hi, mat, bevel=.012, seg=2, coll=None):
    lo, hi = np.array(lo, float), np.array(hi, float); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = [(lo[i] + hi[i]) / 2 + v.co[i] * (hi[i] - lo[i]) for i in range(3)]
    if bevel: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=seg, profile=.6, affect="EDGES")
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat); o = bpy.data.objects.new(name, me); (coll or bpy.context.scene.collection).objects.link(o); return o

def inst(name, me, loc, rot=(0, 0, 0), sc=(1, 1, 1), coll=None):
    o = bpy.data.objects.new(name, me); o.location = loc; o.rotation_euler = rot; o.scale = sc; (coll or bpy.context.scene.collection).objects.link(o); return o

WALL_Y = 34.0; H = 15.5                                           # front plane and height of the great wall
def build(detail=True):
    T = travertine(); TF = travertine("LC.travfloor", "d3c2a2", "a48c68", slab=(1.8, .9), floor=True, wear=.8); K = concrete(); D = travertine("LC.travdark", "b8a37f", "7c6444", slab=(2.4, .8))
    # ---- ground
    box("piazza", (-90, -14, -.5), (90, WALL_Y + 40, 0), TF, .0); box("forecourt", (-400, -400, -.62), (400, -14.0, -.12), asphalt(), .0); box("step1", (-90, -14.42, -.3), (90, -14, -.06), T, .01)
    box("far.ground", (-900, WALL_Y + 40, -.6), (900, 1200, -.05), mt.simple("LC.scrub", "a39568", .95), 0)
    n = 96; q = np.linspace(0, 2 * np.pi, n, endpoint=False); r_ = np.random.default_rng(6); from surfaces import Surf, grid_faces      # the plain, and low hazy hills all around it
    hz = 26 + 16 * np.sin(q * 3 + 1) + 11 * np.sin(q * 7 + 2) + 6 * np.sin(q * 17); rows = [np.stack([R * np.cos(q), R * np.sin(q), z + 0 * q], 1) for R, z in ((390, -.13), (900, -.4), (1500, 0))] + [np.stack([2100 * np.cos(q), 2100 * np.sin(q), np.maximum(hz, 3)], 1)]
    Surf(np.concatenate(rows), grid_faces(4, n, close=True)).build("plain", None, mt.simple("LC.plain", "a99c7c", 1.), 0)
    # ---- the great wall: a giant order of rectangular voids. Uneven bays, one bricked blind.
    px = [-78, -70.5, -63, -55.5, -48, -40.5, -33, -25.5, -18, -10.5, -3, 4.5, 12, 19.5, 27, 34.5, 42, 49.5, 57, 64.5, 72]; pw = 1.9; dep = 5.2
    pier = box("pier.0", (0, 0, 0), (pw, dep, H - 3.2), T, .02).data; bpy.data.objects.remove(bpy.data.objects["pier.0"])
    for i, x in enumerate(px): inst(f"pier.{i}", pier, (x, WALL_Y, 0))
    box("lintel", (px[0], WALL_Y, H - 3.2), (px[-1] + pw, WALL_Y + dep, H), T, .025); box("cornice", (px[0] - .25, WALL_Y - .25, H), (px[-1] + pw + .25, WALL_Y + dep + .25, H + .32), D, .02)
    box("back.wall", (px[0], WALL_Y + dep + 6, 0), (px[-1] + pw, WALL_Y + dep + 7, H - 3.2), K, .0); box("gallery.roof", (px[0], WALL_Y + dep, H - 3.6), (px[-1] + pw, WALL_Y + dep + 7, H - 3.2), D, .0); box("blind.bay", (px[7] + pw, WALL_Y + 1.1, 0), (px[8], WALL_Y + 1.6, H - 3.2), K, .01)
    # loculi: burial niches on the back wall, instanced
    slab = box("loc", (0, 0, 0), (.86, .05, .62), travertine("LC.marble", "e3dccb", "b9ab92", vein=.5, slab=(9, 9), wear=.4), .008).data; bpy.data.objects.remove(bpy.data.objects["loc"]); r = np.random.default_rng(2)
    for b in range(len(px) - 1):
        if b == 7: continue
        for i in range(6):
            for j in range(5): inst(f"loc.{b}.{i}.{j}", slab, (px[b] + pw + .15 + i * .93, WALL_Y + dep + 5.93, .7 + j * .72))
    # ---- lateral ochre wing, long horizontal slab with a single monumental void
    box("wing.a", (40, 6, 0), (42.2, 21, 9.2), K, .02); box("wing.b", (40, 27, 0), (42.2, WALL_Y, 9.2), K, .02); box("wing.top", (40, 21, 6.4), (42.2, 27, 9.2), K, .02)
    box("west.wall", (-52, -14, 0), (-51, WALL_Y, 6.2), K, .02)
    # ---- the free-standing wall where Alberto stops, and a low bench
    box("alberto.wall", (13.5, 17.0, 0), (31.5, 17.9, 8.4), D if False else T, .02); box("alberto.base", (13.4, 16.86, 0), (31.6, 18.04, .34), D, .015); box("bench", (4.0, 21.2, 0), (9.6, 22.0, .46), T, .02)
    # ---- gate pylons on the forecourt side
    box("pylon", (-17.2, -12.6, 0), (-14.2, -9.4, 19.5), K, .025); box("pylon.cap", (-17.35, -12.75, 19.5), (-14.05, -9.25, 19.9), D, .02)
    if detail:                                                     # drain covers, iron rings, a tap: small honest things
        iron = mt.simple("LC.iron", "2a2320", .6, .7)
        for x in (-22, 2, 26): box(f"drain{x}", (x, 12, .001), (x + .5, 12.5, .012), iron, .003)
    return dict(T=T, TF=TF, K=K, D=D)
