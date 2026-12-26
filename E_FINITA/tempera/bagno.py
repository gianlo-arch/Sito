"""The bathroom of È FINITA: foam, enamel, tiles, and the two who sit in it. The brush is the one of LE CONDOGLIANZE."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "LE_CONDOGLIANZE" / "tempera"))
from scene2 import *
import gente
from numba import njit
import volti
gente.pearl = lambda T, s: None                                                    # nobody wears pearls in the bath
FOAM = [(0., "24352f"), (.22, "51655a"), (.42, "8b9a86"), (.60, "bfc4a9"), (.78, "e6e2c8"), (1., "fffaea")]
TILE = [(0., "14211e"), (.30, "2b443d"), (.55, "4d6d60"), (.75, "7f9a85"), (1., "c3cfae")]
CURLS = [(0., "040303"), (.35, "120c0a"), (.60, "2c1d17"), (.80, "5e4636"), (1., "b39a7c")]
ENAMEL = [(0., "2b2a22"), (.25, "6d6b58"), (.50, "aca98f"), (.75, "dcd7bd"), (1., "fffaea")]
@njit(cache=True, fastmath=True)
def _puffs(V, M, X, Y, R, G_):
    h, w = V.shape
    for i in range(len(X)):
        r = R[i]
        if r < .6: continue
        q = r * 1.30; x0, x1, y0, y1 = max(0, int(X[i] - q)), min(w, int(X[i] + q) + 2), max(0, int(Y[i] - q)), min(h, int(Y[i] + q) + 2)
        for y in range(y0, y1):
            for x in range(x0, x1):
                dx, dy = (x + .5 - X[i]) / r, (y + .5 - Y[i]) / r; d = math.sqrt(dx * dx + dy * dy)
                if d > 1.30: continue
                a = min(1., max(0., (1 - d) * r + .5))
                if a < 1 and dx + dy > -.2 and M[y, x] > 0: V[y, x] -= .16 * (1 - a) * (1.30 - d) / .30 * min(1., .8 + dy)      # each bubble leaves a little shade on its neighbour
                if a > 0:
                    z = math.sqrt(max(0., 1 - min(1., d * d))); l = max(0., -.50 * dx - .66 * dy + .56 * z); v = G_[i] + .50 * l + .10 * z; V[y, x] = V[y, x] * (1 - a) + v * a; M[y, x] = max(M[y, x], a)
def puffs(T, X, R, g):
    """Bubbles at X (panel or local units), painted in the order given."""
    if not len(X): return
    q = T.P(X); V, M = T.new(0.), T.new(0.); _puffs(V, M, q[:, 0], q[:, 1], np.asarray(R, float) * T.k, np.asarray(g, float)); T.im[:] = T.im * (1 - M[..., None]) + ramp(np.clip(V + .015 * T.n(1.2, 1.2, 9), 0, 1), FOAM) * M[..., None]
def clump(c, r, seed, n=46, flat_=1.):
    """A handful of foam."""
    z = np.random.default_rng(seed); a, d = z.uniform(0, 6.28, n), np.sqrt(z.random(n)) * r; X = np.stack([c[0] + d * np.cos(a), c[1] + d * np.sin(a) * flat_], 1); R = r * z.uniform(.16, .42, n) * (1.15 - .5 * d / r); g = .42 - .16 * (X[:, 1] - c[1]) / r + z.normal(0, .04, n); o = np.argsort(-d); return X[o], R[o], g[o]
def foam(T, top, base, x0, x1, t, n=900, size=(10, 46), seed=1, melt=0., rate=.02, lines=.30, snow=0.):
    """Foam under the curve top (function of x) down to base. Bubbles die one by one: melt = share already gone."""
    r = np.random.default_rng(seed); xs_ = np.linspace(x0, x1, 400); cw = np.cumsum(np.maximum(base - top(xs_), 1.)); x = np.interp(r.random(n), cw / cw[-1], xs_); u = r.random(n) ** .8; die = r.random(n); tp = top(x); y = tp + u * (base - tp); R = size[0] + (size[1] - size[0]) * r.random(n) ** 2.2 * (.35 + .65 * u); g = .30 + .10 * r.normal(0, 1, n) * .5 + .06 * (1 - u)
    lv = np.clip((die - melt - rate * t) / .03, 0, 1); o = np.argsort(y); x, y, R, g, lv, ph = x[o], y[o], R[o], g[o], lv[o], r.uniform(0, 6.28, n)
    if snow:                                                                        # a body under the bubbles, lit from the left like a range of mountains
        xs = np.linspace(x0, x1, 260); ys = top(xs) + size[0] * .9; sl = np.gradient(top(xs), xs); hx, hy = T.yx()[1], T.yx()[0]; gx = np.interp(hx[0], xs, sl)
        V = .52 - .30 * np.tanh(gx * 1.5)[None] * snow + .07 * T.n(14, 22, 7) + .05 * T.n(4, 5, 8); T.paint(V, FOAM, T.mask(list(zip(xs, ys)) + [(x1, base), (x0, base)], False, 2.)); g = g + .16 * snow - .26 * snow * np.tanh(np.interp(x, xs, sl) * 1.5)
    puffs(T, np.stack([x + 1.2 * np.sin(t * 1.1 + ph), y + 1.0 * np.sin(t * .9 + ph * 2)], 1), R * lv, g)
    for i in np.flatnonzero((R > size[0] * 1.5) & (lv > .9))[::3]: a = np.linspace(-.5, 2.1, 9); T.line(np.stack([x[i] + R[i] * np.cos(a), y[i] + R[i] * np.sin(a)], 1), 1.7, hexc("33453d"), lines, (.4, .4), raw=True)
    for i in range(0, n, 4):                                                        # the ones that shine, and pop
        p = (t * .5 + ph[i]) % 1.6
        if lv[i] > .9 and p < 1.3: b = 3 + 5 * (ph[i] % 1); c = (x[i] + 9 * math.cos(ph[i]), y[i] + 6 * math.sin(ph[i])); T.line(oval(c, b, b), 1.3, hexc("f7f3dc") if i % 8 else hexc("4a5e52"), .55, (0, 0), 14); T.line([(c[0] - b * .4, c[1] - b * .5), (c[0] - b * .1, c[1] - b * .62)], 1.8, hexc("ffffff"), .8, (0, 0), 4)
def peaks(*P, pw=1.35):
    """A skyline of foam: (x, height above base, width)."""
    return lambda x, base=0.: base - np.max([h * np.exp(-np.abs((x - c) / w) ** pw) * (1 + .07 * np.sin(x * .09 + c)) for c, h, w in P], 0)
def curls(T, s):
    """Wet curls: rings of hair, each with its own shine."""
    r = np.random.default_rng(11); H = s.get("hair", CURLS); area = [(262, -6), (286, -110), (400, -216), (560, -296), (740, -316), (930, -278), (1090, -160), (1176, 20), (1200, 230), (1176, 430), (1120, 590), (1040, 660), (930, 640), (890, 500), (846, 470), (824, 350), (780, 262), (690, 170), (590, 104), (470, 50), (350, 30)]
    m = T.mask(area, soft=1.); T.paint(.22, H, m); P_ = []; g = spline(area, 200)
    poly_ = np.array(area, np.float32)
    while len(P_) < 210:
        p = (r.uniform(320, 1200), r.uniform(-320, 660))
        if cv2.pointPolygonTest(poly_.reshape(-1, 1, 2), p, True) > 4 and all((p[0] - a) ** 2 + (p[1] - b) ** 2 > 34 ** 2 for a, b in P_): P_.append(p)
        elif r.random() < .0006: break
    E_ = [tuple(q) for q in g[4:118:4]]
    for p in E_ + P_:
        R_ = r.uniform(34, 52); a0 = r.uniform(0, 6.28); sg = 1 if r.random() < .5 else -1; c = np.array(p) + [0, 1.5 * math.sin(s["t"] * 2 + a0)]; q = oval(tuple(c), R_ * .92, R_ * .84); T.paint(.16, H, T.mask(q, soft=1.) * .92)
        for j in range(7):
            th = np.linspace(0, 4.6, 12) * sg + a0 + j * .1; rr = R_ * (.98 - .115 * j) * (1 - .07 * np.linspace(0, 1, 12)); L_ = np.stack([c[0] + rr * np.cos(th), c[1] + rr * .92 * np.sin(th)], 1); mid = L_[4:8].mean(0) - c; hi = max(0., (-.45 * mid[0] - .8 * mid[1]) / R_); T.line(L_, r.uniform(3, 5.4), ramp(np.array(.30 + .55 * hi + r.normal(0, .07)), H), .85, (.2, .5), raw=True)
def stubble(T, s):
    r = np.random.default_rng(3); m = T.mask([(212, 640), (240, 600), (330, 690), (420, 690), (560, 640), (720, 540), (850, 470), (850, 612), (834, 694), (818, 774), (786, 806), (680, 846), (510, 898), (340, 940), (262, 946), (216, 918), (200, 868), (226, 790), (300, 770), (330, 720), (250, 640)], False, 9.)
    T.lay(hexc("33251c"), m * .26)
    for i in range(900): x, y = r.uniform(205, 905), r.uniform(630, 985); a = r.normal(1.9, .35); T.line([(x, y), (x + 9 * math.cos(a), y + 9 * math.sin(a))], 2.4, hexc("1a110c"), .55, (0, .6), raw=True, clip=m)
def spalle(T, s, tex, who="A"):
    """From the neck down to where the foam begins, sitting, seen from the side."""
    g = 1. if who == "A" else .88; q = lambda x, y: (760 + (x - 760) * g, y); P_ = [q(474, 1130), q(440, 1200), q(330, 1330), q(268, 1520), q(260, 1760), q(1380, 1760), q(1372, 1500), q(1310, 1310), q(1190, 1200), q(1086, 1080), q(1000, 1010), q(700, 1090)]
    V, R = T.new(.60), T.new(); m = T.mask(P_, soft=.8); T.blob(V, q(730, 1450), (170, 170), .22); T.blob(V, q(1150, 1420), (130, 240), -.16); T.tint(V, [q(560, 1200), q(500, 1360), q(520, 1600)], -.16, 40, 14); T.tint(V, [q(960, 1230), q(1010, 1400), q(990, 1640)], -.16, 14, 40); T.tint(V, [q(486, 1170), q(640, 1206), q(800, 1180)], -.15, 9, 16, (.2, .4)); soft = np.clip((T.yx()[0] - (T.o[1] + 1060 * T.k0)) / (110 * T.k0), 0, 1); flesh(T, V, m * soft, R, tex)
    z_ = np.random.default_rng(5 if who == "A" else 6)
    for i in range(22):                                                             # wet skin: beads, and now and then one that runs
        x_, y_ = q(z_.uniform(480, 1240), 0)[0], z_.uniform(1250, 1560); run = (s["t"] * .11 + i * .37) % 2.6; y_ += 190 * max(0., run - 1.9) if i % 4 == 0 else 0; r_ = z_.uniform(7, 14); T.line([(x_ - r_ * .5, y_ + r_ * .2), (x_, y_ + r_ * .7), (x_ + r_ * .5, y_ + r_ * .2)], 3.4, BROWN, .5, (.3, .3)); T.line([(x_ - r_ * .3, y_ - r_ * .5), (x_ - r_ * .1, y_ - r_ * .1)], 5, hexc("fffbe8"), .85, (.2, .2))
    T.line([q(474, 1130), q(440, 1200), q(330, 1330), q(268, 1520), q(260, 1760)], 4.4, BROWN, .9); T.line([q(1086, 1080), q(1190, 1200), q(1310, 1310), q(1372, 1500)], 4, BROWN, .8)
def teo(T, k, o, s, mirror=True):
    profile(T, k, o, mirror, dict(s, young=True, curls=curls, brows=CURLS), "A", lambda T, s, x: spalle(T, s, x, "A")); T.place(k, o, mirror, side_warp(s)); stubble(T, s); old = T.warp; T.warp = lambda p: old(p + [-118, 10]); ear(T, s, Tex(T, 20)); T.warp = old
def nina(T, k, o, s, mirror=False):
    s = dict(s, hair=AUBURN, smile=max(.35, s["smile"])); T.place(k, o, mirror, side_warp(s)); pen = lambda a, b, w=1.: (T.line([a, b], 27 * w, hexc("7a4d10"), 1., (0, 0), 6, raw=True), T.line([a, b], 21 * w, hexc("e0a92e"), 1., (0, 0), 6, raw=True), T.line([(a[0] - 3, a[1] - 5), (b[0] - 3, b[1] - 5)], 5 * w, hexc("ffe9a0"), .8, (0, 0), 6, raw=True))
    pen((1010, 90), (1330, 610)); T.line([(1330, 610), (1346, 636)], 21, hexc("c7543c"), 1., (0, 0), 4, raw=True); profile(T, k, o, mirror, s, "B", lambda T, s, x: spalle(T, s, x, "B")); T.place(k, o, mirror, side_warp(s)); w = 6 * math.sin(s["t"] * 1.7)
    pen((968, 22), (1040, 139)); T.line([(968, 22), (950, -7)], 15, hexc("e6c48f"), 1., (0, .6), 4, raw=True); T.line([(954, 0), (948, -10)], 7, DARK, 1., (0, 0), 4, raw=True)
    for i, (x, l) in enumerate(((955, 330), (990, 390), (1020, 300), (930, 250))): y = 560 if i < 4 else 330; T.line([(x, y), (x + 14 + w * .3, y + l * .4), (x - 10 + w, y + l * .75), (x + 6 + w, y + l)], 6, ramp(np.array(.55 - .1 * (i % 2)), AUBURN), .9, (.05, .5))       # what the pencil does not hold
    r = np.random.default_rng(9)
    for i in range(34):                                                             # a soft lock in front of the ear
        u = i / 33 - .5; e = r.uniform(.72, 1.); q = spline([(668 + 60 * u, 196 + 30 * u), (748 + 46 * u, 330), (716 + 44 * u + w * .4, 470), (752 + 34 * u + w, 610), (722 + 10 * u + w * 1.4, 720)], 40)[:int(40 * e)]; T.line(q, r.uniform(2.6, 5), ramp(np.array(np.clip(.34 + .34 * math.cos(u * 5) * math.sin(i * 1.7) ** 2 + r.normal(0, .06), 0, 1)), AUBURN), .85, (.05, .5), raw=True)
def tiles(T, seed=2, s_=74., gap=4., y1=900):
    r = np.random.default_rng(seed); T.im[:] = hexc("1c2b27"); flat(T)
    for j in range(int(y1 / s_) + 1):
        for i in range(-1, int(W / s_) + 1): x, y = i * s_ + 14, j * s_ - 16; T.paint(float(np.clip(.52 + r.normal(0, .045), 0, 1)), TILE, T.mask([(x + gap, y + gap), (x + s_, y + gap), (x + s_, y + s_), (x + gap, y + s_)], False, .8), .03); T.line([(x + gap + 2, y + gap + 2), (x + s_ - 2, y + gap + 2)], 2, hexc("a9bd9c"), .5, (.1, .3), raw=True)
def frame(T, x0, y0, x1, y1, w=16):
    for a, c, v in ((0, "3a2208", 1.), (2, "8a6020", 1.), (6, "d9b050", .9), (11, "6b4514", 1.)): T.line([(x0 - w + a, y0 - w + a), (x1 + w - a, y0 - w + a), (x1 + w - a, y1 + w - a), (x0 - w + a, y1 + w - a), (x0 - w + a, y0 - w + a)], 6, hexc(c), v, (0, 0), raw=True)
def room(T, t):
    """Mirror, door, window: an altarpiece with a towel in the middle."""
    def fixed():
        tiles(T); shadow(T, [(40, 60), (620, 60), (620, 700), (40, 700)], .35, 8); y, x = T.yx(); m = T.mask([(44, 44), (600, 44), (600, 690), (44, 690)], False, .6); T.lay(ramp(np.clip(.60 + .06 * T.n(60, 40, 5) + .10 * (y / 700 - .5), 0, 1), [(0., "3a4a44"), (.5, "93a294"), (1., "dfe0c8")]), m); T.lay(hexc("2c2a26"), T.mask(oval((330, 300), 150, 190), soft=34.) * m * .34); frame(T, 44, 44, 600, 690)      # his reflection, lost in the steam
        T.paint(.50, OCHRE, T.mask([(700, -20), (1348, -20), (1348, 900), (700, 900)], False, .6), .05); [T.line([(x_, -20), (x_, 900)], 3, DARK, .6, (0, 0), raw=True) for x_ in (700, 1348, 770, 1278)]; T.paint(.7, GOLD, T.mask(oval((1314, 440), 20, 20)))
        with T.win(1448, 44, 2004, 690):
            sky(T, 0., 560, 0.); hills(T, 560); T.paint(.40, OCHRE, T.mask([(1400, 610), (2000, 600), (2000, 720), (1400, 720)], False, .6), .04)
            cypress(T, 1486, 640, 210, 0.); cypress(T, 1900, 650, 190, 0.); c = hexc("241a10"); T.place(1.); [T.line(p, w_, c, .95, (0, 0), raw=True) for p, w_ in (([(1560, 640), (1560, 100)], 7), ([(1480, 130), (1830, 130)], 6), ([(1560, 76), (1480, 130)], 3), ([(1560, 76), (1800, 130)], 3), ([(1770, 130), (1770, 168)], 2))]; [T.line([(1556, y_), (1564, y_ + 16)], 2, hexc("c9a35c"), .7, (0, 0), raw=True) for y_ in range(160, 640, 20)]
        frame(T, 1448, 44, 2004, 690)
        P_ = [(866, 96), (1182, 96), (1192, 440), (1180, 690), (1030, 682), (868, 694), (856, 430)]; shadow(T, [(p[0] + 16, p[1] + 14) for p in P_], .4, 7); stuff(T, P_, LINEN, .74, [([(960, 100), (948, 380), (962, 690)], .20, .2, 50, 44), ([(1092, 100), (1106, 380), (1090, 690)], .20, .2, 50, 44)], None, [((930, 300), (80, 220), .12, 0)], spline_=False, lit="fffbe8")
        for y_ in (500, 526): T.line([(859, y_), (1189, y_ - 4)], 10, hexc("8f2a1e"), .8, (0, 0), raw=True)
        T.paint(.6, GOLD, T.mask(oval((1024, 88), 20, 15)))
    back(T, ("room", T.view), fixed)
def rim(T, y=770):
    """The edge of the bath, as long as an altar."""
    V = T.new(.80); T.tint(V, [(-40, y + 8), (2090, y + 8)], .18, 20, 6, (0, 0)); T.tint(V, [(-40, y + 40), (2090, y + 40)], -.34, 60, 16, (0, 0)); T.tint(V, [(-40, y + 74), (2090, y + 74)], .10, 10, 10, (0, 0)); T.paint(V, ENAMEL, T.mask([(-40, y), (2090, y), (2090, 900), (-40, 900)], False, .7), .012); T.line([(-40, y), (2090, y)], 3, hexc("3b3a2c"), .8, (0, 0), raw=True); T.line([(-40, y + 42), (2090, y + 42)], 2.4, hexc("3b3a2c"), .5, (0, 0), raw=True)
