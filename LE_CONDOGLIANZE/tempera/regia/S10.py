"""S10. She goes on duty."""
from scene1 import *


def _down(s, p_):
    """Bianca's own head, chin lowered by p_: the features slide down the face, the ear goes up, the skull stays."""
    w = bianca_warp(s)
    def f(p):
        q = p.copy(); g = np.exp(-((p[:, 1] - 430) / 340) ** 2); side = sm(1090, 860, p[:, 0]); q[:, 1] += p_ * (g * (1.25 * side - .25) + .35); return w(q)
    return f


def _bust(T, k, o, s, w, tx):
    """bianca_bust without the glasses, with the head carried by the warp w."""
    cw = cloth_warp(s, 6); T.place(k, o, False, w); bianca_knot(T, s); bneck(T, s, tx); T.place(k, o, False, cw); dress(T, s, tx); T.place(k, o, False, w); woman(T, dict(s, eyes=True), tx, "B"); bianca_hair(T, s); ear(T, s, tx, True); pearl(T, s)


def _procession(T, m, cx, hy, sx, F, t):
    """What the lens sees: two files in black, a coffin between them, everything running to one point. F = units to the metre beside the coffin."""
    P = lambda X, Y, Z: (cx + sx * F * X / Z, hy - F * (Y - 1.15) / Z); fill = lambda q, c, a=1.: T.lay(hexc(c), T.mask(q, False, .4) * m * a); ln = lambda a, b, wd, c, al=1.: T.line([a, b], wd, hexc(c), al, (0, 0), 2, m, True)
    for X in np.arange(-6.5, 7, 1.): ln(P(X, 0, 30), P(X, 0, .3), 2.4, "1d160c", .55)
    for Z in (.45, .6, .8, 1.08, 1.5, 2.2, 3.4, 6): ln(P(-9, 0, Z), P(9, 0, Z), 2., "1d160c", .4)
    for e in (-1, 1):                                                                                      # the portico on either hand
        fill([P(3.0 * e, 0, .3), P(3.0 * e, 0, 14), P(3.0 * e, 4.2, 14), P(3.0 * e, 4.2, .3)], "1f140a")
        for Z in (9, 6, 4.2, 3.1, 2.35, 1.8, 1.4, 1.08, .82, .6): fill([P(2.55 * e, 0, Z), P(3.0 * e, 0, Z), P(3.0 * e, 3.4, Z), P(2.55 * e, 3.4, Z)], "6a6248" if Z < 5 else "5c5a46")
        fill([P(2.55 * e, 3.4, .3), P(2.55 * e, 3.4, 14), P(2.55 * e, 4.2, 14), P(2.55 * e, 4.2, .3)], "4f4a37")
    def man(X, Z, i):
        b = .035 * abs(math.sin(math.pi * 1.46 * t + i)); st = .10 * math.sin(math.pi * 1.46 * t + i); u = F / Z
        for d in (-.10 - st, .10 + st): ln(P(X + d * .8, .95 + b, Z), P(X + d, .02, Z), .19 * u * (.5 + .5 * sx), "07080a")
        fill([P(X - .25, .80 + b, Z), P(X - .29, 1.36 + b, Z), P(X - .10, 1.50 + b, Z), P(X + .10, 1.50 + b, Z), P(X + .29, 1.36 + b, Z), P(X + .25, .80 + b, Z)], "0a0c0f"); fill([P(X - .07, 1.50 + b, Z), P(X + .07, 1.50 + b, Z), P(X, 1.22 + b, Z)], "b9ad88")
        c = P(X, 1.64 + b, Z); r = .125 * u; fill(oval(c, r * (.35 + .65 * sx), r * 1.25), "a77f49"); fill([(c[0] + r * 1.1 * (.35 + .65 * sx) * math.cos(a), c[1] - r * .25 - r * 1.15 * math.sin(a)) for a in np.linspace(0, math.pi, 9)], "120b07")
    for i, Z in enumerate((4.4, 3.4, 2.65, 2.05, 1.6, 1.26)):
        for e in (-1, 1): man(.78 * e, Z, i * .4)
    sw = .02 * math.sin(math.pi * 1.46 * t); fill([P(-.42, 1.02, 1), P(.42, 1.02, 1), P(.46 + sw, .05, 1), P(-.46 + sw, .05, 1)], "0b0d10"); ln(P(-.42, 1.02, 1), P(.42, 1.02, 1), .06 * F, "b98a2c"); fill([P(-.27, 1.04, 1), P(-.36, 1.22, 1), P(-.24, 1.42, 1), P(.24, 1.42, 1), P(.36, 1.22, 1), P(.27, 1.04, 1)], "6e2411"); fill([P(-.17, 1.14, 1), P(.17, 1.14, 1), P(.17, 1.28, 1), P(-.17, 1.28, 1)], "cdbd90")
    for e in (-1, 1): man(.80 * e, .98, 2.4)


def _glasses(T, F, t, glint):
    """The glasses of gente.glasses, line for line; only what they look at is new."""
    nr = [(398, 232), (520, 204), (650, 214), (726, 250), (738, 340), (704, 450), (610, 494), (490, 484), (412, 424), (386, 320)]; fr = [(318, 236), (250, 212), (176, 218), (138, 252), (132, 340), (150, 430), (200, 474), (264, 466), (308, 412), (326, 320)]; ink = hexc("0d0806")
    T.line([(728, 268), (850, 292), (1000, 330), (1056, 352)], 26, hexc("0c0806"), 1., (0, .1), 40); T.line([(740, 262), (850, 284), (990, 320)], 5, hexc("a98556"), .8, (.2, .3), 40); y, x = np.mgrid[0:T.h, 0:T.w].astype(np.float32)
    for q, cx, wd, g in ((nr, 560, 170, glint[1]), (fr, 230, 96, glint[0])):
        X = T.new(); T.blob(X, (cx, 520), (wd * 1.3, 70), .30); T.im *= 1 - (X * T.mask(BFACE, soft=.8))[..., None] * np.array([.78, 1., 1.2], np.float32); m = T.mask(q, soft=.6); y0, y1 = T.P([(cx, 214)])[0, 1], T.P([(cx, 490)])[0, 1]; v = (y - y0) / (y1 - y0)
        T.lay(ramp(v + .02 * noise(T.h, T.w, 20, 2, 51), [(0., "05080a"), (.26, "0f1d20"), (.46, "3b5450"), (.545, "8b8660"), (.56, "564b32"), (.75, "3d3422"), (1., "1a140c")]), m); _procession(T, m, cx, 366, wd / 170, F, t)
        T.im *= 1 - (m * .55 * np.clip((.30 - v) / .30, 0, 1))[..., None]                                   # the glass is darker at the top
        T.line(q + q[:1], 19, ink, 1., (0, 0), 120); T.line([(x_, y_ - 6) for x_, y_ in (q[:5])], 4., hexc("c39a64"), .75, (.3, .4), 60)
        X = T.new(); T.tint(X, [(cx + .48 * wd, 236), (cx + .30 * wd, 300), (cx + .20 * wd, 360)], .5, 14, 14, (.3, .5)); T.im += (hexc("cfd2bd") - T.im) * (np.clip(X, 0, 1) * m * .20)[..., None]
        if 0 < g < 1: a = cx + (2.6 * g - 1.3) * wd; X = T.new(); T.tint(X, [(a + .34 * wd, 190), (a, 350), (a - .34 * wd, 510)], .9, .16 * wd, .16 * wd, (0, 0)); T.im += (hexc("e8e6cf") - T.im) * (np.clip(X, 0, 1) * m * .42 * math.sin(math.pi * g))[..., None]
    T.line([(322, 268), (354, 252), (394, 266)], 17, ink, 1., (0, 0), 20); T.line([(326, 262), (354, 246), (390, 260)], 4, hexc("c39a64"), .7, (.2, .2), 20)


def _about(z): return dict(k=z, o=(W / 2 * (1 - z), 330 * (1 - z)))


def _car(T, z=1.):
    """The Alfa through its windscreen, seen from the bonnet: a throne, a halo of leather."""
    flat(T); T.im[:] = ramp(.74 + .04 * T.n(90, 20, 8), STONE); y, x = T.yx(); T.paint(.82, OCHRE, sm(330, 336, y) * sm(420, 414, y)); T.place(**_about(z))
    seat(T, [(-60, 500), (420, 462), (1024, 440), (1628, 462), (2108, 500), (2108, 920), (-60, 920)], base=.46)
    seat(T, [(560, 250), (640, 120), (1024, 84), (1408, 120), (1488, 250), (1470, 470), (1380, 590), (1024, 612), (668, 590), (578, 470)], base=.6)


def _posts(T, z):
    """Two blue posts, one the mirror of the other; they are nearer to us than she is, so they leave the frame first."""
    T.place(**_about(z))
    for e in (0, 1): X = (lambda q: [(2048 - a, b) for a, b in q]) if e else (lambda q: q); stuff(T, X([(1690, -60), (1810, -60), (2130, 920), (1930, 920)]), STEEL, .52, [(X([(1746, -40), (2004, 880)]), .24 if e else .3, .3 if e else .24, 22, 50)], spline_=False, lit="f1ecd2")


@shot("S10")
def S10(T, t, f):
    """She looks at us from under her brow, and shuts the visor. The two clicks and the cloth are already in the sound (.11, .23, .93). In both lenses the funeral has arrived."""
    u = ease(t, .28, .80); gone = ease(t, .87, 1.27); push = ease(t, .9, 4.2); back(T, "S10car", lambda: _car(T)) if push == 0 else _car(T, 1 + .03 * push); mb = mouth("BIANCA", f)
    s = S(t, m=mb, b=.36 - .16 * u, gx=11., gy=-6 * (1 - u), lit=1., roll=2.5 * (1 - u), brow=-1.7 * (1 - ease(t, .6, 1.0)), part=.12 * u); pitch = 62 * (1 - ease(t, .34, .92)) + 7 * math.exp(-((t - .82) / .05) ** 2) + 24 * ease(t, 2.5, 3.5)
    k = .60 + .05 * push; o = (644 - 34 * push, 64 - 18 * push); w = _down(s, pitch); d = (w(A(560, 400)[None])[0] - A(560, 400)) * k; T._tx = tx = Tex(T, 20, d); _bust(T, k, o, s, w, tx)
    c1, c2 = (math.exp(-((t - a) / .035) ** 2) for a in (.11, .23)); D_ = A(-16 * (1 - u), 452 * (1 - u) - 5 * (c1 + c2)); T.place(k, o, False, lambda p: w(p + D_)); _glasses(T, 46 + 20 * ease(t, -.6, 4.4), t, [(t - a) / .30 for a in (.09, .21)] if t < .6 else [(t - a) / .34 for a in (.80, .86)])
    if gone < 1:
        for sx, px, c in ((1, (770, 300), c2), (-1, (120, 300), c1)): q = w(np.array([px], float) + D_)[0] * k + o + A(sx * (300 * gone + 5 * c), 640 * gone); g = pinching(T, 29., tuple(q), (-.62 * sx, .78, .08), (.42 * sx, .22, .88), "L" if sx > 0 else "R"); cuffed(T, g, 29., (q[0] + sx * 420, q[1] + 860), bend=(q[0] + sx * 440, q[1] + 560), slim=.95)
    _posts(T, 1 + .12 * push); flat(T)
