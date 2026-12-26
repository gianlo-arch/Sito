from scene1 import *

EYE = 287.                                                                            # one horizontal line for two pairs of eyes; the push is anchored on it
def plane(T, z, ax=1510.): T.view = (z, -(ax - 1024) * (z - 1), -(EYE - 429) * (z - 1)); flat(T)

def tree(T, cx, by, hh, sw):
    """The cypress of mondo.py, with the swing given from outside."""
    y, x = T.yx(); u = np.linspace(0, 1, 40); r = hh * .085 * np.sin(np.pi * u ** .62) ** .9; m = poly(T, np.vstack([np.c_[cx - r + sw * u ** 2, by - u * hh], np.c_[cx + r + sw * u ** 2, by - u * hh][::-1]]), .6)
    T.paint(np.clip((cx + sw * np.clip((by - y) / hh, 0, 1) ** 2 - x) / (hh * .17) + .42, 0, 1) + .14 * T.n(1.1, 4, 11), [(0., "0a120b"), (.6, "1f331f"), (1., "566a3c")], m)

def grief(hw, g):
    """The muscles of sorrow: the inner ends of the brows rise, the outer ends and the corners of the mouth fall."""
    B = (((386, 214), (74, 66), (0, -50)), ((264, 212), (46, 62), (0, -42)), ((545, 160), (80, 50), (0, 12)), ((716, 206), (96, 60), (0, 36)), ((166, 192), (46, 56), (0, 30)), ((512, 696), (46, 36), (-6, 24)), ((278, 692), (34, 36), (5, 20)), ((390, 660), (60, 28), (0, -8)))
    def f(p):
        q = np.array(p, float)
        for c, r, d in B: q += g * np.exp(-(((p - A(*c)) / A(*r)) ** 2).sum(1))[:, None] * A(*d)
        return hw(q)
    return f

@shot("S09")
def S09(T, t, f):
    """A perfect face of grief lasts exactly one swing of the cypresses; a blink, and it is gone. Only the tear, already paid for, goes on falling while she talks business."""
    mb, ml = mouth("BIANCA", f), mouth("LIDIA", f); p = t / 5.375; g = ease(t, 3.02, 3.22) * (1 - ease(t, 3.92, 4.08)); swing = math.cos(2 * math.pi * (t - 3.14) / 1.68)
    # the road
    cam = (900., 470., 900., 1.3); plane(T, 1 + .012 * p); sky(T, t, cam[1]); hills(T, cam[1]); paving(T, cam); low_wall(T, cam, x0=-16)
    for cx in (800, 900, 1000): tree(T, cx, 517, 300, 16 * swing)
    # the mirror, and in it a face
    plane(T, 1 + .045 * p); stuff(T, [(-140, -80), (2200, -80), (2200, 60), (1100, 34), (-140, 74)], LEATHER, .30, [], spline_=False); T.line([(1520, 20), (1524, 160)], 40, hexc("17181a"), 1., (0, 0), 4)
    c = A(1510, 330); R = lambda e: [(c[0] - 400 - e, c[1] - 90), (c[0] - 370 - e, c[1] - 150 - e), (c[0], c[1] - 176 - e), (c[0] + 380 + e, c[1] - 160 - e), (c[0] + 420 + e, c[1] - 100), (c[0] + 412 + e, c[1] + 100), (c[0] + 370 + e, c[1] + 156 + e), (c[0], c[1] + 172 + e), (c[0] - 372 - e, c[1] + 146 + e), (c[0] - 404 - e, c[1] + 88)]
    with T.win(1050, 110, 1990, 550):
        stuff(T, R(20), GLOVE, .5, [], None, []); m = T.mask(R(0), soft=.7); keep = T.im.copy(); T.im[:] = ramp(np.full((T.h, T.w), .42, np.float32) + .05 * T.n(60, 40, 7), LEATHER); flat(T); stuff(T, [(1790, 100), (2030, 90), (2030, 560), (1830, 560)], STEEL, .62, [], spline_=False)
        shut = max(ease(t, 2.72, 2.92) * (1 - ease(t, 3.06, 3.24)), math.exp(-((t - 4.02) / .06) ** 2)); b = max(lid(t, .10 + .06 * g, .75, 1.75, 4.95), shut)
        l = S(t, m=ml, b=min(1., b), gx=key(t, (0, -10), (2.1, -10), (2.3, 3), (3.0, 3), (3.98, 5), (4.04, -9)), gy=key(t, (0, 0), (2.1, 0), (2.3, 8), (2.9, 8), (3.06, -25), (3.98, -25), (4.04, 0)), brow=.2 * g, sad=.9 * g, part=.35 * g, roll=-1.5 * (1 - g) - 8 * g + .8 * math.sin(t * .8), yaw=5 * math.sin(t * .6), lit=1.)
        k, o = .42, (1300, 150); hw, cw = bianca_warp(l), cloth_warp(l, 6); d = (hw(A(560, 400)[None])[0] - A(560, 400)) * k; tx = Tex(T, 20, d); T.place(k, o, False, hw); lidia_back(T, l); bneck(T, l, tx, True); T.place(k, o, False, cw); dress(T, l, tx, True); T.place(k, o, False, grief(hw, g)); woman(T, l, tx, "L")
        n = key(t, (3.26, 0), (3.95, .62), (5.6, .95))
        if n > .01:
            q = [(556 + 26 * u + 10 * math.sin(u * 4), 372 + 330 * u) for u in np.linspace(0, n, 16)]; e = q[-1]; T.line(q, 11, hexc("f2ddb0"), .45, (.1, .1), 40); T.line([(x + 4, y) for x, y in q], 3.6, hexc("fffbe8"), .85, (.1, .1), 40); T.line([(x - 6, y) for x, y in q], 3., hexc("7a4d22"), .5, (.1, .1), 40)
            r = min(1., n / .12); T.lay(hexc("f0dcb4"), T.mask(oval(e, 13 * r, 20 * r), soft=.5) * .75); T.line(oval(e, 13 * r, 20 * r) + oval(e, 13 * r, 20 * r)[:1], 2.6, hexc("7a4d22"), .7, (0, 0), 30); T.line([(e[0] - 3, e[1] - 8 * r), (e[0] - 4, e[1] + 1)], 6, hexc("fffbe8"), .95, (0, 0), 4)
        T.place(k, o, False, hw); lidia_front(T, l); T.im[:] = keep * (1 - m[..., None]) + T.im * m[..., None] * np.array([.92, .96, .94], np.float32); flat(T); T.line(R(8) + R(8)[:1], 8, hexc("cfd2bd"), .8, (0, 0), 160); T.line(R(22) + R(22)[:1], 5, DARK, .9, (0, 0), 160)
    # the giant: her eye leaves the road when she hears it, weighs it, and goes back
    u = ease(t, 3.36, 3.56) * (1 - ease(t, 4.40, 4.62)); plane(T, 1 + .055 * p); stuff(T, [(-160, 380), (60, 372), (150, 470), (190, 920), (-160, 920)], LEATHER, .34, [], None, lit="d9985a")
    b = S(t, m=mb, b=min(1., lid(t, .30 - .22 * u, .95, 2.80, 4.50)), gx=key(t, (1.85, 12), (1.97, 5), (2.15, 5), (2.27, -2), (2.5, -2), (2.66, 12)) * (1 - u) - 7 * u, gy=9 * (1 - u) - 2 * u, brow=.5 * ease(t, 3.5, 3.75) * (1 - ease(t, 4.5, 5.0)), roll=1.0 * math.sin(t * .7), part=.12); profile(T, .84, (832, 10), True, b, "B", dress_side, 1.); a = 1 - ease(mb, .02, .10)
    if a > .01: T.place(.84, (832, 10), True, side_warp(b)); T.lay(hexc("8c2c24"), T.mask([(190, 691), (252, 696), (312, 701), (200, 716), (174, 713), (180, 702)], False, .6) * a); T.line([(192, 690), (180, 701), (172, 714)], 4.2, BROWN, .88 * a, (.05, .05), 12)
    flat(T); stuff(T, [(-160, 800), (1100, 768), (2200, 800), (2200, 920), (-160, 920)], LEATHER, .32, [], None, lit="d9985a", spline_=False)
