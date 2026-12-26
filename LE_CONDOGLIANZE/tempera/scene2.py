"""From the run to the coffin to the last line. t = seconds in the shot, f = second of the film."""
from attrezzi import *
NAVY = [(0., "05070b"), (.30, "0e1622"), (.55, "1d2c40"), (.75, "3a4e66"), (.90, "6e8395"), (1., "a9b6b8")]
COURT = (1024., 380., 1150., 1.6)
def yard(T, t, cam=COURT, trees=((5.6, 29, 8.2), (10.2, 27, 9.8), (-9.5, 26, 8.8)), side=False): court(T, t, cam, trees, side)
def porch(T, key_, top=-60, low=20, gr=560, bay=430, pier=150, first=-60, lat=.40, joints=7): back(T, key_, lambda: (portico(T, 0, W, top, low, gr, bay, pier, first, lat, 34), ground(T, gr, .74, joints)))
# ---------------------------------------------------------------- seen from the sky
def above(T, x, y, k, ang, who="m1", walk=None, arms=0., ln=250., look=0.):
    """A person from straight above: a head, two shoulders and a shadow that tells the rest."""
    kd, hr, cl = WHO[who]; sd = A(-.80, .60) * ln * k; n = A(.60, .80) * 17 * k; c = A(x, y); shadow(T, [tuple(c + n), tuple(c + sd * .84 + n * 1.1), tuple(c + sd * .87 + n * .5), tuple(c + sd + n * .45), tuple(c + sd + -n * .45), tuple(c + sd * .87 - n * .5), tuple(c + sd * .84 - n * 1.1), tuple(c - n)], .52, 1.6)
    T.place(k, (x, y), False, rot(ang)); a = 0. if walk is None else math.sin(walk)
    for e in (-1, 1): p = 22 * a * e; T.paint(.36, BLACK, T.mask([(p - 6, e * 9 - 5), (p + 17, e * 9 - 5), (p + 21, e * 9), (p + 17, e * 9 + 5), (p - 6, e * 9 + 5)], soft=.5))
    for e in (-1, 1):
        sw = -20 * a * e; P_ = [(0, e * 23), (12 + sw * .4 + 14 * arms, e * (29 - 4 * arms)), (6 + sw + 46 * arms, e * (25 - 8 * arms))]; sleeve(T, P_, [8, 7, 5], cl, .50, None, 2, cap=True); q = oval(A(*P_[-1]) + A(5, 0), 6, 4.4); T.paint(.7, GLOVE if who == "B" else FLESH, T.mask(q, soft=.4))
    B_ = [(9, -25), (13, 0), (9, 25), (-4, 27), (-13, 16), (-14, 0), (-13, -16), (-4, -27)]; V = T.new(.46); T.blob(V, (3, -14), (12, 12), .30); T.paint(V, cl, T.mask(B_, soft=.5)); T.line(B_ + B_[:1], 2., DARK, .8, (0, 0)); T.place(k, (x, y), False, rot(ang + look)); T.paint(.66, FLESH, T.mask([(9, -3), (15, 0), (9, 3)], soft=.3)); V = T.new(.42); T.blob(V, (1, -5), (6, 6), .34); h_ = oval((0, 0), 11.5, 9.5); T.paint(V, hr, T.mask(h_, soft=.4)); T.line(h_ + h_[:1], 1.7, DARK, .85, (0, 0), 40)
    if kd in ("bun", "shades"): q = oval((-12, 0), 5, 5.5); T.paint(V, hr, T.mask(q, soft=.4)); T.line(q + q[:1], 1.4, DARK, .8, (0, 0), 24)
    if kd == "loose": P_ = [(5, -10), (-6, -14), (-20, -10 + 5 * a), (-25, 2 * a), (-20, 10 + 5 * a), (-6, 14), (5, 10)]; T.paint(V, hr, T.mask(P_, soft=.5)); [T.line([(6, i * 1.6), (-8, i * 2.4), (-22, i * 1.7 + 4 * a)], 1.4, ramp(np.array(.62 if i % 2 else .16), hr), .7, (.1, .3), 8) for i in range(-5, 6)]
@shot("N3")
def N3(T, t, f):
    """The only one who runs."""
    k = 1.75; hit = 4.22; ku = max(0., 1 - abs(t - hit - .06) / .10) if t > hit - .03 else 0.
    def bg():
        T.im[:] = 0; y, x = T.yx(); T.paint(.80 + .05 * T.n(70, 50, 8) + .03 * T.n(4, 2, 9), STONE, np.ones((T.h, T.w), np.float32)); r = np.random.default_rng(6)
        for i in range(-1, 12):
            for j in range(-1, 8): X, Y = i * 210 - 40 + 60 * (j % 2), j * 128 - 30; T.paint(.80 + r.normal(0, .035) + .05 * T.n(70, 50, 8) + .03 * T.n(4, 2, 9), STONE, poly(T, [(X, Y), (X + 210, Y), (X + 210, Y + 128), (X, Y + 128)], .3)); seg(T, (X, Y), (X + 210, Y), 2, EDGE, .38); seg(T, (X, Y), (X, Y + 128), 2, EDGE, .38)
        for a in (-300, 660): shadow(T, [(a + 640, -20), (a + 1000, -20), (a + 180, 880), (a - 180, 880)], .50, 1.2)
    back(T, "N3", bg); cx, cy = 1420, 250 + 5 * ku; flat(T); shadow(T, [(cx - 190, cy - 50), (cx + 190, cy + 66), (cx + 130, cy + 112), (cx - 260, cy + 112)], .5, 2.)
    for i, (x, y, a, w) in enumerate(((150, 120, 20, "m1"), (330, 70, 25, "m2"), (250, 260, -5, "m1"), (450, 200, 10, "m3"))):
        above(T, x, y, k, a, w); T.place(k, (x, y), False, rot(a))
        if i == 1: q = oval((26, 4), 17, 17); stuff(T, q, GOLD, .6, [], None, [((20, -4), (10, 10), .3, 0)]); T.paint(.2, GOLD, T.mask(oval((26, 4), 8, 8)))
        if i == 3: stuff(T, [(18, -26), (42, -26), (42, 26), (18, 26)], RED, .5, [], None, [((28, -10), (12, 14), .3, 0)], spline_=False); T.line([(18, -26), (18, 26)], 3, hexc("e8d9a8"), 1, (0, 0)); T.line([(42, -26), (42, 26)], 3, hexc("e8d9a8"), 1, (0, 0))
        if i in (0, 2): T.line([(14, 0), (52, 3)], 5, hexc("d9b154"), 1, (0, 0)); T.paint(.7, GOLD, T.mask(oval((56, 3), 9, 11), soft=.4))
    for x, y, a, w in ((cx - 225, cy - 62, 14, "m1"), (cx - 225, cy + 62, -14, "m2"), (cx + 225, cy - 62, 166, "m3"), (cx + 225, cy + 62, 194, "m1")): above(T, x, y, k, a, w, look=(25 if x < cx else -25) * ease(t, 3.2, 3.8))
    T.place(k, (cx, cy)); B_ = [(-106, -26), (-92, -37), (92, -37), (106, -26), (106, 26), (92, 37), (-92, 37), (-106, 26)]; stuff(T, B_, WOOD, .52, [([(-96, -18), (96, -18)], .24, .10, 5, 7), ([(-96, 20), (96, 20)], .1, .2, 5, 7)], None, [], spline_=False); T.line([(-92, -26), (92, -26), (92, 26), (-92, 26), (-92, -26)], 1.6, DARK, .7, (0, 0), raw=True); flat(T); flowers(T, cx, cy + 50, 125, 100, 60, 13, 3, 3 * ku)
    for i, (x, y, a, w) in enumerate(((1790, 90, 176, "w1"), (1880, 210, 182, "m2"), (1770, 330, 192, "v"), (1980, 110, 180, "m3"), (1960, 330, 190, "w2"), (1890, 450, 200, "w3"))): above(T, x, y, k, a, w, look=-20 * ease(t, 3.0, 3.6) * (i % 2))
    above(T, 830, 150, k, 8, "B", look=key(t, (0, 0), (1.5, 0), (4.0, 14)))
    t0 = 1.0; u = np.clip((t - t0) / (hit - t0), 0, 1); p = A(900, 1010) + (A(1404, 372) - A(900, 1010)) * u ** 1.12; a = math.degrees(math.atan2(-638, 504)) if t < hit else -90 + 8 * math.exp(-(t - hit) * 3); arms = ease(t, 2.5, 3.0) * (1 if t >= hit else .75 + .25 * math.sin(t * 13)); above(T, *(p + A(0, -10) * ease(t, hit, hit + .08)), k, a, "L", (t * 2 * math.pi * 1.75) if t < hit else None, arms)
    if t > hit: r = np.random.default_rng(9); u = t - hit; [T.lay(hexc("c2382c" if i % 3 else "f1e7c9"), T.mask(oval((cx + r.normal(0, 60) + r.normal(0, 150) * min(u, .3), cy + 40 + abs(r.normal(0, 130)) * min(u, .3)), 5, 3.4, 8, r.uniform(0, 3)), soft=.5)) for i in range(16)]
# ---------------------------------------------------------------- the band stops
def drummer(T, t, st, head_, hold, drum=0.):
    k, o = .42, (1090, 70); s = dict(st, hair=DARKHAIR, cloth=NAVY, tie=BLACK); T._tx = Tex(T); alberto_bust(T, k, o, False, s); T.place(k, o, False, head_warp(s)); stuff(T, [(30, 60), (0, -70), (-30, -190), (60, -300), (300, -372), (640, -392), (980, -352), (1230, -230), (1250, -170), (1160, -60), (1130, 60), (900, -10), (560, -30), (240, 0)], NAVY, .52, [([(60, -240), (600, -300), (1200, -190)], .24, .2, 40, 50)], None, [((400, -300), (240, 60), .2, 0)], lit="a9b6b8"); T.line([(26, 40), (240, -20), (560, -52), (900, -32), (1132, 40)], 46, hexc("8e1f17"), 1., (0, 0), 60); T.line([(26, 14), (240, -46), (560, -78), (900, -58), (1134, 14)], 9, hexc("e2bd68"), .95, (0, 0), 60); stuff(T, [(30, 66), (200, 6), (480, -14), (700, 30), (720, 78), (560, 140), (300, 172), (90, 150), (10, 110)], GLOVE, .5, [], None, [((300, 60), (190, 34), .4, -8)]); T.paint(.7, GOLD, T.mask(oval((390, -130), 62, 62), soft=.6)); T.line(oval((390, -130), 62, 62) + [(452, -130)], 6, DARK, .7, (0, 0))
    c = (690, 660); w = 6 * drum; flat(T); L_ = oval((c[0] + 150, c[1] - 14), 360, 366, 40); R_ = oval(c, 372, 378, 40); stuff(T, L_, RED, .46, [], None, []); stuff(T, [(c[0], c[1] - 378), (c[0] + 150, c[1] - 380), (c[0] + 150, c[1] + 352), (c[0], c[1] + 378)], RED, .5, [([(c[0] + 60, c[1] - 380), (c[0] + 90, c[1])], .2, .2, 40, 40)], None, [], spline_=False)
    for i in range(9): a = -1.45 + i * .36; T.line([(c[0] + 374 * math.cos(a), c[1] + 380 * math.sin(a)), (c[0] + 150 + 360 * math.cos(a + .1), c[1] - 14 + 366 * math.sin(a + .1))], 8, hexc("eadcb4"), .95, (0, 0), 4)
    V = T.new(.86); T.blob(V, (c[0] - 130, c[1] - 130), (240, 240), .10); T.blob(V, (c[0] + 160, c[1] + 160), (260, 260), -.18); V += .03 * T.n(40, 40, 7); T.paint(V, LINEN, T.mask(R_, soft=.6)); 
    for i in range(int(3 * drum + .99)): T.line(oval((c[0] + w * (-1) ** i, c[1] - 30), 90 + 80 * i, 92 + 82 * i, 30) + [(c[0] + w * (-1) ** i + 90 + 80 * i, c[1] - 30)], 4, hexc("a98c5a"), .5 * drum, (0, 0), 90)
    T.lay(hexc("9a2219"), letters(T, "SOCIETÀ", c[0] - 20 + w, c[1] - 116, 92, .04)); T.lay(hexc("9a2219"), letters(T, "FILARMONICA", c[0] - 20 - w, c[1] + 4, 82, .0)); T.line(R_ + R_[:1], 26, hexc("b98a3c"), 1., (0, 0), 200); T.line([(x - 4, y - 5) for x, y in R_ + R_[:1]], 6, hexc("f3dfa4"), .8, (0, 0), 200); T.line([(c[0] + 388 * math.cos(a), c[1] + 394 * math.sin(a)) for a in np.linspace(0, 6.283, 60)], 4, DARK, .8, (0, 0), 200)
    hx = A(*hold); q = dict(FIST); sd = A(*head_) - hx; d_, n_ = round_stick((-.90, .16, .15), (sd[0], -sd[1], 0), "L"); h = Hand(q, d_, n_, "L"); kh = 25.; ax_ = h.w((0, 7.4, -2.5)); pp = lambda p: (hx[0] + (p[0] - ax_[0]) * kh, hx[1] - (p[1] - ax_[1]) * kh); flat(T); u = sd / np.linalg.norm(sd); T.line([tuple(hx - u * 90), tuple(A(*head_))], 17, DARK, .95, (0, 0), 4); T.line([tuple(hx - u * 90), tuple(A(*head_))], 12, hexc("b0783a"), 1., (0, 0), 4); V = T.new(.78); T.blob(V, (head_[0] - 16, head_[1] - 18), (34, 34), .2); T.blob(V, (head_[0] + 24, head_[1] + 26), (40, 40), -.3); V += .06 * T.n(4, 4, 9); m = oval(head_, 56, 54); T.paint(V, LINEN, T.mask(m, soft=1.2)); T.line(m + m[:1], 4, EDGE, .8, (0, 0), 60)
    hand(T, h, kh, hx, ax_); fn = lambda p: pp(h.w(p)); cuffed(T, fn, kh, (1580, 830), NAVY, .3, bend=(1350, 790), base=.5)
@shot("N2")
def N2(T, t, f):
    """Even the bass drum looks up."""
    porch(T, "N2", -60, -20, 520, 520, 170, 120, .44); a = key(t, (0, 0), (.16, 1), (.45, .86), (1.5, .9)); s = S(t, b=lid(t, .10 - .06 * ease(t, .2, .4), 1.1), gx=key(t, (0, -6), (.25, 12), (1.5, 12)), brow=.9 * ease(t, .15, .4), part=.3 * ease(t, .3, .6), sad=.2, yaw=6 * ease(t, .1, .5)); q = 3 * math.sin(t * 24) * math.exp(-t * 2.5); drummer(T, t, s, (700 + 80 * a, 520 - 220 * a + q), (1010 + 20 * a, 520 - 60 * a + q), .7 * math.exp(-t * 5))
@shot("N13")
def N13(T, t, f):
    """Then he puts a full stop."""
    porch(T, "N2", -60, -20, 520, 520, 170, 120, .44); a = key(t, (0, .9), (.36, 1.25), (.62, .5), (.68, -.12), (.90, .45), (1.5, .55)); d = 0 if t < .68 else math.exp(-(t - .68) * 3.4); s = S(t, b=lid(t, .20, .70), gx=key(t, (0, 12), (.30, -8), (.95, -8), (1.1, 12)), gy=6 * ease(t, .3, .5) * (1 - ease(t, .95, 1.1)), brow=.4, sad=.5); drummer(T, t, s, (700 + 80 * a, 520 - 220 * a), (1010 + 20 * a, 520 - 60 * a), d)
# ---------------------------------------------------------------- the professional
@shot("S12B")
def S12B(T, t, f):
    """Fifty thousand lire of grief, among the carnations."""
    yard(T, t, (1024., 300., 1150., 1.6)); g = max(0., math.sin(t * 9.5)) * (.6 + .4 * math.sin(t * 2.1)); flat(T); stuff(T, [(-60, -60), (560, -60), (600, 140), (560, 420), (540, 920), (-60, 920)], BLACK, .46, [([(140, -40), (200, 300), (150, 700)], .24, .26, 60, 60)], None, [((360, 100), (120, 200), .16, 0)], lit="93a09a"); T.paint(.8, LINEN, T.mask([(250, -60), (420, -60), (330, 260)], False, .6)); T.paint(.3, BLACK, T.mask([(316, -60), (360, -60), (366, 160), (336, 236), (306, 160)], False, .6)); stuff(T, [(420, -60), (520, -60), (500, 160), (420, 180), (350, 420), (320, 420), (340, 250)], BLACK, .58, [], spline_=False)
    m = mouth("LIDIA", f); s = S(t, m=max(m, .30 + .2 * g), b=.62 + .2 * math.sin(t * 5), sad=1., cry=1., brow=.5, roll=9 + 2.5 * math.sin(t * 4.2), yaw=5 * math.sin(t * 2.6), br=1.2 * math.sin(t * 9.5)); lidia_bust(T, .52, (890 + 6 * math.sin(t * 4.2), 30 + 10 * g), False, s)
    L_ = still(T, "carn", lambda U: flowers(U, 1040, 960, 1250, 330, 150, 45, 5, 0, .40)); put(T, L_, turn((1024, 900), .12 * math.sin(t * 9.5), 1., (0, 5 * g))); c = (1520, 640 + 6 * g); h = lay_hand(T, dict(OVER, slim=.9), 27., c, (-.96, -.16, .1), (.05, .72, .68), "L"); cuffed(T, h, 27., (1900, 1150), bend=(1840, 760), slim=.92); put(T, still(T, "carn2", lambda U: flowers(U, 1100, 990, 1150, 210, 80, 46, 9, 0, .45)), turn((1024, 900), 0, 1., (0, 6 * g)))
@shot("S13E")
def S13E(T, t, f):
    yard(T, t, (1500., 420., 1150., 1.6)); s = S(t, b=.1, roll=.6 * t); bianca_bust(T, 1.42, (420 - 10 * t, 0), False, s)
@shot("S13B")
def S13B(T, t, f):
    """Another black dress. Another pearl."""
    yard(T, t, (400., 400., 1150., 1.6)); s = S(t, hair=ASH, b=lid(t, .12, .42), gx=key(t, (0, -4), (.5, -4), (.62, 14)), sad=.8, brow=.5, cry=.5, roll=-2); bianca_bust(T, .66, (560, 20), False, s, False)
@shot("S13C")
def S13C(T, t, f):
    """Another pair of hands that know what to hold."""
    yard(T, t, (1024., 250., 1150., .9)); flat(T)
    for e in (-1, 1): sleeve(T, [(1024 + e * 130, 500), (1024 + e * 118, 760), (1024 + e * 96, 960)], [118, 108, 88], FLESH, .46, None, 0, edge=BROWN, amp=0); T.line([(1024 + e * 96 - 30, 640), (1024 + e * 84 - 24, 930)], 10, hexc("d9b483"), .35, (.3, .3))
    stuff(T, [(700, -60), (1350, -60), (1390, 200), (1370, 560), (1330, 640), (1024, 656), (720, 640), (680, 560), (660, 200)], BLACK, .44, [([(820, 0), (790, 300), (830, 630)], .22, .24, 60, 60), ([(1010, 60), (1030, 360), (1000, 640)], .18, .24, 60, 60), ([(1230, 0), (1260, 300), (1210, 630)], .2, .24, 60, 60)], None, [((860, 160), (120, 240), .14, 0)], lit="93a09a"); g = ease(t, .35, .7); a, b = folded(T, 43., (1024, 350 + 6 * g), slim=.88, press=9 * g)
    for fn, e in ((b, 1), (a, -1)): cuffed(T, fn, 43., (1024 + e * 760, -260), bend=(1024 + e * 560, -30), slim=.95)
@shot("S13D")
def S13D(T, t, f):
    """Another mouth that must not speak."""
    yard(T, t, (1700., 400., 1150., 1.6)); u = ease(t, .0, .30); s = S(t, hair=FAIR, b=lid(t, .08, .8), sad=.9, brow=.9, gx=8, part=.5, cry=.4, roll=2 * u, br=math.sin(t * 7)); k, o = .64, (620, 10); lidia_bust(T, k, o, False, s); c = (936 + 120 * (1 - u), 846 + 330 * (1 - u)); h = lay_hand(T, dict(SOFT, slim=.9, ab=(1, 0, -1, -2)), 29., c, (-.10, .98, .10), (.30, .05, .95), "L"); cuffed(T, h, 29., (c[0] + 330, c[1] + 560), bend=(c[0] + 160, c[1] + 300), slim=.95)
@shot("S14")
def S14(T, t, f):
    """Fainting included."""
    porch(T, "S14", -60, 10, 590, 430, 150, 40); jolt = 4 * math.exp(-((t - 1.72) / .05) ** 2); coffin(T, 1040, 690, 2.75, True, 74, 2 * math.sin(t * 20) * math.exp(-max(0, t - 1.1) * 4)); g_ = lambda a: key(t, (0, a), (1.0, a), (1.4, a), (2.3, a))
    s = lambda a, gy=0: S(t + a, gx=6, gy=12 * ease(t, 1.2, 1.6), roll=6 * ease(t, 1.3, 1.7)); figure(T, 700, 712, 560, "m1", "s", s(0), True, "down"); figure(T, 1390, 706, 545, "m2", "s", s(1), False, "down"); figure(T, 1480, 722, 560, "m3", "s", s(2), False, "down"); x, y, h = 1060, 736, 510
    if t < .92:
        sw = math.sin(t * 5) * .05 * ease(t, .2, .9); r_ = ease(t, .05, .45)
        def arms(T, arm, paw): arm([(-116, 238), (-190, 300), (-150, 380)], cf=None); p1 = (150 + 20 * r_, 238 - 60 * r_); p2 = (150 - 90 * r_, 390 - 320 * r_); arm([(116, 238), p1, p2], sd=5); paw(-150, 400, (.4, -.9, 0), (0, 0, 1), "L"); paw(p2[0], p2[1], (-.86, .30 + .2 * r_, 0), (0, .3, .95), "R")
        figure(T, x, y, h, "L", "k", S(t), False, arms, tilt=sw + .10 * ease(t, .6, .92))
    else:
        u = np.clip((t - .92) / .80, 0, 1); a = 14 + 76 * u ** 2.0; b = (1 - ease(t, 1.72, 1.95)) * u; flp = lambda T, arm, paw: (paw(150 + 40 * b, 500 - 160 * b, (.6, -.7 + b, 0), (0, .2, .98), "R", SOFT), arm([(6, 236), (70, 360 - 70 * b), (140 + 40 * b, 480 - 150 * b)])); L_ = layer(T, lambda U: figure(U, x, y, h, "L", "s", S(t, b=1., part=.6, sad=.6, bare=t > 1.25), True, flp, cast=None, walk=.35 + .3 * u)); M = turn((x, y), -a, 1., (40 * u + 30 * math.sin(math.pi * u), 34 * math.sin(math.pi * u) - 6 * u + jolt)); shadow(T, [(x - 40 - 500 * u, y - 12), (x + 60, y - 14), (x + 130, y + 24), (x + 10 - 480 * u, y + 30)], .45, 3.); put(T, L_, M)
        v = np.clip((t - 1.25) / .74, 0, 1); P = A(x + 60, y) + A(230 * v, -170 * v * (1 - v) * 4 * .5 + 26 * v); T.place(.60, tuple(P), False, rot(300 * (1 - v) - 8)); Q = [(-52, 0), (-40, -16), (-6, -32), (16, -46), (20, 2), (11, 2), (8, -20), (-14, -4)]; T.paint(.34, BLACK, T.mask(Q, False, .5)); T.line(Q + Q[:1], 4, DARK, .8, (0, 0), raw=True); T.line([(-44, -12), (-14, -24)], 4, hexc("8f978f"), .7, (.2, .3), 4)
# ---------------------------------------------------------------- the man at the wall
@shot("S15C")
def S15C(T, t, f):
    """Everybody looks at the show. She looks at the only one who doesn't."""
    back(T, "S15C", lambda: (blocks(T, 0, -40, 1480, 610, 162, 560, .80, 4), ground(T, 610, .74, 6), flat(T), stuff(T, [(1480, -60), (2110, -60), (2110, 700), (1480, 640)], OCHRE, .62, [], spline_=False))); sh = math.sin(t * 8) * .010 * (.5 + .5 * math.sin(t * 2)); shadow(T, [(680, 640), (690, 420), (700, 250), (730, 216), (742, 150), (790, 128), (836, 160), (838, 220), (874, 260), (880, 420), (850, 640)], .34, 5); figure(T, 620, 760, 620, "A", "k", S(t, br=1.4 * math.sin(t * 8)), False, "front", tilt=sh); s = S(t, b=.1, gx=-6, roll=-2 + 1.5 * ease(t, .8, 1.4), yaw=-6 * ease(t, .5, 1.2)); bianca_bust(T, .66, (1230, 10), False, s)
@shot("S16")
def S16(T, t, f):
    """He came on his own account. Nobody pays him."""
    def bg(): sky(T, 0, 420); blocks(T, 620, 110, W, 660, 138, 430, .70, 8); ground(T, 660, .72, 6); flat(T); stuff(T, [(-60, -60), (520, -60), (520, 920), (-60, 920)], STONE, .84, [], spline_=False); blocks(T, -60, -60, 520, 920, 230, 700, .84, 5); T.im *= (1 - .42 * poly(T, [(520, -60), (640, -60), (640, 920), (520, 920)], 1.))[..., None]; seg(T, (520, -60), (520, 920), 5, EDGE, .8)
    back(T, "S16", bg); sob = math.sin(t * 8.5) * (.5 + .5 * math.sin(t * 2.2)); hk = ease(t, 1.70, 2.0); s = S(t, sad=1., cry=1., b=.86, part=.4, roll=-15 - 1.5 * sob - 4 * hk, yaw=0, br=1.6 * sob, brow=.5); k, o = .46, (770 + 3 * sob, 40 + 4 * sob); f1 = lay_hand(T, dict(FLAT, ta=36, te=10), 25., (568, 560), (-.12, .99, .05), (.94, .10, .34), "R"); cuffed(T, f1, 25., (980, 900), SUIT, .35, bend=(700, 860), base=.5); profile(T, k, o, False, s, "A", suit_side, 1.)
    # the handkerchief comes out, and something else with it
    p = A(1060, 960) + (A(906, 560) - A(1060, 960)) * hk; w = 5 * math.sin(t * 9) * hk
    if hk > .01:
        T.place(1.); H_ = [(p[0] - 130, p[1] - 150 + w), (p[0] - 90, p[1] - 235), (p[0] - 20, p[1] - 250), (p[0] + 30, p[1] - 190), (p[0] + 40, p[1] - 90), (p[0] + 10, p[1] - 10 + w), (p[0] - 50, p[1] + 60), (p[0] - 96, p[1] - 20)]; stuff(T, H_, LINEN, .76, [([(p[0] - 60, p[1] - 220), (p[0] - 50, p[1] - 100), (p[0] - 60, p[1] + 40)], .24, .2, 20, 20), ([(p[0] - 10, p[1] - 230), (p[0] + 6, p[1] - 120), (p[0] - 20, p[1] - 10)], .2, .2, 16, 16)], lit="fffbe6"); f2 = lay_hand(T, dict(CLASP, slim=1.), 25., (p[0] + 90, p[1] + 170), (-.42, .90, .1), (.55, .25, .80), "L"); cuffed(T, f2, 25., (1330, 1010), SUIT, .35, bend=(1130, 960), base=.54)
    u = np.clip((t - 1.84) / .80, 0, 1)
    if t > 1.84: fl = math.cos(u * 7.); q = A(930 - 250 * u + 46 * math.sin(u * 8), 690 + 330 * u ** 1.6); M = turn((1024, 429), 20 + 95 * u, 1.) @ np.array([[1, 0, 0], [0, .30 + .70 * abs(fl), 429 * (.70 - .70 * abs(fl))], [0, 0, 1]]); M[:, 2] += q - (M[:, :2] @ A(1024, 429) + M[:, 2]); put(T, still(T, "fall", lambda U: snapshot(U, (1024 - 110, 429), .40, 0, True, half="R")), M)
@shot("S17")
def S17(T, t, f):
    """Half a photograph. The other half."""
    back(T, "S17", lambda: (blocks(T, -40, -200, W, 210, 210, 700, .70, 9), ground(T, 210, .78, 4))); up = ease(t, 1.32, 2.0); dn = ease(t, .55, 1.12)
    def shoe(x, y, k, rmp, fl, trouser):
        T.place(k, (x, y), fl); shadow(T, [(x - 160 * k, y - 8 * k), (x + 160 * k, y - 8 * k), (x + 190 * k, y + 26 * k), (x - 110 * k, y + 26 * k)], .45, 6); T.place(k, (x, y), fl)
        if trouser: S_ = [(-150, -6), (-156, -46), (-110, -74), (-30, -92), (40, -130), (130, -130), (150, -60), (150, 0)]; stuff(T, S_, rmp, .5, [([(-110, -40), (-20, -56), (40, -100)], .3, .1, 20, 30)], None, [((-90, -44), (40, 18), .4, 0)]); T.line([(-152, -2), (0, 4), (150, 2)], 12, DARK, .9, (0, 0)); sleeve(T, [(90, -900), (90, -420), (74, -92)], [150, 134, 128], SUIT, .5, None, 4, 3); return
        sleeve(T, [(108, -760), (104, -420), (84, -190), (30, -110), (-60, -58)], [92, 74, 46, 44, 34], FLESH, .46, None, 0, edge=BROWN, amp=0); S_ = [(-168, -4), (-160, -34), (-110, -58), (-60, -50), (0, -58), (60, -116), (112, -196), (140, -196), (148, -150), (146, -60), (140, 0), (122, 0), (116, -70), (96, -96), (40, -40), (-20, -6), (-90, 0)]; stuff(T, S_, rmp, .5, [([(-140, -26), (-60, -26), (30, -66), (110, -150)], .3, .1, 16, 26)], None, [((-120, -36), (36, 14), .5, 0)], spline_=False)
    shoe(1700, 330, 1.0, LEATHER, False, True); shoe(1930, 380, 1.05, LEATHER, False, True); shoe(190, 420, .95, BLACK, True, False); shoe(30, 480, 1., BLACK, True, False)
    q = A(1010, 640); lift = A(60, -900) * up; ph = still(T, "half", lambda U: snapshot(U, (1024 - 220, 429), .80, 0, True, half="R")); sq = .46 + .5 * up; M = np.array([[1, -.25 * (1 - up), 0], [0, sq, 0]]); M[:, 2] = q + lift - M[:, :2] @ A(1024, 429); put(T, ph, M)
    if dn > 0:
        c = q + lift + A(130, -50 * sq) + A(330, -800) * (1 - dn); T._tx = Tex(T); g = pinching(T, 46., tuple(c), (-.35, -.93, .05), (-.05, .35, .94), "R", thing=lambda: put(T, ph, M) if t > 1.2 else None, q=mix(PINCH, dict(PINCH, mcp=(28, 36, 44, 50), te=30), (1 - ease(t, .95, 1.22)))); shadow(T, [(c[0] - 40, c[1] + 40), (c[0] + 220, c[1] - 60), (c[0] + 420, c[1] - 10), (c[0] + 160, c[1] + 90)], .0, 8); cuffed(T, g, 46., (c[0] + 640, c[1] - 1350), bend=(c[0] + 560, c[1] - 950), slim=.95)
@shot("F9")
def F9(T, t, f):
    """Two halves of a summer."""
    back(T, "F9", lambda: (blocks(T, -40, -40, W, 900, 300, 900, .70, 11),)); j = ease(t, .25, .75); d = 230 * (1 - j); y0 = 3 * math.sin(t * 2.2); a = still(T, "fL", lambda U: snapshot(U, (1024, 429), 1.16, 0, True)); b = still(T, "fR", lambda U: snapshot(U, (1024, 429), 1.16, 0, True, half="R")); T._tx = Tex(T); Ma = turn((1024, 429), -4 * (1 - j), 1., (-60 - d * .5, 10 + y0)); Mb = turn((1024, 429), 6 * (1 - j), 1., (-52 + d, 12 - y0 + 30 * (1 - j)))
    g = holding(T, 56., tuple(A(640, 610) + A(-60 - d * .5, 10 + y0)), (.74, .67, 0), "L", "glove"); h = holding(T, 56., tuple(A(1450, 570) + A(-52 + d, 12 - y0)), (-.78, .62, 0), "R", "glove"); put(T, a, Ma); put(T, b, Mb); g(); h()
def wall(T, key_="wall", base=.80, seed=12, course=190., long=640.): back(T, key_, lambda: blocks(T, -40, -60, W, 920, course, long, base, seed, 3.2))
@shot("S19A")
def S19A(T, t, f):
    """ "Da quanto?" """
    back(T, "S19A", lambda: (portico(T, 0, 760, -70, 30, 640, 400, 150, -90, .42, 34), blocks(T, 640, -60, W, 640, 100, 330, .84, 6), ground(T, 640, .74, 7), sky_strip(T))); 
    for x, h in ((1030, 372), (1230, 392)): shadow(T, [(x + 60, 642), (x + 90, 640 - h * .62), (x + 116, 640 - h * .80), (x + 150, 640 - h * .84), (x + 176, 640 - h * .74), (x + 196, 640 - h * .5), (x + 190, 642)], .36, 4)
    b = mouth("BIANCA", f); figure(T, 1010, 742, 392, "B", "k", S(t, br=.6 * math.sin(t)), False, "front", tilt=.012 * ease(t, .1, .4)); figure(T, 1210, 748, 412, "A", "k", S(t, br=1.2 * math.sin(t * 5)), False, "front")
def sky_strip(T): return None
# ---------------------------------------------------------------- the two of them
def far_funeral(T, x, y, k, t, lying=True):
    coffin(T, x, y, k, True, 46)
    for dx, w, m in ((-150, "m1", True), (152, "m2", False), (196, "m3", False), (-196, "w1", True), (250, "v", False)): figure(T, x + dx * k, y + 4 + abs(dx) * .02, 176 * k, w, "s", S(t + dx, b=.3), m, "front")
    if lying: L_ = still(T, ("ly", x, y), lambda U: figure(U, x + 60 * k, y + 14, 162 * k, "L", "s", S(0, b=1.), True, "down", cast=None)); put(T, L_, turn((x + 60 * k, y + 14), -89))
@shot("N4", flip=True)
def N4(T, t, f):
    """Twenty-six years, and twenty-three."""
    yard(T, t, (1024., 420., 1150., 1.62), ((-6.5, 29, 8.2), (-15.4, 27, 9.8), (15.5, 26, 8.8))); far_funeral(T, 1024, 560, 1.02, t); ma, mb = mouth("ALBERTO", f), mouth("BIANCA", f)
    a = S(t, m=ma, sad=.55, b=lid(t, .20, 1.9, 3.6), gx=key(t, (0, -4), (.3, -4), (.45, 0), (2.6, 0), (2.9, -10), (4.9, -10), (5.1, 14), (6.7, 14)), gy=6 * ease(t, 4.9, 5.1), brow=.3 * ease(t, 4.8, 5.2), roll=key(t, (0, 2), (2.6, 2), (3.0, -1), (5, -1), (5.3, 3)), cry=.35); b = S(t + .6, m=mb, b=.1, roll=key(t, (0, 0), (2.5, 0), (2.8, -2), (5, -2), (5.4, 1)), yaw=8 * ease(t, 5.0, 5.4)); bianca_bust(T, .37, (690, 150), True, b); alberto_bust(T, .395, (1250, 96), False, a)
@shot("N5")
def N5(T, t, f):
    """She takes them off to give the price."""
    yard(T, t, (300., 400., 1150., 1.62), ((-3.6, 29, 8.2), (-1.2, 27, 9.8), (24, 26, 8.8))); mb = mouth("BIANCA", f); up = ease(t, .0, .34); off = ease(t, .42, 1.30); w_ = ease(t, .9, 1.2)
    s = S(t, m=mb, b=lid(t, .10 + .5 * math.exp(-((t - .75) / .16) ** 2), 1.6, 3.9, 5.6), gx=key(t, (0, -4), (1.4, -4), (1.6, 12), (3.4, 12), (3.65, -8), (6.2, -8)), gy=key(t, (0, 0), (1.4, 0), (1.6, 7), (3.4, 7), (3.65, 0)), sad=.5, brow=.25 + .5 * ease(t, 4.1, 4.4), roll=key(t, (0, -2), (1.4, -1), (1.7, 2), (3.4, 2), (3.8, -2)), cry=.25 * ease(t, 3, 5)); k, o = .60, (860, 30); bianca_bust(T, k, o, False, s, False); w = bianca_warp(s); T._tx = Tex(T); D_ = A(30 * off, 1250 * off)
    if off < 1:
        T.place(k, o, False, lambda p: w(p) + D_ / 1.); glasses(T, S(t))
        for sx, px in ((1, (770, 300)), (-1, (120, 300))): q = w(np.array([px], float))[0] * k + o + D_ * k + A(sx * 260, 560) * (1 - up); g = pinching(T, 29., tuple(q), (-.62 * sx, .78, .08), (.42 * sx, .22, .88), "L" if sx > 0 else "R"); cuffed(T, g, 29., (q[0] + sx * 420, q[1] + 860), bend=(q[0] + sx * 440, q[1] + 560), slim=.95)
    head(T, "A", "k", 210 + 4 * math.sin(t * 1.3), 830, .86, S(t)); T.place(.86, (210, 830 - 1100 * .86)); stuff(T, [(-300, 1010), (-420, 1080), (-900, 1180), (-900, 1500), (900, 1500), (760, 1240), (560, 1110), (320, 1040), (290, 980), (0, 1030)], SUIT, .5, [([(400, 1080), (520, 1200), (560, 1400)], .2, .26, 60, 60)], None, [((420, 1120), (200, 60), .2, 10)])
@shot("N6")
def N6(T, t, f):
    """It begins as a laugh."""
    yard(T, t, (1650., 400., 1150., 1.62), ((-12, 29, 8.2), (1.5, 27, 9.8), (4.2, 26, 8.8))); la = ease(t, .10, .45) * (1 - ease(t, 1.7, 2.3)); cr = ease(t, 1.6, 2.5); p = abs(math.sin(t * 12.5)); q = .5 + .5 * math.sin(t * 9); s = S(t, smile=1. * la + .15 * (1 - cr), cry=.35 + .65 * cr, sad=.4 + .6 * cr, m=la * (.35 + .45 * p) + cr * (.18 + .20 * q), b=lid(t, .15 + .40 * la + .50 * cr, .1), brow=.6 * la + .5 * cr, roll=4 * la * math.sin(t * 3) + 7 * cr, yaw=6 * la, gy=10 * cr, br=2.0 * (la * p + cr * q)); alberto_bust(T, .60, (690, 40 + 7 * la * p + 22 * cr + 6 * cr * q), False, s)
@shot("N7")
def N7(T, t, f):
    """ "Allora le condoglianze gliele devo fare io." """
    wall(T, "N7"); mb = mouth("BIANCA", f); lk = ease(t, 2.4, 3.1); q = math.sin(t * 6) * (1 - .6 * lk)
    for x, sg in ((760, 1), (1560, 1)): shadow(T, [(x + 40, 900), (x + 60, 420), (x + 130, 190), (x + 260, 120), (x + 380, 210), (x + 400, 420), (x + 520, 900)], .30, 7)
    b = S(t, m=mb, b=lid(t, .14, 1.7), roll=1.5 + 3 * ease(t, .5, .9), sad=.3, br=.6 * math.sin(t * 1.5)); profile(T, .47, (900, 80), True, b, "B", dress_side, 1.); T.place(.47, (900, 80), True, cloth_warp(b, 6)); sleeve(T, [(900, 1330), (960, 1700), (900, 2200)], [150, 130, 110], BLACK, .5, None, 5, cap=True)
    a = S(t, sad=1., cry=.8, b=lid(t, .80 - .55 * lk, 3.6), roll=-13 + 12 * lk + q, part=.3 * lk, br=1.2 * q, brow=.6 * lk); profile(T, .50, (1090, 60 + 3 * q), False, a, "A", suit_side, 1.); T.place(.50, (1090, 60), False, cloth_warp(a, 6)); sleeve(T, [(980, 1400), (1060, 1760), (980, 2300)], [170, 150, 130], SUIT, .56, None, 5, cap=True)
@shot("N8")
def N8(T, t, f):
    """She gives him her place."""
    cam = (1024., 330., 1150., 1.62); yard(T, t, cam, ((6.4, 29, 8.2), (9.2, 27, 9.8)), False); flat(T); T.paint(.70 + .03 * T.n(60, 30, 7), OCHRE, poly(T, [(330, 60), (1080, 60), (1080, 366), (330, 366)])); seg(T, (330, 60), (1080, 60), 3, EDGE, .7); seg(T, (1080, 60), (1080, 366), 3, EDGE, .8); T.im *= (1 - .3 * poly(T, [(1080, 60), (1110, 90), (1110, 366), (1080, 366)], 1.))[..., None]; turned_ = ease(t, .8, 2.2)
    R_ = [(360, 640, 520, "w1", 0), (500, 720, 600, "m3", 0), (250, 760, 640, "v", 0), (130, 850, 740, "m1", 0), (1560, 640, 530, "m2", 1), (1700, 700, 580, "w2", 1), (1840, 790, 680, "m3", 1), (1990, 870, 740, "g", 1)]
    u = t / 3.6; z = 5.9 - 2.1 * u ** 1.05; q = at(cam, 0, 0, z); h = cam[2] * 1.76 / z; w = t * 2 * math.pi * .85; bob = -abs(math.sin(w)) * h * .008
    fig = [(R[1], lambda R=R: figure(T, R[0], R[1], R[2], R[3], "q", S(t + R[0], b=lid(t, .2, 1.1 + R[0] % 7 * .2), gx=(6 - 12 * turned_) * (1 if R[4] else -1), roll=(-3 if R[4] else 3) * turned_), not R[4], "front")) for R in R_]
    def two():
        figure(T, q[0] - .22 * h, q[1] + bob, h, "A", "q", S(t, sad=1., cry=.6, b=.45, gy=8, roll=5), True, "front", walk=w); arms = lambda T, arm, paw: (paw(-150, 470, (-.95, -.2, 0), (.1, .4, .9), "R", CLASP), arm([(-116, 238), (-150, 360), (-140, 462)]), arm([(116, 238), (138, 380), (130, 520)], sd=5), paw(130, 540, (0, -1, 0), (.7, 0, .7), "L")); figure(T, q[0] + .12 * h, q[1] + 4 - bob, h * .97, "B", "q", S(t, b=.2, gx=-2, sad=.3), False, arms, walk=w + .4)
    for y_, fn in sorted(fig + [(q[1], two)], key=lambda p: p[0]): fn()
    k = 1.30; cx, by = 1010, 1290; T.place(k, (cx, by)); C = [(-235, -640 + 260), (-300, -790 + 260), (-262, -900 + 260), (-190, -985 + 260), (190, -985 + 260), (262, -900 + 260), (300, -790 + 260), (235, -640 + 260)]; V = T.new(.5); T.tint(V, [(-262, -640), (262, -640)], .3, 14, 30, (0, 0), 6); V += .05 * T.n(16, 2, 21); T.place(.62, (cx, 1216)); T.paint(V, WOOD, T.mask(C, False, .6)); T.line(C + C[:1], 8, DARK, .9, (0, 0), raw=True); put(T, still(T, "N8f", lambda U: flowers(U, cx, 800, 190, 120, 60, 22, 4, 0, .45)))
def queue(T, t, x, w, i): figure(T, x, 716 + (i % 3) * 4, (356, 334, 346, 330, 352, 338, 340, 330)[i % 8], w, "s", S(t + i, b=lid(t, .15, .5 + .3 * i)), False, "front")
@shot("N9")
def N9(T, t, f):
    """The queue understands before anyone explains."""
    porch(T, "N9", -60, 0, 610, 400, 150, -100, .42); coffin(T, 440, 690, 1.62, True, 60); L_ = still(T, "N9l", lambda U: figure(U, 420, 770, 330, "L", "s", S(0, b=.1, m=.0, bare=True), True, "down", cast=None)); u = ease(t, 1.0, 1.7); s = S(t, b=.1, m=mouth("LIDIA", f), gx=-8, sad=.3)
    if t < 1.0: put(T, L_, turn((420, 770), -89))
    else: put(T, layer(T, lambda U: figure(U, 420, 770, 330, "L", "s", s, True, "down", cast=None)), turn((420, 770), -89 + 20 * u * 0, 1.)) if False else put(T, L_, turn((420, 770), -89 + 14 * u, 1., (0, 6 * u)))
    figure(T, 850, 726, 366, "A", "s", S(t, sad=1., cry=.6, b=.5, roll=-6), True, lambda T, arm, paw: (paw(-86, 420, (-.98, 0, 0), (.1, .3, .95), "L", FLAT), arm([(6, 236), (-4, 380), (-80, 414)], cf=9)))
    figure(T, 690, 738, 352, "B", "s", S(t, b=.2), True, "front"); st = ease(t, .4, 1.3) * 34; W_ = ("v", "m1", "w1", "m3", "w2", "m2", "g", "m1", "w3")
    for i in range(9): x = 1010 + 128 * i - (st if i else st * .55); w = W_[i]; figure(T, x, 722 + (i % 3) * 5, (330, 372, 344, 360, 346, 366, 338, 370, 340)[i], w, "s", S(t + i * .7, b=lid(t, .15, .4 + .27 * i), roll=-3 * (i == 0)), False, "front" if i else (lambda T, arm, paw: (paw(-92, 430, (-.98, .05, 0), (-.1, .3, -.95), "R", FLAT), arm([(6, 236), (-10, 390), (-84, 424)]))), walk=(t * 6 + i if .4 < t < 1.3 and i else None))
@shot("N10")
def N10(T, t, f):
    """Nobody gives him the wrong hand."""
    porch(T, "N10", -400, -300, 330, 620, 230, -120, .50, 5); T0 = (.24, 1.58, 2.82); i = 0 if t < 1.18 else 1 if t < 2.44 else 2; u = t - T0[i]; e = (.68, .58, .72)[i]; g = ease(u, -.34, -.02) * (1 - ease(u, e, e + .26) * (i < 2)); r = e - .06; dy = 15 * math.sin(max(0, min(u, r)) / r * 4 * math.pi) * (1 - max(0, min(u, r)) / .9); q = [.86, 1.03, .90][i]; man = i == 1; x = 700 * (1 - g)
    flat(T); stuff(T, [(1700 + x, -60), (2300 + x, -60), (2300 + x, 920), (1640 + x, 920), (1610 + x, 560), (1660 + x, 250)], BLACK, .44, [([(1790 + x, 0), (1750 + x, 400), (1790 + x, 880)], .22, .24, 60, 60)], None, [((1760 + x, 200), (90, 240), .16, 0)], lit="93a09a"); sh = 2 * math.sin(t * 5); stuff(T, [(-60, -60), (330 + sh, -60), (420 + sh, 200), (440 + sh, 560), (400 + sh, 920), (-60, 920)], SUIT, .52, [([(250, 0), (330, 300), (300, 860)], .22, .26, 60, 70), ([(60, 300), (200, 360), (420, 340)], .2, .26, 40, 40)], None, [((330, 260), (90, 260), .14, 0)]); T.line([(400 + sh, 200), (420 + sh, 560), (380 + sh, 920)], 5, DARK, .7, (.1, .1)); T._tx = Tex(T)
    a, b = shake(T, 37., (1040, 470), ("flesh", "flesh"), g, (1., q), dy, (5., 40.)); X = 40 * 37 * (1 - g); cuffed(T, a, 37., (-260, 60 + dy * .3), SUIT, .32, bend=(190, 330 + dy * .6), base=.54, start=-2.); cuffed(T, b, 37. * q, (2360 + X, 40 + dy * .3), BLACK, .30 if man else None, bend=(1900 + X, 330 + dy * .6), start=-2.)
@shot("N11")
def N11(T, t, f):
    """The widow does what is proper. To the widower."""
    porch(T, "N11", -300, -200, 560, 560, 200, -160, .52, 6); mb = mouth("BIANCA", f); g = ease(t, .10, .62); dy = 9 * math.sin(max(0, min(t - .7, 1.0)) * 4 * math.pi) * (1 - max(0, min(t - .7, 1.0))); lk = ease(t, 1.2, 1.9)
    a = S(t, sad=1., cry=.7, b=lid(t, .55 - .35 * lk, 2.7), roll=-10 + 9 * lk, br=math.sin(t * 5), part=.25 * lk, brow=.5 * lk); profile(T, .45, (880, 40), True, a, "A", suit_side, 1.); b = S(t, m=mb, b=lid(t, .14, .8, 2.5), roll=-2 - 3 * ease(t, 1.0, 1.4), sad=.4); profile(T, .42, (1200, 56), False, b, "B", dress_side, 1.); T._tx = Tex(T); c = (1040, 742); p, q = shake(T, 23., c, ("flesh", "glove"), g, (1., .9), dy, 8.); cuffed(T, p, 23., (330, 1090), SUIT, .32, bend=(590, 950), base=.54, start=-2., wide=1.15); cuffed(T, q, 21., (1760, 1080), BLACK, None, bend=(1500, 950), start=-2., wide=1.15)
def pump(T, c, k, deg, mirror=False):
    """A black shoe with a heel, held by the heel."""
    T.place(k, c, mirror, rot(deg)); Q = [(-104, 0), (-98, -20), (-66, -36), (-34, -32), (0, -38), (38, -74), (70, -122), (88, -122), (92, -92), (90, -36), (86, 2), (76, 2), (72, -44), (60, -60), (26, -26), (-12, -4), (-56, 2)]; stuff(T, Q, GLOVE, .5, [([(-88, -18), (-36, -18), (20, -42), (70, -96)], .34, .1, 10, 16)], None, [((-74, -22), (24, 9), .6, 0)], spline_=False); T.line([(-34, -32), (0, -38), (38, -74), (70, -122)], 7, hexc("b98a58"), .95, (.05, .05))
@shot("N12")
def N12(T, t, f):
    """The last question is about money."""
    wall(T, "N12", .82, 15, 210., 700.); mb, ml = mouth("BIANCA", f), mouth("LIDIA", f); d = 1 - ease(t, .85, 1.12)
    for x, y0 in ((900, 60), (1640, 20)): shadow(T, [(x - 90, 900), (x - 70, 640 + y0), (x + 20, 560 + y0), (x + 120, 500 + y0), (x + 110, 330 + y0), (x + 120, 130 + y0), (x + 200, 20 + y0), (x + 310, 0 + y0), (x + 410, 90 + y0), (x + 430, 300 + y0), (x + 390, 480 + y0), (x + 480, 560 + y0), (x + 560, 700 + y0), (x + 580, 900)], .30, 8)
    b = S(t + 1, m=mb, b=.1, roll=key(t, (0, 0), (2.9, 0), (3.2, -2.), (5.2, -2.), (5.5, 1)), yaw=key(t, (0, 0), (2.9, 0), (3.3, -8), (5.2, -8), (5.6, 2)), brow=.35 * ease(t, 5.2, 5.6)); bianca_bust(T, .36, (1270, 142), False, b)
    l = S(t, m=ml, b=lid(t, .12, 1.0, 3.3, 5.9), gx=key(t, (0, 4), (.86, 4), (1.02, -14), (3.0, -14), (3.2, 13), (4.9, 13), (5.15, -14), (7.1, -14), (7.35, 0)), gy=15 * d + 3 * ease(t, 7.1, 7.35), brow=.45 * ease(t, .9, 1.1) + .45 * ease(t, 6.4, 6.9), roll=key(t, (0, 7), (.86, 6), (1.12, -1), (3.0, -2), (3.5, 3), (4.9, 3), (5.3, -3), (7.9, -2)), part=.5 * ease(t, 6.9, 7.2), sad=.75 * ease(t, 6.8, 7.4)); lidia_bust(T, .35, (470, 168), False, l); T._tx = Tex(T)
    q = math.sin(t * 16) * d; c = (236 + 3 * math.sin(t * 1.9), 566 + 5 * math.sin(t * 1.3)); sw = -40 + 4 * math.sin(t * 2.6) + 3 * q; o_ = np.array(c) - rot(sw)(np.array([[84., -104.]]))[0] * 1.5; g = pinching(T, 18.5, c, (-.84, .34, .05), (.10, .50, .86), "R", "flesh", dict(PINCH, slim=.9), lambda: pump(T, tuple(o_), 1.5, sw)); cuffed(T, g, 18.5, (c[0] + 330, c[1] + 640), bend=(c[0] + 310, c[1] + 300), slim=.95)
    if d > .01: p = (900 + 26 * q, 640 + 16 * q + 420 * (1 - d)); h = lay_hand(T, dict(SOFT, slim=.9), 19., p, (-.90, .10 + .30 * q, .1), (.10, .55, .82), "L"); cuffed(T, h, 19., (p[0] + 210, p[1] + 420), bend=(p[0] + 220, p[1] + 200), slim=.95)
