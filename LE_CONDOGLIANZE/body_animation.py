"""Procedural acting: analytic FK/IK on the anatomical skeleton, baked to keyframes.

A performance is a function  pose(t) -> Pose  where t is film time in seconds.
All rotations are expressed in body axes (X = the actor's left, -Y = forward, Z = up),
so poses read like stage directions instead of bone rolls.
"""
import numpy as np, bpy
from config import FPS
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Rotation as Ro

def rx(d): return Ro.from_euler("x", d, degrees=True).as_matrix()
def ry(d): return Ro.from_euler("y", d, degrees=True).as_matrix()
def rz(d): return Ro.from_euler("z", d, degrees=True).as_matrix()
def nz(v): v = np.asarray(v, float); return v / max(np.linalg.norm(v), 1e-9)
def ease(t, a, b):                                             # minimum-jerk 0..1
    x = np.clip((t - a) / max(b - a, 1e-6), 0, 1); return x ** 3 * (10 - 15 * x + 6 * x * x)
def lerp(a, b, k): return np.asarray(a, float) * (1 - k) + np.asarray(b, float) * k

# ---- the style of movement: figures live on twos, like painted animation; a shot may ask for ones where the action is violent
STEP = [lambda t: 2]
def beat(f):
    """The drawing that is on screen at frame f."""
    n = STEP[0](f / FPS); return f if n == 1 else int(f // n * n)

class Curve:
    """Bezier-like monotone spline through (t, value) keys; holds at the ends."""
    def __init__(s, *keys):
        k = sorted(keys, key=lambda x: x[0]); s.t = np.array([x[0] for x in k], float); s.v = np.array([np.atleast_1d(x[1]) for x in k], float)
        s.f = PchipInterpolator(s.t, s.v, axis=0) if len(k) > 1 else None; s.scalar = np.ndim(k[0][1]) == 0
    def __call__(s, t):
        r = s.v[0] if s.f is None else s.f(np.clip(t, s.t[0], s.t[-1])); return float(r[0]) if s.scalar else np.array(r)

def drift(t, seed, f=.35, n=4):
    """slow organic wander in [-1, 1]"""
    r = np.random.default_rng(seed); a = r.uniform(.6, 1.4, n) * f; p = r.uniform(0, 6.28, n); w = 1 / (1 + np.arange(n) * .5)
    return float((np.sin(2 * np.pi * a * np.array([1, 1.7, 2.6, 3.9])[:n] * t + p) * w).sum() / w.sum())

FINGER = {1: ["finger1-1", "finger1-2", "finger1-3"], **{k: [f"finger{k}-1", f"finger{k}-2", f"finger{k}-3"] for k in (2, 3, 4, 5)}}
# curls in degrees: thumb, index, middle, ring, little -> (knuckle, middle, tip); spread in degrees
HANDS = {
 "relax":  dict(c={1: (8, 10, 8), 2: (18, 22, 12), 3: (24, 28, 14), 4: (28, 32, 16), 5: (32, 34, 18)}, s={}),
 "flat":   dict(c={1: (4, 4, 2), 2: (4, 6, 3), 3: (5, 7, 4), 4: (7, 9, 4), 5: (9, 10, 5)}, s={}),
 "fist":   dict(c={1: (30, 34, 26), 2: (72, 88, 50), 3: (76, 92, 52), 4: (78, 92, 52), 5: (80, 90, 50)}, s={}),
 "grip":   dict(c={1: (26, 24, 16), 2: (44, 52, 30), 3: (50, 58, 32), 4: (54, 60, 34), 5: (58, 62, 34)}, s={}),
 "pinch":  dict(c={1: (22, 26, 20), 2: (46, 44, 22), 3: (48, 48, 24), 4: (52, 56, 30), 5: (54, 58, 32)}, s={}),
 "cig":    dict(c={1: (10, 14, 10), 2: (16, 14, 8), 3: (20, 16, 9), 4: (42, 50, 28), 5: (46, 54, 30)}, s={2: 5, 3: -3}),
 "splay":  dict(c={1: (0, 2, 2), 2: (2, 8, 4), 3: (2, 6, 4), 4: (3, 8, 4), 5: (4, 10, 6)}, s={2: 9, 3: 2, 4: -5, 5: -12}),
}
def blend_hand(a, b, k):
    A, B = HANDS[a] if isinstance(a, str) else a, HANDS[b] if isinstance(b, str) else b
    return dict(c={f: tuple(np.array(A["c"][f]) * (1 - k) + np.array(B["c"][f]) * k) for f in range(1, 6)},
                s={f: A["s"].get(f, 0) * (1 - k) + B["s"].get(f, 0) * k for f in range(2, 6)})

class Pose:
    def __init__(s, **k):
        s.pos = np.zeros(3); s.yaw = 0.; s.pelvis = (0, 0, 0); s.hip = np.zeros(3)     # pelvis (pitch, roll, yaw); hip = offset from rest
        s.spine = (0, 0, 0); s.neck = (0, 0, 0); s.head = (0, 0, 0)                     # pitch fwd +, roll to the left +, yaw to the left +
        s.shrug = (0, 0); s.breath = 0.; s.gaze = None; s.eyes = (0, 0)                  # gaze: world point, or eyes (yaw, pitch)
        s.hand = {"L": None, "R": None}; s.fingers = {"L": "relax", "R": "relax"}; s.arm = {"L": (62, 8, 12), "R": (62, 8, 12)}   # FK arm: (down, fwd, elbow)
        s.foot = {"L": None, "R": None}; s.leg = {"L": (0, 0, 0), "R": (0, 0, 0)}        # foot IK: dict(p=, pitch=, yaw=, toe=) or FK leg (fwd, out, knee)
        s.toe = {"L": 0., "R": 0.}; s.footp = {"L": None, "R": None}
        for a, b in k.items(): setattr(s, a, b)

class Rig:
    def __init__(s, human):
        s.h = human; s.arm = human.arm; bs = human.arm.data.bones; s.names = [b.name for b in bs]
        order = []; 
        def walk(b): order.append(b.name); [walk(c) for c in b.children]
        [walk(b) for b in bs if b.parent is None]; s.order = order
        s.R = {b.name: np.array(b.matrix_local.to_3x3()) for b in bs}; s.H = {b.name: np.array(b.head_local) for b in bs}
        s.Tl = {b.name: np.array(b.tail_local) for b in bs}; s.par = {b.name: b.parent.name if b.parent else None for b in bs}
        s.palm0 = {}; s.fdir0 = {}; s.curl = {}
        for S, sg in (("L", 1), ("R", -1)):
            w, i, m, l = s.H["wrist." + S], s.H["finger2-1." + S], s.H["finger3-1." + S], s.H["finger5-1." + S]
            f = nz(m - w); n = nz(np.cross(i - w, l - w)) * sg; n = n if n[2] < 0 else -n       # palm looks down in the rest pose
            s.fdir0[S], s.palm0[S] = f, nz(n - f * (n @ f))
            for k in range(1, 6):
                for b in FINGER[k]:
                    d = nz(s.Tl[f"{b}.{S}"] - s.H[f"{b}.{S}"]); p = s.palm0[S] if k > 1 else nz(s.palm0[S] * .45 + nz(l - i) * .9)
                    s.curl[f"{b}.{S}"] = nz(np.cross(d, p))                                      # rotating about it closes the finger
        s.ground = 0.; s.heel = getattr(human, "heel", 0.)
        s.frames = []; s.data = {b: [] for b in s.names}; s.root = []; s.log = []

    # -------------------------------------------------------------- one frame
    def solve(s, P, t=0.):
        D, T, X = {}, {}, {}
        W = rz(P.yaw)                                               # body -> world (yaw only)
        to_body = lambda p: W.T @ (np.asarray(p, float) - np.asarray(P.pos, float))
        sp_, ro_, yw = P.spine; k = {"spine05": .16, "spine04": .24, "spine03": .24, "spine02": .20, "spine01": .16}
        for b, w in k.items(): D[b] = rz(yw * w) @ ry(ro_ * w) @ rx(sp_ * w)
        D["root"] = np.asarray(P.pelvis) if np.ndim(P.pelvis) == 2 else rz(P.pelvis[2]) @ ry(P.pelvis[1]) @ rx(P.pelvis[0]); D["spine02"] = D["spine02"] @ rx(-1.1 * P.breath)
        for b, w in {"neck01": .34, "neck02": .33, "neck03": .33}.items(): D[b] = rz(P.neck[2] * w) @ ry(P.neck[1] * w) @ rx(P.neck[0] * w)
        D["neck01"] = D["neck01"] @ rx(.7 * P.breath); D["head"] = rz(P.head[2]) @ ry(P.head[1]) @ rx(P.head[0])
        for S, sg, sh in (("L", 1, P.shrug[0]), ("R", -1, P.shrug[1])): D["clavicle." + S] = ry(-sg * (sh + .8 * P.breath))
        I = np.eye(3)
        def place(b):
            p = s.par[b]
            if p is None: T[b] = D.get(b, I); X[b] = s.H[b] + np.asarray(P.hip, float); return
            X[b] = X[p] + T[p] @ (s.H[b] - s.H[p]); T[b] = T[p] @ D.get(b, I)
        done = set()
        def ensure(b):
            if b in done: return
            if s.par[b]: ensure(s.par[b])
            place(b); done.add(b)
        def setT(b, M):                                            # force the total rotation of b
            p = s.par[b]; ensure(p); D[b] = T[p].T @ M; done.discard(b); place(b); done.add(b)
        def two_bone(a, b, c, goal, pole, bend0):
            ensure(s.par[a]); ensure(a); S0 = X[a]; L1, L2 = np.linalg.norm(s.H[b] - s.H[a]), np.linalg.norm(s.H[c] - s.H[b])
            v = goal - S0; d = np.linalg.norm(v); dd = np.clip(d, abs(L1 - L2) + 1e-3, (L1 + L2) * .9985); u = v / max(d, 1e-9)
            if d > (L1 + L2): s.log.append((round(t, 2), a, round(d - L1 - L2, 3)))
            ca = (L1 ** 2 + dd ** 2 - L2 ** 2) / (2 * L1 * dd); pp = nz(pole - u * (pole @ u)); E = S0 + u * L1 * ca + pp * L1 * np.sqrt(max(0, 1 - ca * ca)); G = S0 + u * dd
            d1, d2 = nz(E - S0), nz(G - E); n = nz(np.cross(d1, d2)) if np.linalg.norm(np.cross(d1, d2)) > 1e-3 else nz(np.cross(d1, -pp))
            fr = lambda x, y: np.stack([x, y, np.cross(x, y)], 1)
            u0, l0 = nz(s.H[b] - s.H[a]), nz(s.H[c] - s.H[b]); n0 = nz(np.cross(u0, bend0)); n1 = nz(n0 - l0 * (n0 @ l0))
            setT(a, fr(d1, n) @ fr(u0, n0).T); mid = [q for q in s.names if s.par[q] == a and q.startswith(a[:-4])]
            for q in mid: ensure(q)
            setT(b, fr(d2, n) @ fr(l0, n1).T); return G
        for S, sg in (("L", 1), ("R", -1)):
            ua, la, la2, wr = f"upperarm01.{S}", f"lowerarm01.{S}", f"lowerarm02.{S}", f"wrist.{S}"; h = P.hand[S]; fwd = np.array([0, -1., 0])
            ensure(f"shoulder01.{S}"); chest = T["spine01"]
            if h is None:
                dn, fw, el = P.arm[S]; d0 = nz(s.H[la] - s.H[ua]); base = np.degrees(np.arctan2(-d0[2], abs(d0[0])))
                M = chest @ rx(-fw) @ ry(sg * (dn - base)); setT(ua, M); ensure(f"upperarm02.{S}"); l0 = nz(s.H[wr] - s.H[la]); ax = nz(np.cross(l0, fwd)); flex0 = np.degrees(np.arccos(np.clip(nz(s.H[la] - s.H[ua]) @ l0, -1, 1))); D[la] = Ro.from_rotvec(ax * np.radians(el - flex0 * .8)).as_matrix(); ensure(la); ensure(la2)
                D[wr] = Ro.from_rotvec(l0 * np.radians(sg * 10)).as_matrix() @ np.eye(3); D[la2] = Ro.from_rotvec(l0 * np.radians(sg * 6)).as_matrix(); done.discard(la2); ensure(la2); ensure(wr)
            else:
                g = to_body(h["p"]); fd = nz(W.T @ np.asarray(h["f"], float)); pn = W.T @ np.asarray(h["n"], float); pn = nz(pn - fd * (pn @ fd))
                fr = lambda x, y: np.stack([x, y, np.cross(x, y)], 1); M = fr(fd, pn) @ fr(s.fdir0[S], s.palm0[S]).T
                grip = np.asarray(h.get("grip", (0, 0, 0)), float)                                # goal is a point in the hand: (along fingers, along palm normal, across)
                g = g - fr(fd, pn) @ grip; pole = np.asarray(h.get("pole", (sg * .55, .45, -1.)), float); two_bone(ua, la, wr, g, pole, fwd)
                l0 = nz(s.H[wr] - s.H[la]); rel = T[la].T @ M; q = Ro.from_matrix(rel).as_quat(); tw = 2 * np.degrees(np.arctan2(q[:3] @ l0, q[3])); tw = (tw + 180) % 360 - 180
                D[la2] = Ro.from_rotvec(l0 * np.radians(np.clip(tw, -110, 110) * .55)).as_matrix(); done.discard(la2); ensure(la2); setT(wr, M)
            H = P.fingers[S]; H = HANDS[H] if isinstance(H, str) else H
            for k in range(1, 6):
                for j, b in enumerate(FINGER[k]):
                    b = f"{b}.{S}"; m = Ro.from_rotvec(s.curl[b] * np.radians(H["c"][k][j])).as_matrix()
                    if j == 0 and H["s"].get(k): m = Ro.from_rotvec(s.palm0[S] * np.radians(-sg * H["s"][k])).as_matrix() @ m
                    D[b] = m
            ul, ll, ft = f"upperleg01.{S}", f"lowerleg01.{S}", f"foot.{S}"; f = P.foot[S]; ensure(f"pelvis.{S}")
            pt0 = np.degrees(np.arcsin(min(.6, s.heel / .165))) if s.heel else 0
            if f is None:
                fw, out, kn = P.leg[S]; D[ul] = ry(-sg * out) @ rx(-fw); ensure(f"upperleg02.{S}"); D[ll] = rx(kn); ensure(f"lowerleg02.{S}")
                pt = pt0 if P.footp[S] is None else P.footp[S]; D[ft] = rx(pt); ensure(ft); D["toe1-1." + S] = rx(-pt * .8 + P.toe[S])
            else:
                g = to_body(f["p"]); pt = f.get("pitch", 0.); yw = f.get("yaw", 0.); M = W.T @ np.asarray(f["R"]) if "R" in f else rz(yw) @ rx(pt0 + pt)          # pitch + = heel up
                pole = np.asarray(f.get("pole", (sg * .12, -1., .1)), float); two_bone(ul, ll, ft, g, rz(yw) @ pole, np.array([0, 1., 0])); setT(ft, M)
                for b in ("toe1-1.", ): D[b + S] = rx(-pt0 * .85 - max(0, pt) * .8 + f.get("toe", 0))
            for k in "2345": D[f"toe{k}-1.{S}"] = D["toe1-1." + S]
        for b in s.order: ensure(b)
        for S in "LR":
            b = "eye." + S
            if P.gaze is not None:
                loc = T["head"].T @ nz(to_body(P.gaze) - X[b]); y = np.degrees(np.arctan2(loc[0], -loc[1])); p_ = np.degrees(np.arcsin(np.clip(-loc[2], -1, 1)))
            else: y, p_ = P.eyes
            y, p_ = np.clip(y, -36, 36), np.clip(p_, -26, 30); D[b] = rz(y) @ rx(p_); s._eye = (y, p_)
        s.X, s.T = X, T
        return D, W, X, T

    def key(s, frame, P):
        D, W, X, T = s.solve(P, frame / FPS); s.frames.append(frame)
        for b in s.names:
            m = D.get(b); q = np.array([1., 0, 0, 0]) if m is None else np.roll(Ro.from_matrix(s.R[b].T @ m @ s.R[b]).as_quat(), 1)
            L = s.data[b]
            if L and (L[-1] @ q) < 0: q = -q
            L.append(q)
        s.root.append(np.r_[P.pos, np.radians(P.yaw), s.R["root"].T @ np.asarray(P.hip, float)]); s.eyes_log = getattr(s, "eyes_log", []) + [s._eye]
        return {k: W @ v + P.pos for k, v in X.items()}

    def world(s, P, bone, local=(0, 0, 0)):
        """World position of a point rigidly attached to a bone (offset in body axes of the bone)."""
        D, W, X, T = s.solve(P); return W @ (X[bone] + T[bone] @ np.asarray(local, float)) + P.pos

    def bake(s):
        fr = np.array(s.frames, float); cu = []
        for b, L in s.data.items():
            Q = np.array(L)
            if np.abs(Q - Q[0]).max() < 1e-7 and np.abs(Q[0] - [1, 0, 0, 0]).max() < 1e-7: continue
            cu += [(f'pose.bones["{b}"].rotation_quaternion', i, Q[:, i]) for i in range(4)]
        R = np.array(s.root); cu += [("location", i, R[:, i]) for i in range(3)] + [("rotation_euler", 2, np.unwrap(R[:, 3]))]
        cu += [('pose.bones["root"].location', i, R[:, 4 + i]) for i in range(3)]
        set_curves(s.arm, "OBJECT", s.arm.name + ".act", fr, cu, "HOLD")

def set_curves(idb, idtype, name, frames, curves, interp="LINEAR", merge=False):
    """Write dense keyframes through Blender's layered action API. HOLD = a pose stays put for as long as the shutter is open."""
    if interp == "HOLD":
        frames = np.asarray(frames, float); live = all(STEP[0](f / FPS) == 1 for f in frames); interp = "LINEAR" if live else "CONSTANT"; frames = frames if live else frames - .45
    old = idb.animation_data if merge else None
    if old and old.action: act, slot = old.action, old.action_slot; st = act.layers[0].strips[0]          # add to the movement already there
    else: act = bpy.data.actions.new(name); slot = act.slots.new(id_type=idtype, name=idb.name); st = act.layers.new("L").strips.new(type="KEYFRAME")
    cb = st.channelbag(slot, ensure=True); [cb.fcurves.remove(fc) for fc in list(cb.fcurves) if merge and any(fc.data_path == p and fc.array_index == i for p, i, _ in curves)]
    n = len(frames); ip = bpy.types.Keyframe.bl_rna.properties["interpolation"].enum_items[interp].value
    for path, idx, val in curves:
        val = np.asarray(val, float)
        if n > 1 and np.ptp(val) < 1e-9: fr, v = frames[:1], val[:1]
        else: fr, v = frames, val
        fc = cb.fcurves.new(path, index=idx); fc.keyframe_points.add(len(fr)); co = np.empty(2 * len(fr)); co[0::2], co[1::2] = fr, v
        fc.keyframe_points.foreach_set("co", co); fc.keyframe_points.foreach_set("interpolation", np.full(len(fr), ip, np.int32)); fc.update()
    ad = idb.animation_data or idb.animation_data_create(); ad.action = act; ad.action_slot = slot; return act, slot

def breath(t, rate=.24, depth=1., seed=0):
    x = (t * rate + seed * .37) % 1.; return depth * (np.sin(np.pi * min(1, x / .42)) ** 1.2 if x < .21 else np.cos(np.pi / 2 * min(1, (x - .21) / .62)) ** 1.5 if x < .83 else 0.)

# ------------------------------------------------------------------- walking
def walk(path_s, t, speed=1.05, step=None, width=.075, ground=0., phase=0., lift=.055, sway=1., male=False, bounce=1.):
    """Foot-planted gait along a straight line. path_s(t) -> (pos2d, yaw). Feet are locked to the ground while in stance."""
    step = step or .62 * (speed / 1.1) ** .5; dist = lambda tt: path_s(tt)[2]; d = dist(t); L2 = 2 * step
    out = {}; c = (d / L2 + phase) % 1.
    for S, off, sg in (("L", 0., 1), ("R", .5, -1)):
        u = (d / L2 + phase + off); k = np.floor(u); x = u - k                      # stance for x < .60, swing after
        plant = (k - phase - off) * L2 + .30 * L2; nxt = plant + L2                 # body distance at which the foot is under the hip
        if x < .60: fd = plant; z = 0.; pt = -14 * (1 - ease(x, 0, .10)) + 34 * ease(x, .42, .60) ** 1.4; hz = 0.
        else:
            q = (x - .60) / .40; e = ease(q, 0, 1); fd = plant + (nxt - plant) * e; hz = lift * np.sin(np.pi * q) ** 1.1; pt = 34 * (1 - ease(q, 0, .5)) - 14 * ease(q, .45, 1)
        out[S] = (fd - d, hz, pt, sg * width)
    osc = np.cos(4 * np.pi * (c + .02)); return out, c, dict(z=-.014 * bounce * osc - .012 * bounce, roll=2.6 * sway * np.sin(2 * np.pi * (c - .05)), x=.016 * sway * np.sin(2 * np.pi * (c - .05)), yaw=5.5 * sway * np.cos(2 * np.pi * c + .4), arm=np.cos(2 * np.pi * c))

def walk_pose(rig, P, t, line, **kw):
    """line = (p0 (x,y), direction yaw in degrees, distance function s(t)); yaw 0 walks towards -Y"""
    p0, yaw, sfun = line; f, c, b = walk(lambda tt: (None, None, sfun(tt)), t, **kw); d = np.array([np.sin(np.radians(yaw)), -np.cos(np.radians(yaw)), 0]); lat = np.array([d[1] * -1, d[0], 0])
    pos = np.array([p0[0], p0[1], kw.get("ground", 0.)]) + d * sfun(t); P.pos = pos; P.yaw = yaw; ank = rig.H["foot.L"][2] + rig.heel * .80; moving = np.clip(kw.get("speed", 1.) / .5, 0, 1)
    P.hip = np.array([b["x"], 0, b["z"] + rig.heel * .8 * 1.0 - .004]); P.pelvis = (2 * moving, b["roll"], b["yaw"]); P.spine = (P.spine[0], P.spine[1] - b["roll"] * .8, P.spine[2] - b["yaw"] * 1.5)
    r0 = .165                                                                       # ankle -> ball of the foot
    for S in "LR":
        fd, hz, pt, w = f[S]; a = np.radians(max(0, pt)); up = np.sin(a) * r0 * .82; fwd = (1 - np.cos(a)) * r0; hs = np.radians(min(0, pt)); up += -np.sin(hs) * .035
        P.foot[S] = dict(p=pos + d * (fd + fwd) + lat * w * 1. + np.array([0, 0, ank + hz + up]), pitch=pt, yaw=(5 if S == "L" else -5))
    return b, c
