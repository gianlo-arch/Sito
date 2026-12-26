"""Hands, sleeves, whole figures."""
from gente import *
INK = dict(flesh=BROWN, glove=hexc("050506"), old=BROWN)
def skin(T, V, m, R, tex, mat):
    if mat == "glove": T.paint(np.clip((V - .52) * 1.5 + .46, 0, 1), GLOVE, m, .01)
    else: flesh(T, V, m, R, tex)
def finger(T, p, r, tex, mat="flesh", nail=0, tip=.22, lit=-.35, knuck=(.36, .70)):
    """A finger along the path p. nail: 1 = seen from the back, light on the - side of the path."""
    q = spline(p, 40); g = np.gradient(q, axis=0); g /= np.linalg.norm(g, axis=1, keepdims=True); n = np.c_[-g[:, 1], g[:, 0]]; u = np.linspace(0, 1, 40); w = r * (1.04 - .14 * u + .07 * np.exp(-((u - knuck[0]) / .10) ** 2) + .05 * np.exp(-((u - knuck[1]) / .08) ** 2)); a = np.linspace(-np.pi / 2, np.pi / 2, 14); cap = q[-1] + np.stack([np.cos(a), np.sin(a)], 1) @ np.array([g[-1], n[-1]]) * w[-1]; L, R_ = q - n * w[:, None], q + n * w[:, None]; o = np.vstack([L, cap, R_[::-1]]); m = T.mask(o, False, .7); V, R = T.new(.66), T.new()
    B = box(T.P(o), 4, T.w, T.h)
    if B[2] <= B[0] or B[3] <= B[1]: return q, n, w
    D, U = near(T.P(q), *B); z = np.s_[B[1]:B[3], B[0]:B[2]]; d = D * T.sg / (r * T.k); sg = 1 if lit < 0 else -1; d = d * sg; V[z] += .17 * np.exp(-((d + .35) / .42) ** 2) - .34 * sm(.15, 1.05, d) - .14 * sm(-.7, -1.05, d)
    for k in knuck: V[z] += -.09 * np.exp(-((U - k) / .02) ** 2) + .07 * np.exp(-((U - k + .06) / .05) ** 2) * (d < .3) if mat != "glove" else -.05 * np.exp(-((U - k) / .03) ** 2) + .10 * np.exp(-((U - k + .05) / .04) ** 2) * np.exp(-((d + .3) / .25) ** 2)
    T.blob(R, q[-3], (r * .8, r * .8), tip); T.blob(R, q[int(knuck[0] * 39)], (r * .7, r * .6), tip * .6); skin(T, V, m, R, tex, mat)
    T.line(np.vstack([L, cap, R_[::-1]]), 3.8, INK[mat], .92, (.02, .02), raw=True)
    if nail: c, e, f = q[-1] + g[-1] * r * .10, g[-1], n[-1]; N = [tuple(c + e * r * x + f * r * y) for x, y in ((-.55, -.42), (-.1, -.52), (.45, -.40), (.62, 0), (.45, .40), (-.1, .52), (-.55, .42), (-.68, 0))]; col = nail if isinstance(nail, str) else "e6b884"; T.lay(hexc(col), T.mask(N, soft=.5) * .9); T.line(N + N[:1], 2.2, BROWN, .7, (0, 0), 40)
    return q, n, w
def palm(T, P_, tex, mat="flesh", shades=(), blobs=(), reds=(), edge=(0, None), base=.64):
    V, R = T.new(base), T.new(); m = T.mask(P_, soft=.8)
    for L, am, a, b in shades: T.tint(V, L, am, a, b)
    for c, rr, am in blobs: T.blob(V, c, rr, am)
    for c, rr, am in reds: T.blob(R, c, rr, am)
    e = 1 - G(m, max(1., 9 * T.k)); V -= .22 * np.clip(e * 1.4 - .1, 0, 1); skin(T, V, m, R, tex, mat); T.line(spline(P_ + P_[:1] if edge[1] is None else P_, 200)[edge[0]:edge[1]], 3.8, INK[mat], .9, (.02, .02), raw=True); return m
def sleeve(T, path, wd, rmp=BLACK, base=.44, tex=None, folds=5, seed=1, lit=-.35, cuff=None, amp=.30, edge=None, cap=False):
    """A tube of cloth along a path, wrinkled where the arm bends."""
    q = spline(path, 60); g = np.gradient(q, axis=0); g /= np.linalg.norm(g, axis=1, keepdims=True); n = np.c_[-g[:, 1], g[:, 0]]; u = np.linspace(0, 1, 60); w = np.interp(u, np.linspace(0, 1, len(wd)), wd); r = np.random.default_rng(seed); w = w * (1 + .03 * np.sin(u * 23 + seed)); L, R_ = q - n * w[:, None], q + n * w[:, None]
    if cap: a = np.linspace(np.pi / 2, -np.pi / 2, 12); cp = q[0] + np.stack([-np.cos(a) * .75, np.sin(a)], 1) @ np.array([g[0], n[0]]) * w[0]
    bw = np.linspace(np.pi / 2, -np.pi / 2, 9); en = q[-1] + np.stack([np.cos(bw) * .16, -np.sin(bw)], 1) @ np.array([g[-1], n[-1]]) * w[-1]; o = np.vstack([L, en, R_[::-1]] + ([cp] if cap else [])); m = T.mask(o, False, .8); V = T.new(base); B = box(T.P(o), 4, T.w, T.h)
    if B[2] <= B[0] or B[3] <= B[1]: return q, n, w
    D, U = near(T.P(q), *B); z = np.s_[B[1]:B[3], B[0]:B[2]]; ww = np.interp(U, u, w) * T.k; d = D * T.sg / ww * (1 if lit < 0 else -1); V[z] += .24 * np.exp(-((d + .35) / .45) ** 2) - .26 * sm(.1, 1., d) - .10 * sm(-.75, -1., d); F_ = []
    for i in range(folds): k = int((i + .6 + r.uniform(-.2, .2)) / folds * 58); s_ = 1 if i % 2 else -1; a, b = q[k] - n[k] * w[k] * .92 * s_, q[min(59, k + int(r.uniform(4, 11)))] + n[k] * w[k] * r.uniform(.1, .7) * s_; c = (a + b) / 2 + g[k] * w[k] * r.uniform(.15, .5); F_.append([a, c, b])
    for f in F_: T.tint(V, f, -amp, 1.5, w.mean() * .42, (.05, .5), 24, 1.2); T.tint(V, f, amp * .8, w.mean() * .36, 1.5, (.05, .5), 24, 1.2)
    V += .035 * T.n(26, 38, 61); T.paint(V, rmp, m, .015); lc = ramp(np.array(.86), rmp)
    for f in F_: T.line([p_ + A(2, 0) for p_ in f], 3.4, DARK, .55, (.05, .5), 24, m); T.line([p_ - A(3, 2) for p_ in f], 3.2, lc, .30, (.05, .5), 24, m)
    T.line(L, 3.8, DARK if edge is None else edge, .85, (0, 0), raw=True); T.line(R_, 3.8, DARK if edge is None else edge, .85, (0, 0), raw=True); T.line(en, 3.2, DARK if edge is None else edge, .8, (0, 0), raw=True)
    if cap: T.line(cp, 3., DARK if edge is None else edge, .45, (.2, .2), raw=True)
    if cuff is not None: T.line([L[-1], q[-1] + g[-1] * w[-1] * .16, R_[-1]], cuff, hexc("eadcb4"), 1., (.04, .04), 20); T.line([L[-1] + g[-1] * cuff * .5, q[-1] + g[-1] * (w[-1] * .16 + cuff * .5), R_[-1] + g[-1] * cuff * .5], 3., DARK, .7, (0, 0), 20)
    return q, n, w
# ---------------------------------------------------------------- a hand is one form: the fingers grow out of the palm, like a low relief
def relief(T, fingers, palms, tex, mat="flesh", nails=(), reds=(), lines=(), soft=9., light=(-.50, -.62, .60), base=.17, gain=.72, wd=3.8):
    """fingers = (path, radius); palms = (polygon, height, slope). Everything in one call melts together; its outline is drawn once."""
    pts = [np.array(spline(p, 40)) for p, r in fingers] + [np.array(spline(P_, 120, True)) for P_, *_ in palms]; allp = T.P(np.vstack(pts)); R_ = max([r for p, r in fingers] + [10]) * T.k * 1.5 + 6; B = box(allp, R_, T.w, T.h)
    if B[2] - B[0] < 3 or B[3] - B[1] < 3: return
    z = np.s_[B[1]:B[3], B[0]:B[2]]; acc = None; ks = 1. / (soft * T.k); H_ = []
    for (p, r), q in zip(fingers, pts):
        D, U = near(T.P(q), *B); w = r * T.k * (np.clip(U / .10, 0, 1) ** .5 * .35 + .65) * (1.05 - .13 * U + .07 * np.exp(-((U - .40) / .09) ** 2) + .06 * np.exp(-((U - .72) / .07) ** 2)); H_.append(w * (1 - (D / w) ** 2) * (1. - .55 * sm(.14, 0, U)))
    for (P_, hg, sl), q in zip(palms, pts[len(fingers):]):
        D, U = near(T.P(np.vstack([q, q[:1]])), *B); mk = np.zeros((T.h, T.w), np.uint8); cv2.fillPoly(mk, [np.round(np.clip(T.P(q), -6000, 9000) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); d = np.abs(D) * np.where(mk[z] > 127, 1, -1); f = np.clip(d / (sl * T.k), -3, 1); H_.append(hg * T.k * np.where(f > 0, 1 - (1 - f) ** 2, 2 * f))
    H_ = [np.asarray(q, np.float32) for q in H_]; M = np.max(H_, 0); acc = sum(np.exp(np.clip((h - M) * ks, -30, 0)) for h in H_); h = (M + np.log(acc) / ks).astype(np.float32); hs = G(h, max(.6, 2.2 * T.k)); gy, gx = np.gradient(hs); gn = np.hypot(*np.gradient(h)) + 1e-3; m = G(np.clip(h / gn + .5, 0, 1), .5); inn = np.clip(h, 0, None); s_ = 1.0; nx, ny = -gx * s_, -gy * s_; nz = 1 / np.sqrt(nx * nx + ny * ny + 1); l = np.array(light) / np.linalg.norm(light); lam = np.clip((nx * l[0] * T.sg + ny * l[1] + l[2]) * nz, 0, 1)
    V, R = T.new(), T.new(); full = T.new(); full[z] = m; lap = cv2.Laplacian(hs, cv2.CV_32F, ksize=3); val = np.clip(lap * T.k ** -.0 * 1.0, 0, 1) * (h > 0); V[z] = base + gain * lam - .22 * np.clip(val * 1.6, 0, 1)
    for c, rr, am in reds: T.blob(R, c, rr, am)
    for L, am, a, b in lines: T.tint(V, L, am, a, b)
    if mat == "glove": V[z] = .34 + .62 * (lam - .45) + .42 * np.clip(lam, 0, 1) ** 9 - .2 * np.clip(val * 1.6, 0, 1); T.paint(V, GLOVE, full, .012)
    else: flesh(T, V, full, R, tex)
    ln = np.clip(wd * T.k / 2 + .5 - np.abs(h) / gn, 0, 1) * min(1, wd * T.k) * .9 * (gn > .02); im = T.im[z]; T.im[z] = im * (1 - ln[..., None]) + INK[mat] * ln[..., None]
    for k in nails:
        p, r = fingers[k][:2]; q = pts[k]; g = q[-1] - q[-4]; g /= np.linalg.norm(g); n = A(-g[1], g[0]); c = q[-1] - g * r * .12; N = [tuple(c + g * r * x + n * r * y) for x, y in ((-.62, -.40), (-.1, -.50), (.45, -.38), (.60, 0), (.45, .38), (-.1, .50), (-.62, .40), (-.76, 0))]; X = T.new(.80); T.paint(X, FLESH, T.mask(N, soft=.5) * .75); T.line(N + N[:1], 2.4, BROWN, .65, (0, 0), 40); T.line([N[1], N[2]], 3, hexc("fff0cf"), .5, (.2, .2), 6)
    return full
def wrinkles(T, p, r, us=(.42, .72), w=.75):
    q = spline(p, 40); g = np.gradient(q, axis=0); g /= np.linalg.norm(g, axis=1, keepdims=True)
    for u in us:
        k = int(u * 39); n = A(-g[k, 1], g[k, 0])
        for d in (-.10, .10): c = q[k] + g[k] * r * d; T.line([c - n * r * w, c + g[k] * r * .10, c + n * r * w * .6], 2.6, BROWN, .35, (.3, .3), 10)
def open_hand(T, tex, close=0., mat="flesh"):
    """Palm up, waiting. close: the fingers begin to hold."""
    c = close; F_ = [([(150, 690), (440, 740), (660, 772 - 40 * c), (800, 770 - 170 * c)], 47), ([(160, 600), (520, 652), (780, 680 - 60 * c), (950, 676 - 210 * c)], 54), ([(160, 510), (560, 556), (840, 570 - 60 * c), (1030, 556 - 220 * c)], 57), ([(160, 430), (540, 450), (800, 446 - 60 * c), (970, 420 - 210 * c)], 54), ([(-160, 560), (40, 420), (210, 290), (330 + 60 * c, 160 + 50 * c), (410 + 130 * c, 50 + 100 * c)], 66)]
    P_ = [(-560, 440), (-300, 440), (-80, 390), (110, 330), (280, 330), (420, 380), (490, 480), (500, 600), (440, 710), (290, 780), (60, 806), (-240, 780), (-560, 770)]; th = [(-200, 440), (-20, 380), (110, 420), (130, 540), (40, 660), (-120, 680), (-240, 600)]
    relief(T, F_, [(P_, 52, 90), (th, 78, 120)], tex, mat, reds=[((420, 440), (110, 70), .20), ((100, 720), (140, 80), .14), ((20, 520), (100, 70), .14)] + [(p[-1], (60, 50), .3) for p, r in F_], lines=[([(130, 400), (200, 500), (190, 640), (110, 760)], -.20, 8, 26), ([(230, 480), (340, 530), (470, 620)], -.16, 7, 18), ([(470, 420), (380, 470), (330, 560), (330, 700)], -.13, 8, 22), ([(-330, 470), (-290, 600), (-330, 750)], -.12, 6, 16)], soft=12)
    for p, r in F_[:4]: wrinkles(T, p, r, (.45, .74))
def pinch(T, tex, mat="glove", spread=0., behind=None):
    """Thumb and forefinger hold something at (0, 0); the hand comes from the upper right. behind() is painted between the back fingers and the front ones."""
    g = spread; relief(T, [([(700, -260), (580, -60), (440, 60), (350, 180), (340, 290)], 58), ([(640, -330), (500, -130), (330, -40), (215, 90), (195, 210)], 62), ([(560, -400), (440, -220), (250, -170), (100, -50), (64 - 20 * g, 100)], 64)], [([(620, -460), (520, -300), (560, -120), (700, -60), (800, -200)], 50, 90)], tex, mat, soft=8)
    if behind: behind()
    P_ = [(1040, -760), (840, -700), (640, -560), (470, -400), (370, -280), (380, -160), (470, -60), (600, -10), (740, -60), (860, -230), (1000, -400), (1160, -540)]; F_ = [([(620, -440), (420, -290), (220, -250), (60, -150), (-14, -10 - 40 * g), (-4, 30 - 50 * g)], 62), ([(800, -300), (650, -60), (440, 80), (240, 110), (90, 74 + 30 * g), (10, 26 + 40 * g)], 66)]
    relief(T, F_, [(P_, 62, 120)], tex, mat, () if mat == "glove" else (0, 1), [((420, -270), (70, 60), .24), ((0, 0), (70, 60), .24), ((420, 80), (60, 50), .2)], [([(840, -640), (800, -480), (900, -340)], -.12, 12, 30), ([(520, -420), (560, -250), (560, -100)], -.12, 30, 16)], soft=12)
def fist(T, tex, mat="flesh"):
    """Around a stick at (0, 0), seen from the back; the arm comes from the right."""
    relief(T, [([(330, -150), (150, -220), (-10, -230), (-100, -140)], 60)], [], tex, mat, (0,)); F_ = [([(330, y * .8), (120, y), (0, y + 2), (-84, y + 16), (-86, y + 46), (-20, y + 58)], 52 - 3 * i) for i, y in enumerate((-120, -26, 66, 148))]
    relief(T, F_, [([(760, -170), (420, -190), (220, -190), (100, -130), (70, 20), (110, 160), (240, 200), (420, 190), (760, 160)], 60, 100)], tex, mat, (), [((90, y), (50, 34), .26) for y in (-110, -24, 64, 144)], [([(480, -160), (460, 0), (480, 160)], -.10, 30, 30)], soft=10)
def shoulder_hand(T, tex, watch=True):
    """A hand laid on somebody's shoulder, from the back; fingers downwards, wrist up and to the right."""
    F_ = [([(210, -330), (70, -120), (-36, 60), (-126, 220), (-184, 350)], 57), ([(260, -320), (160, -70), (96, 130), (26, 320), (-24, 480)], 60), ([(330, -320), (262, -50), (226, 150), (176, 330), (136, 480)], 58), ([(400, -330), (360, -60), (356, 100), (334, 250), (306, 370)], 49)]; P_ = [(330, -700), (210, -520), (100, -340), (30, -190), (50, -90), (150, -30), (270, -10), (380, -40), (450, -140), (500, -300), (590, -480), (740, -640)]
    relief(T, F_, [(P_, 58, 110)], tex, "flesh", (0, 1, 2, 3), [((70, -110), (56, 44), .26), ((165, -60), (56, 44), .26), ((268, -40), (56, 44), .24), ((360, -60), (50, 40), .2)] + [(p[-1], (50, 50), .22) for p, r in F_], [([(170, -400), (120, -260), (80, -130)], .08, 14, 14), ([(270, -400), (220, -250), (180, -90)], .08, 14, 14), ([(370, -400), (320, -250), (280, -80)], .08, 14, 14), ([(120, -330), (150, -240), (240, -200)], -.05, 10, 10)], soft=12)
    for p, r in F_: wrinkles(T, p, r, (.52, .78))
    if watch: c = [(150, -640), (320, -530), (500, -480), (680, -480)]; T.line([(x, y + 12) for x, y in c], 112, DARK, .5, (0, 0)); T.line(c, 100, hexc("4a2a18"), 1., (0, 0)); T.line([(x, y - 36) for x, y in c], 6, hexc("a9733f"), .8, (.1, .1)); q = oval((380, -515), 112, 104); V = T.new(.60); T.blob(V, (340, -560), (60, 50), .4); T.paint(V, GOLD, T.mask(q, soft=.6)); T.line(q + q[:1], 7, DARK, .9, (0, 0), 60); T.paint(.86, LINEN, T.mask(oval((380, -515), 82, 76), soft=.6)); T.line([(380, -515), (380, -570)], 8, DARK, 1, (0, 0), 4); T.line([(380, -515), (424, -492)], 8, DARK, 1, (0, 0), 4)
def clasp(T, tex, near_="flesh", far="flesh", grip=1., far_scale=1., sleeve_far=None, sleeve_near=None):
    """Two right hands. The near one comes from the left and shows its back; the far one comes from the right. grip 0: not yet touching."""
    old = T.warp; dx = 420 * (1 - grip); fw = lambda p: old((p - [300, 0]) * far_scale + [300 + dx, 60 * (1 - grip)]); T.warp = fw
    if sleeve_far: sleeve_far()
    FP = ([(1160, -190), (860, -190), (640, -200), (440, -180), (270, -110), (180, 20), (240, 150), (420, 220), (640, 220), (860, 190), (1160, 190)], 66, 130)
    if grip < .5: relief(T, [([(480, 130), (260, 190), (90, 230), (-10, 240)], 48), ([(460, 60), (200, 110), (20, 140), (-100, 150)], 53), ([(460, -20), (180, 20), (0, 40), (-120, 50)], 55), ([(480, -90), (240, -70), (80, -56), (-30, -46)], 52), ([(640, -110), (470, -210), (320, -250), (200, -240)], 60)], [FP], tex, far, () if far == "glove" else (0, 1, 2, 3, 4), [((400, 0), (80, 120), .16)], soft=12)
    else: relief(T, [([(640, -90), (440, -200), (250, -215), (120, -170)], 60)], [FP], tex, far, () if far == "glove" else (0,), [((420, -140), (90, 50), .18)], soft=12)
    T.warp = old
    if sleeve_near: sleeve_near()
    if grip < .5: F_ = [([(120, -110), (380, -140), (600, -150), (760, -140)], 54), ([(120, -30), (430, -36), (680, -36), (840, -26)], 57), ([(120, 60), (410, 74), (640, 82), (790, 92)], 54), ([(100, 140), (340, 172), (520, 196), (640, 210)], 47)]
    else: F_ = [([(120, -110), (330, -124), (490, -110), (590, -50), (606, 30)], 54), ([(120, -30), (350, -24), (510, -10), (610, 50), (620, 120)], 56), ([(120, 60), (340, 70), (480, 90), (570, 140), (570, 190)], 53), ([(100, 140), (290, 152), (420, 176), (500, 212), (500, 246)], 46)]
    relief(T, F_, [([(-520, -150), (-240, -170), (-20, -190), (160, -190), (300, -150), (360, -60), (360, 60), (310, 170), (190, 220), (0, 206), (-240, 180), (-520, 160)], 62, 110)], tex, near_, (0, 1, 2, 3) if grip < .5 and near_ == "flesh" else (), [((300, -120), (56, 44), .28), ((340, -26), (56, 44), .28), ((320, 66), (56, 44), .26), ((270, 150), (46, 40), .22)], [([(-60, -120), (120, -110), (260, -118)], .08, 12, 12), ([(-60, -40), (130, -30), (290, -26)], .08, 12, 12), ([(-80, 50), (110, 60), (270, 66)], .08, 12, 12), ([(-300, -130), (-270, 0), (-300, 140)], -.10, 20, 20), ([(-200, 40), (-40, -10), (80, 40)], -.06, 8, 8)], soft=12)
    if grip < .5:
        for p, r in F_: wrinkles(T, p, r, (.50, .76))
    relief(T, [([(-120, -90), (40, -170), (190, -236), (330, -256), (440, -220)], 58)], [], tex, near_, (0,) if near_ == "flesh" else (), [((440, -220), (50, 50), .24)])
    if grip >= .5: T.warp = fw; relief(T, [([(x + 110, y + 96), (x + 50, y + 40), (x + 10, y - 34 - 6 * (3 - i)), (x - 2, y - 96 - 8 * (3 - i))], 48 - 3 * i) for i, (x, y) in enumerate(((60, 236), (-34, 226), (-124, 208), (-204, 184)))], [], tex, far, () if far == "glove" else (0, 1, 2, 3), [((x, y - 100), (46, 46), .24) for x, y in ((60, 236), (-34, 226), (-124, 208), (-204, 184))]); T.warp = old
