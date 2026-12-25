"""Camera department: anamorphic optics, dollies, rack focus and period photochemical finish.

Everything is keyed from functions of film time, so a camera move is a formula rather than a clip.
"""
import math, numpy as np, bpy
from mathutils import Vector, Matrix
from config import FPS, MASTER_W, MASTER_H, SHUTTER
from body_animation import set_curves, Curve, ease, lerp, drift, beat

SENSOR = 36.0                                                          # horizontal, spherical-equivalent millimetres
_f = lambda v: v if callable(v) else (lambda t, v=v: v)

def look_rot(loc, target, roll=0.):
    q = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y"); return (q.to_matrix() @ Matrix.Rotation(math.radians(roll), 3, "Z"))

class Cam:
    def __init__(s, name):
        s.data = bpy.data.cameras.new(name); s.ob = bpy.data.objects.new(name, s.data); bpy.context.scene.collection.objects.link(s.ob); bpy.context.scene.camera = s.ob
        s.loc = s.target = s.focus = s.lens = None; s.roll = 0.; s.level = False
    def bake(s, frames):
        loc, tg, fo, ln, ro = map(_f, (s.loc, s.target, s.focus, s.lens, s.roll)); L, E, F, Z = [], [], [], []; prev = None
        for f in frames:
            t = beat(f) / FPS; p, g = np.asarray(loc(t), float), np.asarray(tg(t), float)
            e = look_rot(p, g, ro(t)).to_euler("XYZ", prev) if prev else look_rot(p, g, ro(t)).to_euler("XYZ"); prev = e
            z = fo(t); d = float(np.linalg.norm(np.asarray(z, float) - p)) if np.ndim(z) else float(z)
            if np.ndim(z): ax = np.array(look_rot(p, g) @ Vector((0, 0, -1))); d = float((np.asarray(z, float) - p) @ ax)
            L.append(p); E.append(tuple(e)); F.append(d); Z.append(ln(t))
        L, E = np.array(L), np.array(E); fr = np.asarray(frames, float)
        set_curves(s.ob, "OBJECT", s.ob.name + ".move", fr, [("location", i, L[:, i]) for i in range(3)] + [("rotation_euler", i, E[:, i]) for i in range(3)], "HOLD")
        set_curves(s.data, "CAMERA", s.data.name + ".lens", fr, [("dof.focus_distance", 0, np.array(F)), ("lens", 0, np.array(Z, float))], "HOLD")
        s.static = np.ptp(L, axis=0).max() < 1e-6 and np.ptp(E, axis=0).max() < 1e-6 and np.ptp(F) < 1e-6 and np.ptp(Z) < 1e-9
        return s

def create_anamorphic_camera(name, loc, target, lens=50, fstop=2.8, focus=None, squeeze=2.0, shift=(0., 0.), roll=0.):
    """2x anamorphic look: horizontal field of a wide lens with the oval bokeh of the long one."""
    c = Cam(name); d = c.data; d.sensor_width = SENSOR; d.sensor_fit = "HORIZONTAL"; d.clip_start = .01; d.clip_end = 3000; d.dof.use_dof = True; d.dof.aperture_fstop = fstop; d.dof.aperture_ratio = squeeze; d.dof.aperture_blades = 0
    d.shift_x, d.shift_y = shift; c.loc, c.target, c.lens, c.roll = loc, target, lens, roll; c.focus = focus if focus is not None else target; return c

def animate_dolly(cam, a, b, t0, t1):
    """Straight, weighted push or pull between two points."""
    cam.loc = lambda t: lerp(a, b, ease(t, t0, t1)); return cam
def animate_tracking_shot(cam, subject, offset, lag=.0):
    """Travels parallel to a moving subject; the operator reacts `lag` seconds late."""
    cam.loc = lambda t: np.asarray(subject(t - lag), float) + np.asarray(offset, float); return cam
def animate_rack_focus(cam, keys):
    """keys = [(time, world point or distance), ...]; focus pullers ease in and out."""
    c = [(t, np.asarray(p, float)) for t, p in keys]
    def f(t):
        if t <= c[0][0]: return c[0][1]
        for (a, p), (b, q) in zip(c, c[1:]):
            if t <= b: return lerp(p, q, ease(t, a, b))
        return c[-1][1]
    cam.focus = f; return cam
def create_extreme_closeup(name, subject, direction, width, lens=100, fstop=4.0, **k):
    """Frame a subject so that `width` metres fill the picture horizontally."""
    d = width * lens / SENSOR; p = np.asarray(subject, float) + np.asarray(direction, float) / np.linalg.norm(direction) * d; return create_anamorphic_camera(name, p, subject, lens, fstop, **k)
def create_reflection_shot(name, cam_pos, mirror, subject, lens=50, fstop=2.8, target=None, **k):
    """Aim a mirror so that the camera sees `subject` in it and focus on the virtual image."""
    c, m, s = (np.asarray(x, float) for x in (cam_pos, mirror.location, subject)); n = (c - m) / np.linalg.norm(c - m) + (s - m) / np.linalg.norm(s - m); n /= np.linalg.norm(n)
    mirror.rotation_euler = Vector(n).to_track_quat("Z", "Y").to_euler(); cam = create_anamorphic_camera(name, cam_pos, target if target is not None else m, lens, fstop, **k); cam.focus = float(np.linalg.norm(c - m) + np.linalg.norm(s - m)); return cam, n
def animate_camera_crane(cam, pivot, radius, a0, a1, el0, el1, t0, t1):
    """Arc around a pivot: azimuth and elevation in degrees."""
    def loc(t):
        k = ease(t, t0, t1); a, e = np.radians(a0 + (a1 - a0) * k), np.radians(el0 + (el1 - el0) * k); return np.asarray(pivot, float) + radius * np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    cam.loc = loc; return cam
def create_architectural_composition(name, loc, yaw=0., lens=50, rise=0., fstop=11., slide=0., focus=60.):
    """View-camera discipline: optical axis perfectly level, verticals vertical, framing by lens shift only."""
    loc = np.asarray(loc, float); d = np.array([math.sin(math.radians(yaw)), math.cos(math.radians(yaw)), 0]); c = create_anamorphic_camera(name, loc, loc + d * 50, lens, fstop, focus=focus, shift=(slide, rise)); return c

# --------------------------------------------------------------- photochemical chain (numpy / OpenCV)
import cv2
def simulate_lens_distortion(im, k=-.012, ca=.0011, soft=.35):
    """Mild anamorphic barrel, lateral chromatic aberration and softer edges."""
    h, w = im.shape[:2]; y, x = np.mgrid[0:h, 0:w].astype(np.float32); u, v = (x - w / 2) / (w / 2), (y - h / 2) / (w / 2); r2 = u * u * .75 + v * v * 1.5; out = np.empty_like(im)
    for c, s in enumerate((1 + ca, 1., 1 - ca)): f = (1 + k * r2) * (1 - k * .30) / s if False else (1 + k * r2) / (1 + k * .55) * (2 - s); out[..., c] = cv2.remap(im[..., c], u * f * w / 2 + w / 2, v * f * w / 2 + h / 2, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    s = w / 2048; b = cv2.GaussianBlur(out, (0, 0), 1.5 * s + .01); m = np.clip(r2 * 1.1, 0, 1)[..., None] * soft + .10; return out * (1 - m) + b * m
def simulate_halation(im, amount=.055, radius=11., thr=.72):
    """Light scattered back from the film base: a tight red-orange glow around the hottest highlights only."""
    s = im.shape[1] / 2048; L = np.clip(im.max(2) - thr, 0, 3) * 1.0; g = cv2.GaussianBlur(L, (0, 0), radius * s) * .7 + cv2.GaussianBlur(L, (0, 0), radius * 3.4 * s) * .3; return im + g[..., None] * np.array([1.0, .34, .10], np.float32) * amount * 4
_grain = {}
def simulate_film_grain(im, frame, amount=.020, size=1.25, seed=1974):
    """Correlated dye-cloud grain, strongest in the lower mid-tones, different on every frame."""
    h, w = im.shape[:2]; r = np.random.default_rng([seed, frame]); s = max(.45, size * w / 2048); n = r.standard_normal((h, w, 3), np.float32); n = cv2.GaussianBlur(n, (0, 0), s * .62); n /= n.std(); m = n.mean(2, keepdims=True); n = m * .80 + n * np.array([.42, .34, .55], np.float32); L = im.mean(2, keepdims=True); k = amount * (.35 + 1.45 * np.clip(L, 0, 1) ** .5 * (1 - np.clip(L, 0, 1)) ** .8); return im + n * k
def gate_weave(frame, seed=35):
    """Sub-pixel registration error of an old projector gate, in fractions of the picture width."""
    t = frame / FPS; return (.00022 * drift(t, seed, 1.7) + .00010 * drift(t, seed + 1, 6.1), .00030 * drift(t, seed + 2, 1.3) + .00012 * drift(t, seed + 3, 7.3))
