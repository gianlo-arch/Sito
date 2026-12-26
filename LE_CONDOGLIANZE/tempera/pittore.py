"""A painter in code. No 3D, no pictures: only curves, and what a brush does on either side of a curve.
A form is a line that is crisp on one side and dissolves on the other; a fold is a thread of light with the dark next to it."""
import numpy as np, cv2, math
from contextlib import contextmanager
from numba import njit, prange
from scipy.interpolate import CubicSpline
W, H = 2048, 858
hexc = lambda h: np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255
def sm(a, b, x): q = np.clip((x - a) / (b - a), 0, 1); return q * q * (3 - 2 * q)
ease = lambda t, a, b: float(sm(a, b, t))
A = lambda *p: np.array(p, float)
def key(t, *k):
    """Value at t through (time, value) keys, eased."""
    if t <= k[0][0]: return k[0][1]
    for (a, x), (b, y) in zip(k, k[1:]):
        if t <= b: return x + (y - x) * ease(t, a, b)
    return k[-1][1]
def G(a, s): return cv2.GaussianBlur(a, (0, 0), s)
def spline(P, n=48, closed=False):
    P = np.asarray(P, float); Q = np.vstack([P, P[:1]]) if closed else P; d = np.r_[0, np.cumsum(np.sqrt(np.linalg.norm(np.diff(Q, axis=0), axis=1)) + 1e-9)]; d /= d[-1]
    return CubicSpline(d, Q, bc_type="periodic" if closed else "natural")(np.linspace(0, 1, n))
@njit(parallel=True, cache=True, fastmath=True)
def near(P, x0, y0, x1, y1):
    """Signed distance to a polyline and where along it. Going down: + is left. Going right: + is below."""
    D = np.empty((y1 - y0, x1 - x0), np.float32); T = np.empty_like(D); n = len(P)
    for j in prange(y1 - y0):
        for i in range(x1 - x0):
            x, y, b, s, u = i + x0 + .5, j + y0 + .5, 1e18, 1., 0.
            for k in range(n - 1):
                ax, ay = P[k, 0], P[k, 1]; ex, ey = P[k + 1, 0] - ax, P[k + 1, 1] - ay; px, py = x - ax, y - ay; q = min(1., max(0., (px * ex + py * ey) / (ex * ex + ey * ey + 1e-12))); rx, ry = px - q * ex, py - q * ey; r = rx * rx + ry * ry
                if r < b - 1e-9: b = r; s = 1. if ex * py - ey * px > 0 else -1.; u = (k + q) / (n - 1)
            D[j, i] = s * math.sqrt(b); T[j, i] = u
    return D, T
_NOCLIP = np.zeros((1, 1), np.float32)
@njit(cache=True, fastmath=True)
def _stroke(im, q, w, col, alpha, ta, tb, clip, x0, y0, x1, y1):
    """A stroke touches only the pixels it passes over."""
    n = q.shape[0]; r = w / 2 + 1.5; W_, H_ = x1 - x0, y1 - y0; D = np.full((H_, W_), 1e18); U = np.zeros((H_, W_))
    for i in range(n - 1):
        ax, ay, bx, by = q[i, 0], q[i, 1], q[i + 1, 0], q[i + 1, 1]; dx, dy = bx - ax, by - ay; l2 = dx * dx + dy * dy + 1e-12
        u0, u1 = max(x0, int(math.floor(min(ax, bx) - r))), min(x1, int(math.ceil(max(ax, bx) + r)) + 1); v0, v1 = max(y0, int(math.floor(min(ay, by) - r))), min(y1, int(math.ceil(max(ay, by) + r)) + 1)
        for y in range(v0, v1):
            for x in range(u0, u1):
                X, Y = x + .5 - ax, y + .5 - ay; t = (X * dx + Y * dy) / l2; t = 0. if t < 0 else 1. if t > 1 else t; e = (X - t * dx) ** 2 + (Y - t * dy) ** 2
                if e < D[y - y0, x - x0]: D[y - y0, x - x0] = e; U[y - y0, x - x0] = (i + t) / (n - 1)
    g = min(1., w) * alpha; has = clip.shape[0] > 1
    for y in range(H_):
        for x in range(W_):
            if D[y, x] > r * r: continue
            t = U[y, x]; p = 1.
            if ta: p *= min(1., max(0., t / max(ta, 1e-3)))
            if tb: p *= min(1., max(0., (1 - t) / max(tb, 1e-3)))
            a = w / 2 * (.35 + .65 * math.sqrt(p)) + .5 - math.sqrt(D[y, x]); a = min(1., max(0., a)) * g * (.45 + .55 * p)
            if has: a *= clip[y + y0, x + x0]
            if a <= 0: continue
            for c in range(3): im[y + y0, x + x0, c] = im[y + y0, x + x0, c] * (1 - a) + col[c] * a
def box(P, m, w, h): x0, y0 = np.floor(P.min(0) - m).astype(int); x1, y1 = np.ceil(P.max(0) + m).astype(int); return max(0, x0), max(0, y0), min(w, x1), min(h, y1)
def prof(T, taper): a, b = taper; return (np.clip(T / max(a, 1e-3), 0, 1) if a else 1.) * (np.clip((1 - T) / max(b, 1e-3), 0, 1) if b else 1.)
_N = {}
def noise(h, w, sx, sy=None, seed=0):
    k = (h, w, sx, sy, seed)
    if k not in _N: a = cv2.GaussianBlur(np.random.default_rng(seed).normal(size=(h, w)).astype(np.float32), (0, 0), sigmaX=sx, sigmaY=sy or sx); _N[k] = (a - a.mean()) / a.std()
    return _N[k]
def turned(n, ang, dx=0., dy=0.):
    h, w = n.shape; M = cv2.getRotationMatrix2D((w / 2, h / 2), ang, 1.); M[:, 2] += (dx, dy); return cv2.warpAffine(n, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
class Tex:
    """Three grains of the brush, that travel with whatever they are painted on."""
    def __init__(s, T, ang=20, d=(0, 0)): h, w = T.fh, T.fw; z = T.z; s.T = T; s.a = [turned(noise(h, w, .9 * z, 4.4 * z, 31), ang, *d), turned(noise(h, w, 7 * z, 20 * z, 32), ang, *d), noise(h, w, 1.3 * z, 3.6 * z, 33)]
    def __getitem__(s, i): T = s.T; return s.a[i][T.y0:T.y0 + T.h, T.x0:T.x0 + T.w]
class Tela:
    """The panel, 2048 x 858. Every drawing has its own units; place() carries them onto the panel; view = (zoom, x, y) moves the whole picture."""
    def __init__(s, z=1., view=(1., 0., 0.)): s.z = z; s.fw, s.fh = int(round(W * z)), int(round(H * z)); s.x0 = s.y0 = 0; s.w, s.h = s.fw, s.fh; s.view = view; s.im = np.zeros((s.h, s.w, 3), np.float32); s.place(1., (0, 0))
    def place(s, k, o=(0, 0), mirror=False, warp=None): s.k0, s.o, s.sg, s.warp = k, np.asarray(o, float), -1. if mirror else 1., warp or (lambda p: p); s.k = k * s.view[0] * s.z
    def get(s): return s.k0, s.o, s.sg < 0, s.warp
    def out(s, q): v = s.view; return ((q - [W / 2, H / 2]) * v[0] + [W / 2 + v[1], H / 2 + v[2]]) * s.z - [s.x0, s.y0]
    def P(s, pts): return s.out(s.warp(np.asarray(pts, float)) * [s.k0 * s.sg, s.k0] + s.o)
    def yx(s): v = s.view; y, x = np.mgrid[s.y0:s.y0 + s.h, s.x0:s.x0 + s.w].astype(np.float32); return ((y + .5) / s.z - H / 2 - v[2]) / v[0] + H / 2, ((x + .5) / s.z - W / 2 - v[1]) / v[0] + W / 2
    def n(s, sx, sy=None, seed=0): z = s.z; return noise(s.fh, s.fw, sx * z, (sy or sx) * z, seed)[s.y0:s.y0 + s.h, s.x0:s.x0 + s.w]
    @contextmanager
    def win(s, x0, y0, x1, y1):
        """Work only inside this piece of the panel (panel units): small figures cost little."""
        q = s.out(np.array([(x0, y0), (x1, y1)], float)) + [s.x0, s.y0]; a, b = np.floor(q[0]).astype(int), np.ceil(q[1]).astype(int); old = s.x0, s.y0, s.w, s.h, s.im; a = np.maximum(a, [old[0], old[1]]); b = np.minimum(b, [old[0] + old[2], old[1] + old[3]])
        if b[0] - a[0] < 2 or b[1] - a[1] < 2: a, b = np.array([old[0], old[1]]), np.array([old[0] + 2, old[1] + 2]); keep = None; s.im = np.zeros((2, 2, 3), np.float32)
        else: keep = np.s_[a[1] - old[1]:b[1] - old[1], a[0] - old[0]:b[0] - old[0]]; s.im = old[4][keep].copy()
        s.x0, s.y0 = int(a[0]), int(a[1]); s.w, s.h = int(b[0] - a[0]), int(b[1] - a[1])
        try: yield s
        finally:
            if keep is not None: old[4][keep] = s.im
            s.x0, s.y0, s.w, s.h, s.im = old
    def new(s, v=0.): return np.full((s.h, s.w), v, np.float32)
    def curve(s, pts, n=48, closed=False, raw=False): return s.P(pts if raw else spline(pts, n, closed))
    def mask(s, pts, closed_spline=True, soft=.6, n=220):
        q = s.curve(pts, n, True) if closed_spline else s.P(pts); m = np.zeros((s.h, s.w), np.uint8); cv2.fillPoly(m, [np.round(np.clip(q, -6000, 9000) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); m = m.astype(np.float32) / 255; return G(m, soft * s.z) if soft * s.z > .3 else m
    def tint(s, V, pts, amt, a, b, taper=(.25, .25), n=48, power=1.35):
        """Shade beside a line: reaches a on its + side and b on its - side. Small numbers are crisp."""
        q = s.curve(pts, n); a, b = max(a * s.k, .9), max(b * s.k, .9); B = box(q, 2.6 * max(a, b), s.w, s.h)
        if B[2] <= B[0] or B[3] <= B[1]: return
        D, T = near(q, *B); D = D * s.sg; r = np.where(D > 0, D / a, -D / b); V[B[1]:B[3], B[0]:B[2]] += amt * np.exp(-r ** power * .9) * np.sqrt(prof(T, taper))
    def blob(s, V, c, r, amt, ang=0., power=2.):
        c = s.P([c])[0]; rx, ry = r[0] * s.k, r[1] * s.k; m = 2.4 * max(rx, ry); x0, y0, x1, y1 = box(np.array([c]), m, s.w, s.h)
        if x1 <= x0 or y1 <= y0: return
        y, x = np.mgrid[y0:y1, x0:x1].astype(np.float32); ang = ang * s.sg; ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang)); u, v = ((x - c[0]) * ca + (y - c[1]) * sa) / rx, (-(x - c[0]) * sa + (y - c[1]) * ca) / ry; V[y0:y1, x0:x1] += amt * np.exp(-(u * u + v * v) ** (power / 2))
    def line(s, pts, width, col, alpha=1., taper=(.3, .3), n=48, clip=None, raw=False, im=None):
        im = s.im if im is None else im; q = s.curve(pts, n, raw=raw); w = width * s.k; B = box(q, w + 3, s.w, s.h)
        if B[2] <= B[0] or B[3] <= B[1]: return
        _stroke(im, q.astype(np.float64), w, np.asarray(col, np.float32).reshape(3), float(alpha), float(taper[0]), float(taper[1]), clip if clip is not None else _NOCLIP, *B)
    def lay(s, col, m):
        ys = np.flatnonzero(m.max(1) > 1e-4); xs = np.flatnonzero(m.max(0) > 1e-4)
        if not len(ys): return
        z = np.s_[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1]; a = m[z][..., None].astype(np.float32); c = col[z] if np.ndim(col) == 3 else col; s.im[z] = s.im[z] * (1 - a) + c * a
    def paint(s, V, stops, m, grain=0.):
        """Lay a ramp through a matte, only where the matte is."""
        ys = np.flatnonzero(m.max(1) > 1e-4); xs = np.flatnonzero(m.max(0) > 1e-4)
        if not len(ys): return
        z = np.s_[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1]; a = m[z][..., None]; v = V if np.isscalar(V) else V[z]; v = v + grain * s.n(1.3, 3.6, 33)[z] if grain else np.full(a.shape[:2], v, np.float32) if np.isscalar(v) else v; s.im[z] = s.im[z] * (1 - a) + ramp(np.clip(v, 0, 1), stops) * a
_L = {}
def ramp(V, stops):
    k = tuple(stops)
    if k not in _L: x = [q[0] for q in stops]; c = np.stack([hexc(q[1]) for q in stops]); u = np.linspace(0, x[-1], 4096); _L[k] = np.stack([np.interp(u, x, c[:, i]) for i in range(3)], -1).astype(np.float32), 4095 / x[-1]
    lut, f = _L[k]; return lut[np.clip(np.asarray(V) * f + .5, 0, 4095).astype(np.int32)]
# ---------------------------------------------------------------- pigments
FLESH = [(0., "170b05"), (.14, "43230f"), (.28, "70481f"), (.42, "94683a"), (.56, "b98549"), (.70, "d9a964"), (.84, "edc988"), (1., "faeabd")]
BLACK = [(0., "040507"), (.30, "0b0e12"), (.55, "191f24"), (.75, "323b40"), (.90, "566163"), (1., "87928c")]
GLOVE = [(0., "020203"), (.35, "0a0b0d"), (.60, "1b1e21"), (.80, "474d4e"), (.92, "87908c"), (1., "d2d6c8")]
LINEN = [(0., "3a3020"), (.25, "7b6b4c"), (.50, "b5a47c"), (.72, "dccda2"), (.90, "f0e5c4"), (1., "fbf4dc")]
STONE = [(0., "3a2f1f"), (.25, "6f6044"), (.50, "a3926a"), (.75, "cdbd90"), (1., "ece0b8")]
OCHRE = [(0., "1f1006"), (.30, "4d2c10"), (.60, "87571f"), (1., "c08a3c")]
WOOD = [(0., "140604"), (.30, "38130a"), (.60, "6b2c15"), (.85, "a5582c"), (1., "dc9c62")]
SUIT = [(0., "120703"), (.16, "2c140a"), (.34, "4f2814"), (.50, "74401f"), (.64, "93582f"), (.78, "b57b48"), (.90, "d0a06c"), (1., "e8c595")]
WINE = [(0., "100305"), (.30, "2e0c10"), (.55, "55191b"), (.78, "86362f"), (1., "c07a62")]
RED = [(0., "1c0304"), (.16, "4a0706"), (.34, "7f0f0a"), (.50, "ad1c13"), (.64, "c93a24"), (.78, "dd6442"), (.90, "ee9a6c"), (1., "f8c79a")]
SILVER = [(0., "17120d"), (.25, "3c3428"), (.50, "71664f"), (.72, "a89c7f"), (.88, "d6ccae"), (1., "f3ecd4")]
DARKHAIR = [(0., "070403"), (.30, "170d08"), (.55, "2f1a0e"), (.75, "5a351c"), (.90, "8c5c33"), (1., "bd8a55")]
AUBURN = [(0., "120403"), (.25, "34100a"), (.50, "63200f"), (.70, "91381a"), (.86, "c06a35"), (1., "e8a968")]
LEATHER = [(0., "190a04"), (.30, "4a210d"), (.55, "844018"), (.75, "b4662c"), (.90, "d9985a"), (1., "f1c78e")]
STEEL = [(0., "0a1216"), (.30, "1f3a44"), (.55, "3f6a74"), (.75, "7b9c99"), (.90, "c3cdb8"), (1., "f1ecd2")]
GOLD = [(0., "2a1705"), (.35, "7a4f15"), (.60, "b98a2c"), (.80, "e6c463"), (1., "fdf0b4")]
BROWN, EDGE, DARK = hexc("3a1a0a"), hexc("3a1a0a"), hexc("120805")
# ---------------------------------------------------------------- hand skills
def stuff(T, P_, rmp, base, folds=(), tex=None, blobs=(), edge=None, wd=3.8, spline_=True, lit="e8bd86", soft=.8, grain=.015):
    """A piece of cloth, or of anything: folds = (line, light on its + side, dark on its - side, reach, reach)."""
    V = T.new(base); m = T.mask(P_, spline_, soft, 300)
    for c, r_, a, an in blobs: T.blob(V, c, r_, a, an)
    for L, li, dk, a, b in folds: T.tint(V, L, -dk, 1.5, b, (.22, .16), 40, 1.2); T.tint(V, L, li * .8, a, 1.5, (.25, .2), 40, 1.2)
    V += .035 * T.n(26, 38, 61) + .008 * T.n(.9, 4.4, 31); T.paint(V, rmp, m, grain)
    for L, li, dk, a, b in folds:
        if li > .12: T.line([(x - 4, y) for x, y in L], 4., hexc(lit), .42 * min(1, li * 2.4), (.3, .3), 40, m)
        if dk > .12: T.line([(x + 3, y) for x, y in L], 3.6, DARK, .60 * min(1, dk * 2.2), (.25, .2), 40, m)
    if edge is not False: q = np.vstack([P_, P_[:1]]); T.line(q if not spline_ else spline(P_, 260, True), wd, DARK if edge is None else edge, .85, (.0, .0), raw=True)
    return m
def locks(T, a, b, rmp, n=260, wd=(2, 5), hi=.45, hw=.2, lo=.30, seed=1, waves=9., curl=0., fill=.30, ends=True, clip=None):
    """Hair between two locks a and b, each drawn from root to tip; hi: where along it the light sits."""
    r = np.random.default_rng(seed); q0, q1 = spline(a, 60), spline(b, 60); at_ = lambda u, v: np.stack([np.interp(np.clip(v, 0, 1) * 59, np.arange(60), q0[:, k]) * (1 - u) + np.interp(np.clip(v, 0, 1) * 59, np.arange(60), q1[:, k]) * u for k in (0, 1)], -1)
    tip = lambda u: (1.0 - .085 * np.abs(np.sin(u * waves * 1.35 + seed)) ** .7 - .03 * np.sin(u * 37 + seed)) if ends else np.ones_like(u); uu = np.linspace(0, 1, 60); e = tip(uu); end = np.stack([at_(x, y - (.05 if ends else 0)) for x, y in zip(uu, e)]); m = T.mask(np.vstack([q0[:int(59 * (e[0] - .05)) + 1 if ends else 60], end, q1[:int(59 * (e[-1] - .05)) + 1 if ends else 60][::-1]]), False, .9); m = m if clip is None else m * clip; T.paint(fill, rmp, m)
    for i in range(n):
        u = r.random(); top = float(tip(np.array(u))) - r.random() ** 3 * .05; v0 = r.uniform(-.05, .80); v1 = min(top, v0 + r.uniform(.2, .55)); v0 = min(v0, v1 - .12); tt = np.linspace(max(0, v0), v1, 9); near_e = np.clip((tt - top + .16) / .16, 0, 1) if ends else 0. * tt; w_ = u + .03 * np.sin(tt * 7 + i) * curl; c_ = (np.floor(w_ * waves * 1.35 / np.pi) + .5) * np.pi / (waves * 1.35); w_ = np.clip(w_ + (np.clip(c_, 0, 1) - w_) * .45 * near_e ** 1.5, 0, 1); p = at_(w_, tt)
        g = lo + .16 * math.sin(u * waves * 6.28 + 1.7 * math.sin(u * 11)) + .52 * math.exp(-((tt.mean() - hi) / hw) ** 2) * (.65 + .35 * math.sin(u * waves * 9)) + r.normal(0, .07); T.line(p, r.uniform(*wd), ramp(np.array(np.clip(g, .02, 1)), rmp), r.uniform(.45, .85), (.25, .4), 9, raw=True, clip=clip)
    return m
def oval(c, rx, ry, n=12, a=0.): u = np.linspace(0, 2 * np.pi, n + 1)[:-1]; ca, sa = math.cos(a), math.sin(a); return [(c[0] + rx * math.cos(q) * ca - ry * math.sin(q) * sa, c[1] + rx * math.cos(q) * sa + ry * math.sin(q) * ca) for q in u]
def flesh(T, V, m, red, tex, pale=0.):
    v = V + .013 * tex[0] + .010 * tex[1] + pale; c = ramp(np.clip(v, 0, 1), FLESH); g = np.clip(1 - np.abs(v - .40) / .20, 0, 1); c = c * (1 - .16 * g[..., None]) + hexc("77794a") * .16 * g[..., None]; r = np.clip(red, 0, 1)[..., None]; c = c * (1 - r * np.array([.02, .30, .34], np.float32)); T.lay(c, m)
def varnish(T, vig=1.):
    h, w = T.h, T.w; z = T.z; o = T.im; we = np.sin(np.arange(w) * 2 * np.pi / 3.7)[None] * .5 + np.sin(np.arange(h) * 2 * np.pi / 3.9)[:, None] * .5; o = o * (1 + .012 * we + .022 * T.n(.8, .8, 41) + .012 * T.n(2.2, 14, 42) + .03 * T.n(50, 50, 43))[..., None]; o = o * (1 - .05 * (sm(.030, .008, np.abs(T.n(5, 70, 44))) * sm(.7, 1.6, T.n(90, 90, 45)))[..., None])
    y, x = np.mgrid[0:h, 0:w].astype(np.float32); vg = 1 - .26 * vig * (((x / w - .5) * 2) ** 2 * .5 + ((y / h - .5) * 2) ** 2 * .5) ** 1.4; o = o * vg[..., None] * np.array([1.015, 1., .955], np.float32); return np.clip(o, 0, 1)
