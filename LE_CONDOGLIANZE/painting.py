"""The painter: every frame is repainted, stroke by stroke, in the manner of the Italian Realismo Magico.

Broad strokes for walls and sky, small ones where the picture has something to say (eyes, lips, hands).
Strokes follow the form: the direction field comes from the rendered surface normals and from the image itself.
Nothing is filtered: each stroke is a loaded brush with bristles, an edge and a thickness that catches the light.
"""
import numpy as np, cv2, math
from numba import njit, prange

@njit(cache=True, fastmath=True)
def _hash(a, b, c):
    n = (a * 374761393 + b * 668265263 + c * 2147483647) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.

@njit(cache=True, fastmath=True)
def _vn(x, y, s):
    i, j = math.floor(x), math.floor(y); f, g = x - i, y - j; f = f * f * (3 - 2 * f); g = g * g * (3 - 2 * g); i, j = int(i), int(j)
    return (_hash(i, j, s) * (1 - f) + _hash(i + 1, j, s) * f) * (1 - g) + (_hash(i, j + 1, s) * (1 - f) + _hash(i + 1, j + 1, s) * f) * g

@njit(cache=True, fastmath=True)
def _strokes(cv, ht, ref, X, Y, A, L, W, K, C, Q, tol, load, I):
    """cv canvas, ht paint thickness, ref what the brush is looking at. K curvature, Q opacity."""
    h, w = ht.shape
    for n in range(len(X)):
        x0, y0, l, b = X[n], Y[n], L[n], W[n]; ca, sa = math.cos(A[n]), math.sin(A[n]); R = int(math.hypot(l, b) + abs(K[n]) * l * l) + 2
        for j in range(max(0, int(y0) - R), min(h, int(y0) + R + 1)):
            for i in range(max(0, int(x0) - R), min(w, int(x0) + R + 1)):
                dx, dy = i - x0, j - y0; u = (dx * ca + dy * sa) / l; v = (-dx * sa + dy * ca - K[n] * (u * l) ** 2) / b
                if abs(u) > 1.08 or abs(v) > 1.: continue
                hair = _vn(v * 5.5 + 11., u * 1.3 + 3., I[n]); fine = _vn(v * 13. + 5., u * 2.2, I[n] + 77)
                e = 1. - max(0., (abs(v) - .62) / .38) ** 2; end = 1.02 + .10 * (hair - .5) * 2 - abs(u)
                if end <= 0 or e <= 0: continue
                a = min(1., end * l / max(1.5, b * .8)) * min(1., e * 1.6) * (1. - .55 * max(0., u) * (fine < .42)) * Q[n]
                d = abs(ref[j, i, 0] - C[n, 0]) + abs(ref[j, i, 1] - C[n, 1]) + abs(ref[j, i, 2] - C[n, 2]); a *= max(0., 1. - (d / tol) ** 2) if d < tol else 0.
                if a <= .004: continue
                s = 1. + (hair - .5) * .085 * load + (fine - .5) * .05 * load
                for c in range(3): cv[j, i, c] = cv[j, i, c] * (1 - a) + C[n, c] * s * a
                ht[j, i] = ht[j, i] * (1 - a) + a * (.35 + .65 * hair + .35 * abs(v) ** 3) * min(1., b / 9.)

def field(lum, normal=None, sig=4.):
    """Stroke direction (radians) and how sure the picture is about it."""
    gx, gy = cv2.Sobel(lum, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(lum, cv2.CV_32F, 0, 1, ksize=3); g = lambda m: cv2.GaussianBlur(m, (0, 0), sig); a, b, c = g(gx * gx), g(gy * gy), g(gx * gy)
    if normal is not None:                                                  # the brush goes round the form, across the direction in which it turns away
        nx, ny = normal[..., 0], -normal[..., 1]; k = 2.5e-3; a = a + k * g(nx * nx); b = b + k * g(ny * ny); c = c + k * g(nx * ny)
    th = .5 * np.arctan2(2 * c, a - b) + np.pi / 2; coh = np.sqrt((a - b) ** 2 + 4 * c * c) / (a + b + 1e-7); amp = np.sqrt(a + b); return th, coh * np.clip(amp / .010 - .35, 0, 1)

def painter_skin(d, skin, k=1.):
    """Verdaccio: green-umber shadows, warm half-tones, ivory lights."""
    L = (d @ np.array([.30, .59, .11], np.float32)); t = lambda a, b: (lambda q: q * q * (3 - 2 * q))(np.clip((L - a) / (b - a), 0, 1)); sh, hi = 1 - t(.06, .34), t(.42, .74); mid = np.clip(1 - sh - hi, 0, 1)
    tint = sh[..., None] * np.array([.93, 1.03, .90], np.float32) + mid[..., None] * np.array([1.035, .985, .955], np.float32) + hi[..., None] * np.array([1.015, 1.005, 1.0], np.float32); o = d * tint; g = o.mean(2, keepdims=True); o = o + (g - o) * (.16 * hi[..., None]); return d + (o - d) * (skin * k)[..., None]

def paint(d, seed=0, normal=None, skin=None, figure=None, boil=0, strength=1., relief=1.):
    """d: display-referred RGB (H, W, 3). Background strokes keep `seed`, the living ones change with `boil`."""
    d = np.ascontiguousarray(d, np.float32); h, w = d.shape[:2]; S = w / 2048.; skin = np.zeros((h, w), np.float32) if skin is None else skin.astype(np.float32); fig = skin if figure is None else figure.astype(np.float32)
    d = painter_skin(d, skin); soft = cv2.GaussianBlur(d, (0, 0), 9 * S); cv = soft * .86 + .14 * np.array([.42, .33, .23], np.float32) * (soft.mean(2, keepdims=True) * .8 + .25); cv = np.ascontiguousarray(cv, np.float32); ht = np.full((h, w), .3, np.float32)
    lum = d @ np.array([.30, .59, .11], np.float32); fine = cv2.GaussianBlur(np.abs(lum - cv2.GaussianBlur(lum, (0, 0), 5 * S)), (0, 0), 3 * S); fg = cv2.GaussianBlur(fig, (0, 0), 6 * S) if fig.any() else fig; sk = cv2.GaussianBlur(skin, (0, 0), 3 * S) if skin.any() else skin; tf = field(cv2.GaussianBlur(lum, (0, 0), 12 * S), normal, 60 * S)[0]                 # flesh is laid along the big form of the face
    #        half width, length ratio, spacing, tolerance, opacity, error needed on background / on figures, load
    for li, (b, lr, sp, tol, op, eb, ef, load) in enumerate(((30, 2.6, .62, .42, .95, -1, -1, 1.), (15, 3.0, .60, .30, .92, .020, .012, 1.), (7.5, 3.4, .62, .24, .90, .034, .016, .9), (3.8, 3.8, .66, .20, .88, .052, .020, .7), (2.0, 4.0, .75, .17, .85, .080, .026, .45))):
        b *= S
        if b < .75: b = .75
        ref = cv2.GaussianBlur(d, (0, 0), max(.4, b * .34)); st = max(1.2, 2 * b * sp); r = np.random.default_rng(seed * 100 + li); gy, gx = np.mgrid[0:h + st:st, 0:w + st:st]; n = gx.size; jx, jy, ja, jl, jv = r.uniform(-.5, .5, (5, n)); o = r.permutation(n); r2 = np.random.default_rng(seed * 100 + li + 7919 * (boil + 1)); kx, ky, ka = r2.uniform(-.5, .5, (3, n))
        x, y = gx.ravel() + jx * st, gy.ravel() + jy * st; ix, iy = np.clip(x, 0, w - 1).astype(int), np.clip(y, 0, h - 1).astype(int); f = fg[iy, ix]; live = f > .15; x = np.where(live, x + kx * st, x); y = np.where(live, y + ky * st, y); ix, iy = np.clip(x, 0, w - 1).astype(int), np.clip(y, 0, h - 1).astype(int)
        err = np.abs(cv - ref).sum(2); err = cv2.GaussianBlur(err, (0, 0), max(.6, b * .5)); need = eb + (ef - eb) * f + sk[iy, ix] * (.0, .003, .008, .013, .010)[li]; keep = err[iy, ix] > need
        if li == 0: keep &= f < .6
        keep = keep[o]; o = o[keep]; ix, iy, x, y = ix[o], iy[o], x[o], y[o]; th, coh = field(lum, normal, max(1., b * .9 + 3. * S)); A, c = th[iy, ix], coh[iy, ix]; F = sk[iy, ix] * (1 - np.clip((fine[iy, ix] - .010) / .016, 0, 1)); A = np.where(F > .5, tf[iy, ix], A); c = np.maximum(c, F * .9); idle = .30 * np.sin(x / w * 5 + seed) + .22 * np.sin(y / h * 7 + 1.7 * seed)
        A = np.where(c > .22, A, idle) + (ja[o] + .5 * ka[o] * live[o]) * (.55 * (1 - np.clip(c, 0, 1)) + .10) * (1 - .70 * F); L = b * lr * (.75 + .5 * (jl[o] + .5)) * (.70 + .55 * np.clip(c, 0, 1)) * np.where(live[o], .72, 1.); C = ref[iy, ix] * (1 + (jv[o] * .050 * (1 - .55 * f[o]))[:, None]); K = ja[o] * .10 / np.maximum(L, 1.)
        _strokes(cv, ht, ref, x.astype(np.float32), y.astype(np.float32), A.astype(np.float32), L.astype(np.float32), np.full(len(o), b, np.float32), K.astype(np.float32), C.astype(np.float32), np.full(len(o), op, np.float32), tol, load, o.astype(np.int64))
    q = cv2.GaussianBlur(ht, (0, 0), max(.35, .55 * S)); lit = (q - np.roll(q, (int(round(max(1, 1.6 * S))),) * 2, (0, 1))) * (1 - .60 * sk); cv = cv * (1 + np.clip(lit, -.5, .5) * .20 * relief)[..., None]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32); f_ = 2 * np.pi / max(2.6, 4.2 * S); weave = (np.sin(x * f_ + .6 * np.sin(y * .21)) * np.sin(y * f_ + .6 * np.sin(x * .19))); cv = cv * (1 + .011 * weave * (S > .55))[..., None]
    if skin.any():                                                          # enamel: flesh is fused with a soft brush, then eyes and mouth are sharpened with the point of the smallest one
        point = np.clip((fine - .010) / .020, 0, 1); crisp = d + .9 * (d - cv2.GaussianBlur(d, (0, 0), 3.2 * S)); k = (sk * (.34 + .40 * point))[..., None]; cv = cv + (crisp - cv) * k
    return np.clip(d + (cv - d) * strength, 0, 1)
