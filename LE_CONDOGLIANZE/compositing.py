"""Print stage: scene-linear EXR -> 1974 35 mm release print, all in numpy/OpenCV."""
import os; os.environ.setdefault("OPENCV_IO_ENABLE_OPENEXR", "1")
import numpy as np, cv2
from cinematography import simulate_lens_distortion, simulate_film_grain, simulate_halation, gate_weave
from config import FPS

IN = np.array([[.842479062, .0784335999, .0792237451], [.0423282422, .878468636, .0791661275], [.0423756549, .0784336, .879142974]], np.float32); OUT = np.linalg.inv(IN).astype(np.float32)
def tone(x, slope=1.0, power=1.12, sat=1.12):
    """Sigmoid negative/print response in a slightly crosstalked space: colours lose saturation as they burn out."""
    v = np.maximum(x, 0) @ IN.T; v = np.clip((np.log2(np.maximum(v, 1e-10)) + 12.47393) / 16.5, 0, 1); v2 = v * v; v4 = v2 * v2
    v = 15.5 * v4 * v2 - 40.14 * v4 * v + 31.96 * v4 - 6.868 * v2 * v + .4298 * v2 + .1191 * v - .00232; v = np.clip(v, 0, 1); v = (v * slope) ** power; L = v @ np.array([.2126, .7152, .0722], np.float32); v = L[..., None] + (v - L[..., None]) * sat; return np.clip(v @ OUT.T, 0, 1)

def grade(d, warm=1.0, lift=.018, print_=1.0):
    """Eastmancolor warmth: cream highlights, brown-olive shadows, never teal-orange."""
    L = (d @ np.array([.30, .59, .11], np.float32))[..., None]; hi, lo = np.clip((L - .45) / .55, 0, 1) ** 1.3, np.clip((.45 - L) / .45, 0, 1) ** 1.2
    d = d * (1 + warm * hi * np.array([.018, .000, -.062], np.float32)) + warm * lo * np.array([.010, .007, -.006], np.float32); d = lift * np.array([1.05, 1.0, .88], np.float32) + d * (1 - lift - .022 * print_); return np.clip(d, 0, 1)

def smoke_layer(shape, frame, srcs, seed=7):
    """Procedural cigarette smoke: a buoyant ribbon and a slow breath, built from advected fractal noise."""
    h, w = shape; out = np.zeros((h, w), np.float32); t = frame / FPS; q = 2; H, W = h // q, w // q; y, x = np.mgrid[0:H, 0:W].astype(np.float32); u, v = x / W, y / W
    def fbm(a, b, k):
        r = np.random.default_rng(k); s = np.zeros_like(a)
        for i in range(5): f = 3.0 * 1.9 ** i; th = r.uniform(0, 6.28); p = r.uniform(0, 6.28, 2); s += np.sin(f * (np.cos(th) * a + np.sin(th) * b) * 2 + p[0] + 1.3 * np.sin(f * (np.cos(th + 1.7) * a + np.sin(th + 1.7) * b) * 1.4 + p[1])) / 1.6 ** i
        return s / 2.2
    for kind, (sx, sy), amt in srcs:
        dy = sy * H / W - v; dx = u - sx
        if kind == "ember":
            up = np.clip(dy, 0, None); wig = (.004 + .11 * up) * np.sin(up * 15 - t * 2.3 + 1.2 * np.sin(up * 7 - t * 1.1)) + .05 * up * fbm(up * 2, up * 0 + t * .25, seed); wd = .0014 + .020 * up + .05 * up ** 2; a = np.exp(-((dx - wig) / wd) ** 2) + .8 * np.exp(-((dx - wig * .55 - .02 * up) / (wd * 1.6)) ** 2) * (up > .02); a *= (dy > 0) * np.exp(-up * 5.5) * (.55 + .45 * fbm(dx * 6 / (1 + 6 * up), up * 5 - t * .9, seed + 1))
        else:
            sg, age, dirx = amt[1], amt[2], amt[3]; r = .02 + .16 * age ** .7; cx, cy = dirx * (.03 + .20 * age ** .75), .02 * age + .03 * age ** 2; n = fbm(dx * 4 - t * .3, dy * 4 - t * .5, seed + 2) * .5 + .5; rr = np.hypot((dx - cx) / (r * 1.6), (dy - cy) / r); a = np.exp(-rr ** 2 * 1.5) * np.clip(n * 1.5 - .25, 0, 1) ** 1.2 * 1.3; amt = amt[0]
        out += cv2.resize(np.clip(a, 0, None) * amt, (w, h), interpolation=cv2.INTER_CUBIC)
    return np.clip(out, 0, 1)

def develop(lin, frame, exposure=0., warm=1., contrast=1.12, sat=1.12, halation=1., grain=1., vignette=.16, smoke=None, smoke_col=(.62, .66, .74), finish=True, layers=None, size=None, seed=0, boil=None, brush=1.):
    """lin: H x W x 3 scene-linear Rec.709, RGB order. Returns display-referred float RGB."""
    im = lin.astype(np.float32) * 2 ** exposure
    if size: im = np.maximum(cv2.resize(im, size, interpolation=cv2.INTER_CUBIC), 0)
    h, w = im.shape[:2]
    if smoke is not None: s = smoke[..., None] * .55; im = im * (1 - s) + s * np.array(smoke_col, np.float32) * 2 ** exposure
    im = simulate_halation(im, .055 * halation); im = simulate_lens_distortion(im); y, x = np.mgrid[0:h, 0:w]; r2 = ((x / w - .5) * 2) ** 2 * .55 + ((y / h - .5) * 2) ** 2 * .45; im = im * (1 - vignette * r2 ** 1.3)[..., None]; d = grade(tone(im, 1.0, contrast, sat), warm)
    if layers is not None and brush:
        import painting; q = lambda a: None if a is None else simulate_lens_distortion(cv2.resize(a, (w, h), interpolation=cv2.INTER_LINEAR)); ix = layers.get("index"); m3 = lambda a: None if a is None else q(np.dstack([a.astype(np.float32)] * 3))[..., 0]
        o = d; d = painting.paint(d, seed, q(layers.get("normal")), None if ix is None else m3(np.abs(ix - 2) < .5), None if ix is None else m3((ix > .5) & (ix < 2.5)), frame if boil is None else boil, brush)
        if ix is not None and (ix > 2.5).any(): k = cv2.GaussianBlur(m3(ix > 2.5), (0, 0), 1.2)[..., None] * .88; d = d + (o - d) * k               # the one real thing in a painted world
    if finish:
        if grain: d = simulate_film_grain(d, frame, .012 * grain)
        gx, gy = gate_weave(frame); d = cv2.warpAffine(d.astype(np.float32), np.float32([[1.0015, 0, gx * w - .00075 * w], [0, 1.0015, gy * w - .00075 * h]]), (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    return np.clip(d, 0, 1)

def read_layers(p, cam=None):
    """Picture plus the mattes and the form field the painter needs."""
    import OpenEXR; c = {k: v for part in OpenEXR.File(str(p)).parts for k, v in part.channels.items()}; g = lambda k: next((np.ascontiguousarray(v.pixels, np.float32) for n, v in c.items() if k in n), None)
    def vec(k, ax):
        a = g(k)
        if a is not None and a.ndim == 3: return a[..., :3]
        L = [next((np.ascontiguousarray(v.pixels, np.float32) for n, v in c.items() if k in n and n.endswith("." + x)), None) for x in ax]; return None if L[0] is None else np.dstack(L)
    n = vec("Normal", "XYZ"); i = g("IndexOB") if g("IndexOB") is not None else g("Object Index"); i = i[..., 0] if i is not None and i.ndim == 3 else i
    if n is not None and cam is not None: n = n @ np.asarray(cam, np.float32)                       # world -> camera
    assert n is not None and i is not None, f"{p}: mattes missing"
    return dict(rgb=vec("Combined", "RGB"), normal=n, index=i)
def read_exr(p):
    import OpenEXR; c = OpenEXR.File(str(p)).channels(); k = next((k for k in ("RGB", "RGBA") if k in c), None)
    return np.ascontiguousarray(c[k].pixels[..., :3], np.float32) if k else np.dstack([c[x].pixels for x in "RGB"]).astype(np.float32)
def write_png(p, rgb, bits=8):
    m = 255 if bits == 8 else 65535; cv2.imwrite(str(p), (np.clip(rgb, 0, 1) * m + .5).astype(np.uint8 if bits == 8 else np.uint16)[..., ::-1])
