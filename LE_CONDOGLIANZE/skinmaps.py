"""
Skin detail: pores, tone and gloss taken from a CC-BY head scan, wrinkles painted per age.

Only the micro-relief of the scan is used, never its features: our own (fictional) heads are
wrapped onto it once, so that every vertex knows which patch of real skin belongs there.
Source: "Infinite, 3D Head Scan" by Lee Perry-Smith, CC BY 3.0 (assets/head_scan).
"""
import json, struct, functools
import numpy as np, cv2
from scipy.spatial import cKDTree
from scipy.interpolate import RBFInterpolator, LinearNDInterpolator
from config import ROOT, TEXTURES
import characters as ch
SCAN = ROOT / "assets/head_scan"
# landmarks on the 1024 px colour map: eye corners, mouth corners, lips, nose wings, subnasale (right side of the face first)
LM = dict(eRo=(414, 302), eRi=(468, 302), eLi=(558, 302), eLo=(610, 302), mR=(463, 475), mL=(565, 475), lip=(510, 477), lipT=(510, 460), lipB=(510, 498), wR=(474, 404), wL=(550, 404), sub=(511, 421))

@functools.lru_cache(None)
def scan():
    b = open(SCAN / "LeePerrySmith.glb", "rb").read(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); bn = b[20 + n + 8:]
    def acc(i):
        a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[a["type"]]
        return np.frombuffer(bn, {5123: np.uint16, 5126: np.float32}[a["componentType"]], a["count"] * k, v["byteOffset"]).reshape(-1, k)
    F, P, N, U = acc(0).reshape(-1, 3).astype(int), acc(1).astype(float), acc(2).astype(float), acc(3).astype(float); U = np.c_[U[:, 0], 1 - U[:, 1]]      # -> image coordinates, origin top left
    P = np.c_[P[:, 0], -P[:, 2], P[:, 1]]; N = np.c_[N[:, 0], -N[:, 2], N[:, 1]]                                            # Z up, facing -Y
    return P, F, N, U

def lap(F, n):
    import scipy.sparse as sp
    e = np.concatenate([np.array([[f[i], f[(i + 1) % len(f)]] for i in range(len(f))]) for f in F]); A = sp.coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); A.data[:] = 1
    return sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A

@functools.lru_cache(None)
def wrap(debug=False):
    """scan uv (image coordinates 0..1) and confidence for the 13380 skin vertices of the base mesh."""
    f_ = TEXTURES / "scan_uv.npz"
    if f_.exists() and not debug: q = np.load(f_); return q["uv"], q["conf"]
    P, F, N, U = scan(); at = LinearNDInterpolator(U, P); v = ch.morph(dict(gender="male", age=25)); lips_c = v[14590:14598].mean(0)
    for n in ("eye-left-closure", "eye-right-closure"): i, d = ch.target("expression/units/caucasian/" + n); v[i] += ch.yup(d)
    H = v[:13380]; eL, eR = v[14598:14670].mean(0), v[14670:14742].mean(0); front = H[:, 1] < eL[1] + .02
    from surfaces import Surf; from mathutils import Vector; from mathutils.bvhtree import BVHTree
    S = Surf.from_base(v, ch.BODY); nrm = S.N() if callable(S.N) else S.N; lb = lips_mask(); vt_of = np.zeros((13380, 2))
    _, vt, F0, FT, _, _ = ch.base()
    for f, t in zip(F0, FT):
        if f[0] < 13380: vt_of[f] = vt[t]
    lm = lb[np.clip(((1 - vt_of[:, 1]) * lb.shape[0]).astype(int), 0, lb.shape[0] - 1), np.clip((vt_of[:, 0] * lb.shape[1]).astype(int), 0, lb.shape[1] - 1)] > 127
    L = H[lm]; L = L[L[:, 1] < np.percentile(L[:, 1], 80)]
    def lid(e, sg):                                                                       # corners of the closed lids
        r = np.linalg.norm(H - e, axis=1); m = (r < .019) & (np.abs(H[:, 2] - e[2]) < .006) & front; q = H[m]; return q[np.argmin(q[:, 0] * sg)], q[np.argmax(q[:, 0] * sg)]
    eLi, eLo = lid(eL, 1); eRi, eRo = lid(eR, -1); mid = np.abs(H[:, 0]) < .003; face = mid & front
    fz = H[face & (H[:, 2] > lips_c[2]) & (H[:, 2] < eL[2])]; tip = fz[np.argmin(fz[:, 1])]; up = L[np.abs(L[:, 0]) < .004]; lipT, lipB = up[np.argmax(up[:, 2])], up[np.argmin(up[:, 2])]
    fr = up[(up[:, 1] < np.median(up[:, 1]))]; lipc = np.array([0, (lipT[1] + lipB[1]) / 2 + .001, (lipT[2] + lipB[2]) / 2 + .001])
    mL, mR = L[np.argmax(L[:, 0])], L[np.argmin(L[:, 0])]; zz = np.linspace(tip[2] - .003, lipT[2] + .003, 60); hy = [S.bvh.ray_cast(Vector((0, -1, z)), Vector((0, 1, 0)))[0] for z in zz]; hy = np.array([h_.y for h_ in hy]); k_ = int(np.argmax(hy * 1000 - .10 * np.arange(60))); sub = np.array([0, hy[k_], zz[k_]])
    ch_ = H[face & (H[:, 2] < lipB[2] - .012) & (H[:, 2] > lipB[2] - .045)]; chin = ch_[np.argmin(ch_[:, 1])]; w = H[(np.abs(H[:, 2] - tip[2]) < .010) & (H[:, 1] < tip[1] + .030)]; wL = w[np.argmax(np.where(np.abs(w[:, 0]) < .022, w[:, 0], -9))]; wR = wL * [-1, 1, 1]
    sp = lambda k: at(np.array(LM[k]) / 1024)[0]; Pm = np.abs(P[:, 0] - sp("lip")[0]) < .15; tipS = P[np.argmin(P[:, 1])] if False else P[Pm][np.argmin(np.where((P[Pm][:, 2] < sp("eLi")[2]) & (P[Pm][:, 2] > sp("sub")[2] - .1), P[Pm][:, 1], 9))]
    low = P[Pm]; low = low[(low[:, 2] < sp("lipB")[2] - .25) & (low[:, 2] > sp("lipB")[2] - 1.0)]; chinS = low[np.argmin(low[:, 1])]
    A = [eLi, eLo, eRi, eRo, mL, mR, lipT, lipB, sub, tip, chin, wL, wR]; B = [sp("eLi"), sp("eLo"), sp("eRi"), sp("eRo"), sp("mL"), sp("mR"), sp("lipT"), sp("lipB"), sp("sub"), tipS, chinS, sp("wL"), sp("wR")]
    A, B = np.array(A), np.array(B); a0, b0 = A.mean(0), B.mean(0); s = np.linalg.norm(B - b0) / np.linalg.norm(A - a0); uu, _, vv = np.linalg.svd(((A - a0) * s).T @ (B - b0)); R = (uu @ vv).T; X = (H - a0) * s @ R.T + b0; As = (A - a0) * s @ R.T + b0
    if debug: print("scale", s, "landmark rms after similarity (mm)", 1000 / s * np.sqrt(((As - B) ** 2).sum(1)).round(3))
    X = X + RBFInterpolator(As, B - As, kernel="linear", smoothing=1e-6)(X); hd = H[:, 2] > lipB[2] - .16; T = cKDTree(P); W = lap(S.F, len(H)); X0 = X.copy()
    dens = np.concatenate([P[F].mean(1), P]); du = np.concatenate([U[F].mean(1), U]); dn = np.concatenate([N[F].mean(1), N]); T = cKDTree(dens); disp = np.zeros_like(X)
    for it in range(40):
        d, k = T.query(X0 + disp, 6); q = dens[k]; w_ = np.exp(-(d / (d.mean(1, keepdims=True) + 1e-6)) ** 2); tgt = (q * w_[..., None]).sum(1) / w_.sum(1, keepdims=True); step = tgt - (X0 + disp); step[~hd] = 0
        disp = disp + .5 * step
        for _ in range(max(2, 24 - it)): disp = .5 * disp + .5 * (W @ disp)
    X = X0 + disp; bvh = BVHTree.FromPolygons(P.tolist(), F.tolist()); uv = np.zeros((13380, 2)); dist = np.zeros(13380); nn = np.zeros((13380, 3))
    for i in range(13380):
        if not hd[i]: dist[i] = 9; continue
        co, n, fi, di = bvh.find_nearest(Vector(X[i])); a, b, c = P[F[fi]]; M = np.stack([b - a, c - a], 1); g = np.linalg.lstsq(M, np.array(co) - a, rcond=None)[0]; g = np.clip([1 - g.sum(), *g], 0, 1); g /= g.sum(); uv[i] = g @ U[F[fi]]; dist[i] = di / s; nn[i] = n
    same = (nn * (nrm @ R.T)).sum(1); conf = (dist < .006) * np.clip((same + .15) / .4, 0, 1); inside = np.zeros(13380, bool)
    for f in S.F:                                                                          # faces that straddle the seam at the back of the head
        if np.ptp(uv[f], axis=0).max() > .14: conf[f] = 0
    for _ in range(2): conf = np.minimum(conf, W @ conf)
    np.savez(f_, uv=uv, conf=conf)
    if debug: return X, X0, uv, conf, dist, H, S.F, A, B
    return uv, conf

def lips_mask():
    import materials
    a = cv2.imread(str(materials.MPFB / "textures/mpfb_lips.jpg"), 0); return a

# ---------------------------------------------------------------- maps in scan space
def soft(poly, size, feather):
    m = np.zeros((size, size), np.float32); cv2.fillPoly(m, [(np.array(poly, float) * size / 1024).astype(np.int32)], 1.0); return cv2.GaussianBlur(m, (0, 0), feather * size / 1024)
def fill(im, m, sig):
    """Replace a masked region with the surrounding low frequencies."""
    w = (1 - np.clip(m * 1.6, 0, 1))[..., None]; n = cv2.GaussianBlur(im * w, (0, 0), sig).reshape(im.shape); d = cv2.GaussianBlur(w, (0, 0), sig).reshape(w.shape); a = np.clip(m, 0, 1)[..., None]; return im * (1 - a) + a * n / np.maximum(d, 1e-4)
def quilt(im, size):
    """Mirror-tile a clean patch of forehead over the whole map: donor skin for the places we repaint."""
    k = size / 1024; q = im[int(118 * k):int(226 * k), int(404 * k):int(620 * k)]; q = np.concatenate([q, q[:, ::-1]], 1); q = np.concatenate([q, q[::-1]], 0); n = [int(np.ceil(size / a)) for a in q.shape[:2]]; return np.tile(q, (n[0], n[1]) + (1,) * (im.ndim - 2))[:size, :size]
BEARD = [(330, 350), (392, 425), (430, 446), (452, 428), (511, 414), (572, 428), (592, 446), (630, 425), (694, 350), (722, 480), (690, 640), (600, 735), (511, 752), (420, 735), (335, 640), (302, 480)]
BROWS = [[(368, 318), (384, 262), (418, 243), (492, 250), (500, 285), (440, 280), (400, 296), (380, 318)], [(524, 285), (532, 250), (606, 243), (640, 262), (656, 318), (644, 318), (624, 296), (584, 280)]]
LIPS = [(455, 475), (480, 461), (511, 456), (545, 461), (572, 475), (545, 495), (511, 503), (480, 495)]

def tone_maps():
    """skin_tone_m / _f: colour of real skin relative to its mean (men keep the shadow of the beard); skin_gloss: where a face shines."""
    out = [TEXTURES / n for n in ("skin_tone_m.png", "skin_tone_f.png", "skin_gloss_m.png", "skin_gloss_f.png")]
    if all(p.exists() for p in out): return
    S = 2048; c = cv2.resize(cv2.imread(str(SCAN / "Map-COL.jpg")), (S, S), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255; c = np.clip(c, 0, 1) ** 2.2; brow = np.maximum(soft(BROWS[0], S, 5), soft(BROWS[1], S, 5)); lips = soft(LIPS, S, 4); beard = np.clip(soft(BEARD, S, 14), 0, 1) * (1 - np.clip(lips * 1.5, 0, 1))
    hp = c / np.maximum(cv2.GaussianBlur(c, (0, 0), 14), .02); eye = np.maximum(soft([(452, 292), (476, 292), (476, 312), (452, 312)], S, 3), soft([(548, 292), (574, 292), (574, 312), (548, 312)], S, 3))
    base = fill(fill(fill(c, np.clip(brow * 1.4, 0, 1), 34), np.clip(lips * 1.3, 0, 1), 20), np.clip(eye * 2, 0, 1), 16); pores = quilt(hp, S); b3 = brow[..., None]; m = base * (1 - b3) + b3 * base * pores; mean = m[int(S * .22):int(S * .45), int(S * .36):int(S * .64)].mean((0, 1))
    f = fill(m, np.clip(beard * 1.5, 0, 1), 90); b = np.clip(beard * 1.5, 0, 1)[..., None]; src = quilt(hp, S); f = m * (1 - b) + b * f * np.clip(src, .85, 1.15)
    for im, p in ((m, out[0]), (f, out[1])): cv2.imwrite(str(p), np.clip(im / mean * .5 * 65535, 0, 65535).astype(np.uint16))
    g = cv2.resize(cv2.imread(str(SCAN / "Map-SPEC.jpg"), 0), (S, S), interpolation=cv2.INTER_CUBIC).astype(np.float32)[..., None] / 255; g = fill(fill(g, np.clip(brow * 1.5, 0, 1), 30), np.clip(lips * 1.5, 0, 1), 20); gf = fill(g, np.clip(beard * 1.5, 0, 1), 90)
    for im, p in ((g, out[2]), (gf, out[3])): cv2.imwrite(str(p), np.clip(im[..., 0] * 255, 0, 255).astype(np.uint8))

@functools.lru_cache(None)
def pores():
    """High frequencies of the scanned relief, -1..1, 4096 px (0.15 mm per pixel on a real head)."""
    d = cv2.imread(str(SCAN / "Infinite-Level_02_Disp_NoSmoothUV-4096.jpg"), 0).astype(np.float32); d = cv2.GaussianBlur(d, (0, 0), .7); lo = cv2.GaussianBlur(d, (0, 0), 13); h = d - lo; mid = lo - cv2.GaussianBlur(d, (0, 0), 60); S = 4096
    b = np.clip(np.maximum(soft(BROWS[0], S, 4), soft(BROWS[1], S, 4)) * 1.4, 0, 1); sk = quilt(h, S); h = h * (1 - b) + sk * b; mid *= 1 - b; h = np.clip(h, -16, 16); return h / 6., np.clip(mid, -14, 14) / 10.

class Wrinkles:
    """Hand-drawn lines on the face, in millimetres of relief. Coordinates are those of the 1024 px landmark image."""
    def __init__(s, seed): s.h = np.zeros((4096, 4096), np.float32); s.r = np.random.default_rng(seed)
    def line(s, pts, w=1.6, d=.25, wob=1.2, brk=.25, taper=(.25, .25), side=.45):
        """w = width in landmark px (0.55 mm), d = depth in mm; brk = how much the line fades in and out."""
        p = np.array(pts, float) * 4; k = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; n = max(12, int(k[-1] / 5)); u = np.linspace(0, k[-1], n)
        from scipy.interpolate import PchipInterpolator as PI
        q = np.stack([PI(k, p[:, i])(u) for i in (0, 1)], 1); ns = lambda f: np.sin(u / k[-1] * f + s.r.uniform(0, 6.28)) * .6 + np.sin(u / k[-1] * f * 2.3 + s.r.uniform(0, 6.28)) * .4; t = u / k[-1]; tn = np.gradient(q, axis=0); tn /= np.linalg.norm(tn, axis=1, keepdims=True) + 1e-9; q += np.stack([-tn[:, 1], tn[:, 0]], 1) * (ns(9) * wob * 4 * .6)[:, None]
        a = np.clip(t / max(taper[0], 1e-3), 0, 1) * np.clip((1 - t) / max(taper[1], 1e-3), 0, 1); a = a * (1 - brk * (.5 + .5 * ns(16))); R = int(w * 4 * 3.2 + 6); lo = np.maximum(q.min(0).astype(int) - R, 0); hi = np.minimum(q.max(0).astype(int) + R, 4095); m = np.zeros((hi[1] - lo[1], hi[0] - lo[0]), np.float32); L = q - lo
        for i in range(n - 1): cv2.line(m, tuple((L[i] * 16).astype(int).tolist()), tuple((L[i + 1] * 16).astype(int).tolist()), float(a[i]), max(1, int(round(w * 4 * .55))), cv2.LINE_AA, 4)
        sg = w * 4 * .55; g = cv2.GaussianBlur(m, (0, 0), sg); wide = cv2.GaussianBlur(m, (0, 0), sg * 2.6); pk = max(float(g.max()), 1e-3); s.h[lo[1]:hi[1], lo[0]:hi[0]] += d * (-g + side * wide) / pk
    def both(s, pts, **k):
        s.line(pts, **k); s.line([(1024 - 1 - x + 0, y) for x, y in pts], **k)
    def forehead(s, d, n=4):
        for i in range(n):
            y = 236 - 22 * i + s.r.normal(0, 2); a, b = 400 + s.r.uniform(0, 26), 624 - s.r.uniform(0, 26); ar = s.r.uniform(7, 12); s.line([(a, y + 6), ((a + 511) / 2, y - ar * .5), (511, y + 1), ((b + 511) / 2, y - ar * .5), (b, y + 6)], w=2.2, d=d * (1 - .14 * i), wob=1.8, brk=.55)
    def glabella(s, d): s.line([(494, 292), (491, 274), (494, 252), (492, 236)], w=2.0, d=d, brk=.2); s.line([(530, 290), (533, 272), (529, 250)], w=2.0, d=d * .8, brk=.2); s.line([(486, 306), (511, 302), (537, 306)], w=1.8, d=d * .5, brk=.4)
    def crow(s, d, n=5):
        for sg in (0, 1):
            for i in range(n):
                a = np.radians(-38 + 76 * i / (n - 1) + s.r.normal(0, 4)); L = s.r.uniform(24, 46) * (1.1 if 0 < i < n - 1 else .8); x0, y0 = 400 - 5 * np.cos(a), 303 + 8 * np.sin(a) + 3 * (i - n / 2); p = [(x0, y0), (x0 - L * .5 * np.cos(a), y0 + L * .5 * np.sin(a) + 1.5), (x0 - L * np.cos(a), y0 + L * np.sin(a) + 5)]; p = p if sg == 0 else [(1023 - x, y) for x, y in p]; s.line(p, w=1.5, d=d * s.r.uniform(.7, 1.1), wob=1., brk=.3, taper=(.12, .6))
    def bags(s, d):
        s.both([(470, 312), (452, 326), (428, 331), (404, 322)], w=2.6, d=d, wob=.8, brk=.2, side=.6); s.both([(474, 318), (456, 338), (432, 345)], w=2.4, d=d * .7, brk=.3); s.both([(462, 312), (444, 320), (422, 320)], w=1.4, d=d * .45, brk=.4); s.both([(420, 290), (440, 284), (462, 291)], w=1.6, d=d * .55, brk=.2)
    def folds(s, d, dn=.5): s.both([(470, 388), (459, 404), (446, 428), (438, 452), (436, 476)], w=4.2, d=d, wob=1.0, brk=.12, taper=(.1, .35), side=.7); s.both([(457, 481), (450, 496), (446, 516), (449, 534)], w=3.0, d=d * dn, wob=.8, brk=.15, side=.6)
    def lips(s, d, n=11):
        for i in range(n): x = 470 + 82 * i / (n - 1) + s.r.normal(0, 1.8); s.line([(x, 459 - 1.5 * abs(x - 511) / 40), (x + (x - 511) * .05, 449), (x + (x - 511) * .10, 440 + s.r.uniform(-5, 5))], w=1.2, d=d * s.r.uniform(.5, 1.1), wob=.5, brk=.3, taper=(.02, .7))
        for i in range(n - 3): x = 478 + 66 * i / (n - 4) + s.r.normal(0, 1.8); s.line([(x, 502), (x + (x - 511) * .05, 510 + s.r.uniform(0, 7))], w=1.2, d=d * .55, wob=.4, brk=.3, taper=(.02, .7))
    def cheeks(s, d, n=16):
        for i in range(n):
            x, y = s.r.uniform(345, 430), s.r.uniform(350, 520); L = s.r.uniform(18, 55); a = np.radians(90 + 22 * (430 - x) / 85 + s.r.normal(0, 14)); p = [(x, y), (x + .5 * L * np.cos(a) + 2, y + .5 * L * np.sin(a)), (x + L * np.cos(a), y + L * np.sin(a))]; p = p if i % 2 else [(1023 - q, z) for q, z in p]; s.line(p, w=1.3, d=d * s.r.uniform(.5, 1.), wob=1., brk=.5, taper=(.4, .5))
    def neck(s, d):
        for y in (742, 792, 846): a, b = 330 + s.r.uniform(0, 40), 694 - s.r.uniform(0, 40); s.line([(a, y - 40), ((a + 511) / 2, y), (511, y + 8), ((b + 511) / 2, y), (b, y - 40)], w=2.8, d=d, wob=2.5, brk=.45, side=.55)

PROFILE = {  # pore depth mm, natural folds of the scan, forehead, glabella, crow's feet, bags, nasolabial, lips, cheeks, neck
    "LIDIA": (0.076, .02, 0, 0, .02, .05, .10, 0, 0, .05), "BIANCA": (0.095, .05, .055, .10, .12, .16, .26, .06, .02, .16), "ALBERTO": (0.142, .10, .26, .26, .26, .30, .50, .05, .10, .28), "VITTORIO": (0.152, .09, .22, .22, .30, .26, .46, 0, .06, .20),
    "ANZIANA": (0.133, .14, .30, .28, .36, .42, .85, .30, .30, .42), "CIGLIO": (0.076, .02, .02, 0, .02, .05, .09, 0, 0, .05), "CALZA": (0.076, .02, 0, 0, 0, .04, .08, 0, 0, .04), "RISATA": (0.076, .02, 0, 0, .04, .05, .10, 0, 0, .04), "OCCHIALI": (0.095, .05, .05, .08, .10, .12, .28, .05, .02, .12), "PRETE": (0.142, .10, .26, .22, .26, .30, .60, .05, .10, .28)}
RANGE = 4.0                                                             # millimetres spanned by the 16 bits
def relief(name, lids=()):
    key = name if name in PROFILE else "OCCHIALI"; f = TEXTURES / f"skin_relief_{key}.png"
    if f.exists(): return f
    p, m = pores(); a = PROFILE[key]; W = Wrinkles(sum(map(ord, key))); lips = np.clip(soft(LIPS, 4096, 3) * 1.3, 0, 1); h = p * a[0] * (1 + 1.6 * lips) + m * a[1] * (1 - lips); men = key in ("ALBERTO", "VITTORIO", "PRETE"); beard = np.clip(soft(BEARD, 4096, 14) * 1.4, 0, 1)
    if not men: q = beard * (1 - lips); h = h * (1 - q) + (.35 * h + .85 * quilt(p, 4096) * a[0]) * q
    if a[2]: W.forehead(a[2], 5 if a[2] > .2 else 3)
    if a[3]: W.glabella(a[3])
    if a[4]: W.crow(a[4], 6 if a[4] > .2 else 4)
    for q in lids: W.line(q, w=1.7, d=.85, wob=.5, brk=.12, taper=(.12, .16), side=.5); W.line(np.array(q) + (0, -5.5), w=1.2, d=.22 + .5 * a[5], wob=.7, brk=.4, taper=(.25, .25))
    W.bags(a[5]); W.folds(a[6])
    if a[7]: W.lips(a[7])
    if a[8]: W.cheeks(a[8], 30 if a[8] > .2 else 14)
    W.neck(a[9]); h = h + W.h * (1 + .35 * np.clip(p, -1, 1)); cv2.imwrite(str(f), np.clip((h / RANGE + .5) * 65535, 0, 65535).astype(np.uint16)); return f

# ---------------------------------------------------------------- hands, in a crop of the body UV layout
@functools.lru_cache(None)
def hand_layout():
    """(vertex -> uv in the hand picture for both hands, weight). The right island is the mirror image of the left one."""
    _, vt, F, FT, _, _ = ch.base(); v = ch.morph(dict(gender="male", age=25, muscle=.45, weight=.4)); uv = np.zeros((13380, 2)); seen = np.zeros(13380, bool); wr, el = ch.joint_pos(v, ch.rig_def()[0]["wrist.L"]["head"]), ch.joint_pos(v, ch.rig_def()[0]["lowerarm01.L"]["head"]); H = v[:13380]; ax = (wr - el) / np.linalg.norm(wr - el); side = np.sign(H[:, 0]); q = H * np.c_[side, np.ones(13380), np.ones(13380)]; s_ = (q - wr) @ ax
    isl = [f for f in range(len(F)) if F[f][0] < 13380 and vt[FT[f][0]][1] < .20 and abs(H[F[f]].mean(0)[0]) > .3]; LF = [f for f in isl if H[F[f]].mean(0)[0] > 0]; RF = [f for f in isl if H[F[f]].mean(0)[0] < 0]; lu = {}; ru = {}
    for f in LF: lu.update({a: vt[t] for a, t in zip(F[f], FT[f])})
    for f in RF: ru.update({a: vt[t] for a, t in zip(F[f], FT[f])})
    A = np.array(list(lu.values())); B = np.array(list(ru.values())); lo, hi = A.min(0), A.max(0); S = (hi - lo).max() * 1.03; k = A[:, 0].min() + B[:, 0].max(); out = {}
    for a, t in lu.items(): out[a] = (np.array(t) - lo) / S + .012
    for a, t in ru.items(): out[a] = (np.array([k - t[0], t[1]]) - lo) / S + .012
    faces = {tuple(sorted(F[f])): (F[f], FT[f], f in set(LF)) for f in isl}; w = np.clip((s_ + .035) / .03, 0, 1); return dict(vert=out, w=w, lo=lo, S=S, k=k, faces=faces, H=H, v=v, LF=LF)

def hand_maps(old):
    fh, fc = TEXTURES / f"hand_relief_{old}.png", TEXTURES / f"hand_tone_{old}.png"
    if fh.exists() and fc.exists(): return fh, fc
    Q = hand_layout(); v, H = Q["v"], Q["H"]; J = lambda b, e="head": ch.joint_pos(v, ch.rig_def()[0][b + ".L"][e]); r = np.random.default_rng(11 + old); N = 2048; o = [.0, .45, 1.][old]; ids = np.array([a for a in Q["vert"] if H[a, 0] > 0]); U = np.array([Q["vert"][a] for a in ids]); from surfaces import Surf
    nr = Surf.from_base(v, ch.BODY).N; g = (np.arange(512) + .5) / 512; X, Y = np.meshgrid(g, 1 - g); f = LinearNDInterpolator(U, np.c_[H[ids], nr[ids]]); M = f(np.stack([X, Y], -1)); bad = np.isnan(M[..., 0]); M[bad] = 0; w = (~bad).astype(np.float32); b = cv2.GaussianBlur(M, (0, 0), 4) / np.maximum(cv2.GaussianBlur(w, (0, 0), 4), 1e-3)[..., None]; M[bad] = b[bad]; M = cv2.resize(M.astype(np.float32), (N, N), interpolation=cv2.INTER_CUBIC); P, n = M[..., :3], M[..., 3:]; n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-6
    wr = J("wrist"); jt = {k: [J(f"finger{k}-{j}") for j in (1, 2, 3)] + [J(f"finger{k}-3", "tail")] for k in range(1, 6)}; un = lambda a: a / np.linalg.norm(a); A = un((jt[3][0] + jt[4][0]) / 2 - wr); L = jt[5][0] - jt[2][0]; L = un(L - A * (L @ A)); Nd = np.cross(A, L); curl = sum(((q[3] - q[0]) - un(q[1] - q[0]) * np.linalg.norm(q[3] - q[0])) @ Nd for k, q in jt.items() if k > 1); Nd = Nd if curl < 0 else -Nd
    noise = lambda sx, sy=None, a=0., s_=1: (lambda z: z / z.std())(cv2.GaussianBlur(r.normal(size=(N, N)).astype(np.float32), (0, 0), sigmaX=sx, sigmaY=sy or sx)); h = np.zeros((N, N), np.float32); red = np.zeros((N, N), np.float32); nail = red.copy(); lun = red.copy(); tipw = red.copy(); dors = np.clip((n @ Nd - .05) / .5, 0, 1); palm = np.clip((-(n @ Nd) - .05) / .5, 0, 1); best = np.full((N, N), 9.); which = np.zeros((N, N), int)
    for k, q in jt.items():
        for j in range(3): a, c = q[j], q[j + 1]; ln = np.linalg.norm(c - a); t = np.clip((P - a) @ (c - a) / ln ** 2, 0, 1.4 if j == 2 else 1); d = np.linalg.norm(P - a - t[..., None] * (c - a), axis=-1); m = d < best; best[m] = d[m]; which[m] = k * 10 + j
    wn = noise(9) * .5 + noise(26) * .5
    for k, q in jt.items():
        dk = q[1] - (q[0] + un(q[3] - q[0]) * ((q[1] - q[0]) @ un(q[3] - q[0]))); dk2 = q[2] - (q[1] + un(q[3] - q[1]) * ((q[2] - q[1]) @ un(q[3] - q[1]))); dk = un(dk + dk2 + (Nd * .012 if k > 1 else 0)); near = (which // 10 == k)
        for j, (amp, sp, wd) in {1: (.30 if k > 1 else .26, .0021, .0062), 2: (.22, .0018, .0040)}.items():
            ax = un(un(q[j] - q[j - 1]) + un(q[j + 1] - q[j])); D_ = un(dk - ax * (dk @ ax)); la = np.cross(ax, D_); rel = P - q[j]; s_ = rel @ ax; lat = rel @ la; up = np.clip((n @ D_ - .15) / .5, 0, 1); dn = np.clip((-(n @ D_) - .1) / .5, 0, 1); arc = s_ + np.sign(s_) * 9. * lat ** 2 * np.clip(np.abs(s_) / .004, 0, 1) + wn * .00035
            c = (.5 + .5 * np.cos(2 * np.pi * arc / sp + wn * .5)) ** 5 * np.exp(-(s_ / wd) ** 2) * up * near; h -= amp * (.45 + .75 * o) * c * (1 + .3 * noise(5)); red += np.exp(-(s_ / (wd * 1.3)) ** 2) * up * near * .9; h += .16 * np.exp(-(s_ / (wd * 1.6)) ** 2) * up * near * o
            for o_, dd in ((-.0008, .30), (.0011, .18)): h -= dd * np.exp(-((s_ - o_ + wn * .0002) / .00042) ** 2) * dn * near
        if k > 1: rel = P - q[0]; ax = un(q[1] - q[0]); s_ = rel @ ax; dn = palm * (np.linalg.norm(rel, axis=-1) < .030); h -= .32 * np.exp(-((s_ - .021 + wn * .0003) / .0005) ** 2) * dn * near
        ax = un(q[3] - q[2]); D_ = un(dk - ax * (dk @ ax)); la = np.cross(ax, D_); rel = P - q[2]; ln = np.linalg.norm(q[3] - q[2]); s_ = (rel @ ax) / ln; lat = (rel @ la) / (.0072 if k > 1 else .0088); up = np.clip((n @ D_ - .1) / .3, 0, 1); b0 = .50 + .16 * lat ** 2; e = np.minimum(np.minimum((s_ - b0) * ln, (1 - np.abs(lat)) * .0075), .01); nl = np.clip(e / .0004, 0, 1) * up * near * (s_ > .3); nail = np.maximum(nail, nl); h -= .26 * np.exp(-(e / .00045) ** 2) * up * near * (s_ > .3) * (s_ < 1.1); lun = np.maximum(lun, nl * np.clip((.13 - (s_ - b0) - .10 * lat ** 2) / .03, 0, 1)); tipw += near * np.clip((s_ - .3) / .6, 0, 1) * (1 - nl)
    back = dors * (which // 10 > 0); m1 = noise(5.0, 1.0) + noise(1.0, 5.0); rot = cv2.warpAffine(noise(6., .9), cv2.getRotationMatrix2D((N / 2, N / 2), 38, 1), (N, N), borderMode=cv2.BORDER_REFLECT) + cv2.warpAffine(noise(6., .9), cv2.getRotationMatrix2D((N / 2, N / 2), -34, 1), (N, N), borderMode=cv2.BORDER_REFLECT)
    h += (.010 + .016 * o) * (rot * .8 + m1 * .4) * (1 - nail)
    for k in range(2, 6):                                                                       # extensor tendons fan out of the wrist
        a, c = wr + Nd * .02 + L * (k - 3.5) * .0045, jt[k][0]; q = c - a; ln = np.linalg.norm(q); t = (P - a) @ q / ln ** 2; per = (P - a - t[..., None] * q) @ L; h += (.30 + .75 * o) * np.exp(-(per / .0023) ** 2) * np.clip((t - .12) / .25, 0, 1) * np.clip((1.06 - t) / .2, 0, 1) * dors
    veins = np.zeros((N, N), np.float32); org = wr; al, bl = (P - org) @ A, (P - org) @ L; Ln = (jt[3][0] - wr) @ A
    V_ = [[(-.03, .006), (.15, .004), (.42, .012), (.70, .009), (.98, .013)], [(.15, .004), (.38, -.006), (.66, -.004), (.98, -.011)], [(.42, .012), (.62, .024), (.95, .031)], [(.38, -.006), (.52, -.019), (.80, -.022), (1., -.020)], [(.66, -.004), (.72, .003), (.70, .009)], [(-.35, .012), (-.15, .010), (-.03, .006)], [(-.35, -.012), (-.1, -.014), (.2, -.018), (.52, -.019)]]
    for p in V_:
        p = np.array(p) * [Ln, 1]; k_ = np.linspace(0, len(p) - 1, 40); q = np.stack([np.interp(k_, range(len(p)), p[:, i]) for i in (0, 1)], 1); q += np.stack([np.sin(k_ * 5 + r.uniform(0, 6)) * .0008, np.sin(k_ * 3.7 + r.uniform(0, 6)) * .0016], 1); d = np.full((N, N), 9., np.float32)
        for a, c in zip(q[:-1], q[1:]): e = c - a; t = np.clip(((al - a[0]) * e[0] + (bl - a[1]) * e[1]) / (e @ e + 1e-12), 0, 1); d = np.minimum(d, np.hypot(al - a[0] - t * e[0], bl - a[1] - t * e[1]))
        veins = np.maximum(veins, np.exp(-(d / .0014) ** 2))
    veins *= dors; h += (.10 + .75 * o) * veins
    for p, d_ in (([(.98, .035), (.86, .016), (.84, -.004), (.95, -.020)], .45), ([(.55, .036), (.66, .012), (.74, -.012), (.80, -.030)], .42), ([(.80, -.031), (.66, -.012), (.38, -.004), (.08, -.008)], .55), ([(-.05, -.02), (-.07, 0.), (-.05, .02)], .35), ([(-.10, -.02), (-.115, 0.), (-.10, .02)], .22)):
        p = np.array(p) * [Ln, 1]; k_ = np.linspace(0, len(p) - 1, 30); from scipy.interpolate import PchipInterpolator as PI; q = np.stack([PI(range(len(p)), p[:, i])(k_) for i in (0, 1)], 1); d = np.full((N, N), 9., np.float32)
        for a, c in zip(q[:-1], q[1:]): e = c - a; t = np.clip(((al - a[0]) * e[0] + (bl - a[1]) * e[1]) / (e @ e + 1e-12), 0, 1); d = np.minimum(d, np.hypot(al - a[0] - t * e[0], bl - a[1] - t * e[1]))
        h -= d_ * np.exp(-((d + wn * .0001) / .0006) ** 2) * palm
    mot = cv2.GaussianBlur(r.normal(size=(N, N)).astype(np.float32), (0, 0), 38); mot /= mot.std(); T = np.ones((N, N, 3), np.float32); mulT = lambda m, c: T.__imul__(1 - m[..., None] * (1 - np.array(c, np.float32))); red = np.clip(red, 0, 1); mulT(red * (.55 + .2 * o), (1.0, .80, .78)); mulT(np.clip(palm * .75 + tipw * .55, 0, 1), (1.04, .84, .82)); mulT(veins * (.18 + .55 * o), (.80, .92, .97)); mulT(np.clip(mot * .5, 0, 1) * .35, (1.02, .90, .88)); mulT(np.clip(-mot * .5, 0, 1) * .25, (.95, .96, .92))
    if old == 2:
        sp = cv2.GaussianBlur(r.normal(size=(N, N)).astype(np.float32), (0, 0), 7); sp /= sp.std(); mulT(np.clip((sp - 2.35) * 2.6, 0, 1) * np.clip(dors + .1, 0, 1), (.80, .66, .55))
    nc = np.stack([1.02 + 0 * nail, .86 + 0 * nail, .85 + 0 * nail], -1); nc = nc * (1 - lun[..., None]) + np.array([1.05, 1.0, .98]) * lun[..., None]; T = T * (1 - nail[..., None]) + nc * nail[..., None]
    cv2.imwrite(str(fh), np.clip((h / RANGE + .5) * 65535, 0, 65535).astype(np.uint16)); cv2.imwrite(str(fc), (np.clip(np.concatenate([T[..., ::-1] * .5, nail[..., None]], -1), 0, 1) * 65535).astype(np.uint16)); return fh, fc

if __name__ == "__main__":
    import time, sys, concurrent.futures as cf; t = time.time(); wrap(); tone_maps()
    with cf.ProcessPoolExecutor(3) as ex: jobs = [ex.submit(relief, k) for k in ("BIANCA", "ALBERTO", "LIDIA")] + [ex.submit(hand_maps, k) for k in (0, 2)]; [j.result() for j in jobs]
    print("maps", round(time.time() - t, 1)); im = []
    for n in ("hand_relief_2", "hand_relief_0"): h = cv2.imread(str(TEXTURES / f"{n}.png"), -1).astype(np.float32); gx = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) + cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3); im.append(np.clip(cv2.resize(cv2.cvtColor(gx, cv2.COLOR_GRAY2BGR), (900, 900), interpolation=cv2.INTER_AREA) / 14 + 128, 0, 255))
    c = [cv2.resize(cv2.imread(str(TEXTURES / "hand_tone_2.png")), (900, 900))]; cv2.imwrite("/tmp/claude-0/s/996673211796/scratchpad/c.png", np.hstack(im + c))
