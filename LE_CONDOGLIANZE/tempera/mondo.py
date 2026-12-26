"""The place, as in the film: colonnade, forecourt, cypresses, and behind everybody the coffin with its mourners. Drawn with the perspective of 1450."""
from pittore import *
VX, HY, F, EYE = 985., 505., 1100., 1.6
at = lambda X, Y, Z: (VX + F * X / Z, HY - F * (Y - EYE) / Z)
FLESH = [(0., "170b05"), (.14, "43230f"), (.28, "70481f"), (.42, "94683a"), (.56, "b98549"), (.70, "d9a964"), (.84, "edc988"), (1., "faeabd")]
BLACK = [(0., "040507"), (.30, "0b0e12"), (.55, "191f24"), (.75, "323b40"), (.90, "566163"), (1., "87928c")]
LINEN = [(0., "3a3020"), (.25, "7b6b4c"), (.50, "b5a47c"), (.72, "dccda2"), (.90, "f0e5c4"), (1., "fbf4dc")]
STONE = [(0., "3a2f1f"), (.25, "6f6044"), (.50, "a3926a"), (.75, "cdbd90"), (1., "ece0b8")]
OCHRE = [(0., "1f1006"), (.30, "4d2c10"), (.60, "87571f"), (1., "c08a3c")]
WOOD = [(0., "140604"), (.30, "38130a"), (.60, "6b2c15"), (.85, "a5582c"), (1., "dc9c62")]
EDGE, DARK = hexc("3a1a0a"), hexc("120805")
def poly(T, P, soft=.5): m = np.zeros((T.h, T.w), np.uint8); cv2.fillPoly(m, [np.round(np.clip(np.asarray(P, float), -4000, 6000) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); m = m.astype(np.float32) / 255; return G(m, soft) if soft else m
def seg(T, a, b, wd, col, al): k, o, sg, wp = T.k, T.o, T.sg, T.warp; T.place(1., (0, 0)); T.line([a, b], wd, col, al, (0, 0), 2, raw=True); T.k, T.o, T.sg, T.warp = k, o, sg, wp
def place_(T, t):
    h, w = T.h, T.w; y, x = np.mgrid[0:h, 0:w].astype(np.float32); drift = turned(noise(h, w + 80, 240, 26, 1), 0., -6 * t)[:, 40:40 + w]; v = y / HY + .05 * drift + .015 * noise(h, w, 80, 6, 2) + .05 * (x / w - .5)
    T.im = ramp(v, [(0., "08100f"), (.20, "10262a"), (.40, "1f4246"), (.58, "3f665f"), (.74, "7f946f"), (.88, "bfae72"), (1.02, "e0c88a")]) * (1 + .035 * noise(h, w, 40, 2.2, 3) * sm(.3, .8, v))[..., None]
    X = np.arange(0, w + 8, 8.)
    for a, b, s_, c in ((478, 9, .4, "8f9c78"), (491, 7, 2.1, "66774f")): T.lay(hexc(c) * (.94 + .08 * noise(h, w, 30, 5, 7))[..., None], poly(T, np.vstack([np.c_[X, a + b * np.sin(X / 210 + s_) + .5 * b * np.sin(X / 83 + 2 * s_)], [[w + 8, h], [0, h]]]), .8))
    # the pavement
    d = np.clip((y - HY) / (h - HY), 0, 1); g = .74 - .20 * d + .05 * noise(h, w, 60, 9, 8) + .022 * noise(h, w, 3, 1.2, 9); T.lay(ramp(g, STONE), sm(HY - .5, HY + 1.5, y))
    for X_ in np.arange(-20, 21, 1.6): seg(T, at(X_, 0, 3.5), at(X_, 0, 60), 1.5, EDGE, .34)
    for Z in (4.4, 5.2, 6.2, 7.4, 8.8, 10.4, 12.4, 15, 18.5, 24, 34): seg(T, (0, at(0, 0, Z)[1]), (w, at(0, 0, Z)[1]), 1.5, EDGE, .30)
    # the low ochre wall and the cypresses, on the light side of nothing
    T.lay(ramp(.66 + .04 * noise(h, w, 22, 7, 12), OCHRE), poly(T, [at(-6, 0, 30), at(40, 0, 30), at(40, 1.9, 30), at(-6, 1.9, 30)])); seg(T, at(-6, 1.9, 30), at(40, 1.9, 30), 3, hexc("e6cf98"), .8)
    for X_, Z, H_ in ((5.4, 29, 8.2), (9.8, 27, 9.8), (22.5, 26, 8.8)):
        (cx, by), hh = at(X_, 0, Z), F * H_ / Z; sw = 2.2 * math.sin(t * 1.7 + X_); u = np.linspace(0, 1, 40); r = hh * .085 * np.sin(np.pi * u ** .62) ** .9; m = poly(T, np.vstack([np.c_[cx - r + sw * u ** 2, by - u * hh], np.c_[cx + r + sw * u ** 2, by - u * hh][::-1]]), .6); T.lay(ramp(np.clip((cx - x) / (hh * .17) + .42, 0, 1) + .14 * noise(h, w, 1.1, 4, 11), [(0., "0a120b"), (.6, "1f331f"), (1., "566a3c")]), m)
    # the colonnade, on the left, going away
    A_, TOP, LOW = -5.4, 5.0, 4.0; T.lay(ramp(.40 + .035 * noise(h, w, 16, 40, 13) + .02 * noise(h, w, 1.5, 5, 17), OCHRE), poly(T, [at(A_, 0, 3), at(A_, 0, 46), at(A_, TOP, 46), at(A_, TOP, 3)]))
    for Z in np.arange(44, 4, -3.0):
        a, b = Z, Z + 1.15; back = A_ - 1.0                                                   # bay's floor light and lattice, then the pillar: face towards us in light, side in half-tone
        T.lay(ramp(.50 + .04 * noise(h, w, 2, 9, 14), STONE), poly(T, [at(A_, 0, a), at(A_, 0, b), at(A_, LOW, b), at(A_, LOW, a)])); T.lay(ramp(.86 + .05 * noise(h, w, 2, 9, 15), STONE), poly(T, [at(back, 0, a), at(A_, 0, a), at(A_, LOW, a), at(back, LOW, a)])); seg(T, at(A_, 0, a), at(A_, LOW, a), 1.6, EDGE, .6); seg(T, at(A_, 0, b), at(A_, LOW, b), 1.6, EDGE, .45); seg(T, at(back, 0, a), at(back, LOW, a), 1.4, EDGE, .5)
        for Y in (.8, 1.6, 2.4, 3.2): seg(T, at(back, Y, a), at(A_, Y, a), 1.3, EDGE, .30); seg(T, at(A_, Y, a), at(A_, Y, b), 1.3, EDGE, .26)
    T.lay(ramp(.60 + .04 * noise(h, w, 14, 3, 16), STONE), poly(T, [at(A_, LOW, 3), at(A_, LOW, 46), at(A_, TOP, 46), at(A_, TOP, 3)])); T.lay(ramp(np.full((h, w), .22, np.float32), STONE), poly(T, [at(A_, TOP, 3), at(A_, TOP, 46), at(A_ + .25, TOP, 46), at(A_ + .25, TOP, 3)])); T.lay(ramp(np.full((h, w), .84, np.float32), STONE), poly(T, [at(A_ + .25, TOP, 3), at(A_ + .25, TOP, 46), at(A_ + .25, TOP + .3, 46), at(A_ + .25, TOP + .3, 3)])); seg(T, at(A_, LOW, 3), at(A_, LOW, 46), 1.8, EDGE, .6); seg(T, at(A_ + .25, TOP, 3), at(A_ + .25, TOP, 46), 1.8, EDGE, .55); seg(T, at(A_ + .25, TOP + .3, 3), at(A_ + .25, TOP + .3, 46), 1.8, EDGE, .7)
    mourners(T, t)
def shadow(T, x, y, l, wd): T.im *= 1 - .42 * poly(T, [(x - wd, y - 2), (x + wd, y + 4), (x + l + wd, y + 11), (x + l - wd, y + 3)], 1.6)[..., None]
def person(T, x, z, kind, t, tall=1.72, turn=0.):
    """A figure two hands high: the big shapes, the folds, the face by its planes."""
    (px, py), k = at(x, 0, z), F * tall / z / 1000; shadow(T, px, py, 95, 24); T.place(k, (px, py - 1000 * k)); h, w = T.h, T.w; V = T.new(.42); n = 6 * math.sin(t * 1.3 + x * 5)
    if kind in "mw": pass
    if kind == "m": B = [(-44, 146), (-120, 168), (-148, 250), (-152, 420), (-128, 540), (-98, 560), (-92, 960), (-84, 985), (-14, 985), (-4, 640), (8, 985), (80, 985), (92, 955), (100, 560), (132, 540), (152, 420), (146, 250), (118, 168), (44, 146)]
    else: B = [(-34, 150), (-96, 172), (-124, 260), (-122, 430), (-100, 540), (-112, 700), (-104, 800), (104, 800), (112, 700), (100, 540), (122, 430), (124, 260), (96, 172), (34, 150)]
    if kind != "m":
        for q in (-34, 34): T.lay(ramp(np.full((h, w), .22, np.float32), FLESH), T.mask([(q - 22, 790), (q + 22, 790), (q + 12, 980), (q - 14, 980)], False, .5)); T.lay(ramp(np.full((h, w), .2, np.float32), BLACK), T.mask([(q - 24, 960), (q + 14, 955), (q + 18, 992), (q - 30, 992)], False, .5))
    m = T.mask(B, False, .7); T.tint(V, [(-118, 180), (-140, 300), (-130, 520), (-90, 800)], .40, 1, 60, (.1, .1)); T.tint(V, [(-40, 200), (-20, 420), (-40, 780)], .26, 26, 2); T.tint(V, [(40, 190), (60, 420), (40, 800)], .20, 22, 2); T.tint(V, [(-70, 560), (-50, 700), (-60, 900)], .22, 20, 3); T.lay(ramp(np.clip(V, 0, 1), BLACK), m); T.line(B + B[:1], 8, DARK, .8, (0, 0), raw=True); hy = 520 if kind == "m" else 480
    for e in (-1, 1): T.line([(e * 98, 250), (e * 100, 380), (e * 78, 470), (e * 36, hy)], 8, DARK, .85, (.3, .05), 24); T.line([(e * 98 - 9, 250), (e * 100 - 9, 380), (e * 78 - 7, 464)], 7, hexc("4d585a"), .5, (.3, .3), 24)
    if kind == "m": T.lay(ramp(np.full((h, w), .78, np.float32), LINEN), T.mask([(-32, 140), (32, 140), (4, 300), (-4, 300)], False, .4)); T.line([(0, 160), (0, 290)], 17, DARK, .95, (0, .1), 6)
    H = [(-46, 40), (-30, 2), (8, -8), (42, 14), (50, 60), (38, 112), (10, 146), (-18, 138), (-40, 100)]; T.place(k, (px + n * k * .4, py - 1000 * k)); V = T.new(.62); T.tint(V, [(4, 20), (6, 70), (0, 130)], -.30, 1, 60, (0, 0)); T.lay(ramp(np.full((h, w), .42, np.float32), FLESH), T.mask([(-26, 110), (28, 110), (36, 176), (-32, 176)], False, .5)); T.blob(V, (-22, 82), (16, 14), .16); T.lay(ramp(np.clip(V, 0, 1), FLESH), T.mask(H, soft=.5))
    for q in (-22, 14): T.line([(q - 10, 62), (q + 10, 61)], 7, DARK, .9, (.2, .2), 5); T.line([(q - 12, 46), (q + 10, 44)], 5, EDGE, .8, (.2, .2), 5)
    T.line([(-4, 64), (-12, 88), (-2, 94)], 5, EDGE, .8, (.2, .2), 9); T.line([(-18, 112), (8, 112)], 6, hexc("6a2418"), .95, (.2, .2), 5); col = {"m": "1d140d", "w": "3a1d10", "v": "0a0b0d", "g": "8d8672"}[kind if kind != "m" or x < 0 else "g"]
    if kind == "v": hr = [(-44, 60), (-50, 10), (-20, -28), (30, -26), (62, 10), (66, 90), (56, 170), (30, 180), (46, 110), (40, 40), (4, 14), (-32, 26)]
    else: hr = [(-46, 48), (-44, 6), (-16, -22), (30, -20), (58, 12), (60, 66), (50, 92), (44, 50), (26, 22), (-10, 16), (-36, 26)]
    T.lay(np.broadcast_to(hexc(col), T.im.shape), T.mask(hr, soft=.5)); T.line(H[1:] + H[:1], 5, EDGE, .6, (.02, .02), 60)
    T.place(k, (px, py - 1000 * k)); hy = 520 if kind == "m" else 480; V = T.new(.6); T.tint(V, [(-30, hy + 14), (30, hy + 10)], -.3, 20, 4, (0, 0)); T.lay(ramp(np.clip(V, 0, 1), FLESH), T.mask([(-40, hy - 14), (0, hy - 24), (40, hy - 12), (34, hy + 26), (0, hy + 34), (-34, hy + 22)], soft=.5)); T.line([(-30, hy), (30, hy + 8)], 5, EDGE, .7, (.1, .1), 6)
def mourners(T, t):
    h, w = T.h, T.w; person(T, -1.75, 13.6, "m", t, 1.78); person(T, .1, 14.2, "w", t, 1.64); person(T, 1.62, 13.8, "m", t, 1.76)
    Z, k = 12.3, F / 12.3; cx, by = at(-.05, 0, Z); shadow(T, cx + 60, by, 130, 90); T.place(k / 100, (cx, by)); V = T.new(.38)                    # centimetres
    for q in range(-110, 111, 22): T.tint(V, [(q, -62), (q + 5, -30), (q - 3, 0)], .36 * (1 - (q + 110) / 330), 9, 2, (0, 0), 12)
    T.lay(ramp(np.clip(V, 0, 1), BLACK), T.mask([(-112, -64), (112, -64), (118, 0), (-118, 0)], False, .5)); C = [(-104, -64), (-114, -92), (-100, -108), (-84, -122), (84, -122), (100, -108), (114, -92), (104, -64)]; V = T.new(.50); T.tint(V, [(-100, -108), (100, -108)], .34, 5, 9, (0, 0), 8); T.tint(V, [(-104, -66), (104, -66)], -.3, 2, 12, (0, 0), 8); T.blob(V, (-60, -96), (60, 18), .16); V += .05 * noise(h, w, 14, 1.4, 21); T.lay(ramp(np.clip(V, 0, 1), WOOD), T.mask(C, False, .5)); T.line(C + C[:1], 1.8, DARK, .9, (0, 0), raw=True); T.line([(-100, -108), (100, -108)], 1.5, DARK, .8, (0, 0), raw=True); T.line([(-114, -92), (114, -92)], 1.1, DARK, .6, (0, 0), raw=True)
    for q in (-62, 0, 62): T.line([(q - 13, -84), (q - 9, -77), (q + 9, -77), (q + 13, -84)], 2.8, hexc("d9b154"), .95, (0, 0), 12)
    r = np.random.default_rng(3)
    for i in range(110): u = r.normal(0, .42); q = (u * 78, -124 - 20 * math.exp(-u * u * 3) * r.random()); a = r.uniform(0, 6.3); T.line([q, (q[0] + 9 * math.cos(a), q[1] - 5 * abs(math.sin(a)))], 2.6, hexc(("2c4226", "4b6338", "1a2a18")[i % 3]), .9, (.1, .5), 4)
    for i in range(80):
        u = r.normal(0, .40); q = (u * 74, -123 - 22 * math.exp(-u * u * 3) * r.random()); c = hexc("e9dfc0") if r.random() < .62 else hexc("a8241a"); X = T.new(); T.blob(X, q, (3.6, 3.0), 1., 0, 4); T.lay(c * r.uniform(.72, 1.05), np.clip(X * 1.3, 0, 1)); T.line([(q[0] - 2, q[1] + 1), (q[0], q[1] - 1), (q[0] + 2, q[1] + 1)], .8, c * .45, .8, (.1, .1), 5)
    person(T, -2.25, 12.2, "v", t, 1.52); person(T, 2.05, 12.0, "w", t, 1.66); fainted(T, t)
def fainted(T, t):
    """Fifty thousand lire, fainting included. She checks whether anybody is looking."""
    Z = 9.9; k = F / Z / 100; ox, oy = at(-.25, 0, Z); shadow(T, ox - 60, oy + 2, 150, 60); T.place(k, (ox, oy)); up = float(sm(1.9, 2.2, t) * (1 - sm(2.62, 2.85, t))); hw = lambda q: q; h, w = T.h, T.w
    for q in ([(48, -13), (82, -12), (112, -8), (126, -9)], [(46, -7), (80, -5), (108, -3), (122, -3)]): T.line(q, 7.5, hexc("a87442"), 1, (0, .2), 16); T.line([(q[-1][0] - 3, q[-1][1]), (q[-1][0] + 9, q[-1][1] - 2)], 7, DARK, 1, (.1, .4), 6)
    B = [(-42, -20), (-24, -27), (0, -24), (24, -29), (48, -26), (64, -16), (58, -3), (20, -1), (-20, -1), (-44, -4)]; V = T.new(.36); T.tint(V, [(-40, -20), (0, -23), (30, -28), (60, -18)], .40, 9, 1, (.1, .1)); T.tint(V, [(-10, -22), (4, -12), (0, -2)], .24, 6, 2); T.tint(V, [(24, -26), (34, -14), (30, -2)], .26, 6, 2); T.lay(ramp(np.clip(V, 0, 1), BLACK), T.mask(B, soft=.5)); T.line(B, 1.4, DARK, .8, (.05, .05), 60)
    a = 62 * up; c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a)); rot = lambda P: [(-42 + (x + 42) * c - (y + 10) * s_, -10 + (x + 42) * s_ + (y + 10) * c) for x, y in P]
    T.line([(-34, -14), (-52, -4), (-74, -1), (-88, -3)], 5.2, hexc("cf9c5e"), 1, (0, .2), 20); hair_ = [(-46, -20), (-58, -25), (-72, -20), (-84, -8), (-90, 0), (-70, 1), (-54, -2)]; T.lay(np.broadcast_to(hexc("4a1d10"), T.im.shape), T.mask(rot(hair_), soft=.5)); V = T.new(.70); T.blob(V, rot([(-54, -6)])[0], (8, 5), -.2); f = rot([(-46, -17), (-56, -21), (-66, -17), (-68, -10), (-60, -4), (-48, -5)]); T.lay(ramp(np.clip(V, 0, 1), FLESH), T.mask(f, soft=.4)); T.line(f + f[:1], 1.1, EDGE, .8, (.02, .02), 40)
    T.line(rot([(-62, -16), (-62, -13)]), 1.6, DARK, 1, (.1, .1), 4); T.line(rot([(-61, -9), (-61, -7)]), 1.6, DARK, 1, (.1, .1), 4); T.line(rot([(-51, -13), (-51, -9)]), 1.6, hexc("9c2418"), 1, (.1, .1), 4)
