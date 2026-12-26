from scene2 import *
AX = 1024.; K12 = .372; OY = 136.; BX = 1240.                                      # the axis; the size of the two busts; their height; where Bianca stands (Lidia is her reflection across the axis)
def twin_wall(T):
    """The wall of the last picture: the same on both sides of the axis."""
    blocks(T, -40, -60, W, 920, 210., 90000., .82, 15, 3.2); r = np.random.default_rng(3); flat(T)
    for i in range(5):
        y0 = -60 + 210 * i; X = [350, 1050] if i % 2 == 0 else [0, 700, 1400]
        for a in X:
            v = r.uniform(.965, 1.02)
            for g in ((-1, 1) if a else (1,)): x = AX + g * a; seg(T, (x, y0), (x, y0 + 210), 3.2, EDGE, .40); seg(T, (x + 3.2, y0), (x + 3.2, y0 + 210), 2.2, hexc("f2e6c0"), .26)
def cast(T, s, k, o, mirror, d, who, am=.30):
    """What the sun does with a bust: the same outline on the wall behind it, to the right and lower."""
    hw, cw = bianca_warp(s), cloth_warp(s, 6); o = (o[0] + d[0], o[1] + d[1]); T.place(k, o, mirror, hw); q = [BFACE, BSKULL, [(430, 800), (440, 1060), (290, 1190), (1250, 1190), (1060, 900), (1064, 400)]]
    if who == "B": q.append(oval((1206, 560), 118, 132))
    else: q = [q[2], [(330, -190), (180, -60), (110, 140), (92, 380), (104, 620), (150, 860), (420, 930), (780, 1090), (1100, 1125), (1215, 900), (1240, 600), (1222, 260), (1120, -60), (880, -262), (540, -230)]]
    m = T.new()
    for p in q: m = np.maximum(m, T.mask(p, soft=.1))
    T.place(k, o, mirror, cw); m = np.maximum(m, T.mask([(300, 1150), (180, 1182), (70, 1250), (0, 1370), (-36, 1560), (-50, 1800), (-60, 2260), (1880, 2260), (1850, 1900), (1800, 1600), (1700, 1370), (1540, 1230), (1360, 1150), (1230, 1110), (700, 1100)], soft=.1)); m = G(m, 7 * T.z); T.im *= 1 - m[..., None] * (am * np.array([1., .96, .88], np.float32)); flat(T)
def lenses(T, s, t):
    """What she looks at: the last mourners shake his hand and go. Then only the small brown man is left."""
    nr = [(398, 232), (520, 204), (650, 214), (726, 250), (738, 340), (704, 450), (610, 494), (490, 484), (412, 424), (386, 320)]; fr = [(318, 236), (250, 212), (176, 218), (138, 252), (132, 340), (150, 430), (200, 474), (264, 466), (308, 412), (326, 320)]
    T.line([(728, 268), (850, 292), (1000, 330), (1056, 352)], 26, hexc("0c0806"), 1., (0, .1), 40); T.line([(740, 262), (850, 284), (990, 320)], 5, hexc("a98556"), .8, (.2, .3), 40); y, x = np.mgrid[0:T.h, 0:T.w].astype(np.float32); ink = hexc("08090b"); skin_ = hexc("d8a868")
    for q, cx, wd in ((nr, 560, 170), (fr, 230, 96)):
        X = T.new(); T.blob(X, (cx, 520), (wd * 1.3, 70), .30); T.im *= (1 - X * T.mask(BFACE, soft=.8))[..., None]; m = T.mask(q, soft=.6); y0, y1 = T.P([(cx, 214)])[0, 1], T.P([(cx, 490)])[0, 1]; v = (y - y0) / (y1 - y0); c = ramp(v + .02 * T.n(20, 2, 51), [(0., "05080a"), (.30, "0f1d20"), (.50, "3b5450"), (.57, "8d8a64"), (.585, "6d5b3c"), (.72, "5a4a31"), (.90, "1d1710"), (1., "090605")]); T.lay(c, m); w = wd / 170.
        for dx, hh in ((-.62, 92), (-.46, 70)): T.line([(cx + dx * wd, 376), (cx + dx * wd, 376 - hh)], 15 * (.4 + .6 * w), hexc("0a120c"), .95, (.05, .9), 12, m)
        def man(X0, body, hair_, hh, step=0., reach=0., sg=1, bow=0.):                 # X0 in units of the near lens; feet on 440
            f = 440 - 2. * abs(math.sin(step)); q_ = lambda *P_: [(cx + (X0 + a) * w, f - b * hh) for a, b in P_]; z = .4 + .6 * w; st = 7 * math.sin(step)
            for g_ in (-1, 1): T.line(q_((g_ * 5, .46), (g_ * 5 + g_ * st, .0)), 10 * z, body, .97, (0, .15), 6, m)
            T.lay(body, T.mask(q_((-5, .84), (5, .84), (14, .79), (15, .60), (12, .40), (-12, .40), (-15, .60), (-14, .79)), False, .3) * m * .97); T.line(q_((-15, .76), (-17, .58), (-15, .44)), 6 * z, body, .95, (.05, .05), 8, m)
            if reach > .02: T.line(q_((sg * 12, .75), (sg * 18, .60), (sg * (18 + 16 * reach), .575 + .03 * math.sin(t * 9) * reach)), 7 * z, body, .97, (0, 0), 10, m); T.line(q_((sg * (16 + 16 * reach), .575 + .03 * math.sin(t * 9) * reach), (sg * (21 + 16 * reach), .575 + .03 * math.sin(t * 9) * reach)), 7 * z, skin_, .97, (0, 0), 6, m)
            T.lay(skin_, T.mask(q_((-5.5 + bow, .90), (bow, .835 - .01 * bow), (5.5 + bow, .90), (5 + bow, .97), (-5 + bow, .97)), True, .3) * m * .97); T.line(q_((-5.5 + bow, .945), (bow, 1.0), (5.5 + bow, .945)), 6.5 * z, hair_, .97, (.05, .05), 8, m)
        M = -6.; g = [ease(t, a - .25, a) * (1 - ease(t, b, b + .3)) for a, b in ((-.5, .55), (1.6, 2.6), (3.6, 4.4))]
        for i, (a, b, hh) in enumerate(((-.5, .55, 104), (1.6, 2.6, 96), (3.6, 4.4, 102))):      # they come from the right, they shake, they leave on the left, behind him
            Xq = 58. * (1 - ease(t, a - 1.0, a - .1)) + (62. * (1 - ease(t, a - 3.0, a - 2.0))); out = ease(t, b + .15, b + 1.35); xx = M + 58 + Xq - 260 * out; mv = (.02 < out < .98) or (a - 1. < t < a - .1) or (a - 3. < t < a - 2.); man(xx, ink, hexc(("8f8a78", "1c0f08", "120a06")[i]), hh, t * 9 + i if mv else 0., g[i] * (out < .05), -1)
        man(M, hexc("8f5428"), hexc("c4bca6"), 102, 0., max(g), 1, 3. * ease(t, 5.4, 6.2))
        T.line(q + q[:1], 19, hexc("0d0806"), 1., (0, 0), 120); T.line([(x_, y_ - 6) for x_, y_ in (q[:5])], 4., hexc("c39a64"), .75, (.3, .4), 60); X = T.new(); T.tint(X, [(cx + .62 * wd, 236), (cx + .46 * wd, 300), (cx + .38 * wd, 350)], .5, 14, 14, (.3, .5)); T.im += (hexc("cfd2bd") - T.im) * (np.clip(X, 0, 1) * m * .18)[..., None]
    T.line([(322, 268), (354, 252), (394, 266)], 17, hexc("0d0806"), 1., (0, 0), 20); T.line([(326, 262), (354, 246), (390, 260)], 4, hexc("c39a64"), .7, (.2, .2), 20)
def shoe(T, c, k, deg):
    """The black shoe, held by the back; we see a little of the lining."""
    T.place(k, c, True, rot(deg)); top = spline([(91, -124), (72, -119), (44, -86), (16, -54), (-10, -41), (-34, -37)], 30); far = spline([(91, -124), (66, -125), (34, -92), (4, -60), (-18, -46), (-34, -37)], 30)
    stuff(T, np.vstack([far, top[::-1]]), [(0., "2a160a"), (.5, "8d6238"), (1., "d3a672")], .60, (), None, [((60, -112), (26, 16), -.35, 0)], wd=2.4, spline_=False)
    Q = np.vstack([top, spline([(-34, -37), (-62, -37), (-88, -28), (-106, -12), (-106, -3), (-92, 1)], 24), spline([(-92, 1), (-62, 1), (-28, -5), (4, -20), (34, -42), (58, -54)], 24), spline([(58, -54), (70, -46), (77, -22), (80, 3)], 14), np.array([(89, 3)], float), spline([(89, 3), (91, -30), (96, -70), (96, -104), (91, -124)], 16)])
    stuff(T, Q, GLOVE, .46, [([(-84, -14), (-40, -19), (6, -36), (44, -66), (78, -100)], .30, .12, 7, 15)], None, [((-76, -22), (17, 5), .42, -14), ((88, -70), (4, 40), .20, 0)], wd=3., spline_=False); T.line([(-92, 1), (-62, 1), (-28, -5), (4, -20), (34, -42), (58, -54)], 3.4, hexc("6b4a2a"), .8, (.1, .1))
def widow(T, k, o, s, t):
    hw, cw = bianca_warp(s), cloth_warp(s, 6); d = (hw(A(560, 400)[None])[0] - A(560, 400)) * k; tx = Tex(T, 20, d); T.place(k, o, False, hw); bianca_knot(T, s); bneck(T, s, tx); T.place(k, o, False, cw); dress(T, s, tx); T.place(k, o, False, hw); woman(T, dict(s, eyes=False), tx, "B"); bianca_hair(T, s); ear(T, s, tx, True); pearl(T, s)
    with T.win(o[0] + 60 * k - 40, o[1] + 150 * k - 20, o[0] + 1080 * k + 40, o[1] + 620 * k + 30):
        X = T.new(); T.blob(X, (318, 470), (62, 130), 1.); T.im += (np.minimum(T.im.max(-1, keepdims=True), .84) * hexc("ffc87c") - T.im) * (X * T.mask(BFACE, soft=.6))[..., None] * .9; lenses(T, s, t)
def free_tear(T, t):
    """Nobody pays for this one: it comes from the eye that never works. It swells, it goes, it stays on her face until the end."""
    v = ease(t, 5.7, 6.72); u = 0. if t < 6.72 else (t - 6.72) / 1.2; dy = 318 * (.18 * ease(u, 0, .22) + .82 * u ** 1.15 / 1.) if u > 0 else 0.; px = lambda q: 548 + 16 * math.sin(q * .0105) - 3 * math.sin(q * .04)
    if v < .02: return
    L = [(452, 352), (492, 366), (548, 373), (606, 364), (650, 344)]; T.line(L, 5.5, hexc("fff3d2"), .75 * v, (.35, .35)); c = A(px(dy), 374 + 9 * v + dy)
    if dy > 1: tr = [(px(q), 376 + q) for q in np.linspace(0, dy, 24)]; T.line([(a - 6, b) for a, b in tr], 5, hexc("7a4d22"), .55, (.5, .04)); T.line([(a + 5, b) for a, b in tr], 4, hexc("8a5a2a"), .35, (.6, .04)); T.line(tr, 9, hexc("f2ddb0"), .38, (.8, .02)); T.line([(a + 2, b) for a, b in tr], 4., hexc("fffbe8"), .95, (.85, .02)); T.line(tr[:7], 3., hexc("fffbe8"), .6, (.05, .8))
    w_, h_ = 13 * v + 2, 19 * v + 3; dp = [(c[0], c[1] - h_ * 1.6), (c[0] + w_ * .62, c[1] - h_ * .4), (c[0] + w_, c[1] + h_ * .4), (c[0], c[1] + h_), (c[0] - w_, c[1] + h_ * .4), (c[0] - w_ * .62, c[1] - h_ * .4)]; V = T.new(.66); T.blob(V, tuple(c + [w_ * .3, h_ * .45]), (w_ * .7, h_ * .4), .36); T.blob(V, tuple(c - [w_ * .2, h_ * .5]), (w_ * .8, h_ * .4), -.2); T.paint(V, FLESH, T.mask(dp, soft=.4)); T.line(dp + dp[:1], 2.4, BROWN, .85, (0, 0), 50); T.line([tuple(c + [-w_ * .4, -h_ * .3]), tuple(c + [-w_ * .5, h_ * .3])], 5., hexc("ffffff"), .95, (.1, .1), 6)
@shot("N12")
def N12(T, t, f):
    """Two caryatids and a shoe on the axis. A stone falls out of the shoe while she asks the price; when she is told, a tear falls, and nobody has paid for it."""
    back(T, "N12", lambda: twin_wall(T)); mb, ml = mouth("BIANCA", f), mouth("LIDIA", f); hush = 1 - ease(t, 5.4, 6.7)
    b = S(t + 1, m=mb, b=.1, lit=1., roll=key(t, (0, 0), (3.5, 0), (3.85, -1.2), (5.0, -1.2), (5.5, 0)), yaw=key(t, (0, 0), (3.5, 0), (3.9, -5), (5.0, -5), (5.5, 0)), brow=.3 * ease(t, 5.2, 5.6))
    l = S(t, m=ml, b=lid(t, .12, .78, 3.25, 4.75, 6.68), gx=key(t, (0, -13), (.70, -13), (.90, 12), (3.18, 12), (3.36, -15), (4.68, -15), (4.86, 12)), gy=key(t, (0, 15), (.70, 15), (.88, 0)), brow=.4 * ease(t, .8, 1.0) + .4 * ease(t, 4.0, 4.3) - .5 * ease(t, 4.9, 5.6), roll=key(t, (0, -5), (.68, -5), (1.0, 0), (3.2, 0), (3.6, -3), (4.7, -3), (5.2, 0)), part=.85 * ease(t, 5.9, 6.5), sad=.9 * ease(t, 5.7, 7.0))
    o, p = (BX, OY), (2 * AX - BX, OY); cast(T, l, K12, p, True, (430, 62), "L"); cast(T, b, K12, o, False, (430, 62), "B"); widow(T, K12, o, b, t); lidia_bust(T, K12, p, True, l); T.place(K12, p, True, bianca_warp(l)); free_tear(T, t); T._tx = Tex(T)
    tip = ease(t, .10, .55) * (1 - ease(t, 1.75, 2.35)); q = math.sin((t - .7) * 17) * ease(t, .6, .8) * (1 - ease(t, 1.45, 1.75)); sway = 9 * math.sin((t - 2.2) * 4.2) * math.exp(-max(0., t - 2.2) * .9) * ease(t, 1.9, 2.4) + 1.6 * hush * math.sin(t * 2.3); c = (AX + 2.5 * hush * math.sin(t * 1.9), 530 + 4 * hush * math.sin(t * 1.3) - 16 * tip + 7 * q); sw = -54 - 44 * tip + 7 * q + sway; KP = 1.46; F = lambda P_: np.array(c) + (rot(sw)(np.array([P_], float))[0] - rot(sw)(np.array([[84., -104.]]))[0]) * [-KP, KP]
    g = pinching(T, 18.6, c, (.78, .56, .05), (-.24, .46, .86), "L", "flesh", dict(PINCH, slim=.9), lambda: shoe(T, tuple(F((0., 0.))), KP, sw)); cuffed(T, g, 18.6, (c[0] - 330, c[1] + 700), bend=(c[0] - 292, c[1] + 330), slim=.95)
    u = t - 1.34                                                                    # the stone: it leaves the shoe on the third shake
    if 0 < u < .5: a = F((8., -66.)); e = (a[0] + 60 * u, a[1] + 40 * u + 1150 * u * u); T.place(1., e, False, rot(300 * u)); q = [(-13, -3), (-6, -11), (6, -10), (13, -2), (9, 9), (-4, 11), (-12, 6)]; stuff(T, q, STONE, .74, (), None, [((4, 6), (8, 6), -.4, 0), ((-4, -5), (6, 5), .3, 0)]); flat(T)
