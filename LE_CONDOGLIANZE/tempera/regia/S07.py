from scene1 import *
def _hearse(T, cx, gy, u, t):
    """Seen from the front, in metres; u = pixels to the metre. It has all the time in the world."""
    T.place(u, (cx, gy + .006 * u * math.sin(t * 5.1))); p = lambda P_, soft=.5: T.mask(P_, False, soft)
    T.im *= (1 - .55 * T.mask(oval((0, .02), 1.25, .16), soft=1.5))[..., None]
    for s_ in (-1, 1): T.lay(hexc("060505"), p([(s_ * .62, -.36), (s_ * .90, -.36), (s_ * .88, .02), (s_ * .64, .02)]))
    T.paint(.42, BLACK, p([(-.74, -1.0), (-.70, -1.98), (-.62, -2.08), (.62, -2.08), (.70, -1.98), (.74, -1.0)]))
    T.paint(.62, STEEL, p([(-.64, -1.06), (-.54, -1.60), (.54, -1.60), (.64, -1.06)])); T.paint(.30, STEEL, p([(-.60, -1.72), (-.58, -1.94), (.58, -1.94), (.60, -1.72)]))
    for s_ in (-1, 1): T.lay(hexc("0d0a08"), T.mask(oval((s_ * .28, -1.10), .15, .20), soft=.5)); T.lay(hexc("b98a55"), T.mask(oval((s_ * .28, -1.32), .08, .11), soft=.4))
    T.paint(.55, BLACK, p([(-.93, -.30), (-.95, -.80), (-.84, -1.04), (.84, -1.04), (.95, -.80), (.93, -.30)])); T.line([(-.84, -1.03), (.84, -1.03)], .035, hexc("87928c"), .8, (.1, .1), 2, raw=True)
    T.paint(.70, STEEL, p([(-.22, -.46), (-.22, -.90), (.22, -.90), (.22, -.46)])); T.line([(-.96, -.38), (.96, -.38)], .09, hexc("c3cdb8"), .95, (0, 0), 2, raw=True)
    T.line([(0, -2.08), (0, -2.64)], .08, hexc("f0d27a"), 1., (0, 0), 2, raw=True); T.line([(-.18, -2.46), (.18, -2.46)], .08, hexc("f0d27a"), 1., (0, 0), 2, raw=True)
    flat(T)
    for s_ in (-1, 1): x_, y_ = cx + s_ * .62 * u, gy - .68 * u; T.lay(hexc("fff3c4"), T.mask(oval((x_, y_), .13 * u, .13 * u), soft=.6)); glow(T, x_, y_, .55 * u, .42, "ffd98a")
def _avenue(T, t):
    """Behind them, exactly on the axis: walls, cypresses in pairs, and what is coming."""
    cam = (1024., 306., 1100., 1.35); sky(T, t, 330); q = lambda X, Y, Z: at(cam, X, Y, Z)
    T.paint(.70 + .04 * T.n(60, 9, 8), STONE, poly(T, [q(-60, 0, 60), q(60, 0, 60), (2300, 900), (-300, 900)]))
    for Z in (52, 38, 29, 23, 18.5):
        for s_ in (-1, 1): x_, y_ = q(s_ * 4.9, 0, Z); cypress(T, x_, y_, 7.6 * 1100 / Z, t, Z)
    for s_, b in ((-1, .56), (1, .80)):
        T.paint(b + .04 * T.n(22, 7, 12), OCHRE, poly(T, [q(s_ * 3.6, 0, 4), q(s_ * 3.6, 0, 60), q(s_ * 3.6, 2.3, 60), q(s_ * 3.6, 2.3, 4)])); T.paint(.5, STEEL, poly(T, [q(s_ * 3.6, 2.3, 4), q(s_ * 3.6, 2.3, 60), q(s_ * 3.6, 2.55, 60), q(s_ * 3.6, 2.55, 4)])); seg(T, q(s_ * 3.6, 0, 4), q(s_ * 3.6, 0, 60), 2.5, EDGE, .7)
        seg(T, q(s_ * 1.6, 0, 3), q(s_ * 1.6, 0, 60), 1.5, EDGE, .30)
    for Z in (3.2, 4.2, 5.4, 7, 9, 12, 16, 22, 32): seg(T, q(-3.6, 0, Z), q(3.6, 0, Z), 1.5, EDGE, .28)
    Z = 27 - 2.8 * t - .16 * t * t; u = 1100 / Z; x_, y_ = q(0, 0, Z)
    with T.win(x_ - 2 * u, y_ - 3 * u, x_ + 2 * u, y_ + .5 * u): _hearse(T, x_, y_, u, t)
@shot("S07")
def S07(T, t, f):
    """Two women, one mirror, one axis. The hearse that comes up the middle is replaced, on the word 'Vittorio', by Vittorio in red trunks."""
    zf, zw = .900 + .060 * ease(t, -1.2, 5.2), .985 + .022 * ease(t, -1.2, 5.2); ml, mb = mouth("LIDIA", f), mouth("BIANCA", f)
    P_ = lambda e: [(60 - e, 90 - e), (90, 44 - e), (1024, 26 - e), (1958, 44 - e), (1988 + e, 90 - e), (2000 + e, 430), (1988 + e, 770 + e), (1958, 816 + e), (1024, 832 + e), (90, 816 + e), (60 - e, 770 + e), (48 - e, 430)]
    back(T, "S07wine", lambda: (T.im.__setitem__(slice(None), hexc("23100c")), flat(T), stuff(T, [(-60, -60), (2110, -60), (2110, 920), (-60, 920)], WINE, .44, [([(24, -60), (50, 400), (14, 920)], .12, .12, 24, 50), ([(2020, -60), (1994, 420), (2036, 920)], .12, .12, 24, 50)], spline_=False, edge=False)))
    T.view = (zf, 0, 0); flat(T); m = T.mask(P_(0), soft=.8); T.im *= (1 - .5 * T.mask([(x + 6, y + 14) for x, y in P_(32)], soft=9.))[..., None]; keep = T.im.copy(); T.view = (1., 0, 0); flat(T)
    _avenue(T, t); T.view = (zw, 0, 0); flat(T)
    b = S(t, m=mb, b=.2, part=.1, lit=-1., yaw=3 * math.sin(t), roll=2, eyes=True); bianca_bust(T, .70, (1252, -330), False, b, False)
    l = S(t, m=ml, b=lid(t, key(t, (1.75, .10), (2.0, .20), (2.46, .20), (2.72, .08)), .62, 2.60), gx=key(t, (0, -4), (1.75, -4), (2.0, -24), (2.46, -24), (2.72, 6)), gy=key(t, (0, 0), (1.75, 0), (2.0, 14), (2.46, 14), (2.72, -2)), brow=.35 * ease(t, 2.6, 2.9), roll=-3 + 4 * ease(t, 2.4, 2.9), lit=-1.); lidia_bust(T, .56, (734, 40), True, l)
    u = ease(t, 1.18, 2.14); dg = -3 + 1.2 * math.sin(t * 1.4); kp = .54; c = A(1024, 296) - rot(dg)(A(-118, -205)[None])[0] * kp + A(0, 700 * (1 - u))
    if u > 0:
        T._tx = Tex(T); h_ = rot(dg)(A(40, 250)[None])[0] * kp + c; g = holding(T, 33., tuple(h_), (-.70, .71, 0), "R", "glove"); snapshot(T, tuple(c), kp, dg, True); g()
    T.view = (zf, 0, 0); flat(T); T.im[:] = keep * (1 - m[..., None]) + T.im * m[..., None] * np.array([.93, .96, .92], np.float32); q = T.new(); T.tint(q, [(260, 60), (180, 420), (90, 780)], .16, 60, 60); T.im += (hexc("efe2bd") - T.im) * (np.clip(q, 0, 1) * m)[..., None]
    for e, w_, c_ in ((14, 34, "7a4f15"), (12, 24, "c99a35"), (8, 7, "fdf0b4")): T.line(P_(e)[2:] + P_(e)[:3], w_, hexc(c_), 1., (0, 0), 200)
    V = T.new(.6); T.blob(V, (1018, 0), (10, 10), .4); T.paint(V, GOLD, T.mask(oval((1024, 6), 24, 20), soft=.6)); y = T.yx()[0]                 # the clasp above, the hinge below
    for a_, b_ in ((932, 990), (992, 1056), (1058, 1116)): h = [(a_, 830), (b_, 830), (b_, 860), (a_, 860)]; T.paint(np.clip(.88 - ((y - 840) / 21) ** 2 * .7, 0, 1), GOLD, T.mask(h, False, .5)); T.line(h + h[:1], 2., EDGE, .8, (0, 0), raw=True)
    T.view = (1., 0, 0)
