"""From the eye to the glasses. t = seconds in the shot, f = second of the film."""
from attrezzi import *
def hatch(T, c, r0, r1, n=700, seed=2, al=.20):
    """Tempera has no blending: the round of the socket is made of strokes."""
    r = np.random.default_rng(seed)
    for i in range(n): a = r.uniform(0, 6.28); q = r.uniform(0, 1); rx, ry = r0[0] + (r1[0] - r0[0]) * q, r0[1] + (r1[1] - r0[1]) * q; l = r.uniform(.05, .13); P_ = [(c[0] + rx * math.cos(a + u), c[1] + ry * math.sin(a + u)) for u in (0, l / 2, l)]; T.line(P_, r.uniform(1.0, 2.0) , ramp(np.array(r.choice([.95, .34, .9, .42])), FLESH), al * r.uniform(.5, 1), (.4, .4), 8)
@shot("S01")
def S01(T, t, f):
    k = 3.35 + .05 * t; b = key(t, (0, .50), (1.4, .46), (3.0, .60), (3.36, .97), (3.62, .97), (3.86, .06), (5, .08)) + .02 * math.sin(t * 9); g = ease(t, 4.02, 4.14); s = S(t, b=.1, eyes=False, lit=1., sad=.5, br=0); s["lit"] = 1.; o = (1010 - 556 * k + 3 * math.sin(t * 2.2), 446 - 322 * k + 5 * math.sin(t * 3.1) * (1 - g)); tx = Tex(T, 24); T.place(k, o); T.im[:] = hexc("2a150b"); woman(T, s, tx, "L")
    up, lo, cr = [np.array(q, float) for q in EYES_W[0][1:4]]; hatch(T, (552, 318), (150, 84), (300, 210)); gx, gy = 58 * g - 6 * (1 - g), 12 * (1 - g); U = up * (1 - b * .97) + lo * b * .97; L = lo + [0, -3 * (1 - g)]; o_ = np.vstack([spline(U, 60), spline(L, 60)[::-1]]); m = T.mask(o_, False, .6); cr = cr + [0, 18 * b]
    V, R = T.new(.68), T.new(); T.tint(V, cr, -.34, 20, 2, (.1, .1)); T.tint(V, U, -.20, 3, 18, (.05, .05)); T.blob(V, (552, (cr[2, 1] + U[2, 1]) / 2), (70, 16), .22); T.blob(R, (640, 300), (50, 30), .4); flesh(T, V, T.mask(np.vstack([spline(cr, 60), spline(U, 60)[::-1]]), False, 1.) * .96, R, tx)
    for i in range(26): u = (i + .5) / 26; a, c = spline(cr, 60)[int(u * 59)], spline(U, 60)[int(u * 59)]; T.line([a + (c - a) * .12, (a + c) / 2 + [3, 0], a + (c - a) * .86], 1.0, ramp(np.array(.94 if i % 2 else .40), FLESH), .28, (.3, .3), 8)
    E = T.new(.80); T.tint(E, U, -.50, 26, 1, (.05, .05)); T.blob(E, L[0], (34, 34), -.25); T.blob(E, L[-1], (40, 32), -.25); c = ramp(np.clip(E, 0, 1), [(0., "2a1c10"), (.35, "77654a"), (.65, "b7a57e"), (1., "efe3bf")]); T.lay(c, m); w = T.new(); T.blob(w, L[0], (26, 18), .85); T.lay(hexc("b0604a"), w * m)
    r = np.random.default_rng(3)
    for i in range(16): a = L[0] if i % 2 else L[-1]; d = 1 if i % 2 else -1; T.line([a + A(d * 8, r.normal(-8, 8)), a + A(d * r.uniform(24, 44), r.normal(-12, 9)), a + A(d * r.uniform(50, 84), r.normal(-14, 12))], .9, hexc("a83a26"), .55, (.1, .7), 10, m)
    p = A(552 + gx, 320 + gy); y, x = np.mgrid[0:T.h, 0:T.w].astype(np.float32); q = T.P([p])[0]; R = 46 * T.k; d = np.hypot((x - q[0]) / (.94 - .12 * g), y - q[1]); an = np.arctan2(y - q[1], x - q[0]); iris = sm(R + 1.4, R - 1.4, d); fib = .5 * np.sin(an * 61 + 3 * np.sin(an * 9)) + .5 * np.sin(an * 97 + d / R * 3); col = ramp(np.clip(.34 + .45 * sm(-R, R, (y - q[1]) + .3 * (x - q[0])) + .13 * fib * sm(.42, .6, d / R), 0, 1), [(0., "160b05"), (.5, "5a3419"), (1., "b9874c")]); col *= (1 - .82 * sm(R * .74, R, d))[..., None]; pr = R * (.44 - .06 * g); col = col * (1 - sm(pr + 1.2, pr - 1.2, d)[..., None]); T.lay(col, iris * m)
    wx, wy = q[0] - R * .52, q[1] - R * .46; win_ = [(wx + a * R * .24, wy + b_ * R * .26) for a, b_ in ((-1, -1), (1, -.86), (1, .92), (-1, 1))]; mk = np.zeros((T.h, T.w), np.uint8); cv2.fillPoly(mk, [np.round(np.array(win_) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); mk = mk.astype(np.float32) / 255 * m; mk *= 1 - (np.abs(x - wx) < R * .02) * .8; mk *= 1 - (np.abs(y - wy) < R * .02) * .8; T.lay(hexc("fff6dc"), mk * .9)
    wet = T.new(); T.tint(wet, L + [0, -4], .95, 3, 7, (.1, .1)); T.im += (hexc("fff3d2") - T.im) * (np.clip(wet, 0, 1) * .6 * m)[..., None]; T.line(L, 3.6, hexc("c98a68"), .8, (.1, .1)); T.line(L + [0, 5], 1.8, BROWN, .7, (.2, .2)); T.line(U, 7.5, DARK, .95, (.2, .1)); T.line(cr, 2.2, BROWN, .75, (.3, .3))
    qU, qL = spline(U, 90), spline(L, 90)
    for i in range(3, 90, 2): u = i / 89; e = (u - .38) * 1.15; j = math.sin(i * 7.3); dr = b; a = qU[i]; ln = 40 + 12 * math.sin(u * 3.0) + 5 * j; T.line([a, a + A(ln * .42 * e, -ln * .38 + dr * ln * .72), a + A(ln * 1.0 * e + 2 * j, -ln * .86 + dr * ln * 1.30)], 2.5, DARK, .92, (0, .85), 10)
    for i in range(10, 86, 4): u = i / 89; e = (u - .42); a = qL[i]; T.line([a + [0, 2], a + A(10 * e, 9), a + A(26 * e, 17 + 3 * math.sin(i))], 1.5, DARK, .7, (0, .85), 8)
    # the tear: it swells, it hesitates, it goes. professional work
    v = ease(t, 1.1, 2.25); dy = 0 if t < 2.4 else 150 * (t - 2.4) ** 1.7; c = A(540 + 5 * math.sin(dy * .03), 372 + 10 * v + dy)
    if dy > 0: tr = [(540 + 5 * math.sin(q * .03), 374 + q) for q in np.linspace(0, min(dy, 300), 20)]; T.line(tr, 9, hexc("7a4d22"), .35, (.05, .05)); T.line([(a + 2, b_) for a, b_ in tr], 3, hexc("fff3d2"), .7, (.05, .05))
    if v > .02:
        w_, h_ = 11 * v + 2, 15 * v + 3; dp = [(c[0], c[1] - h_ * 1.5), (c[0] + w_ * .62, c[1] - h_ * .4), (c[0] + w_, c[1] + h_ * .4), (c[0], c[1] + h_), (c[0] - w_, c[1] + h_ * .4), (c[0] - w_ * .62, c[1] - h_ * .4)]; V = T.new(.60); T.blob(V, tuple(c + [w_ * .3, h_ * .45]), (w_ * .7, h_ * .4), .38); T.blob(V, tuple(c - [w_ * .2, h_ * .5]), (w_ * .8, h_ * .4), -.2); T.paint(V, FLESH, T.mask(dp, soft=.5)); T.line(dp + dp[:1], 1.5, BROWN, .8, (0, 0), 50); T.line([tuple(c + [-w_ * .4, -h_ * .3]), tuple(c + [-w_ * .5, h_ * .2])], 3.2, hexc("ffffff"), .95, (.1, .1), 6)
@shot("S02")
def S02(T, t, f):
    """A match, a cigarette, a mouth. "Dipende." """
    k = 1.42; o = (1260 - 395 * k, 372 - 695 * k); m = mouth("LIDIA", f); s = S(t, lit=1., m=m * .8, part=.35 + .3 * ease(t, 3.2, 3.5), br=0, yaw=2 * math.sin(t)); T.im[:] = hexc("191512"); lidia_bust(T, k, o, False, s); a = 12 + 1.2 * math.sin(t * 2) + 6 * ease(t, 3.55, 3.8); L_ = 470; tip = A(1190, 392) + A(-L_ * math.cos(math.radians(a)), L_ * math.sin(math.radians(a))); gone = ease(t, 3.05, 3.25)
    if t < 3.2: root = A(1190, 392)
    else: root = A(1190, 392) + A(-60, 160) * ease(t, 3.2, 3.6); tip = root + tip - A(1190, 392)
    flat(T); d = (tip - root) / np.linalg.norm(tip - root); sleeve(T, [root, (root + tip) / 2, tip], [23, 23, 22], LINEN, .66, None, 0, edge=BROWN, amp=0); sleeve(T, [root, root + d * 60, root + d * 130], [24, 24, 24], OCHRE, .92, None, 0, edge=BROWN, amp=0); q = oval(tip, 9, 22, 12, math.radians(-a)); T.paint(.7, LINEN, T.mask(q, soft=.5)); T.line(q + q[:1], 2.4, BROWN, .8, (0, 0), 30)
    lit = ease(t, 1.75, 2.1); on = ease(t, .02, .22) * (1 - ease(t, 2.9, 3.12)); fl = 1 + .10 * math.sin(t * 31) + .07 * math.sin(t * 47 + 1); mx = key(t, (0, 520), (.9, 560), (1.5, tip[0] - 22), (2.6, tip[0] - 26), (3.1, 480)); my = key(t, (0, 900), (.5, 720), (1.5, tip[1] + 74), (2.6, tip[1] + 78), (3.1, 900)); ember = lit * (.7 + .5 * math.exp(-((t - 2.3) / .4) ** 2) + .1 * math.sin(t * 13))
    dk = ease(t, 2.95, 3.35)
    light(T, [(mx, my - 90, 560, 2.3 * on * fl, "ffc26a"), (tip[0], tip[1], 150, 1.1 * ember, "ff7a3a")] + ([(1290, 400, 330, .62 * dk * (.85 + .15 * ember), "ff9a62")] if dk > 0 else []), tuple(a + b_ * dk for a, b_ in zip((.035, .040, .055), (.05, .062, .085))))
    flat(T)
    if on > .01:
        sleeve(T, [(mx - 30, my + 330), (mx - 8, my + 120), (mx, my)], [10, 9, 8], WOOD, .8, None, 0); T.paint(.2, WOOD, T.mask(oval((mx, my - 6), 13, 20), soft=.8)); sw = 10 * math.sin(t * 19) + (tip[0] - mx) * .4 * lit
        for sc, c, al in ((1.35, "c8501a", .55), (1.1, "f09030", .85), (.82, "ffd873", .95), (.5, "fffbe0", 1.)): h_ = 170 * sc * fl * on; P_ = [(mx, my + 6), (mx - 30 * sc, my - h_ * .22), (mx - 20 * sc + sw * .3, my - h_ * .60), (mx + sw, my - h_), (mx + 20 * sc + sw * .3, my - h_ * .55), (mx + 30 * sc, my - h_ * .20)]; T.lay(hexc(c) * 1.1, T.mask(P_, soft=2.2) * al)
        glow(T, mx, my - 90, 260, .30 * on * fl, "ff9a3a")
    if lit > 0: T.lay(hexc("ff8a3c") * (.7 + .5 * ember), T.mask(oval(tip, 12, 24, 12, math.radians(-a)), soft=1.) * lit); r = np.random.default_rng(1); [T.line([tip + r.normal(0, 8, 2), tip + r.normal(0, 8, 2)], 4, hexc("2a0d06"), .7 * lit, (0, 0), 2, raw=True) for _ in range(7)]; glow(T, *tip, 90, .30 * ember, "ff6a2a"); smoke(T, tip[0] - 4, tip[1] - 20, t, 420, .55 * lit)
    if t > 3.25: u = t - 3.25; puff(T, (1040 - 300 * u, 380 - 30 * u), (130 + 260 * u, 80 + 130 * u), t, .75 * min(1, u * 5) * math.exp(-u * .5))
def car_window(T, t):
    """Side window of the Alfa: the portico beyond."""
    sky(T, t, 560); portico(T, 0, W, -200, -60, 470, 330, 130, -40 - 6 * t, .42, 40); ground(T, 470, .72)
@shot("S03")
def S03(T, t, f):
    car_window(T, t); seat(T, [(700, 520), (900, 470), (1010, 560), (1030, 900), (640, 900)]); seat(T, [(790, 400), (930, 380), (980, 440), (960, 520), (800, 520), (764, 450)], base=.6); mb, ml = mouth("BIANCA", f), mouth("LIDIA", f); turn_ = ease(t, .15, .6)
    b = S(t + .4, m=mb, b=lid(t, .10, .9, 2.9), lod=.8, brow=.5 * ease(t, 1.2, 1.7), roll=1.5 * math.sin(t * .8), gx=-4); k = .47; o = (1560 + 0, 60); profile(T, k, (1530, 70), True, b, "B", dress_side, 1.); T.place(k, (1530, 70), True, cloth_warp(b, 6)); sleeve(T, [(960, 1330), (900, 1700), (560, 1850), (100, 1760)], [130, 120, 100, 86], BLACK, .5, None, 7, cap=True)
    flat(T); c = [(1880 + 210 * math.cos(a), 800 + 210 * math.sin(a)) for a in np.linspace(math.pi * .95, math.pi * 1.7, 20)]; T.line(c, 30, hexc("0d0a08"), 1., (0, 0)); T.line([(x - 6, y - 7) for x, y in c], 5, hexc("8a8468"), .7, (.2, .2))
    l = S(t, m=ml, b=lid(t, .16, .3, 2.0), smile=.25 * ease(t, 2.7, 3.2), brow=.3 * ease(t, 1.5, 1.8), roll=-2 + 3 * ease(t, 1.45, 1.9), gx=-4); kl = .56; ol = (720, 60); profile(T, kl, ol, True, l, "L", lambda T, s, x: dress_side(T, s, x, True), 1.)
    kh = 29.; hc = (826 + 6 * math.sin(t * 1.7), 860 + 8 * math.sin(t * 1.3) - 40 * ease(t, .1, .7) * (1 - ease(t, 1.0, 1.5))); h = Hand(dict(CIG, slim=.9), (.42, .90, .1), (.62, .05, .78), "R"); g_ = (h.joint(0, 2) + h.joint(1, 2)) / 2; ax_ = unit(h.M @ np.array([.1, .35, 1.])); pp = lambda w: (hc[0] + w[0] * kh, hc[1] - w[1] * kh); hand(T, h, kh, hc); a_, b_, e_ = pp(g_ - ax_ * 1.6), pp(g_ + ax_ * 5.6), pp(g_ + ax_ * 0.)
    flat(T); sleeve(T, [a_, e_, b_], [11.5, 11.5, 11], LINEN, .74, None, 0, edge=BROWN, amp=0); sleeve(T, [a_, ((a_[0] + e_[0]) / 2, (a_[1] + e_[1]) / 2), e_], [11.5, 11.5, 11.5], OCHRE, .9, None, 0, edge=BROWN, amp=0); T.lay(hexc("ff8a3c"), T.mask(oval(b_, 9, 11), soft=.8)); hand(T, h, kh, hc, front=g_[2] + .05); f = lambda p: pp(h.w(p)); cuffed(T, f, kh, (560, 1060), bend=(700, 980), slim=.92); smoke(T, b_[0], b_[1] - 6, t, 520, .6)
    flat(T); stuff(T, [(1500, -60), (2150, 420), (2150, 300), (1640, -60)], STEEL, .5, [([(1560, -30), (2140, 380)], .3, .2, 14, 30)], spline_=False, lit="f1ecd2"); stuff(T, [(-40, -40), (2100, -40), (2100, 26), (1500, 14), (-40, 30)], STEEL, .34, [], spline_=False); stuff(T, [(-40, 812), (2100, 812), (2100, 900), (-40, 900)], STEEL, .54, [([(0, 826), (2048, 826)], .34, .1, 6, 26)], spline_=False, lit="f1ecd2")
def alfa(T, x, y, k, t, heads=True):
    """A blue saloon, 440 cm."""
    shadow(T, [(x - 220 * k, y - 4 * k), (x + 230 * k, y - 4 * k), (x + 250 * k, y + 12 * k), (x - 200 * k, y + 12 * k)], .5, 2.); T.place(k, (x, y)); 
    for c in (-132, 136): T.paint(.24, BLACK, T.mask(oval((c, -30), 31, 31), soft=.4)); T.paint(.7, STEEL, T.mask(oval((c, -30), 15, 15), soft=.4))
    B_ = [(-220, -42), (-222, -66), (-206, -82), (-130, -88), (-84, -94), (-44, -136), (70, -138), (112, -94), (196, -88), (216, -76), (220, -44), (176, -40), (166, -62), (136, -72), (106, -62), (98, -38), (-94, -36), (-102, -60), (-132, -70), (-164, -60), (-174, -38)]; V = T.new(.52); T.tint(V, [(-210, -80), (0, -84), (210, -80)], .34, 3, 9, (0, 0), 6); T.tint(V, [(-200, -44), (200, -42)], -.3, 3, 14, (0, 0), 4); T.paint(V, STEEL, T.mask(B_, False, .5)); T.paint(.2, STEEL, T.mask([(-74, -94), (-40, -128), (8, -130), (8, -94)], False, .4)); T.paint(.2, STEEL, T.mask([(16, -94), (16, -130), (64, -130), (98, -94)], False, .4))
    if heads: T.lay(hexc("b98549"), T.mask(oval((-18, -108), 8, 10), soft=.4)); T.lay(hexc("2f1a0e"), T.mask(oval((-15, -113), 9, 8), soft=.4)); T.lay(hexc("b98549"), T.mask(oval((-50, -106), 7, 9), soft=.4)); T.lay(hexc("170d08"), T.mask(oval((-47, -112), 8, 7), soft=.4))
    T.line(B_ + B_[:1], 2., DARK, .8, (0, 0), raw=True); T.line([(-206, -70), (204, -70)], 2., hexc("f1ecd2"), .8, (0, 0), 4); T.paint(.9, LINEN, T.mask(oval((-214, -72), 6, 7), soft=.4))
@shot("S04")
def S04(T, t, f):
    """The whole cemetery, and the price."""
    sky(T, t, 640, 14); portico(T, 0, W, 372, 432, 676, 154, 48, -30, .36, 12); blocks(T, 1370, 440, 1780, 676, 47, 150, .84, 3); ground(T, 676, .74, 7)
    flat(T); stuff(T, [(610, 160), (694, 160), (694, 676), (610, 676)], OCHRE, .80, [], spline_=False); stuff(T, [(600, 150), (704, 150), (704, 170), (600, 170)], STONE, .8, [], spline_=False); T.im *= (1 - .3 * poly(T, [(694, 372), (740, 432), (740, 676), (694, 676)], 2.))[..., None]; stuff(T, [(1886, 470), (2100, 440), (2100, 690), (1886, 690)], OCHRE, .78, [], spline_=False); cypress(T, 824, 690, 330, t); alfa(T, 1400, 706, .40, t); smoke(T, 1386, 662, t, 170, .8, 4, 2, .5); r = np.random.default_rng(2)
    for i in range(11):
        g_ = i * .37 + .22 * math.sin(i * 7.); x, y = 900 + 62 * i + 95 * t + 34 * math.sin(i * 2.3 + t * .8), 190 + 58 * math.sin(i * 1.9) - 22 * t + 12 * math.sin(t * 2.1 + i); fl = 15 * math.sin(t * 13 + g_ * 9) * (1 if math.sin(t * 1.7 + i * 2.1) > -.35 else .25); T.place(1.); T.line([(x - 21, y - fl * .6), (x - 8, y - 5 - fl * .3), (x, y), (x + 8, y - 5 - fl * .3), (x + 21, y - fl * .6)], 4.6, DARK, .85, (.35, .35), 12)       # swallows, late for Africa
    wx = 205 + 118 * t; wy = 742; figure(T, wx, wy, 150, "m1", "s", S(t, b=.1), walk=t * 1.15, hands="down"); cy = wy - 78 + 2.2 * abs(math.sin(t * 1.15 * 2 * math.pi)); T.place(1.); r = np.random.default_rng(4)
    for a_ in np.linspace(0, 2 * math.pi, 26, endpoint=False):
        q = (wx + 34 + 41 * math.cos(a_) * .72, cy + 41 * math.sin(a_)); T.line([q, (q[0] + 13 * math.cos(a_ + .6), q[1] + 13 * math.sin(a_ + .6))], 6, hexc("24391f"), .95, (.1, .6), 8)
    for a_ in np.linspace(0, 2 * math.pi, 15, endpoint=False):
        q = (wx + 34 + 40 * math.cos(a_) * .72 + r.normal() * 1.5, cy + 40 * math.sin(a_) + r.normal() * 1.5); c_ = hexc("c23a26") if r.random() < .55 else hexc("e6dcc0"); T.line([(q[0] - 5, q[1]), (q[0] + 5, q[1] + .5)], 11, c_, 1., (0, 0), 6); T.line([(q[0] - 3, q[1] + 3), (q[0] + 4, q[1] + 3)], 2.4, c_ * .55, .7, (.3, .3), 6)       # a wreath bigger than its bearer
def bagdark(T, t): T.im[:] = hexc("150b08"); flat(T); seat(T, [(500, -80), (980, -60), (1040, 380), (900, 940), (420, 940)], base=.34); seat(T, [(-80, 300), (460, 200), (560, 940), (-80, 940)], base=.30)
@shot("S05")
def S05(T, t, f):
    bagdark(T, t); flat(T); stuff(T, [(1560, 180), (1720, 110), (2100, 60), (2100, 900), (1500, 900), (1480, 520)], WINE, .46, [([(1600, 240), (1640, 520), (1620, 860)], .2, .3, 60, 60)], lit="c07a62"); T.line([(1560, 180), (1720, 110), (2100, 60)], 20, hexc("d2a640"), 1., (0, 0)); T.line([(1560, 174), (1720, 104), (2100, 54)], 5, hexc("fdf0b4"), .9, (0, 0))
    T._tx = Tex(T); cl = ease(t, 2.5, 2.95); y0 = 6 * math.sin(t * 2); kh = 46.; q = mix(dict(ASK, slim=.92), dict(ASK, slim=.92, ta=34, te=62, t1=24, t2=26), cl); o = (330, 520 + y0); f = lay_hand(T, q, kh, o, (.98, .10, .10), (.06, -.30, -.95), "L"); laid = [(.62, 0), (.95, 1), (1.28, 2), (2.30, 3), (2.42, 4)]
    def pos(i): return A(960 + 24 * i, 470 - 13 * i + y0), -13 + 3.6 * i
    for t0, i in laid:
        if t >= t0 - .03: c, d = pos(i); u = ease(t, t0 - .03, t0 + .09); note(T, c + A(30, -36) * (1 - u), .62, d - 7 * (1 - u), i)
    hand(T, f.h, kh, o, (0, 0, 0), 2.15); cuffed(T, f, kh, (-420, 640 + y0), bend=(-60, 590 + y0), slim=.92)
    nxt = next((i for t0, i in laid if t < t0 + .05), None); tn = laid[nxt][0] if nxt is not None else 0; away = ease(t, 2.5, 2.8)
    if nxt is not None: c, d = pos(nxt); lift = 1 - ease(t, tn - .20, tn); c = c + A(190 * lift, -170 * lift)
    else: c, d = pos(4); lift = 0.
    h = c + A(250, -96) + A(520, -460) * away
    if away < 1: g = pinching(T, 43., tuple(h), (-.80, -.58, -.1), (-.35, .45, .82), thing=(lambda: note(T, tuple(c), .62, d - 7 * lift, nxt)) if nxt is not None else None); cuffed(T, g, 43., (h[0] + 1150, h[1] - 900), bend=(h[0] + 860, h[1] - 650), slim=.95)
    light(T, [(900, 260, 1500, 1.12, "fff0d0")], (.10, .09, .09))
def inlay(T, m, col, dark="2a0f08"):
    """Marble let into gesso: colour, a dark joint above, a light one below."""
    d = max(1, 3 * T.z); up = np.clip(m - np.roll(m, int(round(d)), 0), 0, 1); dn = np.clip(m - np.roll(m, -int(round(d)), 0), 0, 1); T.lay(col, m); T.im[:] = T.im * (1 - .55 * up[..., None]) + hexc(dark) * .55 * up[..., None]; T.im[:] = T.im * (1 - .4 * dn[..., None]) + hexc("fff2cc") * .4 * dn[..., None]
def gesso(T): T.im[:] = ramp(.80 + .03 * T.n(90, 60, 81) + .02 * T.n(6, 6, 82) + .02 * T.n(1.2, 1.2, 83), [(0., "6a5a34"), (.5, "c9ab62"), (.8, "ead08c"), (1., "fbeebc")])
def marble(T, a, b, c, seed): v = T.n(5, 5, seed) * .5 + T.n(1.6, 1.6, seed + 1) * .5 + .6 * sm(.12, .02, np.abs(T.n(60, 24, seed + 2))); return ramp(np.clip(.45 + .16 * v, 0, 1), [(0., a), (.5, b), (1., c)])
PORPHYRY, SERPENT = ("3c0a0c", "7a1a16", "c4614a"), ("0a1c14", "1f4531", "7f9a68")
@shot("S06", vig=.6)
def S06(T, t, f):
    """The title, inlaid like the panels behind Castagno's famous men."""
    c = [.5, 1.0, 1.5, 2.458]; i = sum(t >= q - .001 for q in c); flat(T); red = marble(T, *PORPHYRY, 84); grn = marble(T, *SERPENT, 88)
    def tree(x, by, h): u = np.linspace(0, 1, 40); r = h * .095 * np.sin(np.pi * u ** .62) ** .9; return poly(T, np.vstack([np.c_[x - r, by - u * h], np.c_[x + r, by - u * h][::-1]]), .5)
    if i == 0: gesso(T); inlay(T, letters(T, "LE", 1024, 446, 1010, .10), red)
    elif i == 1: gesso(T); inlay(T, letters(T, "CONDO", 1024, 196, 520, .0), red); inlay(T, letters(T, "GLIANZE", 1024, 648, 410, .0), red)
    elif i in (2, 4):
        T.im[:] = red; b = 610; T.lay(ramp(.82 + .02 * T.n(3, 3, 82), LINEN), poly(T, [(-20, b), (W + 20, b), (W + 20, H + 20), (-20, H + 20)])); m = poly(T, [(420, 370), (1240, 370), (1240, b), (420, b)])
        for j in range(5): m = m * (1 - poly(T, [(488 + j * 150, 442), (572 + j * 150, 442), (572 + j * 150, b + 4), (488 + j * 150, b + 4)]))
        inlay(T, m, ramp(.84 + .02 * T.n(3, 3, 82), LINEN)); inlay(T, tree(1500, b + 2, 500), grn)
    else:
        gesso(T); inlay(T, letters(T, "LE", 1024, 220, 180, .20), red); L_, R_ = letters(T, "CONDOGL", 690, 470, 200, .02), letters(T, "ANZE", 1586, 470, 200, .02); inlay(T, np.maximum(L_, R_), red); inlay(T, tree(1246, 545, 320), grn); inlay(T, poly(T, [(150, 652), (1898, 652), (1898, 660), (150, 660)]), red)
        for x0, y0, x1, y1 in ((40, 36, 2008, 46), (40, 812, 2008, 822), (40, 36, 50, 822), (1998, 36, 2008, 822)): inlay(T, poly(T, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]), grn)
@shot("S07")
def S07(T, t, f):
    """Two women in a compact mirror. Only one of them shows her mouth."""
    P_ = lambda e: [(60 - e, 90 - e), (90, 44 - e), (1024, 26 - e), (1958, 44 - e), (1988 + e, 90 - e), (2000 + e, 430), (1988 + e, 770 + e), (1958, 816 + e), (1024, 832 + e), (90, 816 + e), (60 - e, 770 + e), (48 - e, 430)]; T.im[:] = hexc("23100c"); flat(T); stuff(T, [(-60, -60), (2110, -60), (2110, 920), (-60, 920)], WINE, .44, [([(0, 850), (700, 838), (1500, 846), (2048, 836)], .2, .2, 12, 30)], spline_=False, edge=False); flat(T); m = T.mask(P_(0), soft=.8); keep = T.im.copy()
    sky(T, t, 900); y, x = T.yx(); T.paint(.78 + .04 * T.n(60, 20, 7), OCHRE, sm(286, 290, y)); T.paint(.5, STEEL, sm(262, 264, y) * sm(292, 290, y)); ml, mb = mouth("LIDIA", f), mouth("BIANCA", f)
    b = S(t, m=mb, b=.2, part=.1, lit=-1., yaw=3 * math.sin(t), roll=2, eyes=True); bianca_bust(T, .70, (1290, -330), False, b, False)
    l = S(t, m=ml, b=lid(t, .10, .7, 2.2), gx=key(t, (0, -4), (.8, -4), (1.1, -14), (2.5, -14), (2.75, 6)), gy=key(t, (0, 0), (.9, 0), (1.1, 8), (2.5, 8), (2.75, 0)), brow=.5 * ease(t, 2.6, 2.9), smile=.3 * ease(t, 3.2, 3.5), roll=-3 + 4 * ease(t, 2.5, 2.9), lit=-1.); lidia_bust(T, .56, (760, 40), True, l)
    u = ease(t, .85, 1.35); hx, hy = 1150 + 14 * math.sin(t * 1.4), 1160 - 640 * u; T._tx = Tex(T); g = pinching(T, 33., (hx, hy), (-.66, .74, .05), (.35, .30, .88), "L", thing=lambda: snapshot(T, (hx - 40, hy - 150), .54, -8 + 3 * math.sin(t * 1.4), True)) if u > 0 else None
    if g: cuffed(T, g, 33., (hx + 520, hy + 900), bend=(hx + 500, hy + 640), slim=.95)
    T.im[:] = keep * (1 - m[..., None]) + T.im * m[..., None] * np.array([.93, .96, .92], np.float32); flat(T); q = T.new(); T.tint(q, [(260, 60), (180, 420), (90, 780)], .16, 60, 60); T.im += (hexc("efe2bd") - T.im) * (np.clip(q, 0, 1) * m)[..., None]
    for e, w_, c in ((14, 34, "7a4f15"), (12, 24, "c99a35"), (8, 7, "fdf0b4")): T.line(P_(e) + P_(e)[:1], w_, hexc(c), 1., (0, 0), 200)
    for x_, y_ in ((1024, 6), (1024, 846)): V = T.new(.6); T.blob(V, (x_ - 6, y_ - 6), (10, 10), .4); T.paint(V, GOLD, T.mask(oval((x_, y_), 24, 20), soft=.6))
@shot("F8")
def F8(T, t, f):
    bagdark(T, t); u = ease(t, 0, .22); c = (1010, 440 + 480 * (1 - u) + 4 * math.sin(t * 3)); c = (c[0] + 90, c[1]); T._tx = Tex(T); g = holding(T, 60., (c[0] + 20, c[1] + 170), (-.62, .78, 0), "R", "flesh"); snapshot(T, c, 1.22, -3 + 1.2 * math.sin(t * 2), True); g(); light(T, [(900, 200, 1500, 1.35, "fff0d0")], (.16, .15, .15))
@shot("F7")
def F7(T, t, f):
    """The part that somebody tore away: a hand, a watch, no name."""
    z = 1. + .02 * t; T.view = (z, 0, 0); flat(T); y, x = T.yx(); T.im[:] = ramp(np.clip(.80 - .2 * sm(300, 520, y) + .02 * T.n(30, 6, 5), 0, 1), [(0., "3b5c58"), (.6, "8fae9c"), (1., "dcdcb6")]); T.paint(.72 + .03 * T.n(40, 8, 6), [(0., "8f7443"), (1., "ecd9a2")], sm(640, 652, y))
    for i, q in enumerate((470, 540, 600)): T.line([(-40, q), (500, q + 12 * (-1) ** i), (1100, q - 8), (2100, q + 6)], 7, hexc("e8ead0"), .55, (0, 0), 40)
    stuff(T, [(560, 920), (600, 640), (720, 440), (930, 320), (1200, 280), (1420, 200), (1560, 40), (1580, -80), (2140, -80), (2140, 940), (560, 940)], FLESH, .70, [([(900, 340), (820, 560), (800, 860)], .16, .22, 120, 80), ([(1560, 60), (1640, 220), (1860, 300)], .10, .24, 90, 70), ([(1000, 700), (1300, 760), (1640, 720)], .10, .16, 80, 80)], None, [((1050, 420), (240, 120), .14, -14), ((1900, 600), (260, 340), -.16, 0)], BROWN, 5, lit="fff0cf"); T._tx = Tex(T); f = lay_hand(T, SOFT, 43., (1390, 210), (-.50, -.86, .05), (.05, .22, .97), "L"); watch(T, f, 43.); cuffed(T, f, 43., (1900, -560), SUIT, .55, base=.56, bend=(1700, -260), start=-4.0)
    flat(T); e = [(1716, -30), (1700, 90), (1730, 200), (1704, 330), (1734, 460), (1700, 600), (1726, 730), (1706, 900)]; m = poly(T, e + [(2200, 900), (2200, -30)], .6); T.im *= (1 - .5 * poly(T, [(a + 14, b_) for a, b_ in e] + [(2200, 900), (2200, -30)], 6.))[..., None]; T.lay(ramp(.20 + .05 * T.n(50, 40, 9), LEATHER), poly(T, [(a + 22, b_) for a, b_ in e] + [(2200, 900), (2200, -30)], .6)); T.line(e, 26, hexc("efe5c4"), 1., (0, 0)); T.line([(a - 12, b_) for a, b_ in e], 3, EDGE, .5, (0, 0)); T.line([(a + 13, b_) for a, b_ in e], 3, EDGE, .8, (0, 0))                                                     # the tear
    u = ease(t, .10, .55); tap = math.exp(-((t - 1.17) / .07) ** 2) + math.exp(-((t - 1.55) / .07) ** 2) * .7; q = dict(POINT, slim=.95, mcp=(4 + 9 * tap, 72, 78, 82)); c = (330 + 470 * (u - 1) + 24 * tap, 800 - 200 * (u - 1) - 14 * tap); f = lay_hand(T, q, 40., c, (.93, .34, 0), (-.30, .62, .72), "R", "glove"); cuffed(T, f, 40., (c[0] - 900, c[1] + 420), bend=(c[0] - 420, c[1] + 190), slim=.95); T.view = (1., 0, 0)
def legs(T, X, Z, F, hy, eye, ph, kind="m", al=1.):
    """Knees, turn-ups, shoes, at the height of a cat. ph = phase of the step."""
    k = F / Z / 1000; cx, gy = VXN + F * X / Z, hy + F * eye / Z; a, b = math.sin(ph), math.cos(ph); 
    for sd in ((-1, 1) if b > 0 else (1, -1)):
        q = a * sd; lift = max(0., b * sd) * 70 if True else 0; fwd = 1 + .05 * q; T.place(k * fwd, (cx + sd * 105 * k, gy - lift * k)); cl = SUIT if kind == "A" else BLACK
        shadow(T, [(cx + sd * 105 * k - 80 * k, gy - 6 * k), (cx + sd * 105 * k + 90 * k, gy - 6 * k), (cx + sd * 105 * k + 260 * k, gy + 26 * k), (cx + sd * 105 * k, gy + 26 * k)], .45, max(1., 10 * k)); T.place(k * fwd, (cx + sd * 105 * k, gy - lift * k)); up = 16 * lift / 70
        if kind in "mA":
            S_ = [(-52, -4), (-58, -34 - up), (-46, -74), (-24, -112), (24, -112), (46, -74), (58, -34 - up), (52, -4), (0, 6)]; V = T.new(.46); T.blob(V, (-16, -62), (22, 26), .46); T.tint(V, [(-50, -12), (0, -4), (50, -12)], -.2, 6, 14); T.paint(V, GLOVE if kind == "m" else LEATHER, T.mask(S_, soft=.8)); T.line(S_ + S_[:1], 5, DARK, .9, (0, 0), 80); T.line([(-54, -6), (0, 4), (54, -6)], 9, DARK, .9, (0, 0)); w = 0 if kind == "m" else 6
            for y_ in (-84, -98): T.line([(-16, y_), (16, y_ + 4)], 4, hexc("5a5f58"), .7, (.1, .1), 4)
            sleeve(T, [(-sd * 30, -1100), (-sd * 6 + 10 * q, -520), (0, -88 - up * .5)], [112, 92, 128], cl, .44 if kind == "m" else .52, None, 5, 3 + sd, amp=.26)
        else:
            S_ = [(-34, 0), (-38, -40 - up), (-26, -84), (26, -84), (38, -40 - up), (34, 0), (0, 8)]; V = T.new(.44); T.blob(V, (-10, -46), (16, 20), .5); T.paint(V, GLOVE, T.mask(S_, soft=.8)); T.line(S_ + S_[:1], 5, DARK, .9, (0, 0), 80); sleeve(T, [(-sd * 34, -640), (-sd * 14, -330), (0, -70)], [74, 64, 36], FLESH, .42, None, 0, edge=BROWN)
    if kind == "B": T.place(k, (cx, gy)); stuff(T, [(-170, -1200), (170, -1200), (196, -900), (176, -520), (0, -500), (-176, -520), (-196, -900)], BLACK, .42, [([(-60, -1100), (-50, -800), (-70, -520)], .24, .24, 40, 40), ([(70, -1100), (60, -800), (80, -520)], .24, .24, 40, 40)], lit="93a09a")
VXN = 960.
@shot("N14")
def N14(T, t, f):
    """The procession comes at us, seen by the pavement. The coffin does not stop."""
    F, hy, eye = 2760., 452., .125; sky(T, t, hy); hills(T, hy); cam = (VXN, hy, F, eye); y, x = T.yx(); low_wall(T, cam, 6, 80, 60, 2.6); cypress(T, 1560, hy + 4, 300, t); cypress(T, 1920, hy + 5, 390, t, 1); T.paint(.74 + .05 * T.n(70, 9, 8) + .03 * T.n(4, 1.6, 9) - .16 * np.clip((y - hy) / 400, 0, 1), STONE, sm(hy + 3.4, hy + 5, y)); flat(T); blocks(T, -40, -60, 470, hy + 14, 76, 260, .70, 5); T.im *= (1 - .25 * poly(T, [(470, -60), (500, -60), (500, hy + 8), (470, hy + 14)], 1.))[..., None]
    for Z in 1.3 * 1.5 ** np.arange(9): q = at(cam, 0, 0, Z)[1]; seg(T, (-300, q), (W + 300, q), 2.2, EDGE, .30)
    for X_ in np.arange(-4.2, 4.3, .84): seg(T, at(cam, X_, 0, .5), at(cam, X_, 0, 60), 2.2, EDGE, .30)
    v = .75; h = .6827; ph = lambda off=0.: math.pi * (t - 1.375 + off) / h; Zc = 6.55 - v * t; o = []
    P_ = lambda t0, X_, kd, off=0.: o.append((.36 + v * (t0 - t), lambda Z: legs(T, X_, Z, F, hy, eye, ph(off), kd)))
    for t0, X_ in ((.92, -.34), (1.25, .33), (2.45, .36), (3.15, -.42), (4.10, .44)): P_(t0, X_, "m", .1 * X_)
    for dz, X_, kd in ((.25, -.66, "m"), (.30, .68, "m"), (.95, -.72, "m"), (1.0, .74, "m"), (1.5, 1.12, "B"), (.7, -1.28, "A"), (1.9, -.5, "m"), (2.2, .6, "m")): o.append((Zc + dz, lambda Z, X_=X_, kd=kd: legs(T, X_, Z, F, hy, eye, ph(.42 * h if kd == "A" else 0), kd)))
    def cart(Z):
        k = F / max(Z, .2) / 1000; cx, gy = VXN + 6 * math.sin(math.pi * t / h) * min(1, k), hy + F * eye / Z; shadow(T, [(cx - 420 * k, gy - 8 * k), (cx + 430 * k, gy - 8 * k), (cx + 560 * k, gy + 40 * k), (cx - 380 * k, gy + 40 * k)], .6, max(1, 12 * k)); T.place(k, (cx, gy)); sw = 7 * math.sin(t * 4.6)
        C = [(-235, -640), (-300, -790), (-262, -900), (-190, -985), (190, -985), (262, -900), (300, -790), (235, -640)]; V = T.new(.46); T.tint(V, [(-262, -900), (262, -900)], .3, 14, 30, (0, 0), 6); T.blob(V, (-120, -830), (150, 90), .16); V += .05 * T.n(16, 2, 21); T.paint(V, WOOD, T.mask(C, False, .6)); T.line(C + C[:1], 8, DARK, .9, (0, 0), raw=True); T.line([(-262, -900), (262, -900)], 6, DARK, .8, (0, 0), 4)
        q = [(-172, -850), (172, -850), (172, -742), (-172, -742)]; T.paint(.86, LINEN, T.mask(q, False, .5)); T.line(q + q[:1], 13, hexc("c99a35"), 1., (0, 0), raw=True); T.line(q + q[:1], 3, hexc("fdf0b4"), .9, (0, 0), raw=True); T.lay(hexc("1a100a"), letters(T, "VITTORIO", cx, gy - 794 * k, 56 * k, .06, ROMAN))
        V = T.new(.36)
        for i, X_ in enumerate(np.linspace(-350, 350, 9)): T.tint(V, [(X_, -640), (X_ + 10 + sw, -320), (X_ * 1.08 + sw * 2, 0)], .32 * (1 - .5 * i / 8), 40, 8, (.05, 0), 16)
        D_ = [(-372, -640), (372, -640), (392 + sw, -10), (200 + sw, -22), (0 + sw, -6), (-200 + sw, -20), (-392 + sw, -8)]; T.paint(V, BLACK, T.mask(D_, False, .8)); T.line([(-372, -634), (372, -634)], 22, hexc("c99a35"), 1., (0, 0), 4); T.line([(-372, -641), (372, -641)], 5, hexc("fdf0b4"), .9, (0, 0), 4)
        for X_ in np.linspace(-366, 366, 38): T.line([(X_, -624), (X_ + 1, -596)], 6, hexc("a97c25"), .9, (0, .2), 4)
        T.line([(-372, -640), (-392 + sw, -8)], 6, DARK, .8, (0, 0), 4); T.line([(372, -640), (392 + sw, -10)], 6, DARK, .8, (0, 0), 4)
    o.append((Zc, cart))
    for Z, fn in sorted(o, key=lambda q: -q[0]):
        if .30 < Z < 12: fn(Z)
    d = ease(t, 7.15, 7.6); T.im *= 1 - .97 * d
@shot("S09")
def S09(T, t, f):
    """She looks at the road; the mirror looks at her."""
    cam = (900., 470., 900., 1.3); court(T, t, cam, ((-4.6, 24, 7.5), (-1.2, 25, 8.2), (4.9, 26, 8.8), (9.2, 25, 7.6)), False); flat(T); stuff(T, [(-40, -40), (2100, -40), (2100, 60), (1100, 34), (-40, 74)], LEATHER, .30, [], spline_=False)
    mb, ml = mouth("BIANCA", f), mouth("LIDIA", f); g = ease(t, 2.9, 3.2) * (1 - ease(t, 3.9, 4.2)); T.im *= np.array([1, 1, 1], np.float32); b = S(t, m=mb, b=lid(t, .12, 1.0, 3.4), gx=-3, brow=.4 * ease(t, 4.2, 4.6), roll=1.2 * math.sin(t * .7), part=.1); profile(T, .84, (810, 10), True, b, "B", dress_side, 1.)
    c = A(1510, 330); R = lambda e: [(c[0] - 400 - e, c[1] - 90), (c[0] - 370 - e, c[1] - 150 - e), (c[0], c[1] - 176 - e), (c[0] + 380 + e, c[1] - 160 - e), (c[0] + 420 + e, c[1] - 100), (c[0] + 412 + e, c[1] + 100), (c[0] + 370 + e, c[1] + 156 + e), (c[0], c[1] + 172 + e), (c[0] - 372 - e, c[1] + 146 + e), (c[0] - 404 - e, c[1] + 88)]
    flat(T); T.line([(1520, 20), (1524, 160)], 40, hexc("17181a"), 1., (0, 0), 4); stuff(T, R(20), GLOVE, .5, [], None, []); m = T.mask(R(0), soft=.7); keep = T.im.copy(); T.im[:] = ramp(np.full((T.h, T.w), .42, np.float32) + .05 * T.n(60, 40, 7), LEATHER); flat(T); stuff(T, [(1760, 100), (2000, 90), (2000, 560), (1800, 560)], STEEL, .62, [], spline_=False)
    lk = key(t, (0, -10), (1.1, -10), (1.3, 10), (2.7, 10), (2.9, -8), (3.9, -8), (4.1, 4)); l = S(t, m=ml, b=lid(t, .10, .6, 2.6, 5.0), gx=lk, gy=6 * (g > .5), brow=.7 * ease(t, 2.9, 3.2), roll=-2 + 3 * math.sin(t * .8), yaw=8 * math.sin(t * .6), lit=1., smile=.2 * g); lidia_bust(T, .42, (1270, 182), False, l); T.im[:] = keep * (1 - m[..., None]) + T.im * m[..., None] * np.array([.92, .96, .94], np.float32); flat(T); T.line(R(8) + R(8)[:1], 8, hexc("cfd2bd"), .8, (0, 0), 160); T.line(R(22) + R(22)[:1], 5, DARK, .9, (0, 0), 160)
    flat(T); stuff(T, [(-40, 806), (1100, 770), (2100, 800), (2100, 920), (-40, 920)], LEATHER, .32, [], None, lit="d9985a", spline_=False)
@shot("S10")
def S10(T, t, f):
    """ "Non sarebbe mai mancata." """
    flat(T); T.im[:] = ramp(.74 + .04 * T.n(90, 20, 8), STONE); y, x = T.yx(); T.paint(.82, OCHRE, sm(330, 336, y) * sm(420, 414, y)); seat(T, [(-60, 480), (900, 440), (2100, 480), (2100, 920), (-60, 920)], base=.46); seat(T, [(1330, 250), (1560, 220), (1650, 330), (1620, 560), (1300, 560), (1270, 380)], base=.6); T.im *= (1 - .3 * poly(T, [(1270, 500), (1660, 500), (1700, 640), (1240, 640)], 30.))[..., None]
    stuff(T, [(1660, -60), (1790, -60), (2100, 860), (2100, 920), (1900, 920)], STEEL, .52, [([(1720, -40), (1980, 880)], .3, .24, 22, 50)], spline_=False, lit="f1ecd2"); u = ease(t, .22, .95); mb = mouth("BIANCA", f); s = S(t, m=mb, b=lid(t, .10 + .45 * (1 - ease(t, .3, .9)), 1.2), lit=1., roll=3 * (1 - u), brow=.3 * ease(t, 1.9, 2.3), part=.12); k, o = .60, (640, 70); bianca_bust(T, k, o, False, s, False)
    dy = 640 * (1 - u); dx = -20 * (1 - u); w = bianca_warp(s); r_ = 8 * (1 - u); T._tx = Tex(T); T.place(k, o, False, lambda p: w(p + [dx, dy])); glasses(T, S(t, refl="court")); gone = ease(t, 1.05, 1.45)
    if gone < 1:
        for sx, px in ((1, (770, 300)), (-1, (120, 300))): q = w(np.array([px], float) + [dx, dy])[0] * k + o + A(sx * 300 * gone, 640 * gone); f = pinching(T, 29., tuple(q), (-.62 * sx, .78, .08), (.42 * sx, .22, .88), "L" if sx > 0 else "R"); cuffed(T, f, 29., (q[0] + sx * 420, q[1] + 860), bend=(q[0] + sx * 440, q[1] + 560), slim=.95)
