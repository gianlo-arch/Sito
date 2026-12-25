"""Theatrical poster, 70 x 100, in the manner of the painted Italian affiches of 1974. Everything in it is staged and rendered for the poster.

    python poster.py bianca | lidia | alberto      expose one element (transparent)
    python poster.py compose                       paint, set the type, write final/LE_CONDOGLIANZE_POSTER.png
"""
import sys, math, warnings; warnings.filterwarnings("ignore")
import numpy as np, cv2
from config import *
W, H = 2100, 3000; EL = FRAMES / "poster"
def shoot(who, spp=24, threads=2):
    import bpy, cast, rendering as R, facial_animation as fa, staging as st_; from body_animation import Rig, Pose; from mathutils import Vector
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; EL.mkdir(parents=True, exist_ok=True); A = st_.make(who.upper()) if who != "lidia" else st_.make("LIDIA", sway_=False); r, h = A.rig, A.h
    if who == "bianca": P = Pose(arm={"L": (86, 8, 16), "R": (86, 8, 16)}, spine=(0, 3, 0), neck=(-4, -3, 6), head=(-5, -4, 9)); w, hh = 1500, 1500
    elif who == "lidia": st_.LG[:] = 0; P = st_.lying(r, 74.); w, hh = 1700, 620
    else: P = Pose(); st_.walk_pose(r, P, 1.1, ((0, 0), 180., lambda t: 1.0 * t), speed=1., phase=.1, lift=.05, sway=.8); P.arm = dict(L=(86, 12, 16), R=(86, -12, 16)); w, hh = 460, 1000
    r.key(1, P); r.bake(); fa.bake_face(h, r, [1], speech=False, lid=1. if who == "lidia" else .1)
    if who == "bianca": cast.wear_glasses(h, cast.black_glasses("g", .06))
    L = bpy.data.lights.new("key", "SUN"); L.energy = 4.6; L.color = (1, .90, .76); L.angle = .01; o = bpy.data.objects.new("key", L); o.rotation_euler = (math.radians(50), 0, math.radians({"bianca": -48, "lidia": -35, "alberto": -40}[who])); S.collection.objects.link(o)
    wo = bpy.data.worlds.new("w"); S.world = wo; b = wo.node_tree.nodes.new("ShaderNodeBackground"); q = wo.node_tree.nodes.new("ShaderNodeOutputWorld"); wo.node_tree.links.new(b.outputs[0], q.inputs[0]); b.inputs[0].default_value = (.62, .56, .46, 1); b.inputs[1].default_value = .75
    R.settings(100, spp, threads, blur=False, w=w, h=hh); S.render.film_transparent = True; I = S.render.image_settings; I.media_type = "IMAGE"; I.file_format = "PNG"; I.color_mode = "RGBA"; I.color_depth = "16"; S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"; S.frame_set(1)
    M = st_.bone_mat(r, P, "head"); e = st_.at(M, h.eyec); c = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", c); S.collection.objects.link(co); S.camera = co
    loc, tg, c.lens = {"bianca": (e + [.42, -2.2, -.10], e + [.0, 0, -.085], 105), "lidia": (np.array([-.15, -5.2, 1.35]), np.array([-.15, 0, .16]), 78), "alberto": (np.array(P.pos) + [-.6, -7.5, 1.3], np.array(P.pos) + [0, 0, .90], 62)}[who]
    co.location = loc; co.rotation_euler = (Vector(tg) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); S.render.filepath = str(EL / f"{who}.png"); bpy.ops.render.render(write_still=True)
def element(who): im = cv2.imread(str(EL / f"{who}.png"), -1).astype(np.float32) / 65535.; a = im[..., 3:]; return im[..., 2::-1] / np.maximum(a, 1e-4) * (a > 0), a
def lay(o, who, cx, by, h, shadow=0.):
    """cx centre, by bottom edge, h height in poster pixels, cropped to the painted silhouette."""
    c, a = element(who); ys, xs = np.where(a[..., 0] > .03); c, a = c[ys.min():ys.max() + 1, xs.min():xs.max() + 1], a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; k = h / c.shape[0]; w = int(c.shape[1] * k); c, a = cv2.resize(c, (w, int(h)), interpolation=cv2.INTER_AREA), cv2.resize(a, (w, int(h)), interpolation=cv2.INTER_AREA)[..., None]; x0, y0 = int(cx - w / 2), int(by - h); X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + int(h)); s = np.s_[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]; 
    if shadow:                                                                     # the same late sun as in the film, thrown towards the right
        S = cv2.warpAffine(a[..., 0], np.float32([[1, -shadow, cx - w / 2 + shadow * h], [0, .16 if shadow > .5 else .55, by - (.16 if shadow > .5 else .55) * h + 5]]), (W, H)); o *= 1 - .52 * cv2.GaussianBlur(S, (0, 0), 3)[..., None] * np.array([.85, .95, 1.])
    o[Y0:Y1, X0:X1] = o[Y0:Y1, X0:X1] * (1 - a[s]) + c[s] * a[s]; return np.pad(a[s][..., 0], ((Y0, H - Y1), (X0, W - X1)))
def compose():
    from PIL import Image, ImageDraw; from editing import _text, cypress, BUTTER, VERM, INK; import painting, compositing as cp
    q = lambda c: tuple(int(v * 255) for v in c); im = Image.new("RGB", (W, H), q(BUTTER)); d = ImageDraw.Draw(im); hz = 2050; STONE = np.array([.80, .70, .52]); SHADE = np.array([.62, .30, .13])
    d.ellipse([W * .5 - 860, 230, W * .5 + 860, 1950], fill=q(VERM)); d.rectangle([0, hz, W, H], fill=q(STONE)); d.rectangle([0, hz - 250, W, hz], fill=q(STONE * 1.10))
    for i in range(9): d.rectangle([40 + i * 236, hz - 190, 178 + i * 236, hz], fill=q(SHADE))
    for x, s in ((150, 1.), (1930, 1.16)): cypress(d, x, hz + 40, 980 * s, INK * .9 + np.array([.0, .05, .01]))
    d.polygon([(0, hz + 520), (W, hz + 330), (W, hz + 380), (0, hz + 640)], fill=q(STONE * .74)); o = np.asarray(im, np.float32) / 255.; m = lay(o, "bianca", W * .50, hz + 6, 1640)
    o[hz:hz + 8] = o[hz:hz + 8] * .6; m = np.maximum(m, lay(o, "alberto", W * .845, hz + 215, 560, 1.2)); m = np.maximum(m, lay(o, "lidia", W * .40, hz + 400, 300, .16)); o = painting.paint(np.clip(o, 0, 1).astype(np.float32), 74, skin=None, figure=m.astype(np.float32), relief=1.25)
    im = Image.fromarray((o * 255).astype(np.uint8)); t = lambda y, s, z, c, **k: _text(im, (W / 2, y), s, z, c, **k); t(120, "«Quanto vuole per piangere?»", 92, INK, font="GFSDidotItalic.otf"); t(2545, "LE", 120, VERM, spacing=34); t(2700, "CONDOGLIANZE", 214, VERM); t(2868, "BIANCA  ·  LIDIA  ·  ALBERTO  e, in fotografia,  VITTORIO", 50, INK, font="GFSDidot.otf"); t(2938, "UNA COMMEDIA NERA ITALIANA IN DUE MINUTI   ·   SETTEMBRE 1974", 38, INK, font="GFSDidot.otf", spacing=2)
    a = np.asarray(im, np.float32) / 255.; r = np.random.default_rng(4); n = cv2.GaussianBlur(r.normal(size=(H, W)).astype(np.float32), (0, 0), 1.1); a = a * (1 + .035 * n[..., None]) * np.array([1., .985, .955]); y, x = np.mgrid[0:H, 0:W]
    for c in (W / 2, ): a *= 1 - .05 * np.exp(-((x - c) / 2.2) ** 2)[..., None]
    for c in (H / 4, H / 2, H * .75): a *= 1 - .05 * np.exp(-((y - c) / 2.2) ** 2)[..., None]                       # folded in eight, like every poster that ever travelled
    FINAL.mkdir(exist_ok=True); cp.write_png(FINAL / "LE_CONDOGLIANZE_POSTER.png", np.clip(a, 0, 1))
if __name__ == "__main__": compose() if sys.argv[1] == "compose" else shoot(sys.argv[1])
