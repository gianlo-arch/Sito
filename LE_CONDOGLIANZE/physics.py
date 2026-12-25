"""Small deterministic simulations: wind-borne paper, a falling photograph, a shoe that lets go."""
import numpy as np, bpy
from body_animation import set_curves, beat
from config import FPS

def paper_sim(frames, start, w=.58, h=.42, nx=19, ny=15, seed=2, wind=lambda t, p: np.zeros_like(p), sub=26, stiff=.93, curl=.03, ground=0., yaw=0.):
    """Verlet sheet with stretch, shear and bending constraints in a turbulent wind field. Returns (F, N, 3)."""
    x, y = np.meshgrid(np.linspace(-w / 2, w / 2, nx), np.linspace(-h / 2, h / 2, ny), indexing="ij"); z = .004 + curl * (np.abs(x) / w * 2) ** 2.2 + .012 * np.sin(y * 14 + x * 6) ** 2; c, s = np.cos(yaw), np.sin(yaw)
    P = np.stack([x * c - y * s, x * s + y * c, z], -1).reshape(-1, 3) + np.asarray(start, float); Q = P.copy(); I = np.arange(nx * ny).reshape(nx, ny); E = []
    for a, b in ((I[1:], I[:-1]), (I[:, 1:], I[:, :-1]), (I[1:, 1:], I[:-1, :-1]), (I[1:, :-1], I[:-1, 1:]), (I[2:], I[:-2]), (I[:, 2:], I[:, :-2]), (I[4:], I[:-4]), (I[:, 4:], I[:, :-4])): E.append(np.c_[a.ravel(), b.ravel()])
    k = np.concatenate([np.full(len(e), v) for e, v in zip(E, (1, 1, .8, .8, .5, .5, .28, .28))]); E = np.concatenate(E); L = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1); flat = np.stack([x, y, 0 * x], -1).reshape(-1, 3); L = .6 * L + .4 * np.linalg.norm(flat[E[:, 0]] - flat[E[:, 1]], axis=1); deg = np.bincount(E.ravel(), minlength=len(P))[:, None]
    dt = 1 / FPS / sub; out = []; r = np.random.default_rng(seed)
    for f in frames:
        for q in range(sub):
            t = (f + q / sub) / FPS; G = P.reshape(nx, ny, 3); n = np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1)).reshape(-1, 3); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
            v = (P - Q) / dt; rel = wind(t, P) - v; fn = (rel * n).sum(1, keepdims=True); acc = np.array([0, 0, -9.81]) + n * fn * np.abs(fn) * 5.2 + rel * .55; acc = np.clip(acc, -160, 160); N = P + (P - Q) * .9985 + acc * dt * dt; Q = P; P = N
            for _ in range(5):
                d = P[E[:, 0]] - P[E[:, 1]]; l = np.linalg.norm(d, axis=1); g = (d * ((l - L) / (l + 1e-9) * .5 * k * stiff)[:, None]); m = np.zeros_like(P); np.add.at(m, E[:, 0], -g); np.add.at(m, E[:, 1], g); P = P + m / deg * 2.6
            lo = P[:, 2] < ground + .003; P[lo, 2] = ground + .003; Q[lo] += (P[lo] - Q[lo]) * np.array([.35, .35, 1.])
        out.append(P.copy())
    return np.array(out), nx, ny

def bake_points(ob, frames, pts):
    """Per-frame vertex positions as shape keys (keeps motion blur and travels inside the .blend)."""
    if not ob.data.shape_keys: ob.shape_key_add(name="Basis")
    fr = np.asarray(frames, float); cu = []
    for i, f in enumerate(frames):
        k = ob.shape_key_add(name=f"f{f}"); k.value = 0; k.data.foreach_set("co", np.asarray(pts[i], np.float32).ravel()); v = np.zeros(len(fr)); v[i] = 1; cu.append((f'key_blocks["f{f}"].value', 0, v))
    set_curves(ob.data.shape_keys, "KEY", ob.name + ".sim", fr, cu)

def flutter(t0, p0, vel, yaw0, ground, amp=.14, freq=1.55, tilt=48, fall=.92, seed=0, flip=False):
    """Phugoid descent of a small card: returns f(t) -> (pos, euler xyz) and the landing time. Eases to rest without bouncing."""
    H = p0[2] - ground; T = H / fall; w = 2 * np.pi * freq
    def f(t):
        u = np.clip(t - t0, 0, T + .22); k = min(1, u / .25); e = np.clip((T - u) / .28, 0, 1); a = amp * k * np.sin(w * u) * (.35 + .65 * e); z = p0[2] - fall * u + .030 * k * np.cos(2 * w * u) * e - .03 * k * e; land = np.clip((u - T) / .22, 0, 1)
        z = max(ground + (.0064 if flip else .0012), z); x, y = p0[0] + vel[0] * u + a, p0[1] + vel[1] * u + .4 * amp * k * np.cos(w * u * .7) * e; rx_ = np.radians(tilt * .45) * k * np.sin(w * u * .7 + .6) * e; ry_ = np.radians(-tilt) * k * np.cos(w * u) * e + (np.pi if flip else 0) * (1 if u > 0 else 1); return np.array([x, y, z]), np.array([rx_, ry_, yaw0 + 1.1 * u / T * (1 - .3 * land)])
    return f, t0 + T + .22

def key_object(ob, frames, fn):
    """fn(t) -> 4x4 world matrix, or (loc, euler), or (loc, euler, scale)."""
    from mathutils import Matrix; L, R, S, prev = [], [], [], None
    for fr in frames:
        m = fn(beat(fr) / FPS); s = (1, 1, 1)
        if isinstance(m, tuple): l, e = m[0], m[1]; s = m[2] if len(m) > 2 else s; q = None; e = tuple(e)
        else: M = Matrix(np.asarray(m).tolist()); l = M.to_translation(); q = M.to_euler("XYZ", prev) if prev else M.to_euler("XYZ"); prev = q; e = tuple(q)
        L.append(tuple(l)); R.append(e); S.append(tuple(s))
    L, R, S = map(np.array, (L, R, S)); R = np.unwrap(R, axis=0); set_curves(ob, "OBJECT", ob.name + ".key", np.asarray(frames, float), [("location", i, L[:, i]) for i in range(3)] + [("rotation_euler", i, R[:, i]) for i in range(3)] + [("scale", i, S[:, i]) for i in range(3)], "HOLD")

def show(ob, frames, on):
    """Keyed visibility for an object tree."""
    v = np.array([0. if on(f / FPS) else 1. for f in frames])
    for o in [ob] + list(ob.children_recursive): set_curves(o, "OBJECT", o.name + ".vis", np.asarray(frames, float), [("hide_render", 0, v)], interp="CONSTANT", merge=True)
