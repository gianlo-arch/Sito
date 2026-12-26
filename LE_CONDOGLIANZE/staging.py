"""Mise-en-scene: one function per shot. Each builds an empty Blender scene into a finished set-up
(world, light, cast, performance, lens) on the film timeline; rendering.py exposes it."""
import json, math, numpy as np, bpy
from mathutils import Vector, Matrix
from scipy.ndimage import gaussian_filter1d
import cast, props, automobile, architecture, environment, lighting, physics as ph, facial_animation as fa, materials as mt, grooming as gr, surfaces
from body_animation import *
from cinematography import *
from config import FPS, SCENES
from timeline import BY_ID
from surfaces import BONES, Surf

REG = {}
def shot(*ids):
    def deco(f):
        for i in ids: REG[i] = f
        return f
    return deco

import os; QUICK = os.environ.get("QUICK", "")                               # comma list of extras kept in blocking tests ("-" = none)
class St:                                                             # what the renderer needs to know about a set-up
    def __init__(s, sid, only=None):
        s.id = sid; s.sh = BY_ID[sid]; s.fr = sorted({f + d for f in only for d in (-2, -1, 0, 1)}) if only else list(range(s.sh.start - 2 + s.sh.start % 2, s.sh.end + 2)); s.t0, s.t1 = s.sh.start / FPS, s.sh.end / FPS; s.cam = None; s.step = 2; s.look = {}; s.track = {}; s.plate = None; s.spp = 1.

# --------------------------------------------------------------------- acting helpers
def mat(R, p): M = np.eye(4); M[:3, :3] = R; M[:3, 3] = p; return M
def bone_mat(rig, P, bone, sol=None):
    """Matrix that carries rest-space body coordinates to the world, rigid with `bone`."""
    D, W, X, T = sol or rig.solve(P); R = W @ T[bone]; return mat(R, W @ X[bone] + np.asarray(P.pos, float) - R @ rig.H[bone])
def at(M, p): return M[:3, :3] @ np.asarray(p, float) + M[:3, 3]

class Gaze:
    """Eyes jump, heads follow. keys = [(time, world point), ...]"""
    def __init__(s, *k): s.k = [(t, np.asarray(p, float)) for t, p in k]
    def _g(s, t, d, lag):
        v = s.k[0][1]
        for a, p in s.k[1:]: v = lerp(v, p, ease(t, a + lag, a + lag + d))
        return v
    def eye(s, t): return s._g(t, .075, 0.)
    def head(s, t, d=.70): return s._g(t, d, .06)
    def turn(s, t, d=.70):
        """0..1..0 while the head is travelling: it dips and rises again, so a look describes an arc and never a straight line."""
        return max([0.] + [math.sin(math.pi * ease(t, a + .06, a + .06 + d)) * min(1., np.linalg.norm(p - q) / 1.5) for (a, p), (_, q) in zip(s.k[1:], s.k[:-1])])

def aim(rig, P, g, t, w=.85, roll=0., micro=1., seed=1, share=.45):
    """Turn neck and head towards the gaze point, with a living residue of movement."""
    P.neck = P.head = (0, 0, 0); D, W, X, T = rig.solve(P); tg = g.head(t) if isinstance(g, Gaze) else np.asarray(g(t) if callable(g) else g, float)
    eye = X["head"] + T["head"] @ (rig.h.eyec - rig.H["head"]); v = T["spine01"].T @ (W.T @ (tg - P.pos) - eye); y = np.degrees(np.arctan2(v[0], -v[1])) * w; p = np.degrees(np.arcsin(np.clip(-v[2] / np.linalg.norm(v), -1, 1))) * w
    arc = g.turn(t) if isinstance(g, Gaze) else 0.; micro = micro * .35; tilt = (3.2 if seed % 2 else -3.2)                # stillness is part of the style: a held, slightly inclined head
    y, p = np.clip(y, -78, 78) + 1.1 * micro * drift(t, seed, .30), np.clip(p, -45, 50) + .8 * micro * drift(t, seed + 7, .36) + 5.5 * arc; r = roll + tilt + .7 * micro * drift(t, seed + 11, .27)
    P.neck = (p * share, r * .5, y * share); P.head = (p * (1 - share), r * .5, y * (1 - share)); P.gaze = g.eye(t) if isinstance(g, Gaze) else tg; return P

def seat(rig, K, hip, lean=-10., yaw=0., knee=74., legs=80., spread=4., twist=0.):
    h0 = (rig.H["upperleg01.L"] + rig.H["upperleg01.R"]) / 2; P = Pose(yaw=K.yaw + yaw); P.pos = K.p(hip) - rz(P.yaw) @ h0; P.pelvis = (lean, 0, 0); P.leg = dict(L=(legs + lean, spread, knee), R=(legs + lean - 3, spread, knee - 4)); P.spine = (lean * .2, 0, twist); return P

def reach(rig, P, S, point, goal, it=2, k=1.):
    """Move the wrist target until point(solution) lands on the goal."""
    for _ in range(it): P.hand[S]["p"] = np.asarray(P.hand[S]["p"], float) + k * (np.asarray(goal) - point(rig.solve(P)))
    return P

class Actor:
    def __init__(s, human): s.h = human; s.rig = Rig(human); s.pose = None; s.kw = {}; s.on = {}
    def play(s, pose, **kw): s.pose = pose; s.kw = kw; return s
    def bake(s, frames):
        s.P = [s.pose(beat(f) / FPS) for f in frames]; sol = []
        for f, P in zip(frames, s.P): s.rig.key(f, P)
        s.rig.bake(); fa.bake_face(s.h, s.rig, frames, **s.kw); o = [x for x in s.rig.log if x[2] > .03]
        if o: print("  reach!", s.h.name, len(o), o[0], max(x[2] for x in o))
        return s
    def hold(s, ob, frames, bone, off, upto=None):
        """Key an object rigid with a bone; off = rest-space 4x4."""
        ph.key_object(ob, frames, lambda t, d=dict(zip(frames, s.P)): bone_mat(s.rig, d.get(round(t * FPS)) or s.pose(t), bone) @ off)
def hide(h, *names):
    for n in names:
        if n in h.ob: h.ob[n].hide_render = True
def sway(h, amount=.004, push=lambda t: (0, 0, 0), frames=(), rate=.5, floor=None):
    """floor = f(t) -> head matrix (rest space to world): hair is kept above z = .004 and tips fall with gravity."""
    m = h.ob["hair"].modifiers.get("Sway")
    if not m: return
    ids = {i.name: i.identifier for i in m.node_group.interface.items_tree if i.in_out == "INPUT"}; I = m.properties.inputs; getattr(I, ids["Amount"]).value = float(amount); v = np.array([push(f / FPS) for f in frames], float); q = 'modifiers["Sway"].properties.inputs.%s.value'; PL = [(q % ids["Plane"], i, x) for i, x in enumerate(np.array([floor(f / FPS)[2, :3] for f in frames]).T)] + [(q % ids["Level"], 0, np.array([.004 - floor(f / FPS)[2, 3] for f in frames]))] if floor else []
    set_curves(h.ob["hair"], "OBJECT", h.name + ".sway", np.array(frames, float), [(q % ids["Phase"], 0, np.array(frames) / FPS * rate)] + [(q % ids["Push"], i, v[:, i]) for i in range(3)] + PL)

# cigarette and small props in the hand, expressed in the rest frame of the hand
def fingers_mid(rig, S, a="finger2-2", b="finger3-2"): return (rig.H[f"{a}.{S}"] + rig.H[f"{b}.{S}"]) / 2
def cig_offset(rig, S, L=.030, fing="finger2-1"):
    """Rest-space matrix of the cigarette clipped between index and middle finger (attached to the index)."""
    n = rig.palm0[S]; m = (rig.H[f"finger2-2.{S}"] * .35 + rig.H[f"finger2-3.{S}"] * .65 + rig.H[f"finger3-2.{S}"] * .35 + rig.H[f"finger3-3.{S}"] * .65) / 2; y = nz(-n + .10 * rig.fdir0[S]); x = nz(np.cross(y, rig.fdir0[S])); z = np.cross(x, y); return mat(np.stack([x, y, z], 1), m + n * L)
def hand_frame(rig, S, along=.0, normal=.0, side=0., R=None):
    """A frame in the hand: x = across the palm towards the thumb, y = along the fingers, z = out of the palm."""
    f, n = rig.fdir0[S], rig.palm0[S]; th = rig.H[f"finger2-1.{S}"] - rig.H[f"finger5-1.{S}"]; x = nz(th - f * (th @ f) - n * (th @ n)); B = np.stack([x, f, n], 1); p = rig.H[f"finger3-1.{S}"] + f * along + n * normal + x * side; return mat(B @ (R if R is not None else np.eye(3)), p)

# --------------------------------------------------------------------- sets
ONES = {"S12A": lambda t: 1, "S14": lambda t: 1 if t < 73.4 else 2}              # where the figures move on ones
class Car:
    def __init__(s, pos=(6., -30., -.12), yaw=90., glazing=True, **k): s.pos = np.asarray(pos, float); s.yaw = yaw; s.R = rz(yaw); s.root = automobile.build(glazing=glazing, **k); s.root.location = pos; s.root.rotation_euler = (0, 0, math.radians(yaw))
    def p(s, x): return s.R @ np.asarray(x, float) + s.pos
    def d(s, x): return s.R @ np.asarray(x, float)
BSEAT, LSEAT = automobile.DRIVER + [0, .02, .005], automobile.PASS + [0, .02, .005]
def exterior(trees=None, sky=True, east=True, **k):
    M = architecture.build(); trees = (trees if trees is not None else environment.TREES) + ([(64, -24, 1.05), (71, -39, .9), (69, -17, 1.15), (92, -33, 1.2), (88, -52, 1.), (60, -60, 1.1), (110, -20, 1.1)] if east else [])
    if east: architecture.box("east.wall", (78, -70, -.12), (79, -12, 3.1), M["K"], .01)
    environment.build(trees if trees is not None else environment.TREES); sun = lighting.sky(**k) if sky else None; return sun
def point(name, loc, power, color, radius=.02):
    L = bpy.data.lights.new(name, "POINT"); L.energy = power; L.color = color; L.shadow_soft_size = radius; o = bpy.data.objects.new(name, L); bpy.context.scene.collection.objects.link(o); o.location = loc; return o

# ===================================================================== SCENA I
def sob(t, _e=[]):
    """How hard she is crying (0..1), read from the recorded performance: her lids shake with her own voice. At 3.62 s it stops, as if somebody had switched off a radio."""
    if not _e: import sound_design as sd; y = sd.crying(); n = sd.SR // 24; e = 20 * np.log10(np.sqrt(np.mean(y[:len(y) // n * n].reshape(-1, n) ** 2, 1)) + 1e-5); _e.append(gaussian_filter1d(np.clip((e + 42) / 32, 0, 1), 1.1))
    return 0. if t >= 3.62 else float(.35 + .65 * np.interp(t * 24, np.arange(len(_e[0])) + .5, _e[0]))
def outward(P, F):
    """Faces wound so that a closed skin looks outwards, judged on a drawing where the shape is fully there."""
    P = np.asarray(P); c = P.mean(0); k = sum(np.cross(P[f[1]] - P[f[0]], P[f[3]] - P[f[0]]) @ (P[list(f)].mean(0) - c) for f in F); return [f[::-1] for f in F] if k < 0 else F
def water(name):
    """A drop the way a painter sees it: the lit skin straight through, a darker rim, a paler belly, one white window. Real glass would only cast its own shadow on the cheek."""
    g = mt.G(name)
    if g.fresh:
        e = g.new("ShaderNodeLayerWeight", 1, Blend=.5); nz_ = g.new("ShaderNodeSeparateXYZ", 2, Vector=g.new("ShaderNodeNewGeometry", 1)); back = g.new("ShaderNodeNewGeometry", 6); up_ = g.step(nz_, -.25, .85); low = g.math("MULTIPLY", g.step(nz_, .05, -.75), g.math("SUBTRACT", 1., back))
        body = g.new("ShaderNodeBsdfTransparent", 0, Color=g.mix(back, g.mix(up_, g.ramp(e, [(0., (1., 1., 1., 1)), (.45, (.96, .93, .92, 1)), (.78, (.62, .52, .48, 1)), (1., (.36, .28, .25, 1))]), (.52, .42, .38, 1)), (1, 1, 1, 1)))
        body = g.new("ShaderNodeMixShader", 0, i0=g.math("MULTIPLY", low, .42), i1=body, i2=g.new("ShaderNodeEmission", 0, Color=(1., .84, .70, 1), Strength=.62))      # light gathers in its belly
        g.done(g.new("ShaderNodeMixShader", 0, i0=g.math("MULTIPLY", g.math("ADD", .06, g.math("MULTIPLY", g.math("POWER", e, 3.), .30)), g.math("SUBTRACT", 1., back)), i1=body, i2=g.new("ShaderNodeBsdfGlossy", 0, Color=(1, 1, 1, 1), Roughness=.03)))
    return g.m
def wet(name):
    """The line a tear leaves: skin seen through a breath of dissolved mascara, and a gleam."""
    g = mt.G(name)
    if g.fresh: g.done(g.new("ShaderNodeMixShader", 0, i0=g.math("ADD", .05, g.math("MULTIPLY", g.new("ShaderNodeLayerWeight", 0, Blend=.5), .5)), i1=g.new("ShaderNodeBsdfTransparent", 0, Color=(.90, .865, .85, 1)), i2=g.new("ShaderNodeBsdfGlossy", 0, Color=(1, 1, 1, 1), Roughness=.08)))
    return g.m
def tears(st, L, eye, fwd, t0=0., run=None, well=None):
    """One tear: it gathers along the lower lid, breaks, hesitates on the cheek and leaves a wet line. Shapes are laid on the skin of every drawing."""
    from mathutils import Vector; from mathutils.bvhtree import BVHTree; body = bpy.data.objects[L.h.name + ".body"]; right = nz(np.cross([0, 0, 1.], -fwd)); fr = st.fr; run = run or Curve((1.72, 0), (1.95, .0030), (2.25, .0055), (2.62, .0063), (2.95, .0100), (3.30, .0165), (3.75, .030)); well = well or (lambda t: ease(t, .25, 1.75) * (1 - .55 * ease(t, 1.75, 2.1)) * (1 - .55 * ease(t, 3.62, 4.2)) + .18)
    nu, nv = 25, 8; R, B, T = [], [], []; S = bpy.context.scene; cap = None; seen = [o for o in bpy.data.objects if o.type in ("MESH", "CURVES") and o != body and not o.hide_viewport]
    for o in seen: o.hide_viewport = True                                                      # only the face is needed here: ten times quicker
    for f in fr:
        S.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); bv = BVHTree.FromObject(body, dg); W = np.array(body.evaluated_get(dg).matrix_world); Wi = np.linalg.inv(W); hit = lambda x, z: bv.ray_cast(Vector(at(Wi, eye + right * x + [0, 0, z] + fwd * .06)), Vector(Wi[:3, :3] @ -fwd), .12); t = beat(f) / FPS - t0; q = lambda h: (at(W, h[0]), W[:3, :3] @ np.array(h[1]))
        dz = float(at(bone_mat(L.rig, L.P[fr.index(f)], "head"), L.h.eR)[2] - eye[2]); rim, zs = [], []
        for x in np.linspace(-.0115, .0115, nu):                                                          # the edge of the lower lid: walking up the cheek until the skin steps back
            z = -.016 + dz; p, n = q(hit(x, z)); top = .004 + dz if cap is None else cap[len(rim)] + dz + .0016      # a closed eye has no edge to find: the lower lid stays where it was
            while z < top:
                h = hit(x, z + .0003)
                if h[0] is None: break
                p2, n2 = q(h)
                if (p - p2) @ fwd > .0011: break
                p, n, z = p2, n2, z + .0003
            rim.append(p); zs.append(z - dz)
        cap = cap or zs
        rim = gaussian_filter1d(np.array(rim), 1.2, axis=0, mode="nearest"); u = np.linspace(-1, 1, nu); r = .00062 * well(t) * (1 - np.abs(u) ** 3) * (1 + .8 * np.exp(-((u - .12) / .28) ** 2) * ease(t, 1.1, 1.72) * (1 - ease(t, 1.76, 1.95))) + .00004; a = np.linspace(0, 2 * np.pi, nv, endpoint=False)
        R.append((rim[:, None] + (np.cos(a)[None, :, None] * fwd + np.sin(a)[None, :, None] * np.array([0, 0, 1.])) * r[:, None, None] + (-fwd * .0002)).reshape(-1, 3))
        s = run(t); x0 = .0014; z0 = float((rim[nu // 2 + 1] - eye)[2]); path = []
        for k in np.linspace(0, 1, 40): d = s * k; path.append(q(hit(x0 + .0009 * math.sin(d * 330) + .06 * d, z0 - d)))
        pp = np.array([p for p, _ in path]); nn = np.array([n for _, n in path]); nn = gaussian_filter1d(nn, 2, axis=0, mode="nearest"); wd = .00085 * ease(s, .0008, .004) * (.55 + .45 * np.linspace(0, 1, 40)); cr = np.array([-1, -.5, 0, .5, 1.]); T.append((pp[:, None] + right[None, None] * (cr[None, :, None] * wd[:, None, None]) + nn[:, None] * (.00034 * (1 - cr ** 2) * ease(s, .0008, .004) - .00002)[None, :, None]).reshape(-1, 3))
        c, n = pp[-1], nn[-1]; big = ease(s, .0002, .0022) * (1 - .25 * ease(s, .015, .03)); U = nz(np.array([0, 0, 1.]) - n * n[2]); V = np.cross(n, U); th, ph_ = np.meshgrid(np.linspace(0, np.pi, 13), np.linspace(0, 2 * np.pi, 20, endpoint=False), indexing="ij"); v = np.cos(th); wv = np.sin(th) * (1 - .42 * np.clip(v, 0, 1)) ; B.append((c + big * (V * (.00195 * wv * np.cos(ph_))[..., None] + U * (.0033 * v + .0008)[..., None] + n * (.00150 * np.maximum(wv * np.sin(ph_), -.25))[..., None])).reshape(-1, 3))
    for o in seen: o.hide_viewport = False
    grid = lambda n, m, wrap: [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n - 1) for j in range(m if wrap else m - 1)]; wm = water("LC.drop")
    for nme, P, F in (("tear.rim", R, grid(nu, nv, True)), ("tear.line", T, grid(40, 5, False)), ("tear.drop", B, grid(13, 20, True))): o = Surf(P[0], outward(P[-1], F) if nme == "tear.drop" else F).build(nme, None, wet("LC.wet") if nme == "tear.line" else wm, 0); o.pass_index = 2; ph.bake_points(o, fr, np.array(P))

@shot("S01")
def s01(st):
    """An eye, crying its heart out. It is an audition."""
    K = Car(glazing=False); lighting.sky(strength=.05, sun=0.); L = Actor(cast.lidia()); r = L.rig; ahead = K.p((-.42, -3., 1.18)); side = K.p((-.01, -.55, 1.21)); fz = Curve((3.62, 1), (3.70, 0)); G = Gaze((-1, ahead - [0, 0, .35]), (3.80, ahead), (4.08, side), (5.62, side + [0, 0, .05]))
    def lp(t):
        k = sob(t); P = seat(r, K, LSEAT, -9); P.breath = .3 + .8 * k; P.shrug = (7 * k, 7 * k); P = aim(r, P, lambda t: ahead + [0, 0, -.05 * fz(t) + .03 * ease(t, 3.66, 4.0)], t, .9, roll=-2 + 1.2 * k, seed=3, micro=1. + 1.6 * fz(t)); P.head = tuple(np.asarray(P.head) + [1.6 * k * math.sin(t * 21), 1.0 * k * math.sin(t * 17 + 1), .5 * math.sin(t * 13) * k]); P.gaze = G.eye(t) if t > 3.7 else ahead - [0, 0, .35]; return P
    shut = lambda t: (.20 + .34 * sob(t) + .05 * drift(t, 4, 6.) * fz(t)) * fz(t) + .95 * ease(t, 3.40, 3.52) * (1 - ease(t, 3.68, 3.82)) + .17 * ease(t, 3.74, 3.9) + .06 * ease(t, 5.0, 5.4)
    L.play(lp, expr={"eyebrows-*-inner-up": lambda t: (.75 + .25 * sob(t)) * fz(t), "eyebrows-*-down": lambda t: .35 * sob(t) * fz(t), "nose-compression": lambda t: .45 * sob(t), "eye-*-slit": lambda t: .30 * sob(t), "eye-*-closure": lambda t: min(1, shut(t)), "eyebrows-right-up": lambda t: .55 * ease(t, 5.55, 5.78)}, blink=(4.72,), lid=0., speech=False)
    for v in L.h.ob["eyeR"].data.vertices: v.co.y += .0009                                    # so close, the cornea must sit behind the lids
    L.bake(st.fr); sway(L.h, .001, frames=st.fr); M = bone_mat(r, lp(4.0), "head"); eye = at(M, L.h.eR); fwd = nz(M[:3, :3] @ [0, -1., 0]); rt = K.d((1, 0, 0)); tears(st, L, eye, fwd)
    iris = [n for n in bpy.data.materials["LIDIA.iris"].node_tree.nodes if n.type == "BSDF_PRINCIPLED"][0]; iris.inputs["Specular IOR Level"].default_value = 0.
    for dx in (-.11, .11): p_ = lighting.area("pane", eye + fwd * .50 - rt * (.25 + dx) + [0, 0, .02], eye, .19, 9.0, (1., .96, .88), .30); p_.visible_diffuse = False; p_.visible_glossy = True          # two panes: a window lives in her eye, and only there
    lighting.area("key", eye + fwd * .34 - rt * .52 + [0, 0, .24], eye, .26, 6.2, (1., .90, .76)); lighting.area("rim", eye + rt * .7 + fwd * .1 + [0, 0, .25], eye, .4, 1.5, (.58, .72, .88)); lighting.area("low", eye + fwd * .5 + [0, 0, -.5], eye, .5, .28, (1., .72, .5))
    st.cam = create_extreme_closeup("CAM", eye + np.array([0, 0, -.0046]) + rt * .001, fwd - .16 * rt, .074, 105, 9., focus=eye + fwd * .010); st.look = dict(exposure=-.05, contrast=1.24, sat=1.14); st.spp = 1.0

@shot("S02")
def s02(st):
    """Black. A match enters, and with it the lower half of a face."""
    K = Car(glazing=False); lighting.sky(strength=.0007, sun=0.); L, B = Actor(cast.lidia()), Actor(cast.bianca()); hide(B.h, "hair", "brows"); rl, rb = L.rig, B.rig
    ahead = K.p((-.30, -2.5, 1.05)); g = Gaze((0, ahead)); suck = Curve((8, 0), (8.35, 1), (9, .85), (9.4, 0)); out = Curve((9.55, 0), (9.7, 1), (9.92, .45), (10.05, .1), (11.1, .05))
    def lp(t):
        P = seat(rl, K, LSEAT, -9); P.breath = .3 + .9 * ease(t, 8.1, 9.2) - 1.0 * ease(t, 9.8, 10.9); P = aim(rl, P, lambda t: K.p((-.30, -2.5, 1.12 - .10 * ease(t, 7.1, 8) + .16 * ease(t, 9.5, 10.2))), t, .9, roll=-2, seed=3); return P
    L.play(lp, expr={fa.B: .05, fa.PU: lambda t: .26 + .22 * suck(t) - .22 * ease(t, 9.6, 9.9), fa.O: lambda t: .035 + .16 * out(t), "mouth-corner-puller": .06}, blink=(7.25, 9.7))
    lips = lambda t: at(bone_mat(rl, lp(t), "head"), L.h.lips); m0 = lips(8.5); fw = K.d((0, -1, 0)); rt = K.d((1, 0, 0)); up = np.array([0, 0, 1.])
    # the cigarette hangs from the lips; its ember is 7 cm ahead
    C = props.cigarette("cig"); droop = lambda t: -13 + 5 * suck(t) + 1.2 * drift(t, 5, .8)
    def cm(t): M = bone_mat(rl, lp(t), "head"); R = np.stack([[1, 0, 0], *(np.array([[0, -np.cos(np.radians(droop(t))), np.sin(np.radians(droop(t)))], [0, np.sin(np.radians(droop(t))), np.cos(np.radians(droop(t)))]]))], 1); return M @ mat(R @ np.diag([-1, 1, 1]), L.h.lips + [.004, .006, -.0012])
    tip = lambda t: at(cm(t), (0, .085, 0)); ph.key_object(C, st.fr, cm)
    Mt = props.match("match"); F = props.flame("flame"); F.parent = None; came = Curve((6.55, 0), (7.35, .82), (8, 1), (8.95, 1), (9.55, .0)); tr = lambda t: np.array([.0011 * drift(t, 9, 2.6), .0011 * drift(t, 10, 2.2), .0013 * drift(t, 11, 2.9)])
    head = lambda t: tip(t) + (1 - came(t)) * (rt * .020 + up * -.075 + fw * .125) + up * -.0135 + tr(t); mdir = nz(rt * .42 + up * -.62 + fw * .60)
    def mm(t): z = -mdir; x = nz(np.cross(up, z)); return mat(np.stack([x, np.cross(z, x), z], 1), head(t))
    ph.key_object(Mt, st.fr, mm); lick = lambda t: 1 + .10 * drift(t, 21, 5.) + .05 * drift(t, 22, 11.); pull = lambda t: .55 * suck(t) * ease(t, 8.05, 8.3)
    def fm(t): z = nz(up + -fw * pull(t) + rt * .10 * drift(t, 23, 3.) + fw * .08 * drift(t, 24, 3.4)); x = nz(np.cross([0, 1, 0], z)); k = lick(t) * (.55 + .45 * ease(t, 6.7, 7)) * (1 - ease(t, 9.44, 9.5)); return head(t) + up * .001, Matrix(np.stack([x, np.cross(z, x), z], 1).tolist()).to_euler(), (k, k, k * (1 + .25 * drift(t, 25, 4.)))
    ph.key_object(F, st.fr, fm); lt = point("flame.light", (0, 0, 0), 1, (1, .52, .17), .007); ph.key_object(lt, st.fr, lambda t: (head(t) + up * .013, (0, 0, 0))); e = np.array([.40 * lick(f / FPS) ** 2 * (1 - ease(f / FPS, 9.4, 9.5)) * ease(f / FPS, 6.5, 6.7) for f in st.fr]); set_curves(lt.data, "LIGHT", "flick", np.array(st.fr, float), [("energy", 0, e)])
    em = bpy.data.materials["CIG.ash"].node_tree; es = [n for n in em.nodes if n.type == "BSDF_PRINCIPLED"][0].inputs["Emission Strength"]; mul = [l.from_node for l in em.links if l.to_socket == es][0]; g_ = np.array([.05 * ease(f / FPS, 8, 8.2) + 46 * (suck(f / FPS) * .9 + .16 * ease(f / FPS, 8.2, 8.5)) * ease(f / FPS, 8.05, 8.35) for f in st.fr]); set_curves(em, "NODETREE", "ember", np.array(st.fr, float), [(f'nodes["{mul.name}"].inputs[1].default_value', 0, g_)])
    def bp(t):
        P = seat(rb, K, BSEAT, -4, yaw=-22, twist=-18); P.shrug = (0, 6); P.hand["R"] = dict(p=head(t) + mdir * .10, f=nz(-rt * .62 + up * .62 - fw * .30), n=nz(-up * .45 - rt * .45 - fw * .75), pole=(-.3, .5, -1)); P.fingers["R"] = "pinch"; tipf = lambda s_: rz(P.yaw) @ ((s_[2]["finger1-3.R"] + s_[2]["finger2-3.R"]) / 2 + s_[3]["finger2-3.R"] @ (rb.Tl["finger2-3.R"] - rb.H["finger2-3.R"]) * .55) + P.pos
        return aim(rb, reach(rb, P, "R", tipf, head(t) + mdir * .034, 3), lambda t: m0, t, .5)
    B.play(bp, speech=False); L.bake(st.fr); B.bake(st.fr); area = lighting.area("rim", K.p((-.95, .35, 1.55)), m0, .5, .42, (.62, .68, .82))
    st.cam = create_extreme_closeup("CAM", m0 + fw * .036 + up * -.002, K.d((.80, -.80, -.02)), .185, 90, 15); st.cam.focus = lambda t: lips(t) + fw * .012 * (1 - 0) ; st.track = dict(ember=tip, mouth=lips); st.smoke = dict(ember=(8.4, 11.1), breath=(9.6, 11.1), gain=.55); st.spp = 1.4

@shot("S03")
def s03(st):
    """Two profiles, two planes. The question on the far one, the price on the near one."""
    K = Car(glazing=False, wild=True); exterior(); L, B = Actor(cast.lidia()), Actor(cast.bianca()); rl, rb = L.rig, B.rig; road = K.p((.2, -8, 1.15)); roadL = K.p((-.5, -8, 1.05)); eB, eL = K.p((.385, .0, 1.2)), K.p((-.385, .0, 1.17))
    gB = Gaze((0, road), (99, road));                                        # she negotiates without ever looking at her
    gL = Gaze((0, roadL), (11.3, K.p((-.2, -3, .85))), (13.55, K.p((.30, -.65, 1.16))), (15.35, roadL))
    puff = Curve((9.0, 0), (9.35, 0), (10.05, 1), (10.65, 1), (11.25, 0)); suck = Curve((10.0, 0), (10.2, 1), (10.6, .9), (10.75, 0)); out = Curve((11.0, 0), (11.15, 1), (11.5, .3))
    rest = K.p((-.60, -.33, .94))
    def lp(t):
        P = seat(rl, K, LSEAT, -13, yaw=2); P.breath = .25 + .9 * ease(t, 10.1, 10.8) - .9 * ease(t, 10.95, 11.6) + .25 * breath(t, .22); P = aim(rl, P, gL, t, .8, roll=-3, seed=3); k = puff(t); M = bone_mat(rl, P, "head"); lip = at(M, L.h.lips); f0, n0 = nz(K.d((.25, -.75, .55))), nz(K.d((.8, .3, -.4))); f1, n1 = nz(M[:3, :3] @ np.array([.55, -.10, .85])), nz(M[:3, :3] @ np.array([.18, 1, .06])); f, n = nz(lerp(f0, f1, k)), nz(lerp(n0, n1, k))
        P.hand["R"] = dict(p=rest, f=f, n=n, pole=(-.75, .25, -1)); P.fingers["R"] = "cig"; off = cig_offset(rl, "R", .034); fil = lambda s_: at(bone_mat(rl, P, "finger2-1.R", s_), off[:3, 3]); goal = lerp(rest + K.d((.03, -.09, .06)), lip + M[:3, :3] @ np.array([-.004, -.004, 0]), k) + .004 * np.array([drift(t, 31, .5), drift(t, 32, .4), drift(t, 33, .6)]) * (1 - k); reach(rl, P, "R", fil, goal, 3)
        P.arm["L"] = (76, 18, 58); P.fingers["L"] = "relax"; return P
    L.play(lp, expr={fa.PU: lambda t: .42 * puff(t) * (1 - ease(t, 10.7, 10.9)) + .30 * out(t), fa.O: lambda t: .04 * puff(t) + .13 * out(t), fa.C: lambda t: .10 + .28 * ease(t, 14.9, 15.4), "eyebrows-*-up": lambda t: .35 * ease(t, 13.7, 14.0) * (1 - ease(t, 15.2, 15.8))}, blink=(9.2, 11.25, 13.5, 15.45), lid=.20)
    def bp(t):
        P = seat(rb, K, BSEAT, -5); P.breath = .5 * breath(t, .2, 1, 2); P = aim(rb, P, gB, t, .72, seed=5, micro=.5); lap = K.p((.385, -.30, .78)); P.hand = dict(L=dict(p=lap + K.d((.07, .02, 0)), f=K.d((-.75, -.6, .05)), n=(0, 0, -1), pole=(.8, .4, -1)), R=dict(p=lap + K.d((-.07, .04, .012)), f=K.d((.75, -.6, .05)), n=(0, 0, -1), pole=(-.8, .4, -1))); return P
    B.play(bp, expr={"eyebrows-*-down": .12, fa.B: .10}, blink=(10.9, 12.4, 15.0), lid=.52); L.bake(st.fr); B.bake(st.fr); C = props.cigarette("cig", L=.066); L.hold(C, st.fr, "finger2-1.R", cig_offset(rl, "R", .034)); bag = props.handbag("bag"); bag.location = K.p((.385, -.30, .585)); bag.rotation_euler = (0, 0, math.radians(K.yaw))
    c = K.p((-2.55, -1.42, 1.17)); st.cam = create_anamorphic_camera("CAM", c, K.p((-.13, -.10, 1.135)), 82, 2.6); animate_dolly(st.cam, c, c + K.d((.10, .05, 0)), 9, 16); dB = float((eB - c) @ nz(K.p((-.09, -.12, 1.115)) - c)); animate_rack_focus(st.cam, [(9.0, eB), (12.10, eB), (12.62, eL), (16, eL)])
    st.track = dict(ember=lambda t: at(bone_mat(rl, lp(t), "finger2-1.R") @ cig_offset(rl, "R", .034), (0, .068, 0)), mouth=lambda t: at(bone_mat(rl, lp(t), "head"), L.h.lips)); st.smoke = dict(ember=(8, 17), breath=(11.0, 11.7)); lighting.area("fill", K.p((-1.7, -1.9, 1.6)), eL, 1.2, 9, (1., .93, .84)); st.spp = 1.3; sway(L.h, .002, frames=st.fr)

@shot("S04")
def s04(st):
    """Architecture first. The petrol-green car is a comma in a page of stone."""
    K = Car(pos=(9.5, -31., -.12), yaw=90.); exterior(trees=[environment.TREES[0]]); L, B = Actor(cast.lidia()), Actor(cast.bianca()); road = K.p((0, -8, 1.1))
    for A, s_, g in ((L, LSEAT, -9), (B, BSEAT, -5)): A.play(lambda t, A=A, s_=s_, g=g: aim(A.rig, seat(A.rig, K, s_, g), lambda t: road, t, .7), lid=.1); A.bake(st.fr)
    st.cam = create_architectural_composition("CAM", (-2.0, -148., 1.75), 0., 66, .118, 11, 0., 118.); st.static = True; st.spp = .8; st.track = {}

@shot("S05")
def s05(st):
    """Macro: three banknotes change hands, and a clause is added."""
    K = Car(glazing=False); exterior(); L, B = Actor(cast.lidia()), Actor(cast.bianca()); rl, rb = L.rig, B.rig; Z = np.array([0, 0, 1.]); O = K.p((-.02, -.30, .80)); come = Curve((21.7, 0), (22.6, .93), (22.95, 1), (30, 1)); give = Curve((23.0, 0), (23.35, 1)); LET = 24.35
    def lp(t):                                                                     # an open palm that does not beg: it receives
        P = seat(rl, K, LSEAT, -4, twist=10); P.hand["L"] = dict(p=O + np.array([0, 0, -.004 * ease(t, 22.85, 23.0) + .0015 * drift(t, 3, .7)]) + K.d((-.022, .010, .012)) * ease(t, 24.5, 25.05), f=nz(K.d((.72, -.62, .10))), n=nz(Z + K.d((0, .25, 0))), pole=(.7, .3, -1), grip=(.085, .0, 0)); P.fingers["L"] = blend_hand("flat", "grip", -.14); return aim(rl, P, lambda t: O, t, .8)
    def lay(t, i):
        """Where note i lies on her palm: centre and axes (x towards Bianca, z out of the palm)."""
        q = bone_mat(rl, lp(t), "wrist.L") @ hand_frame(rl, "L", .030, .0288 + .0016 * i); z = nz(q[:3, 2] - .24 * q[:3, 1]); x = K.d((.985, .17, 0)); x = nz(x - z * (x @ z)); return q[:3, 3] + x * (.034 + .004 * i), x, z
    away = lambda t: K.d((.25, .04, .115)) * (1 - come(t)) + Z * .010 * math.sin(math.pi * come(t))
    nt = [props.banknote(f"lira{i}", i, .006 + .002 * i) for i in range(3)]
    def bp(t):                                                                     # thumb and forefinger hold the far end until the clause is spoken
        c, x, z = lay(min(t, LET), 1); goal = c + x * .062 + away(t) + K.d((.085, .02, .045)) * ease(t, LET + .06, 25.05); P = seat(rb, K, BSEAT, 2, twist=-14); P.hand["R"] = dict(p=goal + K.d((.06, .03, .03)), f=nz(K.d((-.84, -.36, -.30))), n=nz(K.d((-.20, .30, -1))), pole=(-.6, .5, -1), grip=(.10, .02, 0)); P.fingers["R"] = blend_hand("pinch", "relax", .6 * ease(t, LET - .02, LET + .20))
        tipf = lambda s_: rz(P.yaw) @ ((s_[2]["finger1-3.R"] + s_[2]["finger2-3.R"]) / 2 + s_[3]["finger2-3.R"] @ (rb.Tl["finger2-3.R"] - rb.H["finger2-3.R"]) * .7) + P.pos; return aim(rb, reach(rb, P, "R", tipf, goal, 4), lambda t: O, t, .7)
    B.play(bp, speech=False); L.play(lp, speech=False); L.bake(st.fr); B.bake(st.fr)
    def note(i):
        def f(t):
            c, x, z = lay(t, i); th = math.radians((i - 1) * 8 * give(t)); y = np.cross(z, x); X = x * math.cos(th) + y * math.sin(th); piv = c + x * .062; return mat(np.stack([X, np.cross(z, X), z], 1), piv - X * .062 + away(t))
        return f
    for i, n in enumerate(nt): ph.key_object(n, st.fr, note(i))
    bag = props.handbag("bag"); bag.location = K.p((.34, -.26, .60)); bag.rotation_euler = (0, 0, math.radians(K.yaw + 14)); c = O + K.d((-.10, -.36, .45)); st.cam = create_anamorphic_camera("CAM", c, O + K.d((.055, .01, .022)), 55, 7); animate_dolly(st.cam, c, c + K.d((.02, .035, -.025)), 22, 25); st.cam.focus = O + K.d((.04, 0, .03)); lighting.area("fill", K.p((-.6, -1.5, 1.8)), O, .9, 7, (1., .92, .80)); lighting.area("glove", O + K.d((.50, -.30, .55)), O + K.d((.14, .02, .05)), .34, 9, (1., .93, .84)); st.spp = 1.2                 # a cool sheen, or black leather vanishes against black silk

# ===================================================================== SCENA II
@shot("S07")
def s07(st):
    """From inside the handbag: two faces look down at us as if into a grave."""
    K = Car(glazing=False); exterior(); L, B = Actor(cast.lidia()), Actor(cast.bianca()); rl, rb = L.rig, B.rig; bag = props.handbag("bag", size=(.32, .140, .185)); o = K.p((.05, -.34, .60)); T_ = rz(K.yaw) @ rx(-24); up = T_[:, 2]; bag.location = o; bag.rotation_euler = Matrix(T_.tolist()).to_euler(); lens = o + up * .026; [setattr(q, "hide_render", True) for q in bpy.data.objects if q.name.startswith(("CAR.wheel", "CAR.horn", "CAR.spoke", "CAR.hubw", "CAR.col", "CAR.visor"))]
    for q in bag.children:
        if "handle" in q.name: q.hide_render = True
    dip = Curve((27.0, 0), (27.75, 0), (28.5, .95), (29.0, .80), (29.5, 1), (30.35, 1), (31.1, 0), (33, -.2)); sx = Curve((27.7, 0), (28.5, .3), (29.0, -.45), (29.5, .85), (31, .6)); gB = Gaze((0, lens), (30.9, K.p((-.2, -.2, 1.10)))); gL = Gaze((0, lens), (28.55, K.p((.30, -.12, 1.08))), (29.25, lens), (30.95, K.p((.2, -.30, .90))))
    ln = Curve((27, 0), (27.9, 1), (33, 1))
    def lp(t): P = seat(rl, K, LSEAT, 4 + 10 * ln(t), yaw=-6, twist=26); P.spine = (24 + 5 * ln(t), 13 + 6 * ln(t), 14); P.hip = np.array([.03, 0, 0]); P.breath = .4 * breath(t, .24); P.arm["L"] = (70, 20, 40); return aim(rl, P, gL, t, .85, roll=-9, seed=3)
    def bp(t):
        P = seat(rb, K, BSEAT, 2); P.hip = np.array([0, -.013, .008]); P.spine = (43.3, 1, -10); P.breath = .4 * breath(t, .2, 1, 2); P = aim(rb, P, gB, t, .88, roll=-3, seed=5, micro=.6); k = dip(t); a = K.d((1, 0, 0)); P.hand["R"] = dict(p=o + a * (.085 + .040 * sx(t)) - T_[:, 1] * .012 + up * (.42 - .245 * k), f=nz(-up + a * -.18), n=nz(a * -.9 + T_[:, 1] * .3), pole=(-.8, .7, .2), grip=(.10, .0, 0)); P.fingers["R"] = blend_hand("relax", "pinch", ease(t, 29.3, 29.8)); P.hand["L"] = dict(p=o + a * .215 + up * .13, f=nz(K.d((-.25, -.95, .1))), n=K.d((-1, .2, 0)), pole=(.9, .3, -1)); P.fingers["L"] = "grip"; return P
    L.play(lp, expr={"eyebrows-*-up": lambda t: .30 * ease(t, 28.6, 29.1), fa.C: .12}, blink=(27.6, 29.2, 31.2), lid=.05); B.play(bp, expr={"eyebrows-*-down": .15}, blink=(28.1, 30.8), lid=.05); L.bake(st.fr); B.bake(st.fr); f = props.photo("foto", True); PB = dict(zip(st.fr, B.P)); side = mat(np.stack([up, K.d((1, 0, 0)), np.cross(up, K.d((1, 0, 0)))], 1), o + K.d((.06, 0, 0)) + T_[:, 1] * .050 + up * .062)
    def fm(t):
        M = bone_mat(rb, PB[round(t * FPS)], "wrist.R") @ hand_frame(rb, "R", .105, .022, .015, np.array([[0, 1, 0], [1, 0, 0], [0, 0, -1.]]).T); return M if t > 29.75 else side if t < 29.6 else lerp(side, M, ease(t, 29.6, 29.75))
    ph.key_object(f, st.fr, fm); st.cam = create_anamorphic_camera("CAM", lens, lens + up, 18.5, 5.6, focus=.55); lp_ = lipstick("rossetto"); lp_.location = o + K.d((-.105, 0, 0)) - T_[:, 1] * .035 + up * .016; lp_.rotation_euler = (1.2, .3, .6); lighting.area("bounce", K.p((0, -.95, 1.18)), K.p((0, 0, 1.12)), .8, 26, (1., .93, .84)); st.look = dict(exposure=.35); st.spp = 1.4

def lipstick(name):
    from wardrobe import lathe; g = mt.metal("LC.brass", "c8a04e", .14); r = mt.simple("LC.rossetto", "a8121f", .28, coat=.3); a = lathe(name + ".b", [(.0002, 0), (.0085, 0), (.0088, .001), (.0088, .030), (.0076, .031), (.0076, .044), (.0002, .044)], g, 28); b = lathe(name + ".r", [(.0060, .040), (.0061, .056), (.0052, .060), (.0002, .063)], r, 24); return props.group(name, [a, b])

@shot("S08", "S18", "E7", "E8", "E9", "F7", "F8", "F9")
def s08(st):
    """The photograph. In S08 it is Bianca's copy; in S18 the very same frame, whole."""
    full = st.id in ("S18", "E9", "F9"); t0 = st.t0; props.PRINT = {"S": "fotografia.png", "E": "fotografia_anello.png", "F": "fotografia_mano.png", "E7": "fotografia_anello_grande.png", "F7": "fotografia_mano_grande.png"}.get(st.id, {"S": "fotografia.png", "E": "fotografia_anello.png", "F": "fotografia_mano.png"}[st.id[0]])
    if full:
        exterior(); c0 = np.array([21.2, 15.6, 1.18]); X, Y, Zc = np.array([1., 0, 0]), nz([0, .35, 1.]), nz([0, -1, .35]); B = Actor(cast.bianca()); r = B.rig; S, sg = "R", 1; hx = props.PHOTO_W / 2
        body = dict(pos=c0 + [-.03, -.42, -c0[2]], yaw=180.)
    else:
        K = Car(glazing=False); exterior(); c0 = K.p((-.27, -.34, 1.0)); X, Y, Zc = K.d((-1, 0, 0)), nz(K.d((0, -.42, 1.))), nz(K.d((0, 1, .42))); A = Actor(cast.lidia()); r = A.rig; hx = props.PHOTO_W * props.CUT / 2
    f = props.photo("foto", not full); sh = lambda t: .0016 * np.array([drift(t, 1, .5), drift(t, 2, .45), drift(t, 3, .55)]); arrive = lambda t: 0. if st.id in ("E7", "F7") else 1 - ease(t, t0 - .2, t0 + .55)
    R0 = np.stack([X, Y, Zc], 1); pose = lambda t: mat(Ro.from_rotvec(X * np.radians(26 * arrive(t) + 1.2 * drift(t, 4, .4)) + Y * np.radians((150 if full else 0) * (1 - ease(t, t0 + .05, t0 + .95)) + 1.6 * drift(t, 5, .35))).as_matrix() @ R0, c0 + sh(t) + (-Y * .10 - Zc * .02) * arrive(t)); ph.key_object(f, st.fr, pose)
    def grip(P, S, t, side, low):
        if full:                                                              # solved numerically: thumb on the face of the print, four fingers behind it, nothing through it
            M = pose(t); Rg = M[:3, :3] @ Ro.from_rotvec([-.1524, -.8733, .6386]).as_matrix(); f0 = nz([-.80, .52, -.10]); n0 = np.array([-.15, .10, 1.]); P.hand[S] = dict(p=at(M, (.1512, -.0452, .0467)), f=Rg @ f0, n=Rg @ nz(n0 - f0 * (n0 @ f0)), pole=(-.8, .3, -1)); P.fingers[S] = dict(c={1: (-10, 33, 1), 2: (21.5, 28.9, 26.6), 3: (22.5, 30.9, 26.6), 4: (24.5, 31.9, 26.6), 5: (27.5, 32.9, 26.6)}, s={}); return P
        M = pose(t); sx = -1 if side < 0 else 1; P.hand[S] = dict(p=at(M, (sx * (hx + .06), low, -.02)), f=nz(M[:3, :3] @ np.array([-sx * .80, .52, -.10])), n=nz(M[:3, :3] @ np.array([-sx * .15, .10, 1.])), pole=((-1 if S == "R" else 1) * .8, .3, -1)); P.fingers[S] = dict(c={1: (18, 14, 12), 2: (20, 26, 14), 3: (24, 30, 16), 4: (30, 36, 18), 5: (36, 40, 20)}, s={}); tipf = lambda s_: rz(P.yaw) @ (s_[2][f"finger2-3.{S}"] + s_[3][f"finger2-3.{S}"] @ (r.Tl[f"finger2-3.{S}"] - r.H[f"finger2-3.{S}"]) * .4) + P.pos; return reach(r, P, S, tipf, at(M, (sx * (hx - .020), low + .012, -.0085)), 3)
    if full:
        def bp(t): P = Pose(pos=body["pos"], yaw=body["yaw"], spine=(6, 0, 0)); P = aim(r, P, lambda t: c0, t, .7); return grip(P, "R", t, 1, -.028)
        B.play(bp, speech=False); B.bake(st.fr)
        for n, o in B.h.ob.items():                                          # her own eyes: only the glove belongs in the picture, the rest still throws its shadow
            if n != "gloves": o.visible_camera = False
    else:
        def lp(t): P = seat(r, K, LSEAT, -2, twist=8); P = aim(r, P, lambda t: c0, t, .8); return grip(P, "R", t, -1 if X @ K.d((-1, 0, 0)) < 0 else 1, -.026)
        A.play(lp, speech=False); A.bake(st.fr); hide(A.h, "hair", "brows"); B = Actor(cast.bianca()); rb = B.rig; hide(B.h, "hair"); tapk = Curve((32, 0), (33.35, 0), (33.9, 1), (35.0, 1), (35.75, 0)); target = lambda t: at(pose(t), (-.004 + .006 * ease(t, 34.2, 34.9), .012 - .006 * ease(t, 34.2, 34.9), .006 + .012 * (1 - tapk(t))))
        if st.id in ("E8", "F8"): tapk = lambda t: 0.; target = lambda t: at(pose(t), (-.05, .0, .03))                                          # second cut: nobody points until somebody asks
        if st.id in ("E7", "F7"): tapk = Curve((32, 0), (35.35, 0), (35.80, 1), (36.30, 1), (36.44, .82), (36.58, 1), (39, 1)); target = lambda t: at(pose(t), (-.0012, .0072, .0050 + .012 * (1 - tapk(t))))
        def bp(t):
            P = seat(rb, K, BSEAT, 4, twist=-26); P.spine = (8, 4, -26); P.hand["R"] = dict(p=c0 + K.d((.16, .06, .02)), f=nz(K.d((-.86, -.36, .16))), n=nz(K.d((-.2, -.35, -1))), pole=(-.6, .7, -1)); P.fingers["R"] = dict(c={1: (28, 30, 20), 2: (8, 12, 8), 3: (62, 76, 44), 4: (70, 84, 48), 5: (74, 86, 48)}, s={}); tipf = lambda s_: rz(P.yaw) @ (s_[2]["finger2-3.R"] + s_[3]["finger2-3.R"] @ (rb.Tl["finger2-3.R"] - rb.H["finger2-3.R"])) + P.pos; return aim(rb, reach(rb, P, "R", tipf, lerp(target(t) + K.d((.24, .10, -.02)), target(t), tapk(t)), 3), lambda t: c0, t, .6)
        B.play(bp, speech=False); B.bake(st.fr); lighting.area("fill", K.p((-.9, .6, 1.5)), c0, .7, 4.5, (1., .93, .84))
    d = .40; st.cam = create_anamorphic_camera("CAM", c0 + Zc * d + Y * .01, c0 + (X * .0) + Y * .002, 62, 4.5, focus=c0); st.cam.loc = (lambda a, b: lambda t: lerp(a, b, ease(t, st.t0, st.t1)))(c0 + Zc * d, c0 + Zc * (d - (.075 if full else .025))); st.spp = 1.1
    if full: st.look = dict(exposure=-.62, contrast=1.34, sat=1.25)
    if st.id in ("E7", "F7"): h_ = c0 + X * .0052 + Y * .0112; st.cam = create_anamorphic_camera("CAM", h_ + Zc * .100 - Y * .008, h_ - X * .0030, 100, 14, focus=h_); st.cam.loc = (lambda a, b: lambda t: lerp(a, b, ease(t, 34.6, 38.2)))(h_ + Zc * .102 - Y * .008, h_ + Zc * .092 - Y * .008)

@shot("S09")
def s09(st):
    """The rear-view mirror. Lidia understands, and checks her lipstick before answering."""
    K = Car(glazing=False); exterior(); L, B = Actor(cast.lidia()), Actor(cast.bianca()); rl, rb = L.rig, B.rig; M = automobile.mirror(w=.170, h=.052); M.location = K.p((-.045, -.40, 1.272)); m = np.array(M.location); cp = K.p((.015, .66, 1.215)); road = K.p((.3, -6, 1.1))
    from automobile import tube; stalk = tube("CAR.stalk", [m + K.d((0, -.02, .0)), m + K.d((.01, -.03, .05)), m + K.d((.01, .02, .115))], .006, mt.metal("CAR.chrome", "d9dadb", .06), 10)
    gL = Gaze((0, K.p((.17, -.50, 1.18))), (41.35, m + K.d((.02, 0, 0))), (42.95, K.p((-.2, -3, 1.0))), (43.45, K.p((.27, -.36, 1.22))), (44.05, m), (45.75, K.p((.24, -.36, 1.2)))); gB = Gaze((0, road), (38.2, K.p((-.32, -.22, 1.14))), (39.9, road), (41.05, K.p((-.32, -.24, 1.14))), (44.3, K.p((.1, -3, 1.05))), (45.2, K.p((-.32, -.24, 1.14))))
    press = Curve((44.2, 0), (44.45, 1), (44.62, .2), (44.8, .9), (44.95, 0)); lean = Curve((37, .86), (41.3, .88), (41.9, .92), (43.8, .92), (44.25, 1.), (45.0, 1.), (45.8, .90))
    def lp(t): P = seat(rl, K, LSEAT, 0, yaw=0, twist=10); k = lean(t); P.spine = (13 + 15 * k, -5 * k, 10 + 4 * k); P.breath = .5 * breath(t, .22); P.hand["L"] = dict(p=K.p((-.16, -.20, .66)), f=K.d((.3, -1, -.1)), n=(0, 0, -1), pole=(.6, .5, -1)); return aim(rl, P, gL, t, .92, roll=-3 * k, seed=3)
    L.play(lp, expr={fa.B: lambda t: .75 * press(t), fa.O: lambda t: .10 * ease(t, 43.95, 44.1) * (1 - ease(t, 44.15, 44.4)), "eyebrows-*-up": lambda t: .55 * ease(t, 43.35, 43.65) * (1 - ease(t, 44.3, 44.9)) + .3 * ease(t, 44.95, 45.2), fa.C: lambda t: .30 * ease(t, 43.4, 43.9) * (1 - ease(t, 44.05, 44.25))}, blink=(38.4, 40.95, 42.9, 45.65), lid=.04)
    def bp(t): P = seat(rb, K, BSEAT, -4); P.breath = .5 * breath(t, .2, 1, 2); lap = K.p((.40, -.30, .76)); P.hand = dict(L=dict(p=lap + K.d((.07, .0, 0)), f=K.d((-.75, -.6, .05)), n=(0, 0, -1), pole=(.8, .4, -1)), R=dict(p=lap + K.d((-.07, .02, .012)), f=K.d((.75, -.6, .05)), n=(0, 0, -1), pole=(-.8, .4, -1))); return aim(rb, P, gB, t, .80, seed=5, micro=.5)
    B.play(bp, expr={"eyebrows-*-down": lambda t: .15 + .2 * ease(t, 41.6, 42.2)}, blink=(39.0, 41.9, 44.7), lid=.45); L.bake(st.fr); B.bake(st.fr); tf = 44.5 if len(st.fr) > 40 else st.fr[1] / FPS; face = lambda t: at(bone_mat(rl, lp(t), "head"), L.h.lips * .55 + L.h.eyec * .45); ref = lerp(face(38.5), face(44.5), .55)
    st.cam, n = create_reflection_shot("CAM", cp, M, ref, 50, 2.6, target=cp + nz(m - cp) + K.d((.200, 0, -.020))); fl = st.cam.focus; dm = float(np.linalg.norm(cp - m)); ax = nz(cp + nz(m - cp) * 1.0 + K.d((.200, 0, -.020)) - cp); st.cam.focus = lambda t: (dm + float(np.linalg.norm(face(t) - m))) * float(nz(m - cp) @ ax)
    sway(L.h, .002, frames=st.fr); lighting.area("bounce", K.p((-.1, -1.5, 1.35)), K.p((-.2, 0, 1.15)), .8, 8, (1., .94, .86)); st.spp = 1.4

def glasses_rest(h, dz=-.002):
    n = h.skin.P; m = (np.abs(n[:, 0]) < .004) & (np.abs(n[:, 2] - h.eyec[2] - .002) < .006); return np.array([0, float(n[m][:, 1].min()) - .0045, float(h.eyec[2]) + dz])
def two_hands(rig, P, G, k, w=.078):
    """Both hands hold the temples of a pair of glasses whose matrix is G; k = grip weight per hand."""
    for S, sg in (("L", 1), ("R", -1)):
        if not k[S]: continue
        P.hand[S] = dict(p=at(G, (sg * (w + .05), -.02, -.07)), f=nz(G[:3, :3] @ np.array([-sg * .42, .25, .85])), n=nz(G[:3, :3] @ np.array([-sg * .80, .10, -.45])), pole=(sg * .75, .1, -1)); P.fingers[S] = "pinch"
        tipf = lambda s_, S=S: rz(P.yaw) @ ((s_[2][f"finger1-3.{S}"] + s_[2][f"finger2-3.{S}"]) / 2 + s_[3][f"finger2-3.{S}"] @ (rig.Tl[f"finger2-3.{S}"] - rig.H[f"finger2-3.{S}"]) * .5) + P.pos; reach(rig, P, S, tipf, at(G, (sg * w, .018, .004)), 3)
    return P

@shot("S10")
def s10(st):
    """Down goes the shutter: the glasses, the line, and then nothing for as long as it can be borne."""
    K = Car(glazing=False); exterior(); L, B = Actor(cast.lidia()), Actor(cast.bianca()); rl, rb = L.rig, B.rig; road = K.p((.42, -7, 1.12)); g = Gaze((0, K.p((.34, -.5, .9))), (46.55, road)); G0 = glasses_rest(B.h); up = Curve((45.8, 0), (46.95, 1)); gl = cast.black_glasses("BIANCA.glasses"); off = Curve((47.0, 0), (47.55, 1))
    def body(t): P = seat(rb, K, BSEAT, -4); P.breath = .5 * breath(t, .2, 1, 2) + .4 * ease(t, 46.4, 47.0) - .4 * ease(t, 47.2, 48.6); return aim(rb, P, g, t, .82, seed=5, micro=.35 * (1 - .6 * ease(t, 48.4, 48.8)))
    def Gm(t):
        H = bone_mat(rb, body(t), "head"); k = up(t); q = 1 - k; return H @ mat(rx(-24 * q), G0 + np.array([0, -.115 * np.sin(np.pi * min(1, q * .5 + .0)) , -.155 * q]))
    ph.key_object(gl, st.fr, Gm)
    def bp(t):
        P = body(t); k = off(t); lap = {"L": K.p((.52, -.30, .80)), "R": K.p((.27, -.30, .80))}
        two_hands(rb, P, Gm(t), dict(L=1, R=1))
        for S, sg in (("L", 1), ("R", -1)): h = P.hand[S]; h["p"] = lerp(h["p"], lap[S], k) + K.d((sg * .05, -.09, 0)) * np.sin(np.pi * k); h["f"] = nz(lerp(h["f"], K.d((-sg * .7, -.7, 0)), k)); h["n"] = nz(lerp(h["n"], (0, 0, -1), k)); P.fingers[S] = blend_hand("pinch", "relax", k)
        return P
    B.play(bp, expr={"eyebrows-*-down": lambda t: .15 + .1 * ease(t, 48.4, 48.7), fa.B: lambda t: .18 * ease(t, 48.5, 48.8), "eye-*-closure": lambda t: .66 * (1 - ease(t, 46.7, 47.0))}, blink=(), lid=.16); L.play(lambda t: aim(rl, seat(rl, K, LSEAT, -10), lambda t: K.p((.34, -.1, 1.2)), t, .85, seed=3), expr={"eyebrows-*-up": .25}, blink=(47.9,), speech=False); L.bake(st.fr); B.bake(st.fr)
    e = at(bone_mat(rb, body(47.5), "head"), B.h.eyec); c = K.p((.70, -1.45, 1.225)); st.cam = create_anamorphic_camera("CAM", c, e + K.d((-.05, 0, -.052)), 74, 2.6, focus=e + K.d((0, -.03, 0))); lighting.area("fill", K.p((1.3, -1.3, 1.7)), e, .9, 6, (1., .94, .86)); st.spp = 1.2

# ===================================================================== the cemetery set-ups
PY = 6.0                                                              # the procession walks along y = 6 towards -X
def travel(t):
    """Distance walked by the cortege; it halts when Lidia reaches the coffin."""
    v, a, b, c = .75, 49.75, 57.7, 58.5; u = np.clip(t - b, 0, c - b); return v * (min(t, b) - a) + v * (u - u * u / (2 * (c - b)))
bx = lambda t: 4.3 - travel(t)
BX = bx(60.)
PLACE = dict(PRETE=(-3.2, 0), M1=(-.80, .60), M2=(-.80, -.60), M3=(.80, .60), M4=(.80, -.60), BIANCA=(2.35, -.10), OCCHIALI=(3.35, -.95), ANZIANA=(3.6, .55), F1=(4.0, 1.25), ALBERTO=(4.7, 1.9), CIGLIO=(4.6, -.55), F2=(5.3, .35), CALZA=(5.75, -1.05), RISATA=(6.1, -.2), F3=(6.6, .95), M5=(6.9, .15), F4=(7.3, -.75), M6=(8.0, .35))
spot = lambda k, t=60.: np.array([bx(t) + PLACE[k][0], PY + PLACE[k][1], 0.])
AW, BW = np.array([15.42, 15.92, 0]), np.array([14.44, 15.92, 0])     # Alberto and Bianca at the wall
fwd = lambda yaw: np.array([math.sin(math.radians(yaw)), -math.cos(math.radians(yaw)), 0.])
heading = lambda d: math.degrees(math.atan2(d[0], -d[1]))

def make(key, sub=1, sway_=False):
    k = key.lower(); return Actor(cast.mourner(key, sub, sway_) if key in cast.CROWD else cast.lidia(sub, sway_) if k == "lidia" else getattr(cast, k)(sub))
def feet(rig, P, spread=.085, yaw=7, adv=(0, 0)):
    ank = rig.H["foot.L"][2] + rig.heel * .8; R = rz(P.yaw); P.hip = np.array([0, 0, rig.heel * .8 - .006]) + np.asarray(getattr(P, "shift", (0, 0, 0)), float)
    for S, sg, a in (("L", 1, adv[0]), ("R", -1, adv[1])): P.foot[S] = dict(p=np.asarray(P.pos) + R @ np.array([sg * spread, -a, ank]), yaw=sg * yaw)
    return P
def stand(rig, pos, yaw, t=0., seed=1, spread=.085, **k):
    P = Pose(pos=np.array(pos, float), yaw=yaw, **{a: b for a, b in k.items() if a != "shift"}); P.shift = np.asarray(k.get("shift", (0, 0, 0)), float) + np.array([.004 * drift(t, seed + 3, .12), 0, 0]); P.breath = .5 * breath(t, .22, 1, seed)
    if "spine" not in k and "pelvis" not in k: c = 1 if seed % 2 else -1; P.pelvis = (0, 2.6 * c, 2 * c); P.spine = (1.5, -4.2 * c, -3 * c); P.shift = P.shift + np.array([.022 * c, 0, -.006])         # contrapposto
    return feet(rig, P, spread)
def clasp(rig, P, z=.98, y=-.21, bagged=False):
    """Hands folded in front, the default of every funeral."""
    R = rz(P.yaw); c = np.asarray(P.pos) + R @ np.array([0, y, z * rig.H["head"][2] / 1.55]); P.hand = dict(L=dict(p=c + R @ np.array([.075, .02, .01]), f=R @ nz([-.85, -.40, -.30]), n=R @ nz([-.2, .9, -.2]), pole=(.26, .62, -1)), R=dict(p=c + R @ np.array([-.075, -.012, .018]), f=R @ nz([.85, -.40, -.30]), n=R @ nz([.2, .9, -.2]), pole=(-.26, .62, -1))); P.fingers = dict(L="relax", R="relax"); P.shrug = (-4., -4.); return P
def marcher(A, key, seed, gaze=None, hands="clasp", phase=None):
    r = A.rig; ph0 = np.random.default_rng(seed).random() if phase is None else phase; off = PLACE[key]
    def f(t):
        P = Pose(); b, c = walk_pose(r, P, t, ((4.3 + off[0], PY + off[1]), -90, travel), speed=.75, phase=ph0, lift=.045, sway=.7); st = ease(t, 58.2, 58.8); ank = r.H["foot.L"][2] + r.heel * .8
        for S in "LR": h = P.foot[S]; h["p"] = lerp(h["p"], np.r_[h["p"][:2], ank], st); h["pitch"] *= 1 - st
        P.breath = .4 * breath(t, .22, 1, seed); a = b["arm"] * 9
        if hands == "clasp": clasp(r, P)
        elif hands in ("L", "R"):
            sy = PY + (.31 if off[1] > 0 else -.31); P.hand[hands] = dict(p=np.array([P.pos[0] - .04, sy, 1.0]), f=nz([-.95, -.2 * np.sign(off[1]), -.1]), n=(0, 0, -1), pole=((1 if hands == "L" else -1) * .9, .5, -.6)); P.fingers[hands] = "flat"; o = "R" if hands == "L" else "L"; P.arm[o] = (80, a if o == "R" else -a, 16)
        else: P.arm = dict(L=(87, -a, 14), R=(87, a, 14))
        g = gaze(t) if gaze else P.pos + np.array([-6, .3 * drift(t, seed, .1), 1.0]); return aim(r, P, lambda t: g, t, .85, seed=seed)
    return f
def cortege(st, keys, sub=1, lod=0, dens=1., gaze=None, coffin=True, phase=None):
    if QUICK: keys = [k for k in keys if k in QUICK.split(",")]
    surfaces.LOD, gr.DENSITY = lod, dens; out = {}
    for i, k in enumerate(keys):
        A = make(k, sub); hands = {"M1": "L", "M3": "L", "M2": "R", "M4": "R", "ALBERTO": "free", "PRETE": "clasp", "M5": "free", "M6": "free"}.get(k, "clasp")
        if k == "OCCHIALI" or k == "BIANCA": g = cast.black_glasses(k + ".gl"); cast.wear_glasses(A.h, g)
        A.play(marcher(A, k, 10 + i, (lambda t, k=k: gaze(k, t)) if gaze else None, hands, phase), speech=False, blink=tuple(np.random.default_rng(i).uniform(st.t0, st.t1, 2))); A.bake(st.fr); out[k] = A
    surfaces.LOD, gr.DENSITY = 0, 1.
    if coffin:
        c, b = props.coffin("bara"), props.bier("carro")
        for o, z in ((c, .622), (b, 0.)): ph.key_object(o, st.fr, lambda t, z=z: ((bx(t), PY, z), (0, 0, math.radians(90))))
    return out

@shot("S11")
def s11(st):
    """A static page: stone above, a line of black figures below, and one sheet of newspaper that will not stay down."""
    exterior(trees=environment.TREES[:1] + environment.TREES[5:6] + environment.TREES[10:], east=False); cortege(st, list(PLACE), lod=1, dens=.16)
    def wind(t, P):
        """Two tugs, then one long gust that carries it off against the direction of the procession."""
        z = P[:, 2:3] + .12; g = 3.2 * max(0, math.sin((t - 50.0) * 8)) * (t < 50.8) + 9.0 * ease(t, 50.95, 51.35) * (1 - .80 * ease(t, 53.9, 55.2)) * (.80 + .20 * math.sin((t - 51) * 3.1)); s = .45 * np.sin(P[:, :1] * 7 + t * 6 + P[:, 1:2] * 3)
        return np.concatenate([g * np.clip(z / .25, .30, 1.) * (.55 + .25 * s), .8 * np.sin(t * 2.2 + P[:, :1] * 3) * (g > 3.5), g * (.62 + .45 * s) * np.exp(-np.clip(z, 0, 9) / (1.15 + .5 * math.sin((t - 51) * 2.3)))], 1)
    fr = list(range(st.fr[0] - 1, st.fr[-1] + 2)); pts, nx, ny = ph.paper_sim(fr, (-6.6, -9.0, -.12), wind=wind, ground=-.12, yaw=.5, sub=20); n = props.newspaper("giornale", pts[0], nx, ny); ix = [fr.index(f) for f in st.fr]; ph.bake_points(n, st.fr, pts[ix])
    st.cam = create_architectural_composition("CAM", (-.2, -47., 1.75), 0., 61, .108, 11, 0., 53.); st.static = True; st.spp = .9

def lidia_at_coffin(r, t, amt=1.):
    """Thrown over the lid, arms round the wood, cheek among the flowers."""
    sob = .5 * math.sin(t * 11.5) * (.5 + .5 * math.sin(t * 2.1)); P = Pose(pos=np.array([bx(t) + .05, PY - .56, 0.]), yaw=180.); P.shift = np.array([0, .0, -.02]); P.spine = (37 + 1.8 * sob, 3, 6); P.pelvis = (14, 0, 0); P.breath = .8 + .4 * sob; P.shrug = (5 + 2 * sob, 5 + 2 * sob); feet(r, P, .10, 6, (-.10, .12)); P.foot["L"]["pitch"] = 24; P.foot["L"]["p"] = P.foot["L"]["p"] + [0, 0, .055]; c = np.array([bx(t), PY, 0.])
    P.hand = dict(L=dict(p=c + [-.30, .02, 1.115], f=nz([-.55, .8, -.12]), n=nz([.1, .1, -1]), pole=(.9, .5, -.5)), R=dict(p=c + [.34, .0, 1.115], f=nz([.55, .8, -.12]), n=nz([-.1, .1, -1]), pole=(-.9, .5, -.5))); P.fingers = dict(L="splay", R="splay"); return P
def mixP(A, B, k):
    """Blend two poses whose limbs are both driven by targets."""
    P = Pose(); k = float(k)
    for a in ("pos", "hip", "spine", "neck", "head", "shrug", "eyes"): setattr(P, a, lerp(getattr(A, a), getattr(B, a), k))
    P.yaw = A.yaw + (B.yaw - A.yaw) * k; P.breath = A.breath * (1 - k) + B.breath * k; toM = lambda p: np.asarray(p, float) if np.ndim(p) == 2 else rz(p[2]) @ ry(p[1]) @ rx(p[0]); a_, b_ = toM(A.pelvis), toM(B.pelvis); P.pelvis = a_ @ Ro.from_rotvec(Ro.from_matrix(a_.T @ b_).as_rotvec() * k).as_matrix(); P.gaze = None if A.gaze is None or B.gaze is None else lerp(A.gaze, B.gaze, k)
    for S in "LR":
        x, y = A.hand[S], B.hand[S]; P.hand[S] = dict(p=lerp(x["p"], y["p"], k), f=nz(lerp(x["f"], y["f"], k)), n=nz(lerp(x["n"], y["n"], k)), pole=lerp(x.get("pole", (0, 1, -1)), y.get("pole", (0, 1, -1)), k)) if x and y else (y if k > .5 else x); P.fingers[S] = blend_hand(A.fingers[S], B.fingers[S], k); x, y = A.foot[S], B.foot[S]
        fR = lambda q, r_=None: np.asarray(q["R"]) if "R" in q else rz(q["W"]) @ rz(q.get("yaw", 0)) @ rx(q.get("pt", 0) + q.get("pitch", 0)); u, v = fR(x), fR(y); P.foot[S] = dict(p=lerp(x["p"], y["p"], k), R=u @ Ro.from_rotvec(Ro.from_matrix(u.T @ v).as_rotvec() * k).as_matrix(), pole=lerp(x.get("pole", (0, -1, .1)), y.get("pole", (0, -1, .1)), k))
    return P
def footW(rig, P):
    pt = np.degrees(np.arcsin(min(.6, rig.heel / .165))) if rig.heel else 0
    for S in "LR": P.foot[S].update(W=P.yaw, pt=pt)
    return P

@shot("S12A")
def s12a(st):
    """She does not come from the procession. She comes from beside the camera."""
    exterior(trees=environment.TREES[4:5] + environment.TREES[10:], east=True); keys = ["PRETE", "M1", "M2", "M3", "M4", "BIANCA", "OCCHIALI", "ANZIANA", "ALBERTO", "CIGLIO", "F2", "CALZA", "RISATA", "M5"]; L = make("LIDIA", sway_=True); r = L.rig; t0, t1 = 55.95, 58.02; S0, S1 = np.array([-5.0, -.75]), np.array([bx(58.2) + .02, PY - .80]); d = S1 - S0; dist = float(np.linalg.norm(d)); hd = heading(d); run = lambda t: dist * (1 - (1 - np.clip((t - t0) / (t1 - t0), 0, 1)) ** 1.22)
    head_at = lambda t: np.r_[lerp(S0, S1, run(t) / dist), 1.45]; look = lambda k, t: lerp(spot(k, t) + [-6, 0, 1.2], head_at(t), ease(t, 56.75 + .05 * (hash(k) % 5), 57.25)); cortege(st, keys, lod=1, dens=.3, gaze=look)
    def running(t):
        P = Pose(); b, c = walk_pose(r, P, t, (S0, hd, run), speed=2.6, step=.72, lift=.13, bounce=2.2, sway=1.3); P.spine = (P.spine[0] + 9, P.spine[1], P.spine[2]); R = rz(P.yaw); a = b["arm"]; k = ease(t, 57.0, 57.8); up = lambda sg: np.asarray(P.pos) + R @ np.array([sg * (.24 + .05 * k), -.30 - .20 * k + .10 * sg * a * (1 - k), 1.12 + .16 * k + .05 * a * sg * (1 - k)])
        P.hand = dict(L=dict(p=up(1), f=R @ nz([-.1, -.8, .55]), n=R @ nz([-.3, -.5, -.8]), pole=(.8, .4, -1)), R=dict(p=up(-1), f=R @ nz([.1, -.8, .55]), n=R @ nz([.3, -.5, -.8]), pole=(-.8, .4, -1))); P.fingers = dict(L="splay", R="splay"); P.breath = .5; return P
    c0 = np.array([-6.0, .75, 1.46]); G = Gaze((0, np.array([BX, PY, 1.2])), (58.1, np.array([-6., 4.6, 1.35])))
    def lp(t):
        k = ease(t, 57.72, 58.30); P = running(t) if k <= 0 else lidia_at_coffin(r, t) if k >= 1 else None
        if P is None: A, B = running(t), lidia_at_coffin(r, t); P = mixP(footW(r, A), footW(r, B), k)
        return aim(r, P, G, t, .82, roll=-10 * k, seed=3)
    L.play(lp, expr={"eyebrows-*-inner-up": .9, fa.LL: lambda t: .35 * ease(t, 57.4, 57.9), "eye-*-slit": lambda t: .3 * ease(t, 58, 58.4)}, blink=(57.7, 59.1), lid=.02); L.bake(st.fr); sway(L.h, .012, lambda t: (0, .055 * (1 - ease(t, 57.6, 58.1)), .012 * math.sin(t * 19)), st.fr, 2.2)
    st.cam = create_anamorphic_camera("CAM", c0, np.array([-1.35, 5.8, 1.10]), 36, 3.6); animate_rack_focus(st.cam, [(56.2, np.array([-3.9, 2.6, 1.2])), (57.9, np.array([BX, PY - .4, 1.3]))]); st.spp = .9

@shot("S12B")
def s12b(st):
    """The coffin receives a performance. Bianca, behind, is already looking at somebody else."""
    exterior(trees=environment.TREES[:1], east=False); L = make("LIDIA", sway_=True); r = L.rig; look = lambda k, t: np.array([BX, PY - .3, 1.25]) if k != "BIANCA" else lerp(np.array([BX, PY - .3, 1.25]), spot("CIGLIO") + [0, 0, 1.5], ease(t, 60.6, 61.4)); cortege(st, ["M2", "M4", "BIANCA", "OCCHIALI"], lod=1, dens=.4, gaze=look); cp = np.array([BX - .55, PY + 1.42, 1.60])
    G = Gaze((0, np.array([BX - .5, PY + .6, 1.18])), (60.3, np.array([BX - .1, PY + .9, 1.05])), (61.2, np.array([BX - .45, PY + 1.3, 1.75])), (62.5, np.array([BX + .2, PY + .8, 1.1])))
    lp = lambda t: aim(r, lidia_at_coffin(r, t), G, t, .9, roll=-12 + 3 * drift(t, 4, .6), seed=3, micro=2.2)
    L.play(lp, expr={"eyebrows-*-inner-up": 1.0, "eyebrows-*-down": .25, fa.LL: .38, "eye-*-slit": lambda t: .35 + .15 * drift(t, 8, .7), "nose-compression": .3, "mouth-depression": .25}, blink=(59.9, 60.9, 62.0), lid=.18); L.bake(st.fr); sway(L.h, .004, frames=st.fr); f = at(bone_mat(r, lp(st.fr[len(st.fr) // 2] / FPS), "head"), L.h.eyec)
    st.cam = create_anamorphic_camera("CAM", cp, f + [.10, 0, -.02], 52, 2.6, focus=f); st.spp = 1.

# --------------------------------------------------------------------- S13, five faces that give nothing away
def insert(st, key, cam_off, tgt=(0, 0, 0), lens=85, fstop=2.4, yaw=-90., pose=None, bg=(), face=None, expr=None, blink=(), trees=None, lid=.12, look=None, glasses=False):
    exterior(trees=trees if trees is not None else environment.TREES[:5], east=True); A = make(key, sway_=True); r = A.rig; p = spot(key); lk = look or Gaze((0, np.array([BX, PY - .4, 1.15])))
    base = pose or (lambda t: clasp(r, stand(r, p, yaw, t, 5))); fn = lambda t: aim(r, base(t), lk, t, .8, seed=7, micro=.6); A.play(fn, expr=expr or {}, blink=blink, speech=False, lid=lid)
    if glasses: cast.wear_glasses(A.h, cast.black_glasses(key + ".gl", glasses))
    A.bake(st.fr); e = at(bone_mat(r, fn(st.fr[len(st.fr) // 2] / FPS), "head"), A.h.eyec); surfaces.LOD, gr.DENSITY = 1, .35
    for i, k in enumerate(bg): B = make(k); q = spot(k); cast.wear_glasses(B.h, cast.black_glasses(k + ".gl")) if k in ("OCCHIALI", "BIANCA") else None; B.play(lambda t, B=B, q=q, i=i: aim(B.rig, clasp(B.rig, stand(B.rig, q, -90, t, 20 + i)), lambda t: np.array([BX, PY - .4, 1.15]), t, .8, seed=30 + i), speech=False); B.bake(st.fr)
    st.look = dict(exposure=-.50, contrast=1.22, sat=1.18); surfaces.LOD, gr.DENSITY = 0, 1.; st.cam = create_anamorphic_camera("CAM", e + cam_off, e + np.asarray(tgt, float), lens, fstop, focus=e + np.array([-.02, 0, 0])); return A, e

@shot("S13A")
def s13a(st):
    chew = lambda t: max(0., math.sin((t - 63.0) * 2 * np.pi * 1.55)) * (1 - ease(t, 63.86, 63.98)) * .9
    insert(st, "ANZIANA", (-1.10, .86, -.02), (.0, -.02, -.045), 90, bg=["F1", "F2"], expr={fa.O: lambda t: .015 + .11 * chew(t), fa.B: lambda t: .30 * (1 - chew(t)), "mouth-corner-puller": lambda t: .10 * math.sin(t * 9.7) * (1 - ease(t, 63.86, 63.98)), "eyebrows-*-down": .25}, blink=(63.25,), lid=.22, look=Gaze((0, np.array([BX, PY - .4, 1.15])), (64.05, np.array([-3.4, 3.0, 1.45]))))
@shot("S13B")
def s13b(st):
    insert(st, "CIGLIO", (-1.02, .90, .03), (0, -.02, -.035), 92, bg=["F2", "F3"], expr={"eyebrows-left-up": lambda t: 1.15 * ease(t, 65.30, 65.62), "eyebrows-left-extern-up": lambda t: .9 * ease(t, 65.30, 65.62), "eyebrows-right-down": lambda t: .35 * ease(t, 65.30, 65.62), fa.B: .12, fa.C: lambda t: .10 * ease(t, 65.6, 66.0)}, blink=(65.02,), lid=.16, look=Gaze((0, np.array([BX, PY - .4, 1.15])), (65.75, np.array([-3.4, 2.4, 1.40]))))
@shot("S13C")
def s13c(st):
    """A stocking seam, straightened with great concentration at somebody else's tragedy."""
    p = spot("CALZA"); A = {}
    def pose(t):
        r = A["r"]; P = Pose(pos=p.copy(), yaw=-90.); P.shift = np.array([.03, .05, -.10]); P.spine = (52, 6, -6); P.pelvis = (30, 0, 0); feet(r, P, .08, 6, (-.02, .30)); P.foot["R"]["pitch"] = 10; P.foot["R"]["p"] = P.foot["R"]["p"] + [0, 0, .02]
        R = rz(-90); w = lambda v: R @ np.asarray(v, float) + p; H = r.solve(P)[2]; kn, an = w(H["lowerleg01.R"]), w(H["foot.R"]); ax = nz(an - kn); out = R @ np.array([-1., 0, 0]); out = nz(out - ax * (out @ ax)); back = nz(np.cross(ax, out)); back = back * np.sign(back @ (R @ np.array([0, 1., 0])))
        u = .42 - .38 * ease(t, 66.30, 67.15) + .05 * ease(t, 67.25, 67.40) - .07 * ease(t, 67.42, 67.60); c = lerp(kn, an, u); rad = .049 + .010 * math.exp(-((u - .28) / .2) ** 2); k = ease(t, 67.66, 67.9)                # both palms smooth the nylon up the calf, a last small tug, then they let go
        for S, sg in (("R", 1), ("L", -1)):
            q = c + out * sg * (rad + .023 + .02 * k) - back * .012 + ax * .012 * (sg < 0); P.hand[S] = dict(p=q - ax * .09, f=nz(ax * .86 + back * .40 + out * sg * .17), n=nz(-out * sg + back * .10 + ax * .15), pole=(-sg * .8, .5, .1)); P.fingers[S] = blend_hand("flat", "relax", .30)
            palm = lambda s_, S=S: w((s_[2][f"finger2-1.{S}"] + s_[2][f"finger5-1.{S}"]) / 2); reach(r, P, S, palm, q, 3)
        return P
    make_ = make
    def mk(k, **q): a = make_(k, **q); A.setdefault("r", a.rig) if k == "CALZA" else None; return a
    globals()["make"] = mk
    try: a, e = insert(st, "CALZA", (-1, 0, 0), bg=["RISATA", "CIGLIO", "F4"], pose=pose, look=Gaze((0, p + np.array([-.5, -.3, .3]))), blink=(66.9,))
    finally: globals()["make"] = make_
    c = p + np.array([-1.45, 1.42, .52]); st.cam = create_anamorphic_camera("CAM", c, p + np.array([-.30, .06, .43]), 72, 2.8, focus=p + np.array([-.32, .08, .4]))
@shot("S13D")
def s13d(st):
    A = {}; p = spot("RISATA"); shake = lambda t: math.sin(t * 2 * math.pi * 5.2) * (.35 + .65 * ease(t, 68.3, 68.9)) * (1 - .8 * ease(t, 69.1, 69.4))
    def pose(t):
        r = A["r"]; P = stand(r, p, -90, t, 5); P.spine = (7 + .8 * shake(t), 0, 0); P.shrug = (5 + 3 * shake(t), 5 + 3 * shake(t)); clasp(r, P); P = aim(r, P, lambda t: np.array([BX, PY - 2.2, .75]), t, .8, seed=7); M = bone_mat(r, P, "head"); up = ease(t, 67.75, 68.35); m = at(M, r.h.lips); f, n = nz(M[:3, :3] @ np.array([.95, .02, .20])), nz(M[:3, :3] @ np.array([.0, 1, .16])); q = P.hand["R"]; P.hand["R"] = dict(p=lerp(q["p"], m + M[:3, :3] @ np.array([-.012, -.024, -.022]), up), f=nz(lerp(q["f"], f, up)), n=nz(lerp(q["n"], n, up)), pole=(-.6, .1, -1), grip=(.105 * up, .0, 0)); P.fingers["R"] = blend_hand("relax", blend_hand("flat", "relax", .45), up); return P
    make_ = make
    def mk(k, **q): a = make_(k, **q); A.setdefault("r", a.rig) if k == "RISATA" else None; return a
    globals()["make"] = mk
    try: insert(st, "RISATA", (-1.08, .82, -.02), (0, -.02, -.055), 88, bg=["F3", "M5"], pose=pose, look=lambda t: np.array([BX, PY - 2.2, .75]), expr={fa.C: 1.0, fa.B: .35, "eye-*-slit": lambda t: .75 + .15 * shake(t), "eyebrows-*-up": lambda t: .5 + .3 * ease(t, 68.8, 69.0), "eyebrows-*-inner-up": .4}, blink=(68.35, 69.2), lid=.22)
    finally: globals()["make"] = make_
@shot("S13E")
def s13e(st):
    """Behind the lenses the eyes go from one woman to the next."""
    e0 = spot("BIANCA") + [0, 0, 1.6]; scan = Gaze((0, e0 + [-2.4, -1.9, -.2]), (69.72, e0 + [-2.6, -.6, -.1]), (70.05, e0 + [-2.6, .5, -.05]), (70.45, e0 + [-2.2, 1.7, -.1])); hold = e0 + [-3, -.35, -.18]
    class S: eye = staticmethod(scan.eye); head = staticmethod(lambda t: lerp(hold, scan.head(t), .10))
    A = {}; make_ = make
    insert(st, "BIANCA", (-.47, .455, -.015), (0, 0, -.012), 100, 3.2, bg=["ANZIANA"], look=type("G", (Gaze,), dict(eye=lambda s, t: scan.eye(t), head=lambda s, t: S.head(t)))((0, hold)), glasses=.17, expr={"eyebrows-*-down": .2}, lid=.06)

# ===================================================================== the faint
T_OFF = 72.66                                                          # the shoe leaves the foot
LG = np.array([BX - .72, PY - 1.30, 0.])                               # where her pelvis comes to rest
LIE = .056                                                             # height of the pelvis when her back is really on the stone
def lying(r, t, deep=1.):
    """The perfect faint: on her back along the coffin, one arm thrown above the head, face offered to the lens."""
    up, front = np.array([-1., 0, 0]), nz([0, -.38, .93]); left = np.cross(up, front); M = np.stack([left, -front, up], 1); W = rz(180); root = LG + [0, 0, LIE]; q = lambda a, b, c: root + left * a + front * b + up * c; P = Pose(pos=LG.copy(), yaw=180.); P.pelvis = W.T @ M; P.hip = W.T @ np.array([0, 0, LIE]) - r.H["root"]; P.spine = (2, 0, -3); P.breath = .55 * breath(t, .22, 1, 3)
    P.neck = (-2, 0, -20); P.head = (4, 3, -30); L_ = r.H["root"][2] - r.H["foot.L"][2]; kf = W.T @ nz(front * .8 + np.array([0, -.6, 0]))
    P.foot = dict(L=dict(p=q(.05, .0, -L_ * .975) * [1, 1, 0] + [0, 0, .085], R=M @ rz(14) @ rx(42), pole=kf), R=dict(p=q(-.16, .0, -L_ * .87) * [1, 1, 0] + [0, 0, .075], R=M @ rz(-24) @ rx(40), pole=kf))
    P.hand = dict(R=dict(p=q(-.30, 0, .66) * [1, 1, 0] + [0, 0, .040], f=nz(up * .9 - left * [.5, .5, 0]), n=(0, 0, 1.), pole=W.T @ np.array([.3, -1., .1])), L=dict(p=q(-.02, .190, .20), f=nz(-left * .85 - up * .45), n=-front, pole=W.T @ nz(left + front * .3))); P.fingers = dict(R="relax", L="relax"); return P
def swoon(r, t):
    P = stand(r, (BX + .05, PY - .80, 0), 180., t, 4, spine=(-11, 5, 4), pelvis=(-5, 0, 0)); P.neck = (-9, 6, -4); P.head = (-13, 7, -6); P.breath = 1.; M = bone_mat(r, P, "head"); Q = M[:3, :3]
    P.hand = dict(R=dict(p=at(M, r.h.eyec + [.035, -.075, .050]), f=nz(Q @ np.array([.96, -.10, .22])), n=nz(Q @ np.array([.05, -1., .1])), pole=(-.9, -.2, .3)), L=dict(p=np.array([BX - .30, PY - .62, 1.13]), f=nz([-.8, .4, .2]), n=nz([.1, .3, -1]), pole=(.9, .4, -.5))); P.fingers = dict(R="relax", L="relax"); return P
def buckle(r, t):
    P = stand(r, (BX - .20, PY - .98, 0), 180., t, 4, spine=(10, -22, 16), pelvis=(-14, -20, 18)); P.hip = P.hip + np.array([0, .02, -.44]); P.neck = (14, -10, -6); P.head = (12, -10, -8); F = swoon(r, t).foot; P.foot = {k: dict(F[k], pitch=34) for k in F}; P.foot["L"]["p"] = F["L"]["p"] + [0, 0, .06]; P.foot["R"]["p"] = F["R"]["p"] + [0, 0, .06]
    P.hand = dict(R=dict(p=np.array([BX - .55, PY - 1.35, 1.02]), f=nz([-.7, -.5, .5]), n=nz([.2, -.6, .6]), pole=(-.9, -.2, .1)), L=dict(p=np.array([BX - .1, PY - .72, .86]), f=nz([.4, .8, .4]), n=nz([-.4, .2, -.8]), pole=(.9, .2, -.2))); P.fingers = dict(R="relax", L="relax"); return P
def fainting(r, t):
    k1 = ease(t, 71.05, 71.72); a = np.clip((t - 72.02) / .40, 0, 1) ** 1.7; b = np.clip((t - 72.30) / .42, 0, 1) ** 1.55
    if t < 71.8: P = mixP(footW(r, lidia_at_coffin(r, t)), footW(r, swoon(r, t)), k1)
    elif b <= 0: P = mixP(footW(r, swoon(r, t)), footW(r, buckle(r, t)), a)
    else:
        A = mixP(footW(r, swoon(r, t)), footW(r, buckle(r, t)), a); G = lying(r, t); P = mixP(A, G, b); late = np.clip((t - 72.42) / .52, 0, 1) ** 1.6
        P.hand["R"]["p"] = lerp(A.hand["R"]["p"], G.hand["R"]["p"], late); P.hand["R"]["p"][2] += .16 * math.sin(math.pi * late); u = max(0, t - 72.72); P.hip = np.asarray(P.hip) + np.array([0, 0, .020 * math.exp(-9 * u) * abs(math.sin(16 * u))]); P.head = tuple(np.array(P.head) + [0, 0, -7 * math.exp(-5 * u) * math.cos(15 * u) * (u > 0)])
    return P
def loose_shoe(A, S, frames, t0, land, yaw, spin=1.4, dur=.62):
    """The skinned shoe is replaced, in one frame, by a rigid one that keeps falling on its own."""
    from surfaces import Surf; r = A.rig; obs = []
    for n in ("shoe", "sole", "heel"): o = A.h.ob[n + S]; c = o.copy(); c.parent = None; [c.modifiers.remove(m) for m in list(c.modifiers) if m.type == "ARMATURE"]; bpy.context.scene.collection.objects.link(c); obs.append((o, c))
    V = np.array([v.co[:] for v in obs[0][1].data.vertices]); ctr = (V.min(0) + V.max(0)) / 2; e = props.group("shoe.loose", [c for _, c in obs]); M0 = bone_mat(r, A.pose(t0), "foot." + S); p0 = at(M0, ctr); R0 = M0[:3, :3]; R1 = rz(yaw) @ ry(-86 if S == "R" else 86); rel = Ro.from_matrix(R0.T @ R1).as_rotvec(); hw = (V[:, 0].max() - V[:, 0].min()) / 2; p1 = np.array([*land, hw * .97])
    def f(t):
        u = np.clip((t - t0) / dur, 0, 1); k = 1 - (1 - u) ** 1.6; p = lerp(p0, p1, k); fall = np.clip(u / .45, 0, 1); h = p0[2] * (1 - fall ** 2) + .035 * abs(math.sin(math.pi * np.clip((u - .45) / .55, 0, 1))) * (u > .45); p[2] = max(p1[2], h) if u < 1 else p1[2]; w = u - math.sin(2 * math.pi * u) / (2 * math.pi) * .3; s_ = Ro.from_rotvec([0, 0, spin * (1 - u) ** 2 * (u > 0)]).as_matrix(); R = s_ @ R0 @ Ro.from_rotvec(rel * min(1, w * 1.25)).as_matrix(); return mat(R, p - R @ ctr)
    ph.key_object(e, frames, f)
    for o, c in obs: ph.show(o, frames, lambda t: t < t0); ph.show(c, frames, lambda t: t >= t0)
    return e

@shot("S14")
def s14(st):
    """One take, the lens near the ground. She does it beautifully. Then the shot refuses to end."""
    exterior(trees=[] if QUICK else environment.TREES[:3], east=True); L = make("LIDIA", sway_=not QUICK); r = L.rig; look = lambda k, t: lerp(np.array([BX, PY - .5, 1.2]), LG + [-.4, 0, .15], ease(t, 72.35 + .04 * (sum(map(ord, k)) % 7), 72.95)); cortege(st, ["M1", "M2", "M3", "M4", "PRETE", "ANZIANA", "CIGLIO", "ALBERTO", "F2", "RISATA"], lod=1, dens=.25, gaze=look)
    L.play(lambda t: fainting(r, t), expr={"eye-*-closure": lambda t: ease(t, 71.55, 71.85), "eyebrows-*-inner-up": lambda t: .9 - .8 * ease(t, 72.7, 73.1), fa.O: lambda t: .10 + .16 * ease(t, 71.3, 71.7) - .16 * ease(t, 72.8, 73.4)}, blink=(), speech=False); L.bake(st.fr); QUICK or sway(L.h, .010, lambda t: (.05 * math.sin((t - 71) * 5) * (t < 72.8), 0, .05 * (72.2 < t < 72.75)), st.fr, 1.5, floor=lambda t: bone_mat(r, fainting(r, t), "head")); loose_shoe(L, "R", st.fr, T_OFF, (BX + .20, PY - 2.10), 112.)
    st.cam = create_anamorphic_camera("CAM", np.array([BX - .35, PY - 6.9, .34]), np.array([BX - .30, PY - .9, .74]), 47, 4.0, focus=LG + [0, -.1, .3]); st.static = True; st.look = dict(exposure=-.35, contrast=1.18, sat=1.15); st.spp = .9

@shot("S22")
def s22(st):
    """Everybody has gone. Nobody has told her."""
    exterior(trees=environment.TREES[:5], east=True); L = make("LIDIA", sway_=True); r = L.rig; P0 = lying(r, 117.); M = bone_mat(r, P0, "head"); e = at(M, L.h.eyec); eye = at(M, L.h.ecR if hasattr(L.h, "ecR") else L.h.eR); G = Gaze((0, eye + [.2, -2., .5]), (117.62, eye + [-1.5, -1.2, .7]), (117.72, eye + [1.6, -1.4, .5]), (118.55, eye + [.25, -2., .75]))
    def lp(t): P = lying(r, t); P.breath = .4 * breath(t, .22, 1, 3) + .3 * ease(t, 117.5, 117.8); P.gaze = G.eye(t); return P
    L.play(lp, expr={"eye-left-closure": 1.0, "eye-right-closure": lambda t: 1 - .92 * ease(t, 117.34, 117.50), "eyebrows-right-up": lambda t: .75 * ease(t, 117.36, 117.6), "eyebrows-left-down": .15}, blink=(), lid=0.); L.bake(st.fr); fall = M[:3, :3].T @ np.array([.012, .02, -.060]); sway(L.h, .001, push=lambda t: fall, frames=st.fr, floor=lambda t: bone_mat(r, lp(t), "head"))
    c = e + np.array([.10, -.92, .02]); c[2] = .115; st.cam = create_anamorphic_camera("CAM", c, e + [.055, 0, .012], 70, 2.8, focus=eye); st.look = dict(exposure=-.40, contrast=1.2, sat=1.16); st.spp = 1.2

# ===================================================================== SCENA IV
def alberto_leaves(r, t, t0=76.35):
    S0 = spot("ALBERTO")[:2]; d = AW[:2] - S0; u = max(0., t - t0); run = lambda t: (lambda u: 1.05 * (u - .4 * (1 - math.exp(-u / .4))))(max(0., t - t0)); hd = heading(d) - 360; P = Pose(); walk_pose(r, P, t, (S0, hd, run), speed=1.05 * min(1, .15 + u), phase=.1, lift=.05, sway=.8); k = ease(t, t0 - .25, t0 + .85); P.yaw = -90 + (hd + 90) * k; P.spine = (7, 0, 0); a = math.sin(t * 5.2) * min(1, u); P.arm = dict(L=(87, -11 * a, 16), R=(87, 11 * a, 16)); return feet(r, P) if u <= 0 else P
def bianca_watch(r, t): return clasp(r, stand(r, spot("BIANCA"), -90 - 12, t, 5), z=.96)
def s15_set(st, rack):
    exterior(trees=environment.TREES[:2], east=True); B, A = make("BIANCA", sway_=False), make("ALBERTO"); rb, ra = B.rig, A.rig; gl = cast.black_glasses("BIANCA.gl2", .10); cast.wear_glasses(B.h, gl); e0 = spot("BIANCA") + [0, 0, 1.6]; G = Gaze((0, LG + [-.4, 0, .1]), (77.75, e0 + [-2.6, -1.1, -.25]), (78.7, e0 + [-.95, -1.05, -.02]), (80.9, e0 + [-1.6, -.7, -.10]))
    bp = lambda t: aim(rb, bianca_watch(rb, t), G, t, .62, seed=5, micro=.45); B.play(bp, expr={"eyebrows-*-down": lambda t: .12 + .22 * ease(t, 79.2, 81.2), fa.B: lambda t: .06 + .16 * ease(t, 81.2, 82.4)}, blink=(77.2, 80.75), speech=False, lid=.10); B.bake(st.fr); A.play(lambda t: aim(ra, alberto_leaves(ra, t), lambda t: AW + [0, 1, 1.2], t, .5, seed=8), speech=False); A.bake(st.fr); surfaces.LOD, gr.DENSITY = 1, .4
    for i, k in enumerate(("F2", "CIGLIO", "M5", "RISATA")): X = make(k); q = spot(k) + [.5, -.55 - .25 * i, 0]; X.play(lambda t, X=X, q=q, i=i: aim(X.rig, clasp(X.rig, stand(X.rig, q, -90, t, 20 + i)), lambda t: LG + [0, 0, .2], t, .8, seed=30 + i), speech=False); X.bake(st.fr)
    surfaces.LOD, gr.DENSITY = 0, 1.; e = at(bone_mat(rb, bp(78.), "head"), B.h.eyec); st.cam = create_anamorphic_camera("CAM", e + [-1.434, -.439, .015], e + [-1.434 + 1.36, -.439 + .634, -.030], 74, 2.0, focus=e + [-.05, 0, 0]); st.look = dict(exposure=-.45, contrast=1.2, sat=1.16); st.spp = 1.
    if rack: ah = lambda t: at(bone_mat(ra, alberto_leaves(ra, t), "spine01"), ra.H["spine01"]); animate_rack_focus(st.cam, [(80.5, e + [-.05, 0, 0]), (81.35, e + [-.05, 0, 0]), (83.1, ah(83.1)), (84.1, ah(84.1))])
@shot("S15A")
def s15a(st): s15_set(st, False)
@shot("S15C")
def s15c(st):
    """The lens takes almost two seconds to understand what she has already understood."""
    s15_set(st, True)
@shot("S15B")
def s15b(st):
    """In somebody else's glasses, a man in tobacco brown walks out of a funeral."""
    exterior(trees=environment.TREES[:2], east=True); O, A, B = make("OCCHIALI"), make("ALBERTO"), make("BIANCA"); ro, ra, rb = O.rig, A.rig, B.rig; Q = np.array([spot("BIANCA")[0] - .30, spot("BIANCA")[1] - 1.50, 0]); hd = heading(np.array([math.cos(math.radians(58)), math.sin(math.radians(58))])); gl = cast.black_glasses("OCC.gl", .03); cast.wear_glasses(O.h, gl); op = lambda t: aim(ro, clasp(ro, stand(ro, Q, hd, t, 5)), lambda t: Q + [2 * math.cos(math.radians(58)), 2 * math.sin(math.radians(58)), 1.45], t, .9, seed=9, micro=.3)
    O.play(op, blink=(), speech=False); O.bake(st.fr); A.play(lambda t: aim(ra, alberto_leaves(ra, t), lambda t: AW + [0, 1, 1.2], t, .5, seed=8), speech=False); A.bake(st.fr); B.play(lambda t: bianca_watch(rb, t), speech=False); B.bake(st.fr); cast.wear_glasses(B.h, cast.black_glasses("BIANCA.gl2", .10))
    e = at(bone_mat(ro, op(79.7), "head"), O.h.eyec); n = np.array([math.cos(math.radians(80)), math.sin(math.radians(80)), .02]); gp = e + np.array([math.cos(math.radians(58)), math.sin(math.radians(58)), 0]) * .035; side = np.array([-math.sin(math.radians(58)), math.cos(math.radians(58)), 0]); tg = gp - side * .030; st.cam = create_anamorphic_camera("CAM", tg + n * .50, tg, 135, 5.6, focus=tg - n * .02); st.look = dict(exposure=-.35, contrast=1.2, sat=1.16); st.spp = 1.4

WALLP = np.array([15.42, 16.42, 0.]); PF = np.array([15.00, 15.86, 0.])                  # Alberto against the wall; where the photograph lands
FALL = 86.95
PHF = np.array([15.13, 16.20, 1.06])
def photo_fall(): return ph.flutter(FALL, PHF, (PF - PHF)[:2] / (PHF[2] / .80), .5, .0, amp=.10, seed=2, flip=True, fall=.80)
def alberto_wall(r, t):
    """Right palm on the stone, left hand to the jacket pocket, handkerchief to the eyes; the photograph follows it out."""
    k = ease(t, 84.0, 85.1); hd = 196.; P = stand(r, lerp(WALLP + [-.30, -.50, 0], WALLP, k), hd, t, 6, spine=(13 + 6 * ease(t, 85.0, 86.2) + 1.5 * math.sin(t * 7.5) * ease(t, 87.4, 87.9), -2, 0)); P.foot["R"]["p"] = P.foot["R"]["p"] + [0, 0, .05 * math.sin(math.pi * k)]; P.breath = .9 * breath(t, .34, 1, 2); P.shrug = (4, 5)
    wall = np.array([WALLP[0] + .20, 16.985, 1.36]); P.hand["R"] = dict(p=lerp(np.array([15.80, 16.45, 1.02]), wall, ease(t, 84.35, 85.2)), f=nz([-.05, .30, 1.]), n=nz([0, 1., -.2]), pole=(-.75, .3, -.9)); P.fingers["R"] = blend_hand("relax", "splay", ease(t, 84.8, 85.2)); P.neck = (13, -2, 0); P.head = (17, -3, -4 * ease(t, 86, 87)); M = bone_mat(r, P, "head"); C = bone_mat(r, P, "spine04"); body = lambda x, y, z: at(C, np.array([x, y, z])); W = rz(P.yaw)
    pocket = body(.225, -.075, 1.00); out = body(.33, -.20, 1.10); face = at(M, r.h.eyec + [.020, -.100, -.030]); side = body(.30, -.02, .94); g = Curve((84, side), (85.55, side), (86.15, pocket), (86.60, pocket), (86.95, out), (87.60, face), (89.2, face)); a, b = ease(t, 85.6, 86.1), ease(t, 86.85, 87.5)
    f = nz(lerp(lerp(W @ np.array([0, -.1, -1.]), W @ np.array([-.10, -.30, -1.]), a), M[:3, :3] @ np.array([-.55, .05, .83]), b)); n = nz(lerp(W @ np.array([-1., 0, 0.]), M[:3, :3] @ np.array([-.15, 1., .05]), b)); P.hand["L"] = dict(p=g(t), f=f, n=n, pole=(.8, .55, -.8)); P.fingers["L"] = blend_hand("relax", "pinch", ease(t, 86.1, 86.5)); return P
@shot("S16")
def s16(st):
    """A man folds, very correctly, against a wall. The wall is enormous."""
    exterior(trees=environment.TREES[:1], east=False); A = make("ALBERTO"); r = A.rig; A.play(lambda t: alberto_wall(r, t), expr={"eye-*-closure": lambda t: .35 + .65 * ease(t, 86.9, 87.4), "eyebrows-*-inner-up": lambda t: 1. * ease(t, 85.2, 86.6), "mouth-depression": lambda t: .5 * ease(t, 86, 87.2), "mouth-compression": .3}, blink=(85.1,), speech=False); A.bake(st.fr)
    h = props.handkerchief("fazzoletto", 3, 1.); off = hand_frame(r, "L", .060, .016, .0)
    def hang(t):                                                        # cotton hangs from the fingertips, whatever the hand does, and trails a little behind it
        p = lambda u: (bone_mat(r, alberto_wall(r, u), "finger3-1.L") @ off)[:3, 3]; v = (p(t) - p(t - .09)) / .09; k = ease(t, 87.15, 87.6); Mh = bone_mat(r, alberto_wall(r, t), "head")[:3, :3]; return mat(rz(200) @ rx(float(np.clip(v[1] * 24, -30, 30))) @ ry(float(np.clip(-v[0] * 24, -30, 30))) @ np.diag([1 - .25 * k, 1 - .45 * k, 1.]), p(t) + Mh @ np.array([.012, -.012, .0]) * k + [0, 0, -.012])
    ph.key_object(h, st.fr, hang); [ph.show(o, st.fr, lambda t: t > 86.66) for o in ([h] if not h.children_recursive else list(h.children_recursive))]
    f = props.photo("foto", False); fl, T1 = photo_fall(); ph.key_object(f, st.fr, lambda t: fl(max(t, FALL))); [ph.show(o, st.fr, lambda t: t >= FALL) for o in ([f] if not f.children_recursive else list(f.children_recursive))]
    st.cam = create_anamorphic_camera("CAM", np.array([11.55, 14.35, 1.36]), np.array([15.02, 16.45, 1.125]), 51, 3.2, focus=WALLP + [0, -.1, 1.4]); st.static = True; st.look = dict(exposure=-.30, contrast=1.16, sat=1.14); st.spp = .9

@shot("S17")
def s17(st):
    """Travertine, a white rectangle, and a black glove that was not invited."""
    exterior(trees=environment.TREES[:1], east=False); A, B = make("ALBERTO"), make("BIANCA"); r, rb = A.rig, B.rig; A.play(lambda t: alberto_wall(r, 88.9), speech=False); A.bake(st.fr); f = props.photo("foto", False); dt = 89.0 + .55 - (FALL + PHF[2] / .80); fl, T1 = photo_fall(); M1 = (lambda q: mat(rz(math.degrees(q[1][2])) @ ry(math.degrees(q[1][1])) @ rx(math.degrees(q[1][0])), q[0]))(fl(T1 + 1)); up = Curve((92.15, 0), (92.45, .10), (93.4, 1.)); cp = at(M1, (.0, .0, 0)); edge = nz((M1[:3, 0] * [1, 1, 0])); edge = edge if edge[0] < 0 else -edge; gp0 = cp + edge * (props.PHOTO_W / 2 - .014) + [0, 0, .004]
    lift = lambda t: np.array([-.16, -.02, .44]) * up(t); hand = lambda t: gp0 + lift(t) + np.array([-.26, .02, .30]) * (1 - ease(t, 90.75, 91.75)) + np.array([0, 0, .022]) * (1 - ease(t, 91.75, 92.1))
    def bp(t): P = stand(rb, PF + [-.44, .20, 0], 96., t, 5, spine=(50, -6, -10), pelvis=(30, 0, 0)); P.hip = P.hip + np.array([0, .16, -.62]); fl_ = nz(-edge * .86 + np.array([.0, -.12, -.52])); P.hand["R"] = dict(p=hand(t) + [-.08, 0, .10], f=fl_, n=nz([-.55, -.15, -.82]), pole=(-.6, .5, .4)); P.hand["L"] = dict(p=PF + [-.45, .45, .52], f=nz([.6, -.3, -.6]), n=nz([-.2, 0, -1]), pole=(.8, .4, -.3)); P.fingers["R"] = blend_hand("relax", "pinch", ease(t, 91.5, 92.1)); tip = lambda s_: rz(P.yaw) @ ((s_[2]["finger1-3.R"] + s_[2]["finger2-3.R"]) / 2 + s_[3]["finger2-3.R"] @ (rb.Tl["finger2-3.R"] - rb.H["finger2-3.R"]) * .55) + P.pos; return aim(rb, reach(rb, P, "R", tip, hand(t), 3), lambda t: cp, t, .6)
    B.play(bp, speech=False); B.bake(st.fr); H0 = bone_mat(rb, bp(92.15), "finger2-1.R")
    def fm(t):
        if t < 92.15: q = fl(t - dt); return mat(rz(math.degrees(q[1][2])) @ ry(math.degrees(q[1][1])) @ rx(math.degrees(q[1][0])), q[0])
        return bone_mat(rb, bp(t), "finger2-1.R") @ np.linalg.inv(H0) @ M1
    ph.key_object(f, st.fr, fm); st.cam = create_anamorphic_camera("CAM", PF + [-.10, -.74, .175], PF + [.00, 0, .062], 46, 4.0, focus=cp); st.static = True; st.look = dict(exposure=-.35, contrast=1.18, sat=1.14); st.spp = 1.

# ===================================================================== SCENA V
GX = lambda t: .0
def wall_pair(st, sway_=False):
    exterior(trees=environment.TREES[:6] + [(10.4, -11.5, 1.05), (8.7, -13.5, .92)], east=True); architecture.box("low.wall", (1.5, -9.4, 0), (12.0, -9.0, 1.15), architecture.build.__globals__.get("LOWMAT") or mt.simple("lowwall", "a5673a", .9), .01); A, B = make("ALBERTO"), make("BIANCA"); return A, B
def wall_light(e, key=5., both=False):
    """The sunlit wall runs away to her left: a broad warm key from that side, the open colonnade keeps the other cheek dark."""
    lighting.area("bounce", e + [1.50, 1.15, .62], e, .42 if not both else .8, key, (1., .90, .76)).visible_glossy = True; c = architecture.box("flag", (e[0] - (1.15 if not both else 1.0), e[1] + .35, .4), (e[0] - (1.10 if not both else .95), e[1] + 2.6, 3.2), mt.simple("flag", "050505", .9), 0); c.visible_camera = False; c.visible_glossy = False
def parked(x=14.75, y=-34.): return Car((x, y, -.12), 90., glazing=True)
def hide_wall():
    for o in bpy.data.objects:
        if o.name.startswith("alberto.wall"): o.visible_camera = o.visible_diffuse = o.visible_glossy = o.visible_shadow = False                 # its light is rebuilt by wall_light
PH0, PH1 = np.array([14.62, 16.18, 1.10]), np.array([14.98, 16.22, 1.10])
def photo_pass(t): k = ease(t, 105.75, 106.40); return mat(rz(180 + 10 - 20 * k) @ rx(62), lerp(PH0, PH1, k) + [0, 0, .035 * math.sin(math.pi * k)])
def b_wall(r, t, glasses=False):
    P = stand(r, BW, 180., t, 5); clasp(r, P, z=.97); M = photo_pass(t); k = ease(t, 106.35, 106.9); h = P.hand["R"]; p = at(M, (.045, -.02, 0)); P.hand["R"] = dict(p=lerp(p + [-.03, -.085, -.02], h["p"], k), f=nz(lerp([.35, .88, .30], h["f"], k)), n=nz(lerp([.2, -.3, .93], h["n"], k)), pole=(-.8, .5, -1)); P.fingers["R"] = blend_hand("pinch", "relax", k); return P
def a_wall(r, t):
    P = stand(r, AW, 180., t, 7, spine=(6, 0, 0)); clasp(r, P, z=.95); k = ease(t, 105.6, 106.2); M = photo_pass(t); h = P.hand["L"]; p = at(M, (-.050, -.02, 0)); P.hand["L"] = dict(p=lerp(h["p"], p + [.03, -.085, -.02], k), f=nz(lerp(h["f"], [-.35, .88, .30], k)), n=nz(lerp(h["n"], [-.2, -.3, .93], k)), pole=(.8, .5, -1)); P.fingers["L"] = blend_hand("relax", "pinch", k); P.shrug = (2, 2); return P
FARW = lambda x: np.array([x, 19.5, 1.52])
@shot("S19A")
def s19a(st):
    """Two backs and a wall."""
    A, B = wall_pair(st); A.play(lambda t: aim(A.rig, a_wall(A.rig, t), FARW(AW[0]) - [0, 0, .25], t, .7, seed=8), speech=True); B.play(lambda t: aim(B.rig, b_wall(B.rig, t), FARW(BW[0]), t, .8, seed=5), speech=True); A.bake(st.fr); B.bake(st.fr); cast.wear_glasses(B.h, cast.black_glasses("BIANCA.gl2", .10))
    st.cam = create_architectural_composition("CAM", (14.93, 3.6, 1.62), 0., 47, .010, 8, 0., 12.3); st.static = True; st.look = dict(exposure=-.10); st.spp = .8
@shot("S19B", "S21A")
def s19b(st):
    """The wall's point of view. Neither looks at the other; the square behind them is already empty."""
    A, B = wall_pair(st); hide_wall(); ra, rb = A.rig, B.rig; late = st.id == "S21A"; eA, eB = AW + [0, 0, 1.62], BW + [0, 0, 1.58]
    ga = Gaze((0, FARW(AW[0]) - [0, 0, .35]), (102.95, FARW(AW[0])), (104.7, FARW(AW[0]) - [0, 0, .7]), (112.65, eB)); gb = Gaze((0, FARW(BW[0])), (104.45, FARW(BW[0]) - [0, 0, 1.6]), (104.95, FARW(BW[0]) - [0, 0, .3]), (111.7, eA), (113.3, FARW(BW[0])), (114.3, eA)); off = ease
    def ap(t):
        P = a_wall(ra, t) if not late else clasp(ra, stand(ra, AW + [-.10 * ease(t, 113.9, 114.7), 0, 0], 180., t, 7, spine=(5, 0, 0)), z=.95)
        if late: k = ease(t, 113.95, 114.65); h = P.hand["L"]; P.hand["L"] = dict(p=lerp(h["p"], BW + [.40, .20, 1.10], k), f=nz(lerp(h["f"], [-.9, .30, .05], k)), n=nz(lerp(h["n"], [0, -.15, -1.], k)), pole=(.8, .3, -1)); P.fingers["L"] = blend_hand("relax", "flat", k)
        return aim(ra, P, ga, t, .85, seed=8)
    def bp(t):
        P = b_wall(rb, t) if not late else clasp(rb, stand(rb, BW, 180., t, 5), z=.97)
        if late: k = ease(t, 113.15, 113.8); h = P.hand["R"]; P.hand["R"] = dict(p=lerp(h["p"], BW + [.13, .31, 1.08], k), f=nz(lerp(h["f"], [-.45, .88, .12], k)), n=nz(lerp(h["n"], [-.2, -.1, -1.], k)), pole=(-1., .1, -.4 - .3 * (1 - k)))
        return aim(rb, P, gb, t, .85, seed=5, micro=.6)
    A.play(ap, expr={"eyebrows-*-inner-up": lambda t: .55 + .25 * ease(t, 112.8, 113.4), "eye-*-slit": .18, "mouth-corner-puller": lambda t: .30 * ease(t, 114.2, 114.8)}, blink=(103.9, 105.4, 113.35)); B.play(bp, expr={"eyebrows-*-down": .10, fa.C: lambda t: .22 * ease(t, 114.3, 114.9)}, blink=(104.6, 106.1, 113.1), lid=.10); A.bake(st.fr); B.bake(st.fr)
    if not late: cast.wear_glasses(B.h, cast.black_glasses("BIANCA.gl2", .10)); f = props.photo("foto", False); ph.key_object(f, st.fr, photo_pass)
    st.cam = create_anamorphic_camera("CAM", np.array([14.96, 18.42, 1.51]), np.array([14.93, 15.9, 1.468]), 51, 2.8, focus=np.array([14.93, 16.0, 1.5])); wall_light(np.array([14.75, 16.0, 1.55]), 42., True); parked(); st.look = dict(exposure=-.52, contrast=1.24, sat=1.18); st.spp = 1.
@shot("S20")
def s20(st):
    """For the first time, her eyes."""
    A, B = wall_pair(st); hide_wall(); r = B.rig; G0 = glasses_rest(B.h); gl = cast.black_glasses("BIANCA.gl2", .10); off = Curve((106.95, 0), (107.35, .03), (108.75, 1.)); away = Curve((108.7, 0), (109.35, 1)); eA = AW + [0, 0, 1.62]; g = Gaze((0, FARW(BW[0]) - [0, 0, .1]), (107.25, FARW(BW[0]) - [0, 0, 2.2]), (108.95, FARW(BW[0]) + [.1, 0, .0]), (111.55, eA))
    body = lambda t: aim(r, clasp(r, stand(r, BW, 180., t, 5), z=.97), g, t, .80, seed=5, micro=.55)
    def Gm(t): H = bone_mat(r, body(t), "head"); q = off(t); return H @ mat(rx(-30 * q), G0 + np.array([0, -.030 * math.sin(math.pi * min(1, q * 2)) - .125 * q, -.215 * q - .10 * away(t)]))
    def bp(t):
        P = body(t); c = {S: dict(P.hand[S]) for S in "LR"}; k = ease(t, 106.45, 107.05); two_hands(r, P, Gm(t), dict(L=1, R=1))
        for S in "LR": h = P.hand[S]; P.hand[S] = dict(p=lerp(c[S]["p"], h["p"], k), f=nz(lerp(c[S]["f"], h["f"], k)), n=nz(lerp(c[S]["n"], h["n"], k)), pole=h["pole"]); P.fingers[S] = blend_hand("relax", "pinch", k)
        return P
    ph.key_object(gl, st.fr, Gm); B.play(bp, expr={"eyebrows-*-inner-up": lambda t: .10 * ease(t, 108.6, 109.2), "eye-*-slit": lambda t: .12 + .10 * ease(t, 110.8, 111.6), fa.C: lambda t: .20 * ease(t, 111.6, 112.2)}, blink=(107.75, 108.62, 110.95), lid=.17); B.bake(st.fr); A.play(lambda t: aim(A.rig, clasp(A.rig, stand(A.rig, AW, 180., t, 7)), lambda t: FARW(AW[0]), t, .8, seed=8), speech=False); A.bake(st.fr)
    e = at(bone_mat(r, body(109.5), "head"), B.h.eyec); st.cam = create_anamorphic_camera("CAM", e + [.16, 1.50, .02], e + [.03, 0, -.040], 88, 2.4, focus=e + [0, .03, 0]); st.cam.loc = (lambda a, b: lambda t: lerp(a, b, ease(t, 108.4, 112.3)))(e + np.array([.16, 1.50, .02]), e + np.array([.13, 1.36, .02])); wall_light(e, 34.); st.look = dict(exposure=-.70, contrast=1.24, sat=1.18); st.spp = 1.3
@shot("S21B")
def s21b(st):
    """They walk off along the wall, arm in arm, and the wall is much longer than they are."""
    exterior(trees=environment.TREES[:10], east=False); A, B = make("ALBERTO"), make("BIANCA"); run = lambda t: .74 * max(0., t - 114.2)
    def ap(t): P = Pose(); walk_pose(A.rig, P, t, ((15.6, 16.02), -90, run), speed=.74, phase=.0, lift=.045, sway=.7); clasp(A.rig, P, z=.95); P.arm["R"] = (80, 9 * math.sin(t * 4.6), 16); P.hand["R"] = None; P.hand["L"] = dict(p=np.array([P.pos[0] - .20, 15.72, 1.10]), f=nz([-.6, -.75, 0]), n=(0, 0, -1), pole=(.6, .5, -1)); return aim(A.rig, P, lambda t: P.pos + [-5, -.6, 1.4], t, .8, seed=8)
    def bp(t): P = Pose(); walk_pose(B.rig, P, t, ((15.62, 15.48), -90, run), speed=.74, phase=.0, lift=.045, sway=.8); clasp(B.rig, P, z=1.0); return aim(B.rig, P, lambda t: P.pos + [-5, 0, 1.5], t, .8, seed=5)
    A.play(ap, speech=False); B.play(bp, speech=False); A.bake(st.fr); B.bake(st.fr); st.cam = create_architectural_composition("CAM", (25.6, 13.9, 1.50), -81.0, 50, .045, 7, 0., 11.); st.static = True; st.look = dict(exposure=-.25, contrast=1.16, sat=1.14); st.spp = .9

# ===================================================================== THE SECOND CUT: an ending
@shot("E1")
def e1(st):
    """Same flowers, same frame as her great scene. This time there is no audience, and she is telling him the truth."""
    exterior(trees=environment.TREES[:1], east=False); L = make("LIDIA", sway_=True); r = L.rig; T = 62.9; cortege(st, [], lod=1, dens=.4); cp = np.array([BX - .55, PY + 1.42, 1.60]); down = np.array([BX - .32, PY + .34, 1.12])
    G = Gaze((0, down), (132.02, np.array([BX - .30, PY + .62, 1.20])), (133.95, down))
    def lp(t):
        P = lidia_at_coffin(r, T); P.spine = (30, 4, 5); P.shrug = (1, 1); P.breath = .4 * breath(t, .24, 1, 3); P.hand["L"]["p"] = np.array([BX - .20, PY - .10, 1.118]); P.hand["L"]["f"] = nz([.75, .6, -.05]); P.fingers["L"] = "relax"
        return aim(r, P, G, t, .82, roll=-7 + 2.5 * ease(t, 133.7, 134.3), seed=3, micro=.8)
    L.play(lp, expr={"eyebrows-*-inner-up": .12, "eyebrows-right-up": lambda t: .30 * ease(t, 132.0, 132.3), fa.C: lambda t: .10 + .34 * ease(t, 133.55, 134.0), "eye-*-closure": lambda t: .10 * ease(t, 133.6, 134.1)}, blink=(131.1, 133.75), lid=.24); L.bake(st.fr); sway(L.h, .003, frames=st.fr); f = at(bone_mat(r, lp(132.6), "head"), L.h.eyec)
    st.cam = create_anamorphic_camera("CAM", cp, f + [.06, 0, -.02], 58, 2.6, focus=f); st.look = dict(warm=1.06); st.spp = 1.

@shot("E2")
def e2(st):
    """The first conversation, seen again from the same window. One of them has worked; the other has been told something."""
    K = Car(glazing=False, wild=True); exterior(); L, B = Actor(cast.lidia()), Actor(cast.bianca()); rl, rb = L.rig, B.rig; road, roadL = K.p((.2, -8, 1.10)), K.p((-.5, -8, 1.0)); eB, eL = K.p((.385, .0, 1.2)), K.p((-.385, .0, 1.17))
    gL = Gaze((0, K.p((-.45, -1.2, .75))), (140.75, K.p((.10, -1.25, 1.13))), (144.25, K.p((-.2, -3., .95))), (145.95, K.p((.12, -1.20, 1.14))))
    def lp(t):
        P = seat(rl, K, LSEAT, -9, yaw=2); P.breath = .35 * breath(t, .22); P = aim(rl, P, gL, t, .8, roll=-3, seed=3); lap = K.p((-.385, -.30, .76)); P.hand = dict(L=dict(p=lap + K.d((.06, .02, 0)), f=K.d((-.75, -.6, .05)), n=(0, 0, -1), pole=(.8, .4, -1)), R=dict(p=lap + K.d((-.06, .04, .012)), f=K.d((.75, -.6, .05)), n=(0, 0, -1), pole=(-.8, .4, -1))); return P
    L.play(lp, expr={"eyebrows-*-inner-up": lambda t: .12 + .38 * ease(t, 145.9, 146.5), "eyebrows-*-up": lambda t: .30 * ease(t, 140.9, 141.2) * (1 - ease(t, 143.9, 144.3))}, blink=(140.8, 143.1, 144.3, 146.45), lid=.18)
    def bp(t):
        P = seat(rb, K, BSEAT, -5); P.breath = .35 * breath(t, .18, 1, 2) - .3 * ease(t, 144.6, 145.4); P = aim(rb, P, Gaze((0, road), (144.5, K.p((.25, -3., .82))), (146.6, road)), t, .72, seed=5, micro=.4); w = lambda x: K.p((x, -.44, .98)); P.hand = dict(L=dict(p=w(.50), f=K.d((-.35, -.85, .35)), n=K.d((-.2, -.35, -1)), pole=(.8, .4, -1)), R=dict(p=K.p((.36, -.27, .79)), f=K.d((.75, -.6, .05)), n=(0, 0, -1), pole=(-.8, .4, -1))); return P
    B.play(bp, expr={"eyebrows-*-down": .06, "eyebrows-*-inner-up": lambda t: .22 * ease(t, 145.2, 146.0), fa.C: lambda t: .16 * ease(t, 146.2, 146.8), fa.B: lambda t: .14 * (1 - ease(t, 143.4, 143.7))}, blink=(142.2, 144.6, 146.9), lid=.42); L.bake(st.fr); B.bake(st.fr)
    c = K.p((-2.55, -1.42, 1.17)); st.cam = create_anamorphic_camera("CAM", c, K.p((-.13, -.10, 1.135)), 82, 2.6); animate_dolly(st.cam, c, c + K.d((.12, .06, 0)), 139, 148); animate_rack_focus(st.cam, [(139.0, eL), (143.05, eL), (143.6, eB), (148, eB)])
    lighting.area("fill", K.p((-1.7, -1.9, 1.6)), eL, 1.2, 7, (1., .88, .74)); st.look = dict(warm=1.12, exposure=-.12); st.spp = 1.3; sway(L.h, .002, frames=st.fr)

@shot("E3")
def e3(st):
    """The film opened on an eye that wept to order. The same lens, the same light: nobody has paid for this one."""
    T0 = 150.; K = Car(glazing=False); lighting.sky(strength=.05, sun=0.); B = Actor(cast.bianca()); r = B.rig; ahead = K.p((.42, -3., 1.16)); side = K.p((-.02, -.60, 1.18)); hold_ = lambda t: ease(t, 151.2, 152.8) * (1 - .5 * ease(t, 154.6, 155.4)); G = Gaze((0, ahead), (156.95, side))
    def bp(t):
        k = hold_(t); P = seat(r, K, BSEAT, -5); P.breath = .30 * breath(t, .2) + .25 * k; P = aim(r, P, lambda t: ahead, t, .9, roll=-1.5, seed=5, micro=.35 + .25 * k); P.head = tuple(np.asarray(P.head) + [.22 * k * math.sin(t * 19), .15 * k * math.sin(t * 15 + 1), 0]); P.gaze = G.eye(t); return P
    shut = lambda t: .16 + .10 * hold_(t) + .03 * drift(t, 4, 5.) * hold_(t) - .10 * ease(t, 156.95, 157.1)
    B.play(bp, expr={"eyebrows-*-inner-up": lambda t: .10 + .34 * hold_(t), "eye-*-slit": lambda t: .16 * hold_(t), "eye-*-closure": lambda t: min(1, shut(t))}, blink=(155.25,), lid=0., speech=False)
    for v in B.h.ob["eyeR"].data.vertices: v.co.y += .0009
    B.bake(st.fr); M = bone_mat(r, bp(152.0), "head"); eye = at(M, B.h.eR); fwd = nz(M[:3, :3] @ [0, -1., 0]); rt = K.d((1, 0, 0))
    tears(st, B, eye, fwd, T0, Curve((3.05, 0), (3.40, .0026), (3.95, .0046), (4.45, .0052), (4.95, .0095), (5.50, .0175), (6.10, .030)), lambda t: 1.15 * ease(t, .6, 3.0) * (1 - .5 * ease(t, 3.1, 3.6)) + .10 + .35 * ease(t, 5.3, 7.2))
    iris = [n for n in bpy.data.materials["BIANCA.iris"].node_tree.nodes if n.type == "BSDF_PRINCIPLED"][0]; iris.inputs["Specular IOR Level"].default_value = 0.
    for dx in (-.11, .11): p_ = lighting.area("pane", eye + fwd * .50 - rt * (.25 + dx) + [0, 0, .02], eye, .19, 9.0, (1., .96, .88), .30); p_.visible_diffuse = False; p_.visible_glossy = True
    lighting.area("key", eye + fwd * .34 - rt * .52 + [0, 0, .24], eye, .26, 5.6, (1., .88, .72)); lighting.area("rim", eye + rt * .7 + fwd * .1 + [0, 0, .25], eye, .4, 1.5, (.58, .72, .88)); lighting.area("low", eye + fwd * .5 + [0, 0, -.5], eye, .5, .28, (1., .72, .5))
    st.cam = create_extreme_closeup("CAM", eye + np.array([0, 0, -.0046]) + rt * .001, fwd - .16 * rt, .074, 105, 9., focus=eye + fwd * .010); st.look = dict(exposure=-.05, contrast=1.24, sat=1.10); st.spp = 1.0

@shot("E4")
def e4(st):
    """What she has been looking for among the women: a hand, spread on the travertine, and the ring."""
    exterior(trees=environment.TREES[:1], east=False); A = make("ALBERTO", 2); r = A.rig; props.signet(A.h, r, "R", 1.12); fn = lambda t: alberto_wall(r, t); curl = lambda t: .42 * ease(t, 85.75, 86.35)
    def pose(t):
        P = fn(t); w0 = np.array([WALLP[0] + .47, 16.948, 1.40 - .012 * ease(t, 85.75, 86.35)]); P.hand["R"] = dict(p=w0, f=nz([.10, .035, 1.]), n=nz([0, 1., -.05]), pole=(-.75, .3, -.9)); P.fingers["R"] = blend_hand("splay", "relax", curl(t)); return P
    A.play(pose, speech=False); A.bake(st.fr); q = at(bone_mat(r, pose(86.0), "finger4-1.R"), r.H["finger4-1.R"]); st.cam = create_anamorphic_camera("CAM", q + [.30, -.52, .10], q + [-.012, 0, .000], 70, 4.0, focus=q); st.static = True; st.look = dict(exposure=-.30, contrast=1.18, sat=1.14); st.spp = 1.
@shot("E5", "E6")
def e56(st):
    """Not this one. Not this one either."""
    k = "ANZIANA" if st.id == "E5" else "CIGLIO"; p = spot(k); H = {}; t0 = st.t0; make_ = make; rub = lambda t: .5 + .5 * math.sin((t - t0) * (7.5 if st.id == "E5" else 4.2))
    def mk(n, *a, **q): x = make_(n, *a, **q); H.setdefault("r", x.rig) if n == k else None; return x
    def pose(t):
        rg = H["r"]; P = clasp(rg, stand(rg, p, -90, t, 5)); P.fingers = dict(L=blend_hand("relax", "flat", .5 * rub(t)), R=blend_hand("relax", "grip", .35 * rub(t + .3))); P.hand["L"]["p"] = P.hand["L"]["p"] + np.array([0, .010 * rub(t), .006 * rub(t)]); return P
    globals()["make"] = mk
    try: insert(st, k, (-1, 0, 0), bg=["F3" if st.id == "E5" else "F2"], pose=pose)
    finally: globals()["make"] = make_
    P = pose(t0 + .6); c = (P.hand["L"]["p"] + P.hand["R"]["p"]) / 2 + np.array([-.07, 0, -.02]); st.cam = create_anamorphic_camera("CAM", c + [-.80, .50, .16], c, 85, 3.2, focus=c)

import staging3                                                          # the third cut
