"""The place, as in the film: portico, travertine wall, forecourt, cypresses, coffin. Drawn with the perspective of 1450."""
from mani import *
CORTE = (985., 505., 1100., 1.6)                                                      # vanishing point, horizon, distance of the eye, height of the eye
def at(cam, X, Y, Z): return (cam[0] + cam[2] * X / Z, cam[1] - cam[2] * (Y - cam[3]) / Z)
def flat(T): T.place(1.)
def poly(T, P_, soft=.5): g = T.get(); flat(T); m = T.mask(P_, False, soft); T.place(*g[:3], g[3]); return m
def seg(T, a, b, wd, col=EDGE, al=.5): g = T.get(); flat(T); T.line([a, b], wd, col, al, (0, 0), 2, raw=True); T.place(*g[:3], g[3])
def sky(T, t, hy=505., drift=6., dark=0.):
    y, x = T.yx(); d = turned(T.n(240, 26, 1), 0., -drift * t * T.z); v = y / hy + .05 * d + .015 * T.n(80, 6, 2) + .05 * (x / W - .5) - dark
    T.im[:] = ramp(np.clip(v, 0, 1.02), [(0., "08100f"), (.20, "10262a"), (.40, "1f4246"), (.58, "3f665f"), (.74, "7f946f"), (.88, "bfae72"), (1.02, "e0c88a")]) * (1 + .035 * T.n(40, 2.2, 3) * sm(.3, .8, v))[..., None]
def hills(T, hy=505.):
    X = np.arange(-400, W + 408, 8.)
    for a, b, s_, c in ((-27, 9, .4, "8f9c78"), (-14, 7, 2.1, "66774f")): T.lay(hexc(c) * (.94 + .08 * T.n(30, 5, 7))[..., None], poly(T, np.vstack([np.c_[X, hy + a + b * np.sin(X / 210 + s_) + .5 * b * np.sin(X / 83 + 2 * s_)], [[W + 408, hy + 60], [-400, hy + 60]]]), .8))
def paving(T, cam=CORTE, base=.74, step=1.6, rows=(4.4, 5.2, 6.2, 7.4, 8.8, 10.4, 12.4, 15, 18.5, 24, 34), far=60, dx=0.):
    hy = cam[1]; y, x = T.yx(); d = np.clip((y - hy) / (H - hy + 1), 0, 1); T.paint(base - .20 * d + .05 * T.n(60, 9, 8) + .022 * T.n(3, 1.2, 9), STONE, sm(hy - .5, hy + 1.5, y))
    for X_ in np.arange(-20, 21, step): seg(T, at(cam, X_ + dx, 0, rows[0] * .5), at(cam, X_ + dx, 0, far), 1.5, EDGE, .34)
    for Z in rows: q = at(cam, 0, 0, Z)[1]; seg(T, (-300, q), (W + 300, q), 1.5, EDGE, .30)
def cypress(T, cx, by, hh, t, seed=0.):
    y, x = T.yx(); sw = hh * .012 * math.sin(t * 1.7 + cx * .01 + seed); u = np.linspace(0, 1, 40); r = hh * .085 * np.sin(np.pi * u ** .62) ** .9; m = poly(T, np.vstack([np.c_[cx - r + sw * u ** 2, by - u * hh], np.c_[cx + r + sw * u ** 2, by - u * hh][::-1]]), .6); T.paint(np.clip((cx - x) / (hh * .17) + .42, 0, 1) + .14 * T.n(1.1, 4, 11), [(0., "0a120b"), (.6, "1f331f"), (1., "566a3c")], m)
def low_wall(T, cam=CORTE, x0=-6, x1=40, Z=30, h=1.9): T.paint(.66 + .04 * T.n(22, 7, 12), OCHRE, poly(T, [at(cam, x0, 0, Z), at(cam, x1, 0, Z), at(cam, x1, h, Z), at(cam, x0, h, Z)])); seg(T, at(cam, x0, h, Z), at(cam, x1, h, Z), 3, hexc("e6cf98"), .8)
def colonnade(T, cam=CORTE, A_=-5.4):
    """On the left, going away."""
    TOP, LOW = 5.0, 4.0; P = lambda *q: at(cam, *q); T.paint(.40 + .035 * T.n(16, 40, 13) + .02 * T.n(1.5, 5, 17), OCHRE, poly(T, [P(A_, 0, 3), P(A_, 0, 46), P(A_, TOP, 46), P(A_, TOP, 3)]))
    for Z in np.arange(44, 4, -3.0):
        a, b = Z, Z + 1.15; back = A_ - 1.0; T.paint(.50 + .04 * T.n(2, 9, 14), STONE, poly(T, [P(A_, 0, a), P(A_, 0, b), P(A_, LOW, b), P(A_, LOW, a)])); T.paint(.86 + .05 * T.n(2, 9, 15), STONE, poly(T, [P(back, 0, a), P(A_, 0, a), P(A_, LOW, a), P(back, LOW, a)])); seg(T, P(A_, 0, a), P(A_, LOW, a), 1.6, EDGE, .6); seg(T, P(A_, 0, b), P(A_, LOW, b), 1.6, EDGE, .45); seg(T, P(back, 0, a), P(back, LOW, a), 1.4, EDGE, .5)
        for Y in (.8, 1.6, 2.4, 3.2): seg(T, P(back, Y, a), P(A_, Y, a), 1.3, EDGE, .30); seg(T, P(A_, Y, a), P(A_, Y, b), 1.3, EDGE, .26)
    T.paint(.60 + .04 * T.n(14, 3, 16), STONE, poly(T, [P(A_, LOW, 3), P(A_, LOW, 46), P(A_, TOP, 46), P(A_, TOP, 3)])); B_ = A_ + .25; T.paint(.22, STONE, poly(T, [P(A_, TOP, 3), P(A_, TOP, 46), P(B_, TOP, 46), P(B_, TOP, 3)])); T.paint(.84, STONE, poly(T, [P(B_, TOP, 3), P(B_, TOP, 46), P(B_, TOP + .3, 46), P(B_, TOP + .3, 3)])); seg(T, P(A_, LOW, 3), P(A_, LOW, 46), 1.8, EDGE, .6); seg(T, P(B_, TOP, 3), P(B_, TOP, 46), 1.8, EDGE, .55); seg(T, P(B_, TOP + .3, 3), P(B_, TOP + .3, 46), 1.8, EDGE, .7)
def court(T, t, cam=CORTE, trees=((5.4, 29, 8.2), (9.8, 27, 9.8), (22.5, 26, 8.8)), side=True):
    sky(T, t, cam[1]); hills(T, cam[1]); paving(T, cam); low_wall(T, cam)
    for X_, Z, H_ in trees: c = at(cam, X_, 0, Z); cypress(T, *c, cam[2] * H_ / Z, t, X_)
    if side: colonnade(T, cam)
def blocks(T, x0, y0, x1, y1, course=150., long=520., base=.74, seed=0, joint=2.6, skew=0.):
    """A travertine wall seen from the front, course upon course. skew: the courses fall towards the right."""
    r = np.random.default_rng(seed); y, x = T.yx(); m = poly(T, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], .4); V = base + .05 * T.n(120, 60, 71) + .035 * T.n(26, 3.4, 72) + .025 * T.n(4, 1.2, 73) - .10 * sm(1.6, 2.4, T.n(9, 2, 74)); g = []
    for i, yy in enumerate(np.arange(y0, y1, course)):
        X_ = x0 - r.uniform(0, long) - (long / 2 if i % 2 else 0)
        while X_ < x1: l = long * r.uniform(.8, 1.2); T_ = r.normal(0, .022); q = (x > X_) & (x < X_ + l) & (y > yy) & (y < yy + course); V = V + T_ * q; g.append((X_, yy)); X_ += l
    T.paint(V, STONE, m)
    for yy in np.arange(y0, y1, course): seg(T, (x0, yy), (x1, yy), joint, EDGE, .42); seg(T, (x0, yy + joint), (x1, yy + joint), joint * .7, hexc("f2e6c0"), .30)
    for X_, yy in g:
        if x0 < X_ < x1: seg(T, (X_, yy), (X_, min(y1, yy + course)), joint, EDGE, .40); seg(T, (X_ + joint, yy), (X_ + joint, min(y1, yy + course)), joint * .7, hexc("f2e6c0"), .26)
def portico(T, x0, x1, top, low, ground, bay=300., pier=110., first=0., lattice=.40, depth=26., base=.80):
    """The colonnade seen from the front: pier, ochre bay, pier. Behind each bay a window of small squares."""
    y, x = T.yx(); T.paint(.36 + .05 * T.n(60, 90, 75) + .02 * T.n(1.5, 5, 17) - .16 * sm(low + (ground - low) * .30, low, y), OCHRE, poly(T, [(x0, low), (x1, low), (x1, ground), (x0, ground)]))
    for X_ in np.arange(first - bay * 2, x1 + bay, bay):
        a, b = X_ + pier, X_ + bay
        if b < x0 or X_ > x1: continue
        w = b - a; hh = (ground - low) * lattice; ly = ground - (ground - low) * .06
        if lattice:
            q = (a + w * .24, ly - hh, b - w * .04, ly); T.paint(.40 + .05 * T.n(12, 12, 76), STONE, poly(T, [(q[0], q[1]), (q[2], q[1]), (q[2], q[3]), (q[0], q[3])])); T.paint(.90, STONE, poly(T, [(q[0] + (q[2] - q[0]) * .30, q[1] + hh * .10), (q[0] + (q[2] - q[0]) * .66, q[1] + hh * .10), (q[0] + (q[2] - q[0]) * .66, q[3]), (q[0] + (q[2] - q[0]) * .30, q[3])], 2.))
            for i in range(1, 6): X2 = q[0] + (q[2] - q[0]) * i / 6; seg(T, (X2, q[1]), (X2, q[3]), max(1.6, w * .016), hexc("3a2410"), .85)
            for i in range(0, 5): Y2 = q[1] + hh * i / 5; seg(T, (q[0], Y2), (q[2], Y2), max(1.6, w * .016), hexc("3a2410"), .85)
        T.paint(np.clip(.30 - .20 * sm(a + depth * 1.4, a, x), 0, 1), OCHRE, poly(T, [(a, low), (a + depth, low), (a + depth, ground), (a, ground)], .6) * .55)
    for X_ in np.arange(first - bay * 2, x1 + bay, bay):
        if X_ + pier + depth < x0 or X_ > x1: continue
        T.paint(.46 + .04 * T.n(2, 9, 14), STONE, poly(T, [(X_ + pier, low), (X_ + pier + depth * .5, low), (X_ + pier + depth * .5, ground - depth * .16), (X_ + pier, ground)])); T.paint(base + .04 * T.n(30, 60, 15) + .03 * T.n(2, 7, 77), STONE, poly(T, [(X_, low), (X_ + pier, low), (X_ + pier, ground), (X_, ground)])); seg(T, (X_, low), (X_, ground), 2, EDGE, .6); seg(T, (X_ + pier, low), (X_ + pier, ground), 2, EDGE, .6)
        for Y2 in np.arange(ground, low, -max(26., (ground - low) / 9)): seg(T, (X_, Y2), (X_ + pier, Y2), 1.4, EDGE, .26)
    if top < low:
        T.paint(base + .02 + .04 * T.n(60, 12, 16), STONE, poly(T, [(x0, top), (x1, top), (x1, low), (x0, low)])); seg(T, (x0, low), (x1, low), 2.4, EDGE, .7); seg(T, (x0, top), (x1, top), 2.4, EDGE, .7); T.im[:] *= 1 - .35 * (poly(T, [(x0, low), (x1, low), (x1, low + (ground - low) * .05), (x0, low + (ground - low) * .05)], 3.))[..., None]
def ground(T, y0, base=.70, joints=8, vx=1000.):
    y, x = T.yx(); T.paint(base + .05 * T.n(80, 8, 8) + .02 * T.n(3, 1.2, 9) - .10 * np.clip((y - y0) / 400, 0, 1), STONE, sm(y0 - .6, y0 + .6, y)); seg(T, (-400, y0), (W + 400, y0), 2.4, EDGE, .6)
    for i in range(1, joints): Y = y0 + (H - y0 + 60) * (i / joints) ** 1.7; seg(T, (-400, Y), (W + 400, Y), 1.6, EDGE, .28)
    for i in range(-14, 15): seg(T, (vx + i * 210, y0), (vx + i * 210 * (1 + (H - y0) / 260), H + 30), 1.6, EDGE, .26)
def shadow(T, P_, am=.42, soft=3.): T.im *= (1 - am * poly(T, P_, soft))[..., None] * np.array([1., 1., 1.], np.float32)
# ---------------------------------------------------------------- flowers and coffin
def flowers(T, cx, cy, rx, ry, n=80, r_=9., seed=3, sway=0., red=.38):
    """A heap of carnations: each a rosette of torn petals."""
    r = np.random.default_rng(seed); g = T.get(); flat(T)
    for i in range(int(n * 1.3)):
        u = r.normal(0, .46); x, y = cx + u * rx, cy - ry * max(0, 1 - u * u) * r.random() ** .7; a = r.uniform(-2.6, -.5) if r.random() < .6 else r.uniform(0, 6.28); l = r_ * r.uniform(1.6, 3.4); T.line([(x, y), (x + l * .6 * math.cos(a), y + l * .6 * math.sin(a) - r_ * .2), (x + l * math.cos(a), y + l * math.sin(a))], r_ * .55, hexc(("2c4226", "4b6338", "1a2a18", "6b7c46")[i % 4]), .95, (.2, .7), 8)
    P_ = sorted([(r.normal(0, .42), r.random(), r.random()) for _ in range(n)], key=lambda q: -q[1] * max(0, 1 - q[0] ** 2))
    for i, (u, v, c) in enumerate(P_):
        u = max(-1., min(1., u)); x, y = cx + u * rx + sway * v, cy - ry * max(0, 1 - u * u) * v; R0 = r_ * r.uniform(.8, 1.2); col = RED if c < red else LINEN; V = T.new(.62 if col is LINEN else .46); w = [(x + R0 * (1 + .14 * math.sin(k * 5 + i)) * math.cos(k / 14 * 6.283), y + R0 * .86 * (1 + .14 * math.cos(k * 7 + i)) * math.sin(k / 14 * 6.283)) for k in range(14)]
        with T.win(x - R0 * 1.8, y - R0 * 1.8, x + R0 * 1.8, y + R0 * 1.8):
            V = T.new(.60 if col is LINEN else .44); T.blob(V, (x - R0 * .4, y - R0 * .5), (R0 * .7, R0 * .6), .26); T.blob(V, (x + R0 * .5, y + R0 * .6), (R0 * .8, R0 * .6), -.30); m = T.mask(w, soft=.4); T.paint(V, col, m); dk = ramp(np.array(.24), col); lt = ramp(np.array(.96), col)
            for k in range(7 if R0 > 6 else 3): a = k * .9 + i; q = R0 * (.25 + .10 * k % .6); T.line([(x + q * math.cos(a), y + q * .8 * math.sin(a)), (x + R0 * .8 * math.cos(a + .35), y + R0 * .7 * math.sin(a + .35))], R0 * .13, dk, .75, (.1, .5), 5); T.line([(x + q * math.cos(a + .5), y + q * .8 * math.sin(a + .5)), (x + R0 * .85 * math.cos(a + .75), y + R0 * .75 * math.sin(a + .75))], R0 * .11, lt, .55, (.1, .5), 5)
            T.line(w + w[:1], R0 * .12, dk, .7, (0, 0), 40)
    T.place(*g[:3], g[3])
def coffin(T, cx, by, k, drape=True, nfl=80, sway=0.):
    """From the side, in centimetres; k = pixels to the centimetre; by = the ground."""
    flat(T); shadow(T, [(cx - 118 * k, by - 2), (cx + 130 * k, by - 2), (cx + 170 * k, by + 13 * k), (cx - 96 * k, by + 8 * k)]); T.place(k, (cx, by)); V = T.new(.38)
    if drape:
        for q in range(-110, 111, 22): T.tint(V, [(q, -62), (q + 5, -30), (q - 3, 0)], .36 * (1 - (q + 110) / 330), 9, 2, (0, 0), 12)
        T.paint(V, BLACK, T.mask([(-112, -64), (112, -64), (118, 0), (-118, 0)], False, .5)); T.line([(-112, -64), (112, -64)], 1.6, hexc("c99a35"), .9, (0, 0), 4); T.line([(-112, -64), (-118, 0), (118, 0), (112, -64)], 1.3, DARK, .8, (0, 0), raw=True)
    C = [(-104, -64), (-114, -92), (-100, -108), (-84, -122), (84, -122), (100, -108), (114, -92), (104, -64)]; V = T.new(.50); T.tint(V, [(-100, -108), (100, -108)], .34, 5, 9, (0, 0), 8); T.tint(V, [(-104, -66), (104, -66)], -.3, 2, 12, (0, 0), 8); T.blob(V, (-60, -96), (60, 18), .16); V += .05 * T.n(14, 1.4, 21); T.paint(V, WOOD, T.mask(C, False, .5)); T.line(C + C[:1], 1.8, DARK, .9, (0, 0), raw=True); T.line([(-100, -108), (100, -108)], 1.5, DARK, .8, (0, 0), raw=True); T.line([(-114, -92), (114, -92)], 1.1, DARK, .6, (0, 0), raw=True)
    for q in (-62, 0, 62): T.line([(q - 13, -84), (q - 9, -77), (q + 9, -77), (q + 13, -84)], 2.8, hexc("d9b154"), .95, (0, 0), 12)
    if nfl: flowers(T, cx, by - 121 * k, 74 * k, 26 * k, nfl, 4.6 * k, 3, sway)
