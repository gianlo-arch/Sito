"""Hair: every strand is grown in numpy against the head surface, then rendered as Cycles curves."""
import gzip, json
import numpy as np, bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
from config import MPFB
from characters import base

def scalp_faces():
    d = json.load(gzip.open(MPFB / "uv_layers/scalp_solid.json.gz")); return [int(k) for k in d]

def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)

def vnoise(p, f, seed=0):
    """cheap smooth vector noise from random sinusoids"""
    r = np.random.default_rng(seed); o = np.zeros_like(p)
    for _ in range(7):
        k = r.normal(size=(3, 3)) * f; ph = r.uniform(0, 6.28, 3); o += np.sin(p @ k.T + ph)
    return o / 3.2

def hairline(P, eye, h0=.058, recede=0., temple=0.):
    """> 0 where hair grows: a rounded line over the forehead with a hint of widow's peak and recessed temples, then down in front of the ears."""
    x = np.abs(P[:, 0]); jag = .0022 * np.sin(P[:, 0] * 310 + 1.3) * np.sin(P[:, 0] * 97) + .0012 * np.sin(P[:, 0] * 900) + .0015 * np.sin(P[:, 2] * 700)
    line = eye[2] + h0 + recede * (.7 + 1.1 * np.exp(-((x - .040) / .014) ** 2)) - .0045 * np.exp(-(x / .011) ** 2) + .0035 * np.exp(-((x - .038) / .013) ** 2) - .55 * np.maximum(0, x - .050) - 42 * temple * np.maximum(0, x - .043)
    side = eye[1] + .058 + .35 * np.clip(eye[2] + .03 - P[:, 2], -.012, .03) + recede * .4 - temple * smoothstep(.026, .044, P[:, 2] - eye[2]); a, b = P[:, 2] - line + jag, P[:, 1] - side + jag; k = .008; m = np.clip(.5 + .5 * (a - b) / k, 0, 1); return b * (1 - m) + a * m + k * m * (1 - m)

DENSITY = 1.0                              # < 1 for figures far from the lens
class Groom:
    def __init__(s, coords, seed=1):
        s.c = coords; s.rng = np.random.default_rng(seed)
        F = [f for f in base()[2] if f[0] < 13380]
        s.F = F; s.bvh = BVHTree.FromPolygons([tuple(p) for p in coords[:13380]], F)
        s.eye = (coords[14598:14670].mean(0) + coords[14670:14742].mean(0)) / 2
        s.top = coords[:13380, 2].max()
        h = coords[:13380]; hd = h[h[:, 2] > s.eye[2] - .01]
        s.C = np.array([0, (hd[:, 1].min() + hd[:, 1].max()) / 2, s.eye[2] + .02])      # centre of the cranium
        s.back = hd[:, 1].max(); s.front = hd[:, 1].min(); s.half = np.abs(hd[(hd[:, 2] > s.eye[2] + .03)][:, 0]).max()

    def roots(s, n, keep=None, extra=()):
        n = int(n * DENSITY); ids = scalp_faces(); A = base()[2]; q = np.array([A[i] for i in ids]); P = s.c[q]
        a = .5 * np.linalg.norm(np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1]), axis=1)
        k = s.rng.choice(len(ids), n * 2, p=a / a.sum()); u, v = s.rng.random((2, n * 2, 1))
        p = (1 - u) * (1 - v) * P[k, 0] + u * (1 - v) * P[k, 1] + u * v * P[k, 2] + (1 - u) * v * P[k, 3]
        nn = unit(np.cross(P[k, 2] - P[k, 0], P[k, 3] - P[k, 1]))
        nn *= np.sign(((p - s.C) * nn).sum(1, keepdims=True))
        if keep is not None: m = keep(p, s); p, nn = p[m], nn[m]
        return p[:n], nn[:n]

    def near(s, p):
        h = [s.bvh.find_nearest(Vector(x)) for x in p]
        q = np.array([x[0] for x in h]); n = np.array([x[1] for x in h]); d = ((p - q) * n).sum(1)
        return q, n, d

    def grow(s, p, n, length, field, clear, steps=16, stiff=.55, hug=0.):
        """field(P, t, root, nrm)->desired direction; clear(t)->min distance from skin."""
        P = p.copy(); v = unit(field(P, 0., p, n)); out = [P.copy()]; ds = (length / steps)[:, None]
        for i in range(1, steps + 1):
            t = i / steps; want = unit(field(P, t, p, n)); v = unit(stiff * v + (1 - stiff) * want); P = P + v * ds
            q, nn, d = s.near(P); c = clear(t, p) if callable(clear) else clear
            c = np.broadcast_to(c, d.shape); lo = d < c
            P[lo] += nn[lo] * (c - d)[lo, None] * .9
            if hug: P[~lo] -= nn[~lo] * (d - c)[~lo, None] * hug
            out.append(P.copy())
        return np.stack(out, 1)

    def children(s, H, k, jit=.0007, spread=.045):
        """k interpolated strands per grown one: neighbours that travel together share the space between them."""
        if DENSITY < 1 or k <= 1: return H
        _, nb = cKDTree(H[:, 0]).query(H[:, 0], 6); i = np.repeat(np.arange(len(H)), k - 1); j = nb[i, s.rng.integers(1, 6, len(i))]; w = s.rng.random(len(i)); w[np.linalg.norm(H[i] - H[j], axis=2).max(1) > spread] = 0
        o = s.rng.normal(0, jit, (len(i), 1, 3)); t = np.linspace(0, 1, H.shape[1])[None, :, None]; C = H[i] * (1 - w)[:, None, None] + H[j] * w[:, None, None] + o * (.35 + .65 * np.sin(np.pi * np.clip(t * 1.1, 0, 1))); return np.concatenate([H, C])

    def clump(s, H, nc, amt=.6, pw=1.6):
        nc = max(20, int(nc * DENSITY)); k = s.rng.choice(len(H), min(nc, len(H)), replace=False); _, j = cKDTree(H[k, 0]).query(H[:, 0])
        t = np.linspace(0, 1, H.shape[1])[None, :, None] ** pw
        a = amt * s.rng.uniform(.6, 1.0, (len(H), 1, 1)); return H * (1 - a * t) + H[k][j] * a * t

    def frizz(s, H, amp, f=60, seed=3):
        t = np.linspace(0, 1, H.shape[1])[None, :, None]
        return H + vnoise(H.reshape(-1, 3) + np.repeat(H[:, 0], H.shape[1], 0) * 3, f, seed).reshape(H.shape) * amp * t

# ------------------------------------------------------------------ styles
def low_bun(g, n=11000, h0=.058, kids=5, temple=.015):
    """Bianca: side parting, hair drawn over the skull into a controlled low chignon."""
    B = np.array([0, g.back - .004, g.eye[2] - .052]); part = .020; p, nr = g.roots(n, lambda p, s: s.rng.random(len(p)) < smoothstep(-.0004, .0014, hairline(p, g.eye, h0, 0., temple) + .0009 * vnoise(p, 90, 9)[:, 0]))
    side = np.where(p[:, 0] > part - .25 * np.maximum(0, p[:, 1] - g.C[1]), 1., -1.); ang = np.arccos(np.clip((unit(p - g.C) * unit(B - g.C)).sum(1), -1, 1)); L = .108 * ang + .016; lay = g.rng.random(len(p)); fr = smoothstep(.0, -.07, p[:, 1] - g.C[1]) * smoothstep(.03, .07, p[:, 2] - g.eye[2]) * (.12 + .88 * smoothstep(.006, .030, hairline(p, g.eye, h0, 0., temple)))      # at the hairline everything is combed straight back
    def field(P, t, r, nn):
        tan = lambda v: (lambda q: unit(q - nn * (q * nn).sum(1, keepdims=True)))(np.broadcast_to(v, P.shape)); f = smoothstep(.030, -.030, P[:, 1] - g.C[1])[:, None]; d = unit(tan(unit(B - P)) * (1 - f) + tan(np.array([0, 1., .12])) * f); k = fr * (1 - smoothstep(.05, .50, t)); d[:, 0] += side * .95 * k; d[:, 2] -= .08 * k * smoothstep(.02, .06, np.abs(P[:, 0])); return d + nn * .10 * (1 - t) ** 4
    H = g.grow(p, nr, L, field, lambda t, r: .0012 + (.0022 + .0065 * lay) * np.sin(np.pi * min(1., t * 1.05 + .01)) ** .6, 17, .45, hug=.8); m = H.shape[1]
    w = smoothstep(.50, 1., np.linspace(0, 1, m))[None, :, None]; H = H + (B + unit(H[:, -1:] - B) * .010 - H[:, -1:]) * w
    H = g.children(g.clump(H, 700, .35, .9), kids); H = g.frizz(H, .0011, 90)
    q, qn = g.roots(5200, lambda p, s: (lambda d: (d > -.0045) & (d < .006))(hairline(p, g.eye, h0, 0., temple))); dq = unit(q - g.C) * np.array([.9, 0, .9]) + np.array([0, .75, .1]); baby = g.grow(q, qn, g.rng.uniform(.006, .022, len(q)), lambda P, t, r, nn: unit(dq + .5 * vnoise(q, 160, 4)) + nn * .25 * (1 - t), .0004, 6, .7, hug=.4)
    # chignon: strands wound on a flattened torus
    k = int(3000 * DENSITY); a0 = g.rng.uniform(0, 6.283, k); rr = np.sqrt(g.rng.random(k)); ph = g.rng.uniform(0, 6.283, k); M = 22; T = np.linspace(0, 1, M)
    A = a0[:, None] + T * 3.4; tw = ph[:, None] + T * 2.6; R = .024 + .0145 * rr[:, None] * np.cos(tw); Z = .0145 * rr[:, None] * np.sin(tw)
    bun = np.stack([R * np.cos(A) * 1.18, .012 + Z * 1.1 + .006, R * np.sin(A) * .98], -1) + B
    core = np.stack([.012 * np.cos(A) * rr[:, None], .010 + Z * 1.2, .012 * np.sin(A) * rr[:, None]], -1) + B
    bun = np.where((g.rng.random(k) < .16)[:, None, None], core, bun); bun = g.frizz(bun, .0012, 120, 9)
    return [H, g.children(bun, 3, .0006), baby]

def seventies_flip(g, n=14000, h0=.060, kids=3):
    """Lidia: centre-parted, volume at the crown, curtain fringe, layered ends flicked outwards."""
    hair = lambda p, s: s.rng.random(len(p)) < smoothstep(-.0015, .0075, hairline(p, g.eye, h0))
    p, nr = g.roots(n, hair); x = p[:, 0]; side = np.where(x > .002, 1., -1.)
    front = smoothstep(.01, -.055, p[:, 1] - g.C[1]) * smoothstep(.055, .085, p[:, 2] - g.eye[2])
    low = smoothstep(.05, -.02, p[:, 2] - g.eye[2])
    L = .285 - .075 * low + g.rng.normal(0, .010, len(p)) - .055 * front - .05 * (g.rng.random(len(p)) < .25)
    ph = vnoise(p, 30, 5)
    def field(P, t, r, nn):
        s1 = np.zeros_like(P); lift = .85 * (1 - smoothstep(0, .22, t))
        s1 += nn * lift[..., None] if np.ndim(lift) else nn * lift
        s1[:, 0] += side * (.55 * front * (1 - t) + .16 * (1 - t) - .06 * t); s1[:, 1] += (-.35 * front * (t < .22) + .40 * front * (t >= .22) + .12 * (1 - front))
        s1[:, 2] -= .35 + 2.2 * smoothstep(.06, .32, t)
        fl = smoothstep(.76, 1.0, t); out = unit((P - g.C) * np.array([1, .8, 0])); s1 += out * 2.8 * fl; s1[:, 2] += 1.9 * fl
        return s1 + ph * .05
    clear = lambda t, r: .002 + (.011 + .006 * front) * smoothstep(0, .28, t)
    H = g.grow(p, nr, L, field, clear, 20, .60, hug=.22 if n else 0); H = g.frizz(g.clump(H, 260, .72, .9), .0022, 40)
    # curtain: whatever would fall across the face is parted towards the temples
    zone = smoothstep(g.C[1] - .010, g.C[1] - .045, H[:, :, 1]) * smoothstep(g.eye[2] + .058, g.eye[2] + .020, H[:, :, 2])
    zone = np.maximum.accumulate(zone, 1); edge = (.071 + .010 * g.rng.random(len(H)))[:, None]; ax = np.abs(H[:, :, 0])
    H[:, :, 0] = np.sign(H[:, :1, 0] + 1e-6) * (ax + zone * np.maximum(0, edge - ax)); H[:, :, 1] += zone * .022
    return [g.frizz(g.children(H, kids, .0010), .0010, 110, 8)]

def combed_back(g, n=14000, length=.075, volume=.010, recede=.0, part=.03, over_ear=.02, h0=.060, kids=4):
    """Alberto / Vittorio / mourners: side parting, combed back with brilliantine."""
    def keep(p, s):
        return s.rng.random(len(p)) < smoothstep(-.0015, .0080, hairline(p, g.eye, h0, recede))
    p, nr = g.roots(n, keep); side = np.where(p[:, 0] > part, 1., -1.)
    up = smoothstep(.02, .08, p[:, 2] - g.eye[2]); L = length * (.45 + .55 * up) * g.rng.uniform(.8, 1.1, len(p))
    ph = vnoise(p, 25, 2)
    def field(P, t, r, nn):
        d = np.zeros_like(P); d[:, 1] = 1.0; d[:, 0] = side * .55 * up; d[:, 2] = -.55 * (1 - up) - .25 * t
        d = d - nn * (d * nn).sum(1, keepdims=True); return d + nn * (.30 * (1 - t) ** 3 * up + .02)[:, None] + ph * .08
    H = g.grow(p, nr, L, field, lambda t, r: .0015 + volume * smoothstep(0, .4, t) * (.3 + .7 * up), 10, .45, hug=.75)
    return [g.frizz(g.children(g.clump(H, 800, .5, 1.0), kids, .0008), .0013, 80)]

# ------------------------------------------------------------------ output
def sway_group():
    """Geometry Nodes: secondary motion, growing towards the strand tips."""
    ng = bpy.data.node_groups.get("LC_HairSway")
    if ng: return ng
    ng = bpy.data.node_groups.new("LC_HairSway", "GeometryNodeTree"); I = ng.interface
    I.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); I.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    for nme, d in (("Amount", 0.0), ("Phase", 0.0)): I.new_socket(nme, in_out="INPUT", socket_type="NodeSocketFloat").default_value = d
    I.new_socket("Push", in_out="INPUT", socket_type="NodeSocketVector"); I.new_socket("Plane", in_out="INPUT", socket_type="NodeSocketVector").default_value = (0, 0, 1); I.new_socket("Level", in_out="INPUT", socket_type="NodeSocketFloat").default_value = -1e3
    N = ng.nodes; L = ng.links; gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    sp_ = N.new("GeometryNodeSplineParameter"); pos = N.new("GeometryNodeInputPosition"); no = N.new("ShaderNodeTexNoise"); no.noise_dimensions = "4D"
    no.inputs["Scale"].default_value = 5; no.inputs["Detail"].default_value = 1
    sub = N.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"; sub.inputs[1].default_value = (.5, .5, .5)
    sc = N.new("ShaderNodeVectorMath"); sc.operation = "SCALE"; ad = N.new("ShaderNodeVectorMath"); ad.operation = "ADD"
    pw = N.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 1.8
    s2 = N.new("ShaderNodeVectorMath"); s2.operation = "SCALE"; sp2 = N.new("GeometryNodeSetPosition")
    L.new(pos.outputs[0], no.inputs["Vector"]); L.new(gi.outputs["Phase"], no.inputs["W"]); L.new(no.outputs[1], sub.inputs[0])
    L.new(sub.outputs[0], sc.inputs[0]); L.new(gi.outputs["Amount"], sc.inputs["Scale"]); L.new(sc.outputs[0], ad.inputs[0]); L.new(gi.outputs["Push"], ad.inputs[1])
    L.new(sp_.outputs[0], pw.inputs[0]); L.new(ad.outputs[0], s2.inputs[0]); L.new(pw.outputs[0], s2.inputs["Scale"])
    L.new(gi.outputs[0], sp2.inputs["Geometry"]); L.new(s2.outputs[0], sp2.inputs["Offset"])
    # hair that would sink below the floor is laid out on it: p += n * max(0, level - p.n)
    q = N.new("GeometryNodeInputPosition"); dt = N.new("ShaderNodeVectorMath"); dt.operation = "DOT_PRODUCT"; sb = N.new("ShaderNodeMath"); sb.operation = "SUBTRACT"; mx = N.new("ShaderNodeMath"); mx.operation = "MAXIMUM"; mx.inputs[1].default_value = 0; s3 = N.new("ShaderNodeVectorMath"); s3.operation = "SCALE"; sp3 = N.new("GeometryNodeSetPosition")
    L.new(q.outputs[0], dt.inputs[0]); L.new(gi.outputs["Plane"], dt.inputs[1]); L.new(gi.outputs["Level"], sb.inputs[0]); L.new(dt.outputs["Value"], sb.inputs[1]); L.new(sb.outputs[0], mx.inputs[0]); L.new(gi.outputs["Plane"], s3.inputs[0]); L.new(mx.outputs[0], s3.inputs["Scale"]); L.new(sp2.outputs[0], sp3.inputs["Geometry"]); L.new(s3.outputs[0], sp3.inputs["Offset"]); L.new(sp3.outputs[0], go.inputs[0])
    return ng

def to_curves(name, bundles, mat, arm, r0=.00007, r1=.00003, sway=False):
    r0, r1 = r0 / DENSITY ** .8, r1 / DENSITY ** .8; cu = bpy.data.hair_curves.new(name)
    for H in bundles: cu.add_curves([H.shape[1]] * H.shape[0])
    P = np.concatenate([H.reshape(-1, 3) for H in bundles]).astype(np.float32)
    R = np.concatenate([np.tile(np.linspace(r0, r1, H.shape[1]) * np.clip(.30 + 5 * np.linspace(0, 1, H.shape[1]), 0, 1), H.shape[0]) for H in bundles])                 # a hair is thin where it leaves the skin.astype(np.float32)
    cu.attributes["position"].data.foreach_set("vector", P.ravel())
    ra = cu.attributes.get("radius") or cu.attributes.new("radius", "FLOAT", "POINT"); ra.data.foreach_set("value", R)
    cu.materials.append(mat); ob = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(ob)
    bone_parent(ob, arm, "head")
    if sway: m = ob.modifiers.new("Sway", "NODES"); m.node_group = sway_group()
    return ob

def bone_parent(ob, arm, bone):
    from mathutils import Matrix
    b = arm.data.bones[bone]; ob.parent = arm; ob.parent_type = "BONE"; ob.parent_bone = bone
    ob.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()
