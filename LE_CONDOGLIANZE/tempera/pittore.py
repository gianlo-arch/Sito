"""A painter in code. No 3D, no pictures: only curves, and what a brush does on either side of a curve.
A form is a line that is crisp on one side and dissolves on the other; a fold is a thread of light with the dark next to it."""
import numpy as np, cv2, math
from numba import njit, prange
from scipy.interpolate import CubicSpline
hexc = lambda h: np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255
def sm(a, b, x): q = np.clip((x - a) / (b - a), 0, 1); return q * q * (3 - 2 * q)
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
def box(P, m, w, h): x0, y0 = np.floor(P.min(0) - m).astype(int); x1, y1 = np.ceil(P.max(0) + m).astype(int); return max(0, x0), max(0, y0), min(w, x1), min(h, y1)
def prof(T, taper): a, b = taper; return (np.clip(T / max(a, 1e-3), 0, 1) if a else 1.) * (np.clip((1 - T) / max(b, 1e-3), 0, 1) if b else 1.)
class Tela:
    """The panel. Units are the drawing's own; k and o carry them onto the picture."""
    def __init__(s, w, h, k, o): s.w, s.h = w, h; s.place(k, o); s.im = np.zeros((h, w, 3), np.float32)
    def place(s, k, o, mirror=False, warp=None): s.k, s.o, s.sg, s.warp = k, np.asarray(o, float), -1. if mirror else 1., warp or (lambda p: p)
    def P(s, pts): return s.warp(np.asarray(pts, float)) * [s.k * s.sg, s.k] + s.o
    def new(s, v=0.): return np.full((s.h, s.w), v, np.float32)
    def curve(s, pts, n=48, closed=False, raw=False): return s.P(pts if raw else spline(pts, n, closed))
    def mask(s, pts, closed_spline=True, soft=.6, n=220):
        q = s.curve(pts, n, True) if closed_spline else s.P(pts); m = np.zeros((s.h, s.w), np.uint8); cv2.fillPoly(m, [np.round(q * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); return G(m.astype(np.float32) / 255, soft)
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
        D, T = near(q, *B); a = np.clip(w / 2 * (.35 + .65 * np.sqrt(prof(T, taper))) + .5 - np.abs(D), 0, 1) * min(1., w / 1.0) * alpha * (.45 + .55 * prof(T, taper)); z = np.s_[B[1]:B[3], B[0]:B[2]]; a = a if clip is None else a * clip[z]; im[z] = im[z] * (1 - a[..., None]) + np.asarray(col, np.float32) * a[..., None]
    def lay(s, col, m):
        ys = np.flatnonzero(m.max(1) > 1e-4); xs = np.flatnonzero(m.max(0) > 1e-4)
        if not len(ys): return
        z = np.s_[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1]; a = m[z][..., None].astype(np.float32); c = col(z) if callable(col) else col[z] if np.ndim(col) == 3 else col; s.im[z] = s.im[z] * (1 - a) + c * a
_L = {}
def ramp(V, stops):
    k = tuple(stops)
    if k not in _L: x = [q[0] for q in stops]; c = np.stack([hexc(q[1]) for q in stops]); u = np.linspace(0, x[-1], 4096); _L[k] = np.stack([np.interp(u, x, c[:, i]) for i in range(3)], -1).astype(np.float32), 4095 / x[-1]
    lut, f = _L[k]; return lut[np.clip(np.asarray(V) * f + .5, 0, 4095).astype(np.int32)]
_N = {}
def noise(h, w, sx, sy=None, seed=0):
    k = (h, w, sx, sy, seed)
    if k not in _N: a = cv2.GaussianBlur(np.random.default_rng(seed).normal(size=(h, w)).astype(np.float32), (0, 0), sigmaX=sx, sigmaY=sy or sx); _N[k] = (a - a.mean()) / a.std()
    return _N[k]
def turned(n, ang, dx=0., dy=0.):
    h, w = n.shape; M = cv2.getRotationMatrix2D((w / 2, h / 2), ang, 1.); M[:, 2] += (dx, dy); return cv2.warpAffine(n, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
