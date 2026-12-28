"""ДЕСЯТЬ / DIECI: ten seconds on the canvas, fifty seconds long. A man lying down is a fallen 1.
python dipingi.py paint I N | sheet OUT.jpg t t t ..."""
import sys, numpy as np, cv2, math
from numba import njit
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
cv2.setNumThreads(1); W, H, FPS, DUR = 1920, 804, 24, 50.0; D = Path(__file__).parent; OUT = D / "frames"
CR, RE, BK, GR, OC, DR, WH = [np.array(c[::-1], np.float32) for c in ((234, 221, 194), (204, 40, 24), (24, 20, 19), (122, 113, 101), (217, 160, 62), (120, 18, 14), (250, 244, 228))]
COUNT = [6, 12, 17.5, 22, 26, 29.5, 32.5, 35, 37, 41]; WORD = "РАЗ ДВА ТРИ ЧЕТЫРЕ ПЯТЬ ШЕСТЬ СЕМЬ ВОСЕМЬ ДЕВЯТЬ ДЕСЯТЬ".split()
_r = np.random.default_rng(7)
def _tex(a):
    n = cv2.GaussianBlur(_r.normal(0, 1, (2400, 2400)).astype(np.float32), (0, 0), sigmaX=60, sigmaY=.9) * 9 + cv2.GaussianBlur(_r.normal(0, 1, (2400, 2400)).astype(np.float32), (0, 0), sigmaX=24, sigmaY=3) * 9
    n = cv2.warpAffine(n, cv2.getRotationMatrix2D((1200, 1200), a, 1.42), (2400, 2400), borderMode=cv2.BORDER_REFLECT); return np.clip(.5 + n[200:200 + H + 300, 100:100 + W + 300] / n.std() * .2, 0, 1)
TEX = [_tex(a) for a in (0, 30, 62, 90, 118, 150)]; GRA = _r.random((H + 300, W + 300)).astype(np.float32)
@njit(cache=True, fastmath=True)
def blend(img, m, x0, y0, tex, gra, ox, oy, c0, c1, gx, gy, g0, al):
    for y in range(m.shape[0]):
        for x in range(m.shape[1]):
            a = m[y, x] * al / 255.
            if a <= 0: continue
            Y = y + y0; X = x + x0; u = X * gx + Y * gy - g0; u = min(max(u, 0.), 1.); g = gra[Y + oy, X + ox]
            u = 1. if u > .04 + .92 * g else u * .35                 # lithographic grain, not a smooth fade
            k = .80 + .36 * tex[Y + oy, X + ox]
            for c in range(3): img[y + y0, x + x0, c] = img[y + y0, x + x0, c] * (1 - a) + min(255., (c0[c] * (1 - u) + c1[c] * u) * k) * a
class Q:
    def __init__(s, f): s.img = np.empty((H, W, 3), np.float32); s.n = 0; s.b = f // 3; s.M = np.eye(3)
    def cam(s, x=W / 2, y=H / 2, z=1., rot=0.): a = math.radians(rot); c, d = z * math.cos(a), z * math.sin(a); s.M = np.array([[c, -d, W / 2 - c * x + d * y], [d, c, H / 2 - d * x - c * y], [0, 0, 1]])
    def bg(s, c, c1=None, ang=90, tex=1): s.img[:] = c; s._put(np.full((H, W), 255, np.uint8), 0, 0, c, c1, ang, tex, (0, 0, W, H), 1.)
    def _put(s, m, x0, y0, c, c1, ang, tex, bb, al):
        r = np.random.default_rng(s.n * 13 + 5); ox, oy = r.integers(0, 300, 2); a = math.radians(ang); gx, gy = math.cos(a), math.sin(a); X, Y, w, h = bb; P = [X * gx + Y * gy, (X + w) * gx + Y * gy, X * gx + (Y + h) * gy, (X + w) * gx + (Y + h) * gy]; lo, hi = min(P), max(P); L = max(hi - lo, 1)
        if c1 is None: blend(s.img, m, x0, y0, TEX[tex % 6], GRA, ox, oy, c, c, 0., 0., 1., al)
        else: blend(s.img, m, x0, y0, TEX[tex % 6], GRA, ox, oy, c, c1, gx / L, gy / L, lo / L, al)
    def P(s, pts, c, c1=None, ang=90, tex=None, al=1., rough=1.6, raw=False):
        s.n += 1; p = np.asarray(pts, float); p = p if raw else p @ s.M[:2, :2].T + s.M[:2, 2]; r = np.random.default_rng(s.n * 101 + s.b)
        if len(p) < 40 and rough:                                       # a hand holds the ruler
            q = [];
            for a, b in zip(p, np.roll(p, -1, 0)): k = int(min(12, max(1, np.hypot(*(b - a)) // 45))); q.append(a + (b - a) * (np.arange(k) / k)[:, None])
            p = np.concatenate(q)
        p = np.clip(p + r.normal(0, rough * .55, p.shape), -4000, 6000); x0, y0 = np.floor(p.min(0)).astype(int) - 2; x1, y1 = np.ceil(p.max(0)).astype(int) + 2; bb = (x0, y0, x1 - x0, y1 - y0); x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
        if x1 <= x0 or y1 <= y0: return
        m = np.zeros((y1 - y0, x1 - x0), np.uint8); cv2.fillPoly(m, [np.round((p - [x0, y0]) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); s._put(m, x0, y0, c, c1, ang, s.n if tex is None else tex, bb, al)
    def C(s, x, y, r, c, c1=None, ang=60, k=1., rot=0, **kw): a = np.linspace(0, 2 * np.pi, 64, endpoint=False); R = math.radians(rot); u, v = r * np.cos(a), r * k * np.sin(a); s.P(np.c_[x + u * math.cos(R) - v * math.sin(R), y + u * math.sin(R) + v * math.cos(R)], c, c1, ang, **kw)
    def RING(s, x, y, r, w, c, c1=None, k=1., **kw): a = np.linspace(0, 2 * np.pi, 72); s.P(np.r_[np.c_[x + r * np.cos(a), y + r * k * np.sin(a)], np.c_[x + (r - w) * np.cos(a[::-1]), y + (r - w) * k * np.sin(a[::-1])]], c, c1, **kw)
    def L(s, a, b, w0, w1, c, c1=None, **kw): a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; n = np.array([-d[1], d[0]]) / (np.hypot(*d) + 1e-6); s.P([a + n * w0 / 2, b + n * w1 / 2, b - n * w1 / 2, a - n * w0 / 2], c, c1, **kw)
    def T(s, txt, x, y, h, c, rot=0., sx=1., sh=0., c1=None, al=1.):
        m = glyph(txt); k = h / m.shape[0]; a = math.radians(rot); A = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]) @ np.array([[k * sx, k * sh], [0, k]]); A = s.M[:2, :2] @ A; o = s.M[:2, :2] @ [x, y] + s.M[:2, 2] - A @ [m.shape[1] / 2, m.shape[0] / 2]; s.n += 1; q = cv2.warpAffine(m, np.c_[A, o], (W, H), flags=cv2.INTER_AREA if k < .5 else cv2.INTER_LINEAR); s._put(q, 0, 0, c, c1, 90, s.n, (0, 0, W, H), al)
_g = {}
def glyph(t):
    if t not in _g:
        f = ImageFont.truetype("/usr/share/fonts/opentype/inter/InterDisplay-Black.otf", 620); b = f.getbbox(t); im = Image.new("L", (b[2] - b[0] + 8, b[3] - b[1] + 8)); ImageDraw.Draw(im).text((4 - b[0], 4 - b[1]), t, 255, font=f); _g[t] = np.array(im)
    return _g[t]
ease = lambda u: (lambda v: v * v * (3 - 2 * v))(min(1., max(0., u))); back = lambda u: 1 - (1 - min(1., max(0., u))) ** 4; lerp = lambda a, b, u: a + (b - a) * u
# ---- the man: angles from the vertical, clockwise. torso, head, thigh/shin near, thigh/shin far, arm/forearm near, arm/forearm far
GUARD = np.array([10, 6, 158, 192, 200, 212, -210, -322, -192, -338.]); LIE = np.array([-90, -96, 84, 92, 74, 98, 118, 96, -150, -100.]); SIT = np.array([-52, -30, 52, 158, 78, 100, -110, -170, -125, -185.]); KNEE = np.array([24, 22, 88, 182, 176, 268, -230, -200, -184, -195.]); RISE = np.array([30, 10, 130, 200, 196, 226, -195, -220, -175, -190.]); BLOW = np.array([-14, -34, 165, 186, 205, 200, 120, 80, -145, -190.]); HIT = np.array([30, 16, 140, 186, 214, 222, -268, -270, -190, -335.])
LIB = LIE + [0, 0, 0, 0, 0, 0, -246, -196, 0, 0]
HEAD = np.array([(-.40, .22), (-.33, .42), (-.05, .52), (.24, .47), (.37, .30), (.38, .13), (.55, -.10), (.42, -.14), (.45, -.21), (.39, -.25), (.43, -.31), (.36, -.36), (.38, -.50), (.18, -.56), (-.10, -.34), (-.20, -.60), (-.44, -.50)]); HAIR = np.array([(-.43, .02), (-.44, .26), (-.35, .46), (-.05, .57), (.26, .51), (.36, .34), (.12, .30), (-.08, .12), (-.14, -.04), (-.24, -.12)])
dirv = lambda a: np.array([math.sin(math.radians(a)), math.cos(math.radians(a))])
def man(q, pose, x, y, s, light=CR, dark=GR, trunk=RE, glove=RE, hair=BK, al=1., flip=1, lift=0., tilt=0.):
    a = np.asarray(pose, float); hip = np.zeros(2); sh = hip + 33 * dirv(a[0]); K = [hip + 25 * dirv(a[i]) for i in (2, 4)]; A = [K[i] + 25 * dirv(a[3 + 2 * i]) for i in (0, 1)]; E = [sh - 3 * dirv(a[0]) + 17 * dirv(a[i]) for i in (6, 8)]; G = [E[i] + 17 * dirv(a[7 + 2 * i]) for i in (0, 1)]; hd = sh + 13.5 * dirv(a[1])
    low = min(p[1] for p in (*[k - [0, 5] for k in K], *[p - [0, 5] for p in A], hip - [0, 8], hd - [0, 8], sh - [0, 8], *[g - [0, 6] for g in G])); R = math.radians(tilt)
    def F(p): p = np.atleast_2d(np.asarray(p, float)) - [0, low]; p = p @ np.array([[math.cos(R), -math.sin(R)], [math.sin(R), math.cos(R)]]); return np.c_[x + flip * p[:, 0] * s, y - lift - p[:, 1] * s]
    def limb(a_, b_, w0, w1, c, d):
        v = b_ - a_; n = np.array([-v[1], v[0]]) / np.hypot(*v); m = (a_ * .55 + b_ * .45); q.P(F([a_ + n * w0, m + n * w0 * 1.12, b_ + n * w1, b_ - v * -.04, b_ - n * w1, m - n * w0 * 1.05, a_ - n * w0]), c, al=al); q.P(F([a_, m - n * .15 * w0, b_, b_ - n * w1, m - n * w0 * 1.05, a_ - n * w0]), d, al=al)
    def leg(i, c, d):
        limb(hip, K[i], 6.4, 4.4, c, d); limb(K[i], A[i], 4.6, 2.8, c, d); t = dirv(a[3 + 2 * i]); f = np.array([-t[1], t[0]]); f = f if f[0] > -.2 else -f; q.P(F([A[i] - t * 9 - f * 3.6, A[i] - t * 9 + f * 3.4, A[i] + f * 4, A[i] + t * 1.5 + f * 11, A[i] + t * 5 + f * 11, A[i] + t * 5 - f * 4]), hair, al=al); limb(hip, hip + (K[i] - hip) * .56, 8.2, 7.6, trunk, trunk * .62)
    def arm(i, c, d):
        o = sh - 3 * dirv(a[0]); limb(o, E[i], 4.8, 3.6, c, d); limb(E[i], G[i], 3.7, 2.8, c, d); v = dirv(a[7 + 2 * i]); n = np.array([-v[1], v[0]]); g = G[i]; q.P(F([g - v * 6 + n * 3.4, g - v * 1 + n * 6.6, g + v * 6 + n * 6.2, g + v * 10 + n * 2, g + v * 9 - n * 4.6, g + v * 2 - n * 6.8, g - v * 6 - n * 3.6]), glove, al=al); q.P(F([g - v * 6 - n * 1, g + v * 3 - n * 1.2, g + v * 9 - n * 4.6, g + v * 2 - n * 6.8, g - v * 6 - n * 3.6]), glove * .55, al=al); q.L(*F([g - v * 6.6 + n * 4, g - v * 6.6 - n * 4]), 2.6 * s, 2.6 * s, WH, al=al)
    arm(1, dark, dark * .7); leg(1, dark, dark * .7); u = dirv(a[0]); n = np.array([u[1], -u[0]])
    q.P(F([hip - n * 6.4 - u * 3, hip - n * 6.8 + u * 8, sh - n * 10 - u * 6, sh - n * 6 + u * 1.5, sh + n * 5 + u * 1.5, sh + n * 10.5 - u * 7, hip + n * 7 + u * 9, hip + n * 6.4 - u * 3]), light, al=al); q.P(F([hip - n * 6.4 - u * 3, hip - n * 6.8 + u * 8, sh - n * 10 - u * 6, sh - n * 6 + u * 1.5, sh - n * 1, hip + n * 1 + u * 14]), dark, al=al); q.P(F([hip - n * 7.6 - u * 5, hip - n * 7.4 + u * 6, hip + n * 7.6 + u * 6, hip + n * 7.6 - u * 5]), trunk, al=al)
    leg(0, light, dark); h = dirv(a[1]); m = np.array([h[1], -h[0]]); Z = lambda Pp: F(hd + np.outer(Pp[:, 0] * 17, m) + np.outer(Pp[:, 1] * 17, h)); q.P(Z(HEAD), light, al=al); q.P(Z(np.array([(-.44, -.5), (-.2, -.6), (-.1, -.34), (.18, -.56), (.38, -.5), (.02, -.12), (-.3, .1)])), dark, al=al); q.P(Z(HAIR), hair, al=al); q.P(Z(np.array([(.18, .12), (.38, .13), (.36, .05), (.2, .04)])), hair, al=al); arm(0, light, dark)
def mix(*k):                                                            # keys: (time, pose), ...
    def f(t):
        if t <= k[0][0]: return k[0][1]
        for (a, p), (b, r) in zip(k, k[1:]):
            if t <= b: return lerp(p, r, ease((t - a) / (b - a)))
        return k[-1][1]
    return f
UP = [LIE, LIE, LIE, LIE, lerp(LIE, SIT, .55), SIT, KNEE, lerp(KNEE, RISE, .55), RISE, GUARD]
def rays(q, x, y, n, c, a0=0., w=.5, r=2600, al=1.):
    for i in range(n): a = a0 + 2 * np.pi * i / n; b = a + 2 * np.pi / n * w; q.P([(x, y), (x + r * math.cos(a), y + r * math.sin(a)), (x + r * math.cos(b), y + r * math.sin(b))], c, al=al)
def ropes(q, c, y0=250, dy=74, w=9, sl=0.):
    for i in range(3): q.L((-600, y0 + i * dy - sl), (W + 600, y0 + i * dy + sl), w, w, c)
def num(q, k, t, x, y, h, c, rot=-12, word=True, c2=None):
    u = back((t - COUNT[k - 1]) / .32); q.T(str(k), x, y, h * lerp(2.6, 1, u), c, rot * u + (1 - u) * 25, .92, 0, al=min(1., .3 + u))
    if word: q.T(WORD[k - 1], x + (1 - u) * 1500, y + h * .64, h * .17, c2 if c2 is not None else c, rot, 1.05)
def face(q, x, y, s, rot=0., light=CR, dark=GR, hair=BK, mouth=0., eye=1., flip=1, back_=None, bruise=0.):
    R = math.radians(rot); c, d = math.cos(R), math.sin(R)
    def Z(p): p = np.atleast_2d(np.asarray(p, float)) * [flip, -1]; return np.c_[x + s * (p[:, 0] * c - p[:, 1] * d), y + s * (p[:, 0] * d + p[:, 1] * c)]
    j = lambda p: (lambda v, a: np.c_[v[:, 0] * math.cos(a) + v[:, 1] * math.sin(a), -v[:, 0] * math.sin(a) + v[:, 1] * math.cos(a)] + [-.06, -.16])(np.atleast_2d(np.asarray(p, float)) - [-.06, -.16], mouth * .42)
    q.P(Z([(-.42, .1), (-.62, -.9), (-.5, -1.6), (.22, -1.6), (.1, -.8), (.05, -.3)]), dark, BK, 60)
    if mouth > .03: q.P(Z(np.r_[[(-.02, -.2), (.42, -.2)], j([(.40, -.27), (.05, -.42)])]), BK); q.P(Z([(.22, -.2), (.425, -.2), (.415, -.232), (.24, -.235)]), WH); t = j([(.1, -.36), (.34, -.30), (.36, -.33), (.14, -.42)]); q.P(Z(t), RE)
    q.P(Z([(-.40, .22), (-.33, .42), (-.05, .52), (.24, .47), (.37, .30), (.385, .16), (.41, .08), (.55, -.10), (.53, -.135), (.42, -.14), (.455, -.195), (.44, -.225), (.2, -.235), (-.06, -.3), (-.16, -.3), (-.42, -.1)]), light, dark, 150 if flip > 0 else 30)
    q.P(Z(j([(-.14, -.28), (.2, -.235), (.42, -.245), (.445, -.29), (.37, -.335), (.375, -.38), (.41, -.46), (.35, -.54), (.18, -.57), (-.08, -.42)])), light, dark, 120); q.P(Z(j([(.2, -.235), (.42, -.245), (.445, -.29), (.37, -.318), (.24, -.27)])), DR)
    q.P(Z([(.24, -.2), (.42, -.165), (.455, -.195), (.44, -.225), (.22, -.232)]), DR); q.P(Z([(-.1, .04), (.2, .0), (.3, -.14), (.14, -.22), (-.05, -.3), (-.16, -.28)]), dark, BK, 120, al=.75); q.P(Z([(.30, .06), (.41, .08), (.55, -.1), (.42, -.14), (.36, -.1)]), WH, light, 60); q.P(Z([(.36, -.1), (.42, -.14), (.53, -.135), (.44, -.105)]), BK)
    q.P(Z([(.10, .17), (.22, .235), (.40, .19), (.40, .14), (.22, .17), (.11, .125)]), hair); e = max(.04, eye); q.P(Z([(.16, .06), (.24, .06 + .055 * e), (.34, .06 + .045 * e), (.355, .055), (.32, .055 - .03 * e), (.23, .055 - .03 * e)]), WH if e > .1 else BK)
    if e > .15: q.C(*Z([(.30, .062)])[0], .034 * s, BK, k=min(1, .5 + e / 2)); q.C(*Z([(.31, .075)])[0], .008 * s, WH)
    if bruise: q.P(Z([(.08, -.02), (.26, .02), (.33, -.05), (.2, -.12), (.1, -.09)]), RE, DR, 80, al=.8 * bruise)
    q.P(Z(HAIR), hair, DR * .7, 20); q.P(Z([(-.2, .12), (-.1, .14), (-.06, .02), (-.1, -.12), (-.17, -.1), (-.21, .02)]), light, dark, 90); q.P(Z([(-.16, .08), (-.11, .09), (-.1, .0), (-.14, -.05)]), dark * .6)
def EYE(q, t, op, look=0., cold=False, z=1.):                               # Leone: only an eye
    a, b, ir = (CR, GR, RE) if not cold else (BK * 2.4, BK, CR); q.bg(a, b, 100, 0); q.cam(960 + 14 * math.sin(t * 1.1), 402, z, -5 if not cold else 6)
    q.P([(-200, -200), (2200, -200), (2200, 40), (1650, 150), (1240, 60), (420, 150), (-200, 230)], BK, DR, 90); q.P([(1500, 230), (2300, 100), (2300, 1000), (1780, 1000), (1620, 700)], b, BK, 40); q.P([(-200, 640), (500, 760), (1100, 740), (1500, 900), (-200, 1000)], RE if not cold else DR, DR, 90, al=.9)
    X = np.linspace(330, 1590, 40); u = (X - 330) / 1260; top = 470 - op * 270 * np.sin(np.pi * u ** .85) ** .9; bot = 470 + (20 + 120 * op) * np.sin(np.pi * u ** 1.1); q.P(np.r_[np.c_[X, top - 60], np.c_[X[::-1], bot[::-1] + 46]], b, BK, 90)
    A = np.r_[np.c_[X, top], np.c_[X[::-1], bot[::-1]]]
    if op > .04:
        q.P(A, WH, CR, 90); cx, cy = 960 + look * 230, 430; m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.round((A @ q.M[:2, :2].T + q.M[:2, 2]) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); keep = q.img.copy(); q.C(cx, cy, 205, ir, DR if not cold else GR, 70)
        for i in range(26): g = 2 * np.pi * i / 26 + t * .05; q.L((cx + 96 * math.cos(g), cy + 96 * math.sin(g)), (cx + 196 * math.cos(g), cy + 196 * math.sin(g)), 4, 13, OC if i % 2 else BK)
        q.C(cx, cy, 98 - 14 * math.sin(t * 6), BK); q.P([(cx - 120, cy - 130), (cx - 40, cy - 140), (cx - 50, cy - 62), (cx - 126, cy - 54)], WH); k = (m / 255.).astype(np.float32)[..., None]; q.img = keep * (1 - k) + q.img * k
    q.P(np.r_[np.c_[X, top - 34 * np.sin(np.pi * u) - 5], np.c_[X[::-1], top[::-1] + 6]], BK)
    for i in range(11): v = .1 + i * .08; x = 330 + 1260 * v; y = np.interp(x, X, top); q.L((x, y), (x + (v - .5) * 170, y - 74 + 40 * (1 - op)), 13, 2, BK)
def CROWD(q, t, beat, op):
    q.bg(BK, DR, 90, 2); q.cam(960, 402, 1.12, -11)
    for r in range(5):
        for c in range(11):
            x = c * 205 - 120 + (r % 2) * 100; y = 60 + r * 190 + 26 * op * (1 if (r + c) % 2 else -1); K = (CR, RE, OC, CR, GR)[(r * 3 + c * 7) % 5]; q.P([(x - 90, y + 190), (x - 60, y + 84), (x + 60, y + 84), (x + 90, y + 190)], K * .45); q.P([(x - 62, y - 46), (x - 24, y - 84), (x + 34, y - 80), (x + 64, y - 40), (x + 54, y + 52), (x + 14, y + 96), (x - 28, y + 88), (x - 58, y + 40)], K, K * .4, 20); q.P([(x - 66, y - 34), (x - 24, y - 92), (x + 36, y - 86), (x + 68, y - 34), (x + 20, y - 52)], BK if r % 2 else DR)
            q.P([(x - 40, y - 20), (x - 10, y - 14), (x - 12, y - 4), (x - 38, y - 6)], BK); q.P([(x + 12, y - 14), (x + 42, y - 20), (x + 40, y - 6), (x + 14, y - 4)], BK); q.C(x + 2, y + 44, 22, BK, k=.25 + 1.25 * op)
def SHOUT(q, k, t, t0):
    o = max(0, 1 - (t - t0) / 1.6) * (.75 + .25 * math.sin(t * 40)); q.bg(RE, DR, 0, 5); q.cam(960, 402, 1 + .05 * (t - t0), 0); u = back((t - t0) / .22); q.P([(600, 440), (600 + 1700 * u, -260), (600 + 1700 * u, 1140)], CR, OC, 0); q.P([(600, 440), (600 + 1700 * u, 700), (600 + 1700 * u, 1140)], BK); face(q, 330, 380, 760, -8 - 5 * o, CR, GR, BK, .25 + .75 * o, .6); q.T(str(k), 1420 + 25 * o * math.sin(t * 60), 395, 560 * lerp(.3, 1, u), BK, -14, .95); q.T(WORD[k - 1], 1260, 690, 84, CR, 11, 1.1)
def LEGS(q, t, k, pose, z=1., tick=0.):                                     # the duel, framed by the winner's legs
    q.bg(RE, DR, 270, 0); q.cam(960, 440, z, 3 * math.sin(t * .5)); q.C(960, 250, 215, CR, OC, 90); ropes(q, BK, 330, 66, 8); q.P([(-500, 640), (2400, 640), (2400, 1300), (-500, 1300)], CR, OC, 90)
    for i in range(7): q.P([(960 + (i - 3) * 90, 640), (960 + (i - 3) * 90 + 10, 640), (960 + (i - 3) * 420 + 40, 1300), (960 + (i - 3) * 420, 1300)], GR, al=.5)
    man(q, pose, 960, 700, 3.1, WH, GR); q.P([(720, 705), (1240, 705), (1500, 740), (640, 740)], BK, al=.35)
    for f in (-1, 1): s = 6 * tick; q.P([(960 + f * 250, -300), (960 + f * 900, -300), (960 + f * 760, 420), (960 + f * 690, 700 - s), (960 + f * 480, 700 - s), (960 + f * 430, 400)], BK, DR, 0 if f > 0 else 180); q.P([(960 + f * 470, 480), (960 + f * 700, 480), (960 + f * 730, 800), (960 + f * 330, 800), (960 + f * 340, 735), (960 + f * 470, 660)], BK * 1.9, BK, 90); [q.L((960 + f * 490, 520 + i * 42), (960 + f * 570, 540 + i * 42), 8, 8, CR) for i in range(4)]
def MOTOR(q, t, k, p):                                                        # the heart is an engine
    q.bg(CR, OC, 45, 3); q.cam(960, 402, 1.02, -8); s = abs(math.sin(math.pi * p)); q.P([(-300, 900), (900, -300), (1300, -300), (100, 900)], RE, DR, 45)
    for x, y, r, n, w, c in ((1390, 330, 250, 14, 1, BK), (1005, 590, 170, 10, -1.4, GR)):
        a = t * w * 2.2
        for i in range(n): g = a + 2 * np.pi * i / n; q.P([(x + (r - 12) * math.cos(g - .13), y + (r - 12) * math.sin(g - .13)), (x + (r + 46) * math.cos(g - .08), y + (r + 46) * math.sin(g - .08)), (x + (r + 46) * math.cos(g + .08), y + (r + 46) * math.sin(g + .08)), (x + (r - 12) * math.cos(g + .13), y + (r - 12) * math.sin(g + .13))], c)
        q.C(x, y, r, c, DR if c is BK else BK); q.C(x, y, r * .62, CR, OC); cr = (x + r * .4 * math.cos(a), y + r * .4 * math.sin(a))
        if c is BK: q.L((520, 330), cr, 60, 44, BK, GR); q.C(*cr, 40, RE)
    q.C(470, 330, 190 * (1 + .22 * s), RE, DR, 60); q.C(470, 330, 120 * (1 + .3 * s), BK); q.C(470, 330, 52 * (1 + .6 * s), WH)
def SIDE(q, t, pose, z=1., x=960, rot=0., word=None, bgc=(CR, OC), echo=None, big=None):
    q.bg(*bgc, 90, 0); q.cam(x, 430, z, rot)
    if big: q.T(big, 1420, 330, 700, RE, -10, .95, al=.95)
    ropes(q, BK, 210, 92, 10); q.P([(-900, 640), (2900, 640), (2900, 1500), (-900, 1500)], RE, DR, 90); q.L((-900, 640), (2900, 640), 16, 16, BK)
    for i, e in enumerate(echo or []): man(q, e, 960, 690, 5.4, GR, GR * .7, GR, GR, GR, al=.22 + .5 * i / len(echo))
    man(q, pose, 960, 690, 5.4, WH, GR)
stand = mix((26, LIB), (27.2, lerp(LIB, SIT, .7)), (29.5, lerp(LIB, SIT, .55)), (31, SIT), (32.5, SIT), (33.6, KNEE), (35, KNEE), (37, KNEE), (37.7, lerp(KNEE, RISE, .8)), (38.5, lerp(KNEE, RISE, .6)))
def frame(i):
    t = i / FPS; q = Q(i); p = (t * 2) % 1; hit = min([t - c for c in COUNT if t >= c] + [9]); flash = 0.
    if t < 2.0:                                                             # the blow
        q.bg(BK, DR, 0, 0); q.cam(960, 402, 1.02 + .03 * t); u = (t / 2) ** 5; x = lerp(150, 1010, u); [q.P([(-900, 300 + j * 70), (x - 250 - j * 90, 330 + j * 40), (x - 250 - j * 90, 350 + j * 40), (-900, 350 + j * 70)], RE if j % 2 else OC, al=.75) for j in range(5)]
        q.P([(x - 1500, 180), (x - 210, 300), (x - 210, 560), (x - 1500, 760)], CR * .55, BK, 90); q.P([(x - 260, 262), (x - 190, 262), (x - 190, 590), (x - 260, 590)], WH); q.P([(x - 190, 280), (x - 60, 190), (x + 130, 205), (x + 215, 330), (x + 200, 520), (x + 90, 620), (x - 80, 625), (x - 190, 570)], RE, DR, 70); q.P([(x - 60, 420), (x + 120, 400), (x + 160, 480), (x + 60, 560), (x - 90, 540)], RE * .62, DR, 90); face(q, 1560, 420, 760, 0, CR, GR, BK, .12, 1 if (t % 1.3) > .12 else .05, -1)
    elif t < 3:                                                             # the face becomes motion
        u = back((t - 2) / .9); q.bg(RE if t > 2.12 else WH, DR if t > 2.12 else WH, 0, 1); q.cam(960, 402, 1.1 - .06 * u, 0); rays(q, 1080, 440, 15, CR, .1 + .2 * u, .38, al=.9); [face(q, 1330 + 170 * v, 420 - 40 * v, 700, 44 * v, CR if j == 3 else (GR, OC, CR)[j], GR if j == 3 else BK, BK, .9, .04 if j < 3 else .5, -1, bruise=1) for j, v in enumerate((u * .15, u * .45, u * .75, u))]; w = 1 - u
        q.P([(-400, 200), (900 - 300 * u, 250), (1010 - 300 * u, 430), (900 - 300 * u, 610), (-400, 680)], RE * .8, BK, 90); [q.C(1000 - 700 * a * u, 500 - (300 * b - 260 * u) * u, 9 + 5 * a, WH) for a, b in ((.3, 1.6), (.7, 1.1), (1.1, 2.), (-.2, 2.2), (-.5, 1.5), (.9, .4))]
    elif t < 6:                                                             # the 1 falls
        q.bg(BK, DR, 90, 0); q.cam(960, 420, 1.0, 0); q.RING(1290, 330, 330, 110, RE, DR); q.P([(-300, 690), (2300, 690), (2300, 1200), (-300, 1200)], CR, OC, 90); u = lambda s: min(1., max(0., (s - 3.2) / 2.8)) ** 2.6
        for j in range(8, -1, -1): v = u(t - j * .11); k = 1 if j == 0 else 0; man(q, lerp(BLOW, LIE, min(1, v * 1.05)), 1000 - 160 * v, 712, 5.3, WH if k else (OC, RE, GR)[j % 3], GR if k else (OC, RE, GR)[j % 3] * .6, RE, RE if k else GR, al=1 if k else .42 * min(1, v * 5), lift=0)
    elif t < 9:                                                             # 1: the world is horizontal
        u = t - 6; k = math.exp(-u * 5); q.bg(RE, DR, 270, 0); q.cam(960 + 30 * k * math.sin(t * 70), 420 + 26 * k * math.cos(t * 83), 1.05 + .035 * u, 0); num(q, 1, t, 1370, 300, 560, CR, 0, False); q.T('РАЗ', 850 + 1500 * (1 - back((t - 6) / .32)), 330, 150, CR, 0, 1.1); q.P([(-300, 640), (2300, 640), (2300, 1200), (-300, 1200)], CR, OC, 90); q.L((-300, 640), (2300, 640), 14, 14, BK); q.P([(-100, 752), (1500, 752), (1500, 768), (-100, 768)], BK, al=.3); man(q, LIE + [0, 2 * math.sin(t * 3)] + [0] * 8 if False else LIE, 760, 762, 8.2, WH, GR); q.P([(-300, 0), (620 - 60 * u, -200), (190, 640), (-300, 640)], BK, DR, 0)
    elif t < 12: u = t - 9; EYE(q, t, .9 * ease(u / 2.4 - .1) * (1 - .8 * math.exp(-((u - 1.9) / .07) ** 2)) + .02, .5 * math.sin(u * 1.4) - .2, z=1.0 + .06 * u)
    elif t < 15.5: LEGS(q, t, 2, LIE, 1.0 + .02 * (t - 12), p < .2); num(q, 2, t, 960, 235, 330, BK, 0, False)
    elif t < 17.5: u = t - 15.5; EYE(q, t, .42 + .06 * math.sin(t * 5), .25, True, 1.05 + .08 * u)
    elif t < 20: SHOUT(q, 3, t, 17.5)
    elif t < 22: CROWD(q, t, p, max(0, 1 - p * 1.6))
    elif t < 24.5: MOTOR(q, t, 4, (t * 1.0) % 1 if t > 22 else 0); num(q, 4, t, 1640, 610, 230, BK, -8, True)
    elif t < 26: u = t - 24.5; q.bg(CR, OC, 90, 0); q.cam(960, 430, 1.2 + .1 * u, -14); q.P([(-600, 560), (2600, 560), (2600, 1600), (-600, 1600)], RE, DR, 90); h = 60 * ease(u / .5) * (1 - .5 * ease((u - .9) / .4)); q.P([(1900, -200 - h), (2300, 100 - h), (1160, 640 - h), (1010, 500 - h)], CR, GR, 60); q.L((1080, 430 - h), (1240, 640 - h), 70, 70, WH); y = 560 - h; q.P([(640, y - 60), (760, y - 180), (960, y - 190), (1130, y - 90), (1190, y + 60), (1090, y + 130), (820, 660), (650, 640)], BK, DR, 40); q.P([(700, y - 40), (840, y - 90), (930, y - 20), (820, y + 50), (690, y + 40)], RE, DR, 60); q.P([(560, 668), (1240, 668), (1500, 720), (480, 720)], BK, al=.45)
    elif t < 29.5: ps = stand(t); SIDE(q, t, ps, 1.25 + .03 * (t - 26), 900, -4 * (t - 26) / 3.5, big="5", echo=[stand(t - .5), stand(t - .25)]); (t < 26.6) and q.T("ПЯТЬ", 560 + 900 * (1 - back((t - 26) / .3)), 215, 130, BK, -4, 1.1)
    elif t < 32.5:
        u = t - 29.5; j = int(u / .5)
        if j % 2 == 0: EYE(q, t, .95, .0, False, 1.0 + .16 * j)
        else: EYE(q, t, .5, .0, True, 1.0 + .16 * j)
        if u < .9: num(q, 6, t, 420, 400, 620, WH if j % 2 else BK, -10, False)
    elif t < 35:
        ps = stand(t); SIDE(q, t, ps, 1.12, 960, 5 * math.sin(t), bgc=(OC, RE), echo=[stand(t - .6), stand(t - .4), stand(t - .2)], big="7")
    elif t < 37:                                                            # 8: montage of attractions
        j = int((t - 35) / .25); [lambda: SHOUT(q, 8, t, 35), lambda: CROWD(q, t, 0, 1), lambda: EYE(q, t, 1., 0, False, 1.35), lambda: LEGS(q, t, 8, KNEE, 1.1), lambda: MOTOR(q, t, 8, t * 4), lambda: EYE(q, t, .55, 0, True, 1.4), lambda: CROWD(q, t, 0, .3 + .7 * (int(t * 16) % 2)), lambda: SIDE(q, t, KNEE, 1.5, 960, -8, bgc=(CR, RE), big="8")][j]()
    elif t < 38.5: ps = stand(t); SIDE(q, t, ps, 1.05 + .12 * (t - 37), 960, -7 + 12 * (t - 37), bgc=(RE, BK), echo=[stand(t - .3), stand(t - .15)]); num(q, 9, t, 1470, 290, 470, CR, -10, True)
    elif t < 41:                                                            # silence: a line that wants to be vertical
        u = (t - 38.5) / 2.5; q.bg(BK, BK * 1.6, 90, 0); a = lerp(62, 6, ease(u * 1.08 - .04) ** 1.5) + 2.2 * math.sin(t * 19) * (1 - u); r = math.radians(a); d = np.array([math.sin(-r), -math.cos(r)]); b = np.array([700., 690.]); q.L((380, 696), (1500, 696), 6, 6, RE); q.L(b, b + d * 560, 74, 74, WH, CR); q.P([b + d * 470 + [d[1] * 37, -d[0] * 37], b + d * 560 + [d[1] * 37, -d[0] * 37], b + d * 470 + [d[1] * 110, -d[0] * 110], b + d * 400 + [d[1] * 110, -d[0] * 110]], WH)
    elif t < 46:                                                            # 10: he is the 1, the gong is the 0
        u = t - 41; k = math.exp(-u * 4); q.bg(RE, DR, 270, 0); q.cam(960 + 24 * k * math.sin(t * 80), 402 + 20 * k * math.cos(t * 71), 1.16 - .16 * back(u / 1.2), 0); rays(q, 1240, 350, 16, CR, t * .12, .42, al=.88); q.P([(-300, 716), (2300, 716), (2300, 1300), (-300, 1300)], BK, DR, 90); q.RING(1240, 368, 318, 122, BK, DR, 1.04); q.RING(1240, 368, 330, 14, WH, None, 1.04)
        g = lerp(GUARD, HIT + [-46, -20, 0, 0, 0, 0, 80, -40, 10, 0], ease((t - 45.2) / .6)); b = 1.6 * math.sin(t * 2 * np.pi); man(q, g + [b, b, 0, 0, 0, 0, b * 2, b * 2, b, b], 690, 724, 6.1, WH, GR); (u < 1.4) and q.T("ДЕСЯТЬ", 960 + 1500 * (1 - back(u / .3)), 764, 70, CR, 0, 1.25)
    elif t < 48.6:                                                          # and rings it
        u = t - 46; k = math.exp(-u * 2.6); q.bg(WH if u < .09 else CR, OC, 90, 0); q.cam(960 + 40 * k * math.sin(t * 90), 402 + 24 * k * math.cos(t * 77), 1.0 + .05 * back(u)); x = 1240 + 46 * k * math.sin(t * 60)
        for j in range(9): r = (u * 900 - j * 150); (r > 60) and q.RING(1240, 368, r + 330, 30, RE if j % 2 else BK, None, 1., al=max(0, 1 - r / 1900))
        q.P([(-300, 716), (2300, 716), (2300, 1300), (-300, 1300)], BK, DR, 90); q.RING(x, 368, 318, 122, RE, DR, 1.04 + .1 * k * math.sin(t * 60)); man(q, lerp(HIT, GUARD, ease((u - .8) / .9)), 690, 724, 6.1, WH, GR)
    else: u = t - 48.6; q.bg(BK, BK * 1.5, 90, 0); q.T("ДЕСЯТЬ", 960, 370, 150, CR, 0, 1.2, al=min(1, u * 9)); q.L((560, 500), (560 + 800 * back(u / .5), 500), 12, 12, RE); q.T("DIECI", 960, 570, 50, RE, 0, 1.5, al=min(1, u * 5))
    I = q.img
    if 6 <= t < 41 and hit < .085 and not 38.4 < t: g_ = np.clip((I.mean(2, keepdims=True) - 40) / 150, 0, 1); I = (1 - g_) * CR + g_ * BK       # a frame or two of negative on each count, in black and paper only
    f = np.random.default_rng(i); dx, dy = f.integers(-1, 2, 2); ox, oy = f.integers(0, 280, 2); I = np.roll(I, (dy, dx), (0, 1)); I[..., 2] = np.roll(I[..., 2], 2, 1)
    Y, X = np.ogrid[:H, :W]; v = 1 - .34 * (((X - W / 2) / W * 2) ** 2 * .6 + ((Y - H / 2) / H * 2) ** 2 * .5) ** 1.4; I = I * v[..., None].astype(np.float32) * (1 + .02 * f.normal()) + (GRA[oy:oy + H, ox:ox + W, None] - .5) * 17
    return np.clip(I, 0, 255).astype(np.uint8)
if __name__ == "__main__":
    if sys.argv[1] == "paint":
        I, N = map(int, sys.argv[2:4]); OUT.mkdir(exist_ok=True)
        for i in range(I, int(DUR * FPS), N):
            p = OUT / f"{i:04d}.jpg"
            if not p.exists(): cv2.imwrite(str(p), frame(i), [1, 95])
    else:
        T = [cv2.resize(frame(int(float(a) * FPS)), (640, 268), interpolation=cv2.INTER_AREA) for a in sys.argv[3:]]; T += [T[0] * 0] * (-len(T) % 3); cv2.imwrite(sys.argv[2], np.vstack([np.hstack(T[i:i + 3]) for i in range(0, len(T), 3)]), [1, 88])
