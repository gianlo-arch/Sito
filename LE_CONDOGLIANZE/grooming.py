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
        ids = scalp_faces(); A = base()[2]; q = np.array([A[i] for i in ids]); P = s.c[q]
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

    def clump(s, H, nc, amt=.6, pw=1.6):
        k = s.rng.choice(len(H), nc, replace=False); _, j = cKDTree(H[k, 0]).query(H[:, 0])
        t = np.linspace(0, 1, H.shape[1])[None, :, None] ** pw
        a = amt * s.rng.uniform(.6, 1.0, (len(H), 1, 1)); return H * (1 - a * t) + H[k][j] * a * t

    def frizz(s, H, amp, f=60, seed=3):
        t = np.linspace(0, 1, H.shape[1])[None, :, None]
        return H + vnoise(H.reshape(-1, 3) + np.repeat(H[:, 0], H.shape[1], 0) * 3, f, seed).reshape(H.shape) * amp * t

# ------------------------------------------------------------------ styles
def low_bun(g, n=12000):
    """Bianca: side parting, hair drawn over the skull into a controlled low chignon."""
    B = np.array([0, g.back - .004, g.eye[2] - .052]); part = .018
    hair = lambda p, s: ~((p[:, 1] < s.C[1] - .02) & (p[:, 2] < s.eye[2] + .042) & (np.abs(p[:, 0]) < .062))
    p, nr = g.roots(n, hair); m = 18
    d0 = unit(p - g.C); d1 = unit(B - g.C)
    side = np.where(p[:, 0] > part, 1., -1.)[:, None]
    H = np.zeros((len(p), m, 3)); lay = g.rng.random(len(p)); H[:, 0] = p
    # the comb first carries strands sideways away from the parting, then back to the bun
    via = unit(d0 * .75 + d1 * .55 + np.array([0, .10, .16]) + side * np.array([.55, 0, 0]) * smoothstep(-.12, .25, -d0[:, 1:2] + .35 * d0[:, 2:3]))
    for i in range(1, m):
        t = i / (m - 1); e = t ** 1.12
        a = unit(d0 * (1 - e) + via * e); b = unit(via * (1 - e) + d1 * e); d = unit(a * (1 - e) + b * e)
        h = .0025 + (.004 + .010 * lay) * np.sin(np.pi * min(1, t * 1.15 + .02)) ** .7 + .006 * smoothstep(0, .5, d[:, 2]) * np.sin(np.pi * t)
        far = [g.bvh.ray_cast(Vector(g.C + x * .4), Vector(-x), .4) for x in d]
        r = np.array([(f[0] - Vector(g.C)).length if f[0] else .1 for f in far]); H[:, i] = g.C + d * (r + h)[:, None]
    w = smoothstep(.72, 1., np.linspace(0, 1, m))[None, :, None]; gather = unit(H[:, -1:] - B) * .020
    H = H * (1 - w) + (B + gather + (H - B) * .25) * w
    H = g.frizz(g.clump(H, 420, .45, .8), .0016, 90)
    # chignon: strands wound on a flattened torus
    k = 2600; a0 = g.rng.uniform(0, 6.283, k); rr = np.sqrt(g.rng.random(k)); ph = g.rng.uniform(0, 6.283, k); M = 22; T = np.linspace(0, 1, M)
    A = a0[:, None] + T * 3.4; tw = ph[:, None] + T * 2.6; R = .024 + .0145 * rr[:, None] * np.cos(tw); Z = .0145 * rr[:, None] * np.sin(tw)
    bun = np.stack([R * np.cos(A) * 1.18, .012 + Z * 1.1 + .006, R * np.sin(A) * .98], -1) + B
    core = np.stack([.012 * np.cos(A) * rr[:, None], .010 + Z * 1.2, .012 * np.sin(A) * rr[:, None]], -1) + B
    bun = np.where((g.rng.random(k) < .16)[:, None, None], core, bun); bun = g.frizz(bun, .0012, 120, 9)
    return [H, bun]

def seventies_flip(g, n=15000):
    """Lidia: centre-parted, volume at the crown, curtain fringe, layered ends flicked outwards."""
    hair = lambda p, s: ~((p[:, 1] < s.C[1] - .02) & (p[:, 2] < s.eye[2] + .040) & (np.abs(p[:, 0]) < .060))
    p, nr = g.roots(n, hair); x = p[:, 0]; side = np.where(x > .002, 1., -1.)
    front = smoothstep(.01, -.055, p[:, 1] - g.C[1]) * smoothstep(.055, .085, p[:, 2] - g.eye[2])
    low = smoothstep(.05, -.02, p[:, 2] - g.eye[2])
    L = .33 - .05 * low + g.rng.normal(0, .018, len(p)) - .10 * front - .07 * (g.rng.random(len(p)) < .3)
    ph = vnoise(p, 30, 5)
    def field(P, t, r, nn):
        s1 = np.zeros_like(P); lift = .85 * (1 - smoothstep(0, .22, t))
        s1 += nn * lift[..., None] if np.ndim(lift) else nn * lift
        s1[:, 0] += side * (.75 * front * (1 - t) + .28 * (1 - t) + .10); s1[:, 1] += (-.35 * front * (t < .22) + .40 * front * (t >= .22) + .12 * (1 - front))
        s1[:, 2] -= .35 + 2.2 * smoothstep(.06, .32, t)
        fl = smoothstep(.70, 1.0, t); out = unit((P - g.C) * np.array([1, .8, 0])); s1 += out * 2.6 * fl; s1[:, 2] += 1.7 * fl
        return s1 + ph * .10
    clear = lambda t, r: .002 + (.013 + .009 * front) * smoothstep(0, .28, t)
    H = g.grow(p, nr, L, field, clear, 20, .60); H = g.frizz(g.clump(H, 420, .66, 1.1), .0035, 45)
    # curtain: whatever would fall across the face is parted towards the temples
    zone = smoothstep(g.C[1] - .010, g.C[1] - .045, H[:, :, 1]) * smoothstep(g.eye[2] + .058, g.eye[2] + .020, H[:, :, 2])
    zone = np.maximum.accumulate(zone, 1); edge = (.071 + .010 * g.rng.random(len(H)))[:, None]; ax = np.abs(H[:, :, 0])
    H[:, :, 0] = np.sign(H[:, :1, 0] + 1e-6) * (ax + zone * np.maximum(0, edge - ax)); H[:, :, 1] += zone * .022
    return [H]

def combed_back(g, n=14000, length=.075, volume=.010, recede=.0, part=.03, over_ear=.02):
    """Alberto / Vittorio / mourners: side parting, combed back with brilliantine."""
    def keep(p, s):
        tmp = np.abs(p[:, 0]) / s.half
        line = s.eye[2] + .050 + recede * (.6 + .8 * smoothstep(.25, .6, tmp))
        return ~((p[:, 1] < s.C[1] - .02 + .2 * recede) & (p[:, 2] < line) & (np.abs(p[:, 0]) < .064))
    p, nr = g.roots(n, keep); side = np.where(p[:, 0] > part, 1., -1.)
    up = smoothstep(.02, .08, p[:, 2] - g.eye[2]); L = length * (.45 + .55 * up) * g.rng.uniform(.8, 1.1, len(p))
    ph = vnoise(p, 25, 2)
    def field(P, t, r, nn):
        d = np.zeros_like(P); d[:, 1] = 1.0; d[:, 0] = side * .55 * up; d[:, 2] = -.55 * (1 - up) - .25 * t
        d = d - nn * (d * nn).sum(1, keepdims=True); return d + nn * (.30 * (1 - t) ** 3 * up + .02)[:, None] + ph * .08
    H = g.grow(p, nr, L, field, lambda t, r: .0015 + volume * smoothstep(0, .4, t) * (.3 + .7 * up), 10, .45, hug=.75)
    return [g.frizz(g.clump(H, 600, .6, 1.0), .0016, 70)]

# ------------------------------------------------------------------ output
def sway_group():
    """Geometry Nodes: secondary motion, growing towards the strand tips."""
    ng = bpy.data.node_groups.get("LC_HairSway")
    if ng: return ng
    ng = bpy.data.node_groups.new("LC_HairSway", "GeometryNodeTree"); I = ng.interface
    I.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); I.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    for nme, d in (("Amount", 0.0), ("Phase", 0.0)): I.new_socket(nme, in_out="INPUT", socket_type="NodeSocketFloat").default_value = d
    I.new_socket("Push", in_out="INPUT", socket_type="NodeSocketVector")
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
    L.new(gi.outputs[0], sp2.inputs["Geometry"]); L.new(s2.outputs[0], sp2.inputs["Offset"]); L.new(sp2.outputs[0], go.inputs[0])
    return ng

def to_curves(name, bundles, mat, arm, r0=.00007, r1=.00003, sway=False):
    cu = bpy.data.hair_curves.new(name)
    for H in bundles: cu.add_curves([H.shape[1]] * H.shape[0])
    P = np.concatenate([H.reshape(-1, 3) for H in bundles]).astype(np.float32)
    R = np.concatenate([np.tile(np.linspace(r0, r1, H.shape[1]), H.shape[0]) for H in bundles]).astype(np.float32)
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
