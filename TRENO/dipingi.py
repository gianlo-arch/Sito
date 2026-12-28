"""L'ARRIVO DI UN TRENO. Fifty seconds, the length of a Lumiere film; one fixed frame, three trains, one colour. python dipingi.py reel I N | sheet OUT t..."""
import sys, subprocess; A0 = sys.argv[1:]; sys.argv = ["x", ""]
from pathlib import Path
R0 = Path(__file__).resolve().parent.parent
src = (R0 / "DESYAT/dipingi.py").read_text().split("if __name__")[0].replace("W, H, FPS, DUR = 1920, 804, 24, 50.0", "W, H, FPS, DUR = 960, 720, 24, 50.0").replace("cache=True, ", "").replace("u = 1. if u > .04 + .92 * g else u * .35", "u = min(max(u + (g - .5) * .10, 0.), 1.)").replace("-4000, 6000", "-30000, 30000"); exec(src)
s_ = (R0 / "DIECI/dipingi.py").read_text(); exec(s_[s_.index("@njit(fastmath=True)\ndef strokes"):s_.index("FNT = ")])
g_ = lambda v: np.array([v, v, v], np.float32); RED, RDK = np.array([20, 24, 205], np.float32), np.array([8, 6, 84], np.float32); FAR = 226.
hz = lambda v, z: g_(lerp(v, FAR, 1 - math.exp(-max(z, 0) / 46)))
def sp(p, n=6): p = np.asarray(p, float); a, b, c, d = np.roll(p, 1, 0), p, np.roll(p, -1, 0), np.roll(p, -2, 0); u = (np.arange(n) / n)[None, :, None]; a, b, c, d = [x[:, None] for x in (a, b, c, d)]; return (.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3)).reshape(-1, 2)
class Cam:
    def __init__(s, p=(1.6, 1.75, -3.2), yaw=-12, pitch=-2, roll=0, f=770): s.p = np.array(p, float); a, b = math.radians(yaw), math.radians(pitch); s.R = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]]) @ np.array([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]]); s.f = f; s.r = math.radians(roll)
    def __call__(s, P):
        C = (np.asarray(P, float) - s.p) @ s.R.T; o = []
        for a, b in zip(C, np.roll(C, -1, 0)):
            if a[2] > .25: o.append(a)
            if (a[2] > .25) != (b[2] > .25): o.append(a + (b - a) * (.25 - a[2]) / (b[2] - a[2]))
        if len(o) < 3: return None
        o = np.array(o); x, y = s.f * o[:, 0] / o[:, 2], -s.f * o[:, 1] / o[:, 2]; c, d = math.cos(s.r), math.sin(s.r); return np.c_[W / 2 + x * c - y * d, H / 2 + x * d + y * c]
    def pt(s, P): C = s.R @ (np.asarray(P, float) - s.p); z = max(C[2], .05); x, y = s.f * C[0] / z, -s.f * C[1] / z; c, d = math.cos(s.r), math.sin(s.r); return W / 2 + x * c - y * d, H / 2 + x * d + y * c, s.f / z, C[2]
def F(q, C, P, c, c1=None, ang=90, **k): p = C(P); p is not None and q.P(p, c, c1, ang, **k)
_yy, _xx = np.mgrid[-1:1:128j, -1:1:128j].astype(np.float32); PUFF = [np.clip((1 - np.sqrt(_xx ** 2 + _yy ** 2)) * 1.7 + (cv2.GaussianBlur(_r.normal(0, 1, (128, 128)).astype(np.float32), (0, 0), 9) * 9), 0, 1) * np.clip((1 - np.sqrt(_xx ** 2 + _yy ** 2)) * 3, 0, 1) for _ in range(5)]
def steam(q, L):                                                            # x, y, radius, alpha, tone
    h, w = H // 4, W // 4; A = np.zeros((h, w), np.float32); C = np.zeros((h, w), np.float32)
    for i, (x, y, r, a, v) in enumerate(L):
        n = int(2 * r / 4)
        if n < 2 or n > 900 or a <= .01: continue
        x0, y0 = int(x / 4 - n / 2), int(y / 4 - n / 2); X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + n, w), min(y0 + n, h)
        if X1 <= X0 or Y1 <= Y0: continue
        m = cv2.resize(PUFF[i % 5], (n, n))[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0] * a; A[Y0:Y1, X0:X1] = A[Y0:Y1, X0:X1] * (1 - m) + m; C[Y0:Y1, X0:X1] = C[Y0:Y1, X0:X1] * (1 - m) + m * v
    q.img = q.img * (1 - cv2.resize(A, (W, H)))[..., None] + cv2.resize(C, (W, H))[..., None]
def plume(q, C, t, zl, n=26, life=3.2, y=3.5, a=.85, v=205):
    L = []
    for k in range(n): u = (t * n / life + k) % n / n; id_ = math.floor((t * n / life + k) / n) * n + k; r = np.random.default_rng(int(id_) + 999); g = u * life; X, Y, s, z = C.pt((-3.1 + r.normal(0, .3) + .25 * g, y + 1.5 * g ** .8, zl(t - g) + r.normal(0, .5))); z > .4 and L.append((z, (X, Y, (.45 + 1.25 * g) * s, a * (1 - u) ** .8, v + 26 * r.random() - 40 * (1 - u))))
    steam(q, [b for _, b in sorted(L, key=lambda e: -e[0])])
def scarf(q, P, w, k=1., c=RED):                                             # a ribbon along a line
    P = np.asarray(P, float); n = len(P); s = np.linspace(0, n - 1, 8 * n); P = np.c_[[np.interp(s, np.arange(n), P[:, i]) for i in (0, 1)]].T; P = np.c_[[np.convolve(np.pad(P[:, i], 4, "edge"), np.ones(9) / 9, "valid") for i in (0, 1)]].T; d = np.gradient(P, axis=0); N_ = np.c_[-d[:, 1], d[:, 0]] / (np.hypot(*d.T)[:, None] + 1e-6); W_ = w * (1 + .18 * np.sin(s * 2.1))[:, None] / 2; q.P(np.r_[P + N_ * W_, (P - N_ * W_)[::-1]], c, None, rough=0); q.P(np.r_[P - N_ * W_ * .1, (P - N_ * W_)[::-1]], lerp(c, RDK, .6), None, rough=0); q.P(np.r_[P + N_ * W_ * .55, (P + N_ * W_ * .4)[::-1]], lerp(c, RDK, .45), None, rough=0)
def figure(q, C, kind, x, z, t, ph=0., walk=0., red=False, wave=0., al=1., h=1., dark=30, flip=1):
    X, Y, s, zz = C.pt((x, 0, z)); s *= h
    if zz < .5: return
    o = lambda P, d=0.: np.asarray([(X + flip * a * s + d * s, Y - b * s + d * s) for a, b in P]); c, m, l = hz(dark, zz), hz(dark + 34, zz), hz(214, zz); w = math.sin(t * 7 + ph) * walk; old = kind == "vecchia"
    def B(P, k=c, rim=True): p = sp(o(P)); rim and q.P(p - [.018 * s, .016 * s], l, rough=0, al=al); q.P(p, k, k * .72, 0, rough=0, al=al)
    q.P(sp([(X - .34 * s, Y), (X, Y - .05 * s), (X + .5 * s, Y + .02 * s), (X + .1 * s, Y + .06 * s)]), g_(20), al=.35 * al, rough=0)
    if kind in ("soldato", "figlio"):
        for sg in (-1, 1): k = w * sg; q.L(o([(.1 * sg, .9)])[0], o([(.11 * sg + .14 * k, .05 + .08 * max(0, k))])[0], .19 * s, .13 * s, c, al=al, rough=0); B([(.03 * sg + .11 * sg + .14 * k - .08, .0), (.11 * sg + .14 * k, .12), (.11 * sg + .14 * k + .1, .0)], c, False)
        B([(-.10, 1.53), (-.24, 1.46), (-.30, 1.15), (-.25, .98), (-.32, .50), (0, .47), (.32, .50), (.25, .98), (.30, 1.15), (.24, 1.46), (.10, 1.53)]); [B([(.21 * sg, 1.44), (.29 * sg, 1.40), (.35 * sg, 1.12), (.33 * sg - .1 * w, .84), (.26 * sg - .1 * w, .84), (.25 * sg, 1.12)], m if sg < 0 else c, False) for sg in (-1, 1)]; q.P(o([(-.26, 1.0), (.26, 1.0), (.26, .95), (-.26, .95)]), m, al=al); B([(-.17, 1.40), (.17, 1.40), (.18, 1.08), (-.18, 1.08)], m); B([(-.24, 1.44), (0, 1.52), (.24, 1.44), (0, 1.36)], hz(dark + 60, zz))
        B([(-.05, 1.50), (-.10, 1.66), (-.06, 1.78), (.06, 1.78), (.10, 1.66), (.05, 1.50)], hz(120, zz)); B([(-.12, 1.72), (-.11, 1.86), (0, 1.89), (.11, 1.86), (.12, 1.72), (0, 1.70)])
    elif kind == "bimbo": [q.L(o([(.05 * g, .5)])[0], o([(.05 * g, .02)])[0], .1 * s, .07 * s, c, al=al, rough=0) for g in (-1, 1)]; B([(-.06, .92), (-.15, .86), (-.21, .42), (.21, .42), (.15, .86), (.06, .92)]); B([(-.09, 1.02), (-.05, 1.13), (.05, 1.13), (.09, 1.02), (.04, .92), (-.04, .92)], hz(120, zz)); B([(-.12, 1.06), (-.08, 1.17), (.08, 1.17), (.12, 1.06), (0, 1.04)]); B([(.13, .84), (.20, .80), (.32, .92), (.27, .96)], c, False)
    else:
        e = .16 if old else 0; b = lambda P: [(a - e * (y / 1.4) ** 2, y * (1 - .10 * old)) for a, y in P]; B(b([(-.09, 1.36), (-.20, 1.29), (-.22, 1.05), (-.15, .93), (-.23, .60), (-.36, .02), (0, -.02), (.36, .02), (.23, .60), (.15, .93), (.22, 1.05), (.20, 1.29), (.09, 1.36)])); B(b([(-.23, 1.26), (0, 1.36), (.23, 1.26), (.20, 1.02), (.02, .72), (-.20, 1.02)]), hz(dark + 52, zz)); B(b([(-.11, 1.40), (-.12, 1.52), (-.07, 1.63), (.05, 1.64), (.12, 1.53), (.11, 1.40), (.02, 1.26)]), hz(dark + 78 if not old else dark + 20, zz))
        if wave: k = .07 * math.sin(t * 9 + ph); B([(.15, 1.27), (.22, 1.26), (.33, 1.48), (.36 + k, 1.76), (.30 + k, 1.77), (.27, 1.50)], m); q.P(o([(.30 + k, 1.74), (.38 + k, 1.76), (.44 + 2 * k, 1.92), (.33 + 2 * k, 1.90)]), hz(238, zz), al=al)
    if red: y = 1.55 if kind in ("soldato", "figlio") else .93; L = .62 if kind != "bimbo" else .86; q.P(sp(o([(-.13, y - .04), (0, y - .08), (.13, y - .04), (.12, y + .06), (0, y + .04), (-.12, y + .06)])), RED, RDK, 90, rough=0); scarf(q, o([(.05 + .05 * j * wave + .012 * math.sin(t * 5 - j), y - j * L / 6 * (1 - .35 * wave) + .03 * wave * math.sin(t * 8 - j)) for j in range(7)]), .13 * s)
def sky(q, v0, v1): q.bg(g_(v0), g_(v1), 90, 0)
def station(q, C, t, v=(128, 240), clock=0.):
    sky(q, *v); F(q, C, [(-400, -1, 400), (400, -1, 400), (400, -1, .3), (-400, -1, .3)], g_(190), g_(96), 90); F(q, C, [(-300, 0, 300), (-190, 16, 300), (-120, 9, 300), (-60, 20, 300), (10, 4, 300), (10, -1, 300), (-300, -1, 300)], hz(120, 80)); F(q, C, [(-5.2, -1, 200), (-1.5, -1, 200), (-1.5, -1, -4), (-5.2, -1, -4)], g_(150), g_(52), 90)
    for x in (-4.0, -2.45): F(q, C, [(x, -.93, 180), (x + .09, -.93, 180), (x + .09, -.93, -3), (x, -.93, -3)], g_(236))
    for i in range(12, -1, -1): z = 4 + i * 9; F(q, C, [(-8, -1, z), (-7.85, -1, z), (-7.85, 6.4, z), (-8, 6.4, z)], hz(56, z)); F(q, C, [(-8.7, 5.7, z), (-7.1, 5.7, z), (-7.1, 5.85, z), (-8.7, 5.85, z)], hz(56, z))
    F(q, C, [(-1.5, 0, 160), (40, 0, 160), (40, 0, -4), (-1.5, 0, -4)], g_(222), g_(118), 90); F(q, C, [(-1.5, 0, 160), (-1.5, 0, -4), (-1.5, -1, -4), (-1.5, -1, 160)], g_(70)); F(q, C, [(-1.5, .005, 160), (-1.15, .005, 160), (-1.15, .005, -4), (-1.5, .005, -4)], g_(236), g_(205))
    F(q, C, [(6, 0, 70), (6, 5.4, 70), (6, 5.4, -2), (6, 0, -2)], g_(176), g_(84), 0); [F(q, C, [(5.97, .1 if i % 2 else 1, z), (5.97, 3, z), (5.97, 3, z + 1.7), (5.97, .1 if i % 2 else 1, z + 1.7)], hz(40, z)) for i, z in enumerate(np.arange(2, 60, 4.))]; F(q, C, [(2.5, 4.5, 60), (6.2, 4.9, 60), (6.2, 4.9, -2), (2.5, 4.5, -2)], g_(120), g_(38), 0); F(q, C, [(2.5, 4.5, 60), (2.5, 4.95, 60), (2.5, 4.95, -2), (2.5, 4.5, -2)], g_(150), g_(58), 0)
    for z in np.arange(50, 4, -6.): F(q, C, [(2.62, 0, z), (2.8, 0, z), (2.8, 4.6, z), (2.62, 4.6, z)], hz(48, z))
def train(q, C, t, zn, lead, red=None, heads=True):                       # lead: the engine is the near end
    n = 6; L = 11.; z0 = zn + (9 if lead else 0)
    for i in range(n - 1, -1, -1):
        a, b = z0 + i * L + .5, z0 + (i + 1) * L
        if b < C.p[2]: continue
        d = a - C.p[2]; F(q, C, [(-1.72, -.35, a), (-1.72, 2.85, a), (-1.72, 2.85, b), (-1.72, -.35, b)], hz(74, d), hz(74, d + L), 0); F(q, C, [(-1.71, .95, a), (-1.71, 1.05, a), (-1.71, 1.05, b), (-1.71, .95, b)], hz(150, d)); F(q, C, [(-1.72, 2.85, a), (-1.95, 3.15, a), (-1.95, 3.15, b), (-1.72, 2.85, b)], hz(130, d)); F(q, C, [(-4.4, -.35, a), (-4.4, 2.85, a), (-3.9, 3.2, a), (-2.2, 3.2, a), (-1.72, 2.85, a), (-1.72, -.35, a)], hz(44, d), hz(24, d), 90)
        for j in range(6):
            z = a + .7 + j * 1.65; F(q, C, [(-1.70, 1.25, z), (-1.70, 2.35, z), (-1.70, 2.35, z + 1.1), (-1.70, 1.25, z + 1.1)], hz(22, z), hz(60, z), 90); X, Y, s, zz = C.pt((-1.62, 1.62, z + .55))
            if heads and zz > .6: k = math.sin(i * 7 + j * 3); q.P(sp([(X - .10 * s, Y), (X - .07 * s, Y - .2 * s), (X + .07 * s, Y - .2 * s), (X + .1 * s, Y)]), hz(150, zz), rough=0); q.P(sp([(X - .12 * s, Y - .12 * s), (X, Y - .27 * s), (X + .12 * s, Y - .12 * s)]), hz(28, zz), rough=0); w = .1 * math.sin(t * 8 + i * 5 + j * 2); k > -.2 and q.L((X + .08 * s, Y), (X + (.38 + w) * s, Y - .42 * s), .1 * s, .07 * s, hz(60, zz), rough=0)
    if red is not None:
        X, Y, s, zz = C.pt((-1.5, 1.7, zn + red)); zz > .5 and (scarf(q, [(X + .15 * s + .16 * s * j, Y - .30 * s + .05 * s * j + .09 * s * math.sin(t * 13 - j * 1.1)) for j in range(7)], max(3.2, .26 * s)), q.C(X + .1 * s, Y - .3 * s, max(2.2, .11 * s), RED))
    if lead:
        z = zn; F(q, C, [(-4.3, -.3, z + 6), (-4.3, 3.1, z + 6), (-1.8, 3.1, z + 6), (-1.8, -.3, z + 6)], g_(34)); F(q, C, [(-1.8, -.3, z + 6), (-1.8, 3.1, z + 6), (-1.8, 3.1, z + 9), (-1.8, -.3, z + 9)], g_(52)); a = np.linspace(0, 2 * np.pi, 26, endpoint=False); ci = lambda r, zz, y=1.45: [(-3.05 + r * math.cos(k), y + r * math.sin(k), zz) for k in a]; p = [C(ci(.95, z + 6)), C(ci(.95, z))]
        if p[0] is not None and p[1] is not None: q.P(cv2.convexHull(np.r_[p[0], p[1]].astype(np.float32))[:, 0], g_(120), g_(18), 60, rough=0)
        F(q, C, [(-1.95, -.2, z), (-1.95, .55, z), (-1.95, .55, z + 6), (-1.95, -.2, z + 6)], g_(40)); F(q, C, ci(.99, z), g_(26)); F(q, C, ci(.86, z - .05), g_(74), g_(22), 60); F(q, C, ci(.12, z - .1), g_(210)); F(q, C, [(-3.3, 2.3, z + .8), (-3.42, 3.5, z + .8), (-2.68, 3.5, z + .8), (-2.8, 2.3, z + .8)], g_(26)); F(q, C, [(-4.4, -.1, z - .1), (-4.4, .38, z - .1), (-1.7, .38, z - .1), (-1.7, -.1, z - .1)], g_(60), g_(26)); [F(q, C, [(x + .24 * math.cos(k), .14 + .24 * math.sin(k), z - .5) for k in a], g_(150), g_(40)) for x in (-3.95, -2.15)]; X, Y, s, zz = C.pt((-3.05, 2.62, z)); q.C(X, Y, .19 * s, g_(255)); r = (60 + .9 * s); G = np.exp(-((XX - X) ** 2 + (YY - Y) ** 2) / (r * r))[..., None] * .8; q.img = q.img * (1 - G) + 255 * G
YY, XX = np.mgrid[:H, :W].astype(np.float32); LUM = Cam(); FT = lambda n: ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf", n)
# ---- the two faces: the lovers of another film, in another war
_c = {}
def testa(who, k, o, s):
    key = (who, k, o, tuple(sorted((a, round(float(b), 2)) for a, b in s.items())))
    if key not in _c:
        import os; sys.path.insert(0, str(R0 / "E_FINITA/tempera")); import bagno as B, quadri as Q_; from gente import S; r = []
        for v in (0., 1.): T = Q_.tela_alta(1., W, H, (1., 0., 0.)); T.im[:] = v; (B.teo if who == "T" else B.nina)(T, k, o, S(**s)); r.append(T.im.copy())
        a = np.clip(1 - (r[1] - r[0]).mean(2), 0, 1); _c[key] = (np.clip(r[0].mean(2) / np.maximum(a, .05), 0, 1) * 255, a)
    return _c[key]
def volto(q, who, k, o, s, x=0, y=0, gain=1., dark=0., mir=False):           # painted in greys, with cap or headscarf
    v, a = testa(who, k, o, s); sg = -1 if who == "T" else 1; L = lambda P: np.array([(o[0] + sg * k * p[0] + x, o[1] + k * p[1] + y) for p in P]); M = np.float32([[1, 0, x], [0, 1, y]]); v, a = cv2.warpAffine(v, M, (W, H)), cv2.warpAffine(a, M, (W, H)); v = np.clip((v - 26) * 1.16 * gain, 0, 255) * (1 - dark); a = a[..., None]; q.img = q.img * (1 - a) + v[..., None] * a; c, d = g_(46 * (1 - dark * .6)), g_(16)
    if who == "T": q.P(sp(L([(236, 250), (300, -40), (640, -120), (1010, -10), (1120, 300), (1010, 320), (640, 215)])), g_(84), d, 0 if sg > 0 else 180, rough=0); q.P(sp(L([(330, 205), (120, 262), (80, 300), (250, 300), (420, 262)])), d, rough=0); q.P(sp(L([(300, 1090), (470, 1010), (900, 1000), (1160, 960), (1420, 1300), (1520, 1900), (150, 1900), (220, 1300)])), g_(78), d, 90, rough=0)
    else: q.P(sp(L([(268, 190), (380, -120), (700, -270), (1110, -90), (1300, 380), (1240, 820), (1330, 1160), (1000, 1290), (600, 1130), (470, 965), (640, 905), (735, 700), (690, 440), (560, 215), (400, 140)])), g_(150), g_(34), 20, rough=0); [q.L(*L([a_, b_]), 5 * k * 4, 2 * k * 4, g_(40), al=.6) for a_, b_ in (((640, 60), (1010, 560)), ((800, 20), (1120, 480)), ((740, 760), (1080, 900)))]; q.P(sp(L([(330, 1200), (560, 1080), (1000, 1210), (1350, 1120), (1600, 1500), (1700, 2000), (100, 2000), (180, 1500)])), g_(62), d, 90, rough=0)
def heads(q, t, u):
    sky(q, 170, 246); steam(q, [(100 + 130 * j + 20 * math.sin(t + j), 200 + 160 * ((j * 7) % 3), 210, .8, 236 - 20 * (j % 2)) for j in range(7)]); n = int(u * 6) / 6; e = 12 * (1 - ease(u / 1.6)); volto(q, "T", .50, (560, 130), dict(t=0., b=.25 + .5 * ease((n - .8) / .6), sad=.6), -40 - e, 0); volto(q, "N", .47, (425, 165), dict(t=0., b=.3 + .6 * ease((n - .5) / .6), sad=.7, cry=.6), 45 + e, 0); w = 5 * math.sin(t * 3)
    scarf(q, [(40, 640), (190, 585), (330, 590 + w), (470, 640), (620, 615 - w), (760, 610), (930, 680)], 92); scarf(q, [(330, 600), (352, 660 + w), (338, 760)], 74)
def wheel(q, t, w, z=1., v=60):
    sky(q, 200, 120); q.cam(480, 360, z, -9); q.P([(-300, 640), (1300, 640), (1300, 900), (-300, 900)], g_(70), g_(20)); q.L((-300, 636), (1300, 636), 20, 20, g_(235)); a = t * w
    for x in (190, 800):
        q.RING(x, 380, 252, 44, g_(v), g_(16), ang=70); q.RING(x, 380, 256, 9, g_(230)); [q.L((x, 380), (x + 214 * math.cos(a + i * np.pi / 7), 380 + 214 * math.sin(a + i * np.pi / 7)), 26, 15, g_(48), g_(22)) for i in range(14)]; q.C(x, 380, 62, g_(110), g_(20)); g = [a + 2.2 + .12 * i for i in range(12)]; q.P([(x + 210 * math.cos(k), 380 + 210 * math.sin(k)) for k in g], g_(24))
    c, d = 118 * math.cos(a), 118 * math.sin(a); q.L((190 + c, 380 + d), (800 + c, 380 + d), 50, 50, g_(236), g_(110)); q.L((800 + c, 380 + d), (1500, 330), 40, 34, g_(190), g_(80)); [q.C(x + c, 380 + d, 34, g_(60), g_(14)) for x in (190, 800)]; q.cam(480, 360); steam(q, [((t * 260 * (1 + j % 3) + j * 210) % 1300 - 160, 560 - (j % 4) * 60, 120 + 30 * (j % 3), .55, 232) for j in range(9)])
def clock(q, t, sp_=1.):
    sky(q, 60, 24); q.cam(480, 360, 1.04, 6); q.C(480, 360, 318, g_(24)); q.C(480, 360, 292, g_(244), g_(170), 60); [q.L((480 + 268 * math.cos(k), 360 + 268 * math.sin(k)), (480 + (214 if i % 3 == 0 else 238) * math.cos(k), 360 + (214 if i % 3 == 0 else 238) * math.sin(k)), 18 if i % 3 == 0 else 8, 12 if i % 3 == 0 else 8, g_(22)) for i, k in enumerate(np.arange(12) * np.pi / 6)]; a = t * sp_; [q.L((480 - 40 * math.cos(k), 360 - 40 * math.sin(k)), (480 + l * math.cos(k), 360 + l * math.sin(k)), w, 7, g_(18)) for k, l, w in ((a, 236, 20), (a / 12 + 1, 150, 28))]; q.C(480, 360, 20, g_(18)); q.cam(480, 360)
def faces(q, t, m):                                                          # one face, multiplied
    sky(q, 40, 150)
    for r in range(3):
        for c in range(3): k = .235 + .07 * r; volto(q, "N", k, (300, 200), dict(t=0., m=.85 * (m if (r + c) % 2 else 1 - m), b=.02, sad=.4), -330 + c * (250 + 50 * r) + 90 * (r % 2) - 40 * r, -200 + r * 170 + 10 * math.sin(t * 9 + r * 2 + c), .74 + .13 * r, .34 - .16 * r)
def eye(q, t, blink=0., red=0., look=0.):
    key = ("E", round(blink, 1), int(look))
    if key not in _c:
        sys.path.insert(0, str(R0 / "E_FINITA/tempera")); import quadri as Q_; T = Q_.tela_alta(H / 858, 2048, 858, (1., 0., 0.)); Q_.occhio(T, .5, "B", lambda c, ro, rp: (T.place(1.), T.lay(Q_.hexc("080808"), T.mask(Q_.oval(c, rp, rp), soft=5.))), 1.35, blink, look); x = (T.im.shape[1] - W) // 2; _c[key] = np.clip(T.im[:H, x:x + W].mean(2) * 1.12 - .04, 0, 1) * 255
    q.img[:] = _c[key][..., None]; x, y = 480 + look * .84, 440 * H / 858
    if red: scarf(q, [(x - 14, y - 60 * red), (x + 10, y - 20 * red), (x - 8, y + 30 * red), (x + 12, y + 80 * red)], 34 * red)
def trio(q, t, his=True, red=False, kid=True, wave=0., old=False):
    figure(q, LUM, "vecchia" if old else "donna", 2.05, 1.2, t, 0, wave=wave, dark=22); (kid and not old) and figure(q, LUM, "bimbo", 1.62, 1.15, t, dark=26, red=red)
MOB = [(k, x, z, i) for i, (k, x, z) in enumerate((("donna", -.7, 7), ("soldato", -.35, 7.1), ("soldato", .9, 9), ("donna", 1.2, 9.1), ("donna", -.6, 12), ("soldato", -.25, 12), ("soldato", 1.4, 14), ("donna", 1.7, 14.2), ("soldato", -.5, 17), ("donna", -.1, 17.2), ("donna", 1., 20), ("soldato", 1.35, 20), ("soldato", -.4, 25), ("donna", .3, 27), ("soldato", 1.2, 30), ("donna", 2., 33)))]
def mob(q, t, keep=1., wave=0., walk=0.): [figure(q, LUM, k, x + (0 if not walk else -.25 * walk * math.sin(t + i)), z, t, i * 1.7, walk, wave=wave if k == "donna" else 0, dark=40) for k, x, z, i in sorted(MOB, key=lambda e: -e[2]) if (i // 2 * 5) % 8 < keep * 8]
def year(q, s, u, n):
    a = min(1, u / .15, (n - u) / .2)
    if a > 0: im = Image.new("L", (W, 120)); d = ImageDraw.Draw(im); f = FT(84); d.text((64, 8), s, 255, font=f); m = np.array(im, np.float32) / 255 * a; I = q.img[585:705]; I *= (1 - .7 * cv2.GaussianBlur(m, (0, 0), 7))[..., None]; I += (250 - I) * m[..., None]
def weather(q, t, k):
    r = np.random.default_rng(int(t * 12))
    if k == "pioggia": q.img *= .62; [q.L((x, y), (x - 12, y + 70), 2.4, 1, g_(225), al=.55) for x, y in r.uniform((0, -60), (W + 40, H), (110, 2))]
    if k == "neve": r = np.random.default_rng(2); [q.C((x + 30 * math.sin(t * 1.3 + y)) % W, (y + t * (70 + 60 * (i % 3))) % H, 2.2 + 1.6 * (i % 3), g_(255)) for i, (x, y) in enumerate(r.uniform((0, 0), (W, H), (130, 2)))]
    if k == "nebbia": q.img = q.img * .45 + 222 * .55; steam(q, [((j * 190 + t * 40) % 1250 - 140, 300 + 90 * (j % 4), 200, .55, 228) for j in range(9)])
OUTZ = lambda u: 1.2 * max(0, u) ** 2.25 + 1.                                   # how a train goes away
def leave(q, t, u, old=False):
    station(q, LUM, t); zl = lambda s: 64 + OUTZ(u - (t - s)); train(q, LUM, t, OUTZ(u) - 1.2, False, 6.2); plume(q, LUM, t, lambda s: OUTZ(u - (t - s)) + 34, 26, 3., 3.3, .75, 150); X, Y, s, z = LUM.pt((-1.4, 1.42, OUTZ(u) + 5.)); (u > 2.4) and q.C(X, Y, max(3.6, .16 * s) * (1 - ease((u - (4.3 if old else 4.6)) / .45)), RED)
    if not old: mob(q, t, 1, wave=1)
    trio(q, t, wave=0 if old else 1, old=old)
def guide(f):
    t = f / FPS; q = Q(f); q.M = np.eye(3)
    if t < 4.8:                                                             # 1915
        station(q, LUM, t); train(q, LUM, t, -.4, False); mob(q, t, 1, walk=.7); steam(q, [(60 + 90 * j + 30 * math.sin(t + j), 560 - 30 * (j % 3) - 14 * ((t * 2 + j) % 4), 90, .5, 238) for j in range(5)]); figure(q, LUM, "soldato", lerp(1.05, 1.22, ease(t / 2)), 1.25, t, 0, .35 * (1 - ease(t / 1.4)), red=t > 2.2, dark=28); trio(q, t); year(q, "1915", t - .3, 2.2)
        if 1.4 < t: X, Y, s, _ = LUM.pt((1.6, 1.40, 1.2)); q.L((X + 40, Y + 6), (X + lerp(20, -42, ease((t - 1.4) / .8)), Y - 14), 20, 14, g_(26), rough=0)
    elif t < 7.2: heads(q, t, t - 4.8)
    elif t < 8: wheel(q, t, 1.2 + 3 * (t - 7.2))
    elif t < 8.8: clock(q, t, 5)
    elif t < 9.6: wheel(q, t, 9, 1.15)
    elif t < 14.4: leave(q, t, t - 9.6)
    elif t < 20.8:                                                          # she waits, the frame does not move
        u = t - 14.4; k = [i for i, a in enumerate((0, 1.6, 2.4, 3.2, 4., 4.4, 4.8, 5.2, 5.6, 6.)) if u >= a][-1]
        if k in (2, 9): clock(q, t, 9 + k)
        elif k == 5: wheel(q, t, 13, 1.2)
        elif k == 7: eye(q, t, .15, 0, 60)
        else: station(q, LUM, t, (90, 200) if k in (0, 6) else (150, 246)); (k in (0, 4)) and (train(q, LUM, t, 40 - 46 * u if k == 0 else 3 - 30 * (u - 4), True), plume(q, LUM, t, lambda s: 40 - 46 * (u - t + s) if k == 0 else 3., 16, 2.)); trio(q, t); weather(q, t, {0: "pioggia", 1: "neve", 4: "nebbia", 6: "pioggia", 8: "neve"}.get(k, "")); k < 4 and year(q, "1916" if k == 0 else "1917", u - (0 if k == 0 else 1.6 if k == 1 else 3.2), 1.5 if k == 0 else .75)
    elif t < 23.2: u = t - 20.8; C = Cam((-1.15, .15, -2.2), -9, 8, -7, 700); z = lambda s: 60 * (1 - min(1, max(0, (s - 20.8) / 2.35))) ** 1.25 - .6; station(q, C, t); train(q, C, t, z(t), True); plume(q, C, t, z, 26, 2.2, 3.5, .9, 170); year(q, "1918", u, 1.5)
    elif t < 24: faces(q, t, .5 + .5 * math.sin(t * 16))
    elif t < 24.8: wheel(q, t, 6 * (1 - (t - 24)), 1.25)
    elif t < 25.6: faces(q, t, .5 + .5 * math.sin(t * 20 + 2))
    elif t < 30.4:                                                          # everybody comes back, one by one they go home
        u = t - 25.6; j = int(max(0, u - 1.6) / .8); keep = (1, .75, .5, .25, .0)[min(4, j + (u > 1.6))]; station(q, LUM, t); train(q, LUM, t, 2.2, True, heads=u < 1.6); mob(q, t, keep, wave=1 if u < 1.6 else 0, walk=.3); steam(q, [(40 + 80 * j_ + 30 * math.sin(t + j_), 520 - 22 * ((t * 2 + j_) % 5), 100, .5, 236) for j_ in range(5)]); trio(q, t)
        if u < 1.6: r = np.random.default_rng(6); [q.C(x + 60 * vx * u, 330 - (560 * v * u - 420 * u * u), 9, g_(28), k=.5, rot=300 * u * vx) for x, vx, v in zip(r.uniform(330, 900, 16), r.uniform(-1, 1, 16), r.uniform(.5, 1.1, 16))]
    elif t < 31.2: eye(q, t, 0. if t < 31.05 else .5, 0, int(110 * math.sin((t - 30.4) * 9) / 20) * 20)
    elif t < 35.2:                                                          # a red thing in the steam
        u = t - 31.2; z = lerp(26, 2.6, ease(u / 2.5)); station(q, LUM, t); train(q, LUM, t, 2.2, True, heads=False); a = 1 - .85 * ease((u - 1.7) / .9); q.img = q.img * (1 - .72 * a) + 232 * .72 * a; steam(q, [((j * 170 + t * 30) % 1200 - 120, 260 + 100 * (j % 4), 210, .62 * a, 236) for j in range(12)]); figure(q, LUM, "soldato", -.1 + .1 * u, z, t, 0, .5 * (1 - ease((u - 2.1) / .4)), dark=lerp(150, 34, ease((u - .9) / 1.4))); X, Y, s, zz = LUM.pt((-.1 + .1 * u, .92, z)); X -= .36 * s; scarf(q, [(X + .05 * s * math.sin(t * 3 - j * .6) * (j / 6), Y + .115 * s * j) for j in range(7)], max(6, .17 * s)); q.C(X, Y, .065 * s, g_(30)); (u > 2) and trio(q, t)
    elif t < 36.4:                                                          # not at his neck: in another man's hand
        u = t - 35.2; sky(q, 214, 250); steam(q, [(120 * j + 20 * math.sin(t + j), 200 + 130 * (j % 4), 190, .6, 240 - 18 * (j % 2)) for j in range(9)]); w = 14 * math.sin(t * 2.4); scarf(q, [(470, 250), (478 + .2 * w, 350), (462 + .5 * w, 470), (486 + .8 * w, 600), (470 + w, 780)], 118); scarf(q, [(450, 250), (420 + .3 * w, 360), (408 + .8 * w, 520), (426 + w, 640)], 88); q.P(sp([(560, -60), (980, -60), (720, 190), (560, 262), (470, 200)]), g_(92), g_(22), 120, rough=0); q.P(sp([(392, 214), (420, 160), (520, 140), (590, 190), (588, 270), (530, 316), (420, 312), (384, 268)]), g_(64), g_(14), 80, rough=0); [q.L((404 + 6 * i, 206 + i * 26), (500, 200 + i * 30), 3.5, 2, g_(120), al=.7) for i in range(4)]
    elif t < 38.4: u = t - 36.4; n = int(u * 6) / 6; sky(q, 236, 200); steam(q, [(40 + 150 * j, 260 + 120 * (j % 3), 220, .5, 246) for j in range(4)]); volto(q, "N", .74, (190, -10), dict(t=0., b=.1 + .85 * ease((n - .7) / .8), sad=1., cry=1., m=.12 + .3 * math.exp(-((n - .5) / .3) ** 2)), 0, 14 * ease(u / 2), 1.05)
    elif t < 41.6:                                                          # a scarf too long for him; and then not any more
        o = t >= 40; station(q, LUM, t); o and train(q, LUM, t, -.4, False); X_ = 1.62; o and mob(q, t, .6, walk=.4); figure(q, LUM, "figlio" if o else "bimbo", X_ - .12 * o, 1.15, t, red=True, dark=26); o and figure(q, LUM, "vecchia", 2.05, 1.2, t, dark=22); weather(q, t, "neve" if not o else ""); o and year(q, "1940", t - 40, 1.6)
    elif t < 42: wheel(q, t, 7, 1.1)
    elif t < 42.4: faces(q, t, .5 + .5 * math.sin(t * 20))
    elif t < 42.8: eye(q, t, .3, 1., 0)
    elif t < 43.2: wheel(q, t, 14, 1.3)
    elif t < 48: leave(q, t, t - 43.2, True)
    else:
        q.bg(g_(14), g_(22), 90, 0); im = Image.new("L", (W, H)); d = ImageDraw.Draw(im); f_ = FT(46); s = "L'ARRIVO DI UN TRENO"; d.text(((W - d.textlength(s, font=f_)) / 2, 330), s, 255, font=f_); q.img += np.array(im, np.float32)[..., None] * .9 * ease((t - 48.3) / .4)
    q.img = np.clip(q.img, 0, 255).astype(np.float32); return q.img
_e = np.maximum(np.abs(XX - W / 2) - W / 2 + 34, 0) ** 2 + np.maximum(np.abs(YY - H / 2) - H / 2 + 34, 0) ** 2; GATE = np.clip((28 - np.sqrt(_e)) / 3, 0, 1)[..., None]; VIG = (1 - .50 * (((XX / W - .5) * 2) ** 2 * .5 + ((YY / H - .5) * 2) ** 2 * .5) ** 1.3)[..., None]
def film(P, i):                                                             # nitrate: silver, flicker, scratches; the red is put on by hand
    r = np.random.default_rng(i); I = P.astype(np.float32); m = np.clip((I[..., 2] - np.maximum(I[..., 0], I[..., 1]) - 26) / 40, 0, 1)[..., None]; L = I.mean(2, keepdims=True); S = cv2.resize(L[..., 0], (W // 6, H // 6), interpolation=cv2.INTER_AREA); L = L + cv2.resize(cv2.GaussianBlur(np.maximum(S - 190, 0), (0, 0), 6), (W, H))[..., None] * .5; L = 255 * np.clip((L - 16) / 226, 0, 1.05) ** 1.12; B = L * np.array([.90, .985, 1.03], np.float32) + np.array([6, 7, 9], np.float32); I = B * (1 - m) + np.clip(I * 1.12, 0, 255) * m
    I *= 1 + .035 * math.sin(i * 1.9) + .028 * r.normal(); dx, dy = 1.1 * math.sin(i * .8) + r.normal(0, .5), 1.3 * math.sin(i * .57) + r.normal(0, .7); I = cv2.warpAffine(I, np.float32([[1.012, 0, dx - 6], [0, 1.012, dy - 4]]), (W, H)); I = I * VIG + (r.normal(0, 1, (H, W)).astype(np.float32) * 9)[..., None]
    for _ in range(r.poisson(2.2)): x, y = r.integers(0, W), r.integers(0, H); cv2.ellipse(I, (int(x), int(y)), (int(r.integers(1, 5)), int(r.integers(1, 3))), float(r.integers(0, 180)), 0, 360, (235, 240, 242) if r.random() < .6 else (10, 10, 10), -1, cv2.LINE_AA)
    for k in range(2):
        if ((i // 30) + k) % 3: x = (i // 30 * 197 + k * 411) % W + 1.5 * math.sin(i); cv2.line(I, (int(x), 0), (int(x + 2), H), (214, 222, 226) if k else (40, 40, 40), 1, cv2.LINE_AA)
    return np.clip(I * GATE * min(1, max(0, (50 - i / FPS) / .5)), 0, 255).astype(np.uint8)
if __name__ == "__main__":
    if A0[0] == "reel":
        I, N = int(A0[1]), int(A0[2]); a, b = [int(round(600 * k / N)) * 2 for k in (I, I + 1)]; p = subprocess.Popen(f"ffmpeg -y -loglevel error -f rawvideo -pix_fmt bgr24 -s {W}x{H} -r 24 -i - -vf scale=1440:1080:flags=lanczos -c:v libx264 -preset veryfast -crf 21 -maxrate 11M -bufsize 16M -pix_fmt yuv420p r{I:02d}.mp4".split(), stdin=subprocess.PIPE)
        for f in range(a, b, 2): P = oil(guide(f), f); [p.stdin.write(film(P, f + j).tobytes()) for j in (0, 1)]
        p.stdin.close(); p.wait()
    else: T = [cv2.resize(film(oil(guide(int(float(a) * 12) * 2), int(float(a) * 12) * 2), int(float(a) * 24)), (480, 360), interpolation=cv2.INTER_AREA) for a in A0[2:]]; T += [T[0] * 0] * (-len(T) % 4); cv2.imwrite(A0[1], np.vstack([np.hstack(T[i:i + 4]) for i in range(0, len(T), 4)]), [1, 85])
