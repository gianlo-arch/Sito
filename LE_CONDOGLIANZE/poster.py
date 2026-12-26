"""Three theatrical posters, 70 x 100, in the manner of the Italian affiches of 1974. Everything in them is staged, drawn and set by code.

    python poster.py bianca | lidia | alberto               expose one element (transparent)
    python poster.py occhiali | fotografia | manifesto      compose one poster into previews/
    python poster.py scarpe; python poster.py corteo        the cortege from the ground: the title takes the heads
    python poster.py choose NAME                            copy the chosen one to final/LE_CONDOGLIANZE_POSTER.png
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
DIDOT, ITALIC, BOLD_IT, BOLD = "GFSDidot.otf", "GFSDidotItalic.otf", "GFSDidotBoldItalic.otf", "GFSDidotBold.otf"
SMALL = "UNA COMMEDIA NERA ITALIANA IN DUE MINUTI"
rgb = lambda c: tuple(int(round(v * 255)) for v in c)
font = lambda n, s: __import__("PIL.ImageFont", fromlist=["x"]).truetype(f"/usr/share/fonts/opentype/didot/{n}", int(s))
def canvas(col):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (W, H), rgb(col)); return im, ImageDraw.Draw(im)
def arr(im): return np.asarray(im, np.float32) / 255.
def img(a):
    from PIL import Image
    return Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))
def mask(points, soft=1.):
    """Filled outline as an anti-aliased matte."""
    m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.round(np.asarray(points) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); return cv2.GaussianBlur(m.astype(np.float32) / 255., (0, 0), soft)[..., None]
def over(o, m, c): return o * (1 - m) + np.asarray(c, np.float32) * m
def squircle(cx, cy, a, b, n=3.4, lean=0.):
    t = np.linspace(0, 2 * np.pi, 400, endpoint=False); x = np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / n) * a; y = np.sign(np.sin(t)) * np.abs(np.sin(t)) ** (2 / n) * b; return np.c_[cx + x * (1 - .10 * y / b), cy + y + lean * x]
def bez(*segs):
    """Closed outline from cubic segments that share their end points."""
    t = np.linspace(0, 1, 40)[:, None]; return np.vstack([(1 - t) ** 3 * np.array(a, float) + 3 * (1 - t) ** 2 * t * np.array(b, float) + 3 * (1 - t) * t ** 2 * np.array(c, float) + t ** 3 * np.array(d, float) for a, b, c, d in segs])
def film_title(im, cx, y, size, col, tree):
    """The title as in the film: a cypress stands in for the I."""
    from PIL import ImageDraw; from editing import cypress
    F = font(BOLD, size); d = ImageDraw.Draw(im); a, b = "CONDOGL", "ANZE"; g = size * .36; wa, wb = F.getlength(a), F.getlength(b); x = cx - (wa + g + wb) / 2
    d.text((x, y), a, font=F, fill=rgb(col), anchor="ls"); d.text((x + wa + g, y), b, font=F, fill=rgb(col), anchor="ls"); cypress(d, x + wa + g * .47, y + size * .03, size * 1.12, tree)
def paper(a, seed=4, fold=True):
    r = np.random.default_rng(seed); n = cv2.GaussianBlur(r.normal(size=(H, W)).astype(np.float32), (0, 0), 1.1); a = a * (1 + .03 * n[..., None]) * np.array([1., .99, .965], np.float32); y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    if fold:
        for q, c in ((x, W / 2), (y, H / 4), (y, H / 2), (y, H * .75)): a *= 1 - .045 * np.exp(-((q - c) / 2.2) ** 2)[..., None]                  # folded in eight, like every poster that ever travelled
    return np.clip(a, 0, 1)
def save(name, a):
    import compositing as cp
    PREVIEWS.mkdir(exist_ok=True); cp.write_png(PREVIEWS / f"locandina_{name}.png", np.clip(a, 0, 1))

def occhiali():
    """A face without a face: the widow's lenses, and what she sees in them."""
    from editing import cypress, BUTTER, VERM, INK; import painting; from PIL import ImageDraw
    BL = np.array([.055, .045, .055]); STONE = np.array([.80, .70, .52]); SHADE = np.array([.50, .25, .11]); cy, dx = 1010, 478; gy = 1195
    im, d = canvas((.66, .76, .77)); d.rectangle([0, 760, W, gy], fill=rgb(STONE * 1.10)); d.rectangle([0, 742, W, 760], fill=rgb(STONE * .8))                          # the cemetery, as the glass shows it
    for i in range(-1, 13): d.rectangle([30 + i * 176, 850, 128 + i * 176, gy], fill=rgb(SHADE)); d.polygon([(30 + i * 176, 850), (52 + i * 176, 868), (52 + i * 176, gy), (30 + i * 176, gy)], fill=rgb(STONE * .9))
    d.rectangle([0, gy, W, H], fill=rgb(STONE * .97)); cypress(d, 1800, gy + 24, 520, np.array([.06, .12, .07])); cypress(d, 330, gy + 10, 380, np.array([.07, .14, .08])); d.polygon([(0, 1330), (W, 1236), (W, 1262), (0, 1400)], fill=rgb(STONE * .76)); s = arr(im).copy()
    m = lay(s, "lidia", W / 2 - dx + 4, 1322, 196, .16); m = np.maximum(m, lay(s, "alberto", W / 2 + dx + 20, 1290, 400, 1.2)); s = painting.paint(s, 61, figure=m, relief=1.1); y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    s = s * np.array([.80, .77, .70], np.float32) * (1 - .52 * np.clip((1010 - y) / 380, 0, 1) ** 1.2)[..., None]; band = np.exp(-(((x + y * .62) % 957 - 480) / 60) ** 2) * .10; s = s + band[..., None]
    o = np.ones((H, W, 3), np.float32) * np.asarray(BUTTER, np.float32); out, inn = [np.max([mask(squircle(W / 2 + k * dx, cy, 452 + e, 398 + e, lean=.03 * k)) for k in (-1, 1)], 0) for e in (0, -66)]
    br = mask(bez(((W / 2 - 90, cy - 150), (W / 2 - 40, cy - 250), (W / 2 + 40, cy - 250), (W / 2 + 90, cy - 150)), ((W / 2 + 90, cy - 78), (W / 2 + 40, cy - 176), (W / 2 - 40, cy - 176), (W / 2 - 90, cy - 78)))); arm = np.maximum(mask([(0, cy - 262), (175, cy - 240), (175, cy - 132), (0, cy - 160)]), mask([(W, cy - 262), (W - 175, cy - 240), (W - 175, cy - 132), (W, cy - 160)])); fr = np.maximum(np.maximum(out, br), arm)
    soft = cv2.GaussianBlur(fr[..., 0], (0, 0), 26); o *= 1 - .20 * np.roll(np.roll(soft, 34, 0), 22, 1)[..., None] * np.array([.7, .9, 1.], np.float32); gl = cv2.GaussianBlur(fr[..., 0], (0, 0), 11); lit = np.clip(np.gradient(gl, axis=0) * .75 + np.gradient(gl, axis=1) * .65, 0, None); o = over(o, fr, BL); o += (lit * fr[..., 0] * 9.)[..., None] * np.array([.75, .80, .90], np.float32); o = over(o, inn, s)
    lx, ly = W / 2, 1800; up = bez(((lx - 250, ly), (lx - 150, ly - 70), (lx - 74, ly - 104), (lx - 40, ly - 98)), ((lx - 40, ly - 98), (lx - 18, ly - 94), (lx - 8, ly - 74), (lx, ly - 74)), ((lx, ly - 74), (lx + 8, ly - 74), (lx + 18, ly - 94), (lx + 40, ly - 98)), ((lx + 40, ly - 98), (lx + 74, ly - 104), (lx + 150, ly - 70), (lx + 250, ly)), ((lx + 250, ly), (lx + 120, ly + 10), (lx + 40, ly - 6), (lx, ly + 4)), ((lx, ly + 4), (lx - 40, ly - 6), (lx - 120, ly + 10), (lx - 250, ly)))
    lo = bez(((lx - 236, ly + 8), (lx - 120, ly + 18), (lx - 40, ly + 6), (lx, ly + 14)), ((lx, ly + 14), (lx + 40, ly + 6), (lx + 120, ly + 18), (lx + 236, ly + 8)), ((lx + 236, ly + 8), (lx + 160, ly + 96), (lx + 76, ly + 122), (lx, ly + 122)), ((lx, ly + 122), (lx - 76, ly + 122), (lx - 160, ly + 96), (lx - 236, ly + 8))); mu, ml = mask(up), mask(lo); o = over(o, mu, (.50, .11, .09)); o = over(o, ml, (.68, .17, .13)); o += (ml[..., 0] * np.exp(-((x - lx + 40) / 95) ** 2 - ((y - ly - 52) / 20) ** 2) * .34)[..., None]
    for k in (-1, 1): c = (W / 2 + k * 905, 1560); p = mask(squircle(*c, 46, 46, 2.)); r = np.hypot(x - c[0] + 14, y - c[1] + 16) / 70; o = over(o, p, 1.); o = o * (1 - p) + p * np.clip(1.02 - .62 * r[..., None] ** 1.7, 0, 1) * np.array([.97, .94, .88], np.float32); o = over(o, mask(squircle(c[0], c[1] - 55, 11, 11, 2.)), (.62, .46, .18))
    tx, ty = W / 2 - dx - 60, 1556; dr = mask(bez(((tx, ty - 130), (tx + 12, ty - 50), (tx + 60, ty - 8), (tx + 60, ty + 34)), ((tx + 60, ty + 34), (tx + 60, ty + 104), (tx - 60, ty + 104), (tx - 60, ty + 34)), ((tx - 60, ty + 34), (tx - 60, ty - 8), (tx - 12, ty - 50), (tx, ty - 130)))); g = np.clip((y - ty + 100) / 190, 0, 1)
    o = o * (1 - dr) + dr * (np.array([.36, .52, .56], np.float32) * (1 - g[..., None]) + np.array([.86, .94, .94], np.float32) * g[..., None]); o = over(o, mask(squircle(tx - 20, ty + 14, 11, 26, 2.4)), (1, 1, 1)); fig = np.clip(np.max([fr, mu, ml, dr], 0)[..., 0], 0, 1)
    o = painting.paint(np.clip(o, 0, 1).astype(np.float32), 74, figure=fig, relief=1.2); im = img(o); d = ImageDraw.Draw(im); a = np.radians(9); C = np.array([tx + 34, ty + 292]); R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]); T = lambda p: [tuple(C + R @ np.array(q, float)) for q in p]                      # the price tag
    st = bez(((tx + 8, ty + 84), (tx + 6, ty + 130), (tx - 40, ty + 140), T([(0, -92)])[0])); d.line([tuple(p) for p in st], fill=rgb((.30, .20, .14)), width=5, joint="curve"); sh = [(-150, -62), (-92, -122), (92, -122), (150, -62), (150, 92), (-150, 92)]; d.polygon([(p[0] + 12, p[1] + 16) for p in T(sh)], fill=rgb(np.asarray(BUTTER) * .72)); d.polygon(T(sh), fill=rgb((.965, .94, .87))); h0 = T([(0, -92)])[0]; d.ellipse([h0[0] - 13, h0[1] - 13, h0[0] + 13, h0[1] + 13], fill=rgb((.55, .16, .10)))
    from PIL import Image; q = Image.new("L", (300, 200), 0); dq = ImageDraw.Draw(q); dq.text((150, 62), "LIRE", font=font(DIDOT, 38), fill=255, anchor="mm"); dq.text((150, 122), "50.000", font=font(BOLD, 82), fill=255, anchor="mm"); q = q.rotate(-9, resample=Image.BICUBIC, expand=True); im.paste(Image.new("RGB", q.size, rgb(VERM)), (int(C[0] - q.size[0] / 2), int(C[1] - 12 - q.size[1] / 2)), q)
    from editing import _text; _text(im, (W / 2, 232), "«Quanto vuole per piangere?»", 104, INK, font=ITALIC); _text(im, (W / 2, 2290), "LE", 132, VERM, spacing=42); film_title(im, W / 2, 2580, 212, VERM, INK); d = ImageDraw.Draw(im); d.line([(175, 2672), (W - 175, 2672)], fill=rgb(VERM), width=6); _text(im, (W / 2, 2790), "BIANCA  ·  LIDIA  ·  ALBERTO", 58, INK, font=DIDOT); _text(im, (W / 2, 2872), SMALL, 40, INK, font=DIDOT, spacing=5); save("occhiali", paper(arr(im)))

def fotografia():
    """Half a photograph, and a hand that belongs to nobody."""
    from editing import _text, BUTTER, VERM; from PIL import ImageDraw
    BG = np.array([.085, .205, .195]); im, d = canvas(BG); import painting; y, x = np.mgrid[0:H, 0:W].astype(np.float32); o = arr(im) * (1.12 - .30 * np.hypot((x - 800) / W, (y - 1000) / H))[..., None]; o = painting.paint(o.astype(np.float32), 19, relief=1.3)
    p = cv2.imread(str(ROOT / "textures" / "fotografia.png"))[..., ::-1].astype(np.float32) / 255.; hh, ww = p.shape[:2]; k = 1700 / hh; ang = -3.2; ox, oy = 130, 440; cut = .496 * ww; ca, sa = math.cos(math.radians(ang)) * k, math.sin(math.radians(ang)) * k; M = np.float32([[ca, -sa, ox], [sa, ca, oy]]); pic = cv2.warpAffine(p, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    r = np.random.default_rng(3); v = np.linspace(0, hh, 60); e = cut + 9 * np.sin(v / 150 + .6) + 5 * np.sin(v / 47) + np.cumsum(r.normal(0, .5, 60)) + np.where((v > 640) & (v < 700), 7, 0); T = lambda q: np.asarray(q, float) @ M[:, :2].T + M[:, 2]; edge = T(np.c_[e, v]); poly = np.vstack([T([(0, 0)]), edge, T([(0, hh)])]); m = mask(poly); lip = mask(np.vstack([T([(0, 0)]), edge + [7, 1], T([(0, hh)])]))
    sh = cv2.GaussianBlur(m[..., 0], (0, 0), 30); o *= 1 - .62 * np.roll(np.roll(sh, 46, 0), 34, 1)[..., None]; o = over(o, lip, (.97, .95, .90)); o = o * (1 - m) + np.clip(pic * np.array([1.05, 1.0, .95], np.float32), 0, 1) * m
    c = T([(303 / 978 * ww, 296 / 700 * hh)])[0]; im = img(o); q = ImageDraw.Draw(im); t = np.linspace(-.5, 2 * np.pi + .25, 160); rad = 1 + .05 * np.sin(2 * t + 1) + .018 * t; P = np.c_[c[0] + 150 * rad * np.cos(t), c[1] + 168 * rad * np.sin(t)]                                                             # a grease pencil, as on a contact sheet
    for (a, b), w in zip(zip(P, P[1:]), 15 + 4 * np.sin(np.linspace(0, 9, 159))): q.line([tuple(a), tuple(b)], fill=rgb(VERM), width=int(w)); q.ellipse([b[0] - w / 2, b[1] - w / 2, b[0] + w / 2, b[1] + w / 2], fill=rgb(VERM))
    x0 = 1748; _text(im, (x0, 1010), "Di chi", 158, BUTTER, font=ITALIC); _text(im, (x0, 1190), "è la", 158, BUTTER, font=ITALIC); _text(im, (x0, 1370), "mano?", 158, BUTTER, font=ITALIC)
    _text(im, (W / 2, 210), "Lui è morto. Nella fotografia, invece, è molto allegro.", 68, BUTTER, font=ITALIC); _text(im, (W / 2, 2440), "LE", 132, VERM, spacing=40); film_title(im, W / 2, 2725, 212, VERM, np.asarray(BUTTER)); _text(im, (W / 2, 2864), SMALL, 44, BUTTER, font=DIDOT, spacing=6); save("fotografia", paper(arr(im)))

def manifesto():
    """The black-bordered notice every Italian town pastes on its walls, except that this one is an invoice."""
    from editing import _text, VERM, INK; from PIL import Image, ImageDraw; import painting
    STONE = np.array([.78, .69, .52]); im, d = canvas(STONE); r = np.random.default_rng(8); gy = 2560
    for j, y0 in enumerate(range(-120, gy, 380)):
        for i in range(-1, 4): x0 = i * 820 + (j % 2) * 410; d.rectangle([x0, y0, x0 + 812, y0 + 372], fill=rgb(np.clip(STONE * r.uniform(.94, 1.06), 0, 1))); d.rectangle([x0 + 812, y0, x0 + 820, y0 + 380], fill=rgb(STONE * .66)); d.rectangle([x0, y0 + 372, x0 + 820, y0 + 380], fill=rgb(STONE * .66))
    d.rectangle([0, gy, W, H], fill=rgb(STONE * 1.07)); d.rectangle([0, gy - 6, W, gy + 10], fill=rgb(STONE * .52)); o = arr(im).copy(); m = lay(o, "lidia", W * .50, 2905, 430, .16); o = painting.paint(np.clip(o, 0, 1).astype(np.float32), 47, figure=m, relief=1.35)
    w, h = 1660, 2270; P = Image.new("RGB", (w, h), rgb((.945, .925, .87))); d = ImageDraw.Draw(P); IK = (.075, .065, .07); d.rectangle([34, 34, w - 35, h - 35], outline=rgb(IK), width=54); d.rectangle([108, 108, w - 109, h - 109], outline=rgb(IK), width=6); c = w / 2; t = lambda y, s, z, f=DIDOT, col=IK, **k: _text(P, (c, y), s, z, col, font=f, **k)
    from editing import cypress; cypress(d, c, 330, 168, np.array(IK)); t(410, "È mancato all'affetto dei suoi cari", 66, ITALIC); t(560, "VITTORIO", 196, BOLD, spacing=14); t(696, "di anni 58", 60, ITALIC); d.line([(c - 150, 770), (c + 150, 770)], fill=rgb(IK), width=4); t(850, "Ne danno il triste annuncio, dietro compenso:", 62, ITALIC)
    y = 980
    for a, b, z in (("Lidia, che lo adorava", "L. 30.000", 64), ("supplemento svenimento", "L. 20.000", 64), ("Alberto, amico di famiglia", "gratis", 64)):
        F = font(DIDOT, z); d.text((190, y), a, font=F, fill=rgb(IK), anchor="ls"); d.text((w - 190, y), b, font=F, fill=rgb(IK), anchor="rs"); x0, x1 = 190 + F.getlength(a) + 24, w - 190 - F.getlength(b) - 24; [d.ellipse([q, y - 9, q + 6, y - 3], fill=rgb(IK)) for q in np.arange(x0, x1, 22)]; y += 112
    d.line([(190, y - 40), (w - 190, y - 40)], fill=rgb(IK), width=5); F = font(BOLD, 84); d.text((190, y + 62), "Totale", font=F, fill=rgb(IK), anchor="ls"); d.text((w - 190, y + 62), "L. 50.000", font=F, fill=rgb(IK), anchor="rs")
    t(1608, "LE", 96, BOLD, VERM, spacing=30); film_title(P, c, 1800, 152, VERM, np.array(IK)); t(1896, "si ricevono in contanti", 92, ITALIC); d.line([(c - 150, 1974), (c + 150, 1974)], fill=rgb(IK), width=4); t(2038, "Cimitero comunale, settembre 1974", 46); t(2096, SMALL, 31, spacing=4)
    p = arr(P).copy(); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); n = lambda s, seed: (lambda a: (a - a.mean()) / a.std())(cv2.GaussianBlur(np.random.default_rng(seed).normal(size=(h, w)).astype(np.float32), (0, 0), s))                                              # paste, creases and one tear on the total
    f = n(46, 1) * 26 + n(120, 2) * 40; p = cv2.remap(p, xx + n(60, 5) * 2.2, yy + n(60, 6) * 2.2, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); gyy, gxx = np.gradient(cv2.GaussianBlur(f, (0, 0), 7)); p *= np.clip(1 + (gxx * .9 + gyy * .7) * .055, .84, 1.045)[..., None]; tx, ty = w - 268, y + 66; rr = np.hypot((xx - tx) / 1.0, (yy - ty) / 1.12) * (1 + .035 * np.sin(np.arctan2(yy - ty, xx - tx) * 3 + 1) + .016 * np.sin(np.arctan2(yy - ty, xx - tx) * 7)); wet = 1 / (1 + np.exp((rr - 92) / 3.)); bl = p * .45 + .55 * cv2.GaussianBlur(p, (0, 0), 9); bl = np.minimum(bl, np.roll(cv2.GaussianBlur(p, (0, 0), 13), 30, 0)); p = p * (1 - wet[..., None]) + (bl * .97) * wet[..., None]; p *= 1 - (.13 * np.exp(-((rr - 88) / 9.) ** 2) + .05 * wet)[..., None] * np.array([.8, .9, 1.], np.float32)
    A = cv2.getRotationMatrix2D((w / 2, h / 2), 1.1, 1.); A[:, 2] += [(W - w) / 2, 128]; q = cv2.warpAffine(p, A, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); al = cv2.GaussianBlur(cv2.warpAffine(np.ones((h, w), np.float32), A, (W, H), flags=cv2.INTER_LINEAR), (0, 0), .8)[..., None]; o *= 1 - .34 * np.roll(np.roll(cv2.GaussianBlur(al[..., 0], (0, 0), 7), 12, 0), 10, 1)[..., None]; o = o * (1 - al) + q * al
    S, ds = canvas((0, 0, 0)); [cypress(ds, bx, H + 260, hh, np.array([1., 1., 1.])) for bx, hh in ((2050, 2700), (2360, 3150))]; s = arr(S)[..., 0]; s = cv2.GaussianBlur(cv2.warpAffine(s, np.float32([[1, .16, -300], [0, 1, 0]]), (W, H)), (0, 0), 9)[..., None]; o = o * (1 - s * np.array([.46, .38, .28], np.float32)); save("manifesto", paper(o, fold=False))
PIC = 2040                                                                    # the title stands above this, where the heads should be
def shoot_cortege(pct=60, spp=12, threads=3, f=1240):
    """The cortege from the ground again, upright: the title cuts every head but one."""
    import bpy, json, rendering as R, staging as sg, staging3 as s3, surfaces, grooming as gr, cinematography as cg; R.SCENES = EL; EL.mkdir(parents=True, exist_ok=True)
    def plate(st):
        y = sg.PY; t = f / FPS; xc = sg.bx(t) - 1.06 - 2.05; keep = dict(sg.PLACE); sg.PLACE.update(M1=(-.86, .80), M2=(-.86, -.80), M5=(-.30, 1.62), M6=(-.30, -1.62), ALBERTO=(3.1, 1.20))
        sg.exterior(trees=sg.environment.TREES[:6], east=True); sg.cortege(st, ["M1", "M2", "M5", "M6"], lod=1, dens=.05, phase=0.); surfaces.LOD, gr.DENSITY = 0, 1.
        A = sg.make("ALBERTO"); g = sg.marcher(A, "ALBERTO", 77, lambda t: np.array([xc + 1.2, y + .2, .2]), "free", phase=.29); A.play(g, speech=False, lid=.35); A.bake(st.fr); s3.nameplate(st)
        for o in bpy.data.objects:
            if o.name.startswith("bara.h"): o.hide_render = True                    # end-on, the handles only look like hooks
        w = .525; top, bot = .622, .398; st.cam = cg.create_anamorphic_camera("CAM", np.array([xc, y, .085]), np.array([xc + 10., y, .085]), 18 / w, 16., focus=lambda t: 2.4, shift=(0., (top - bot) / 2 / (2 * w))); st.look = dict(exposure=-.10, contrast=1.20, sat=1.22); sg.PLACE.clear(); sg.PLACE.update(keep)
    sg.REG["N14"] = plate; st = R.stage("N14", [f]); R.settings(pct, spp, threads, blur=False, w=W, h=PIC); p = EL / f"{f:05d}.exr"; p.unlink(missing_ok=True); R.expose(st, [f], EL); p.replace(EL / "corteo.exr"); (EL / "N14.json").replace(EL / "corteo.json")
def corteo():
    """At a funeral nobody has a face. One man does."""
    import json, compositing as cp; from editing import _text, BUTTER, VERM, INK; m = json.loads((EL / "corteo.json").read_text()); ly = cp.read_layers(EL / "corteo.exr", m["cam"]); d = np.clip(cp.develop(ly["rgb"], 7, layers=ly, size=(W, PIC), seed=m["seed"], boil=7, finish=False, vignette=.05, **m["look"]), 0, 1)
    o = np.ones((H, W, 3), np.float32) * np.asarray(BUTTER, np.float32); y0 = H - PIC; o[y0:] = d; im = img(o); c = W / 2
    _text(im, (c, 215), "Cinquantamila lire. Svenimento compreso.", 84, INK, font=ITALIC); _text(im, (c, 520), "LE", 140, VERM, spacing=46); film_title(im, c, y0 - 66, 214, VERM, INK)
    _text(im, (c, H - 128), "BIANCA  \u00b7  LIDIA  \u00b7  ALBERTO", 64, BUTTER, font=DIDOT); _text(im, (c, H - 56), SMALL, 42, BUTTER, font=DIDOT, spacing=6); save("corteo", paper(arr(im)))
def choose(name):
    import shutil
    FINAL.mkdir(exist_ok=True); shutil.copy(PREVIEWS / f"locandina_{name}.png", FINAL / "LE_CONDOGLIANZE_POSTER.png")
if __name__ == "__main__":
    a = sys.argv[1]; choose(sys.argv[2]) if a == "choose" else shoot_cortege(*map(int, sys.argv[2:])) if a == "scarpe" else {"corteo": corteo, "occhiali": occhiali, "fotografia": fotografia, "manifesto": manifesto}.get(a, lambda: shoot(a))()
