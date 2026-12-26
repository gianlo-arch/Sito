"""Whole figures: the same heads on standing bodies. The body is 1000 units from crown to sole."""
from mondo import *
from pose import *
ASH = [(0., "0f0b08"), (.30, "2c2219"), (.55, "54432f"), (.75, "857052"), (.90, "b39e78"), (1., "d8c79c")]
FAIR = [(0., "1c0f05"), (.30, "4f3212"), (.55, "8a6026"), (.75, "bd8f45"), (.90, "e0bf78"), (1., "f6e3ae")]
WHO = dict(A=("man", SILVER, SUIT), m1=("man", DARKHAIR, BLACK), m2=("man", ASH, BLACK), m3=("man", SILVER, BLACK), B=("bun", DARKHAIR, BLACK), w1=("bun", ASH, BLACK), L=("loose", AUBURN, BLACK), w2=("loose", FAIR, BLACK), w3=("loose", DARKHAIR, BLACK), v=("veil", ASH, BLACK), g=("shades", DARKHAIR, BLACK))
HK = .112
def head(T, who, view, x, y, k, s, mirror=False):
    """Head and neck; (x, y) = where the neck meets the body. view: q three quarters, s side, k back."""
    kind, hr, _ = WHO[who]; s = dict(s, hair=hr); s.setdefault("lod", min(1., max(.06, k * 1.6))); sg = -1 if mirror else 1; none = lambda *a: None; nx, ny = (760, 1090) if view == "q" else (840, 1100); o = (x - sg * nx * k, y - ny * k); tx = Tex(T) if not hasattr(T, "_tx") else T._tx; T._tx = tx
    with T.win(x - 1100 * k, y - 1500 * k, x + 1100 * k, y + 330 * k):
        if view == "k":
            T.place(k, (x, y - 1100 * k)); T.paint(.40, FLESH, T.mask([(-190, 640), (190, 640), (210, 900), (300, 1120), (-300, 1120), (-210, 900)], soft=.6)); 
            for e in (-1, 1): T.paint(.50, FLESH, T.mask(oval((e * 440, 420), 60, 130), soft=.5)); T.line(oval((e * 440, 420), 60, 130), 5, BROWN, .7, (0, 0), 30)
            top, bot = [(-420, 420), (-430, 60), (-250, -200), (0, -265), (250, -200), (430, 60), (420, 420)], {"man": 700, "bun": 640, "loose": 1130, "veil": 1150, "shades": 640}[kind]
            if kind == "veil": T.paint(.30, BLACK, T.mask(top + [(560, 1150), (0, 1240), (-560, 1150)], soft=.8)); return
            if kind == "man":
                V = T.new(.44); T.blob(V, (-90, 860), (90, 260), .16); T.blob(V, (200, 880), (90, 300), -.16); T.paint(V, FLESH, T.mask([(-215, 640), (215, 640), (226, 900), (300, 1060), (420, 1140), (-420, 1140), (-300, 1060), (-226, 900)], soft=.6)); T.line([(-216, 640), (-226, 900), (-300, 1060)], 5, BROWN, .8, (0, 0)); T.line([(216, 640), (226, 900), (300, 1060)], 5, BROWN, .8, (0, 0)); [T.line([(-190, y_), (0, y_ + 22), (180, y_)], 4, BROWN, .35, (.3, .3)) for y_ in (850, 930)]
                for e in (-1, 1): E_ = [(e * 400, 300), (e * 470, 268), (e * 520, 320), (e * 512, 430), (e * 476, 520), (e * 420, 560), (e * 396, 500)]; V = T.new(.60); T.blob(V, (e * 430, 420), (36, 90), -.26); T.paint(V, FLESH, T.mask(E_, soft=.6)); T.line(E_ + E_[:1], 5, BROWN, .85, (0, 0), 60); T.line([(e * 410, 330), (e * 470, 312), (e * 490, 400), (e * 452, 490)], 4, BROWN, .5, (.2, .3))
                locks(T, [(-10, -262), (-300, -190), (-446, 60), (-440, 330), (-340, 560), (-215, 800)], [(10, -262), (300, -190), (446, 60), (440, 330), (340, 560), (215, 800)], hr, max(60, int(900 * s["lod"])), (3, 8), .34, .15, .32, 3, 7., .5, .38); [T.line([(x_, 740 - abs(x_) * .5), (x_ * .97, 800 - abs(x_) * .5), (x_ * .94, 850 - abs(x_) * .55)], 4, ramp(np.array(.35 if int(x_) % 3 else .7), hr), .6, (.5, .7), 8) for x_ in np.linspace(-205, 205, 46)]; T.line([(-10, -266), (-304, -194), (-450, 60), (-444, 330), (-344, 560), (-219, 780)], 4, DARK, .6, (.05, .1)); T.line([(10, -266), (304, -194), (450, 60), (444, 330), (344, 560), (219, 780)], 4, DARK, .6, (.05, .1)); return
            wd = 470 if kind == "loose" else 330; locks(T, [(-10, -262), (-300, -190), (-450, 60), (-450, 400), (-wd, bot)], [(10, -262), (300, -190), (450, 60), (450, 400), (wd, bot)], hr, max(60, int(700 * s["lod"])), (3, 8), .32, .16, .30, 3, 7., .4, ends=kind == "loose")
            if kind in ("bun", "shades"): T.warp = lambda p: p - [1206, 0]; bianca_knot(T, s)
            return
        if view == "q":
            if kind == "man": alberto_bust(T, k, o, mirror, s, tx, none)
            elif kind in ("bun", "shades"): hw = bianca_warp(s); T.place(k, o, mirror, hw); bianca_knot(T, s); bneck(T, s, tx); woman(T, dict(s, eyes=kind != "shades"), tx, "B"); bianca_hair(T, s); ear(T, s, tx, True); pearl(T, s); (glasses(T, s) if kind == "shades" else None)
            elif kind == "loose": lidia_bust(T, k, o, mirror, s, False, tx)
            else:
                T.place(k, o, mirror, bianca_warp(s)); T.paint(.22, BLACK, T.mask([(120, 300), (80, 0), (240, -230), (600, -330), (1000, -230), (1240, 60), (1300, 500), (1360, 1140), (300, 1180), (200, 900)], soft=.8)); bneck(T, s, tx); woman(T, s, tx, "B"); V = T.new(.36); P_ = [(150, 330), (120, 60), (240, -180), (560, -290), (940, -210), (1180, 60), (1240, 460), (1260, 900), (1200, 1200), (900, 1160), (880, 900), (930, 600), (900, 240), (700, 30), (420, -20), (230, 60), (180, 200)]; T.tint(V, [(500, -250), (900, -80), (1080, 300), (1080, 900)], .26, 90, 60); T.paint(V, BLACK, T.mask(P_, soft=.8)); T.line(P_ + P_[:1], 5, DARK, .8, (0, 0), 160)
        else:
            if kind == "veil": T.place(k, o, mirror, side_warp(s)); side_neck(T, s, tx, "B"); side_face(T, s, tx, "B"); V = T.new(.36); P_ = [(300, -30), (330, -220), (600, -330), (960, -260), (1200, 0), (1240, 500), (1260, 1160), (560, 1180), (640, 900), (640, 500), (560, 200), (420, 60)]; T.tint(V, [(560, -280), (860, 0), (900, 500), (860, 1000)], .28, 90, 60); T.paint(V, BLACK, T.mask(P_, soft=.8)); T.line(P_ + P_[:1], 5, DARK, .8, (0, 0), 160)
            else: profile(T, k, o, mirror, s, {"man": "A", "bun": "B", "shades": "B", "loose": "L"}[kind], None, 1., tx)
def shoes(T, view, xs, k, o, mirror, heel):
    for x in xs:
        if view == "s": P_ = [(x - 58, 992), (x - 50, 972), (x - 14, 958), (x + 24, 956), (x + 28, 994)] if not heel else [(x - 52, 994), (x - 40, 978), (x - 6, 962), (x + 16, 950), (x + 20, 996), (x + 11, 996), (x + 8, 974), (x - 14, 990)]
        else: P_ = [(x - 24, 992), (x - 20, 962), (x + 20, 962), (x + 26, 992), (x, 1000)]
        T.paint(.30, BLACK, T.mask(P_, False, .5)); T.line(P_ + P_[:1], 4, DARK, .8, (0, 0), raw=True); T.line([(P_[1][0] + 4, P_[1][1] + 6), (P_[0][0] + 14, P_[0][1] - 10)], 4, hexc("8f978f"), .6, (.2, .3), 4)
def figure(T, x, y, h, who, view="q", s=None, mirror=False, hands="front", walk=None, tilt=0., cast=(95, 11), headview=None):
    """Feet at (x, y), h pixels tall. hands: front, down, or a function(T) that draws its own arms. walk = phase of the step."""
    s = s or S(0.); kind, hr, cl = WHO[who]; man = kind == "man"; k = h / 1000; o = (x, y - 1000 * k); lean = lambda p: np.stack([p[:, 0] + tilt * (1000 - p[:, 1]) * (p[:, 1] < 1000), p[:, 1] + 0.], 1); lit = hexc("e0b27a") if cl is SUIT else hexc("8f9a94"); up = -3. * s["br"]
    if cast: l, d = cast[0] * k * (h / 1000) ** 0, cast[1] * k; shadow(T, [(x - 70 * k, y - 4 * k), (x + 70 * k, y + 2 * k), (x + 70 * k + l * 3, y + d * 4), (x - 40 * k + l * 3, y + d * 4)], .40, 2.)
    with T.win(x - 420 * k, y - 1080 * k, x + 420 * k, y + 30 * k):
        T.place(k, o, mirror, lean); a = 0. if walk is None else math.sin(walk); base = .50 if cl is SUIT else .40
        leg = lambda x0, x1, x2, w: sleeve(T, [(x0, 520), (x1, 740), (x2, 968)], [w * 1.25, w, w * .92], cl, base, None, 3, int(x0) % 7 + 3, amp=.22)
        if view in ("q", "k"):
            lift = 24 * a
            if man: shoes(T, "f", (-46, 46), k, o, mirror, False); leg(-44, -46, -47, 47); leg(44, 46, 47, 47)
            else:
                for e in (-1, 1): T.paint(.30 if view == "q" else .26, FLESH, T.mask([(e * 38 - 26, 760), (e * 38 + 26, 760), (e * 34 + 14, 970), (e * 34 - 14, 970)], False, .6)); T.line([(e * 38 - 26, 760), (e * 34 - 14, 970)], 3, BROWN, .6, (0, 0), 4)
                shoes(T, "f", (-34, 34), k, o, mirror, False)
            if man: B_ = [(-52, 168), (-118, 190), (-152, 240), (-150, 340), (-126, 440), (-122, 560), (-112, 600), (0, 612), (112, 600), (122, 560), (126, 440), (150, 340), (152, 240), (118, 190), (52, 168), (0, 176)]
            else: B_ = [(-70, 186), (-112, 200), (-130, 250), (-116, 330), (-92, 430), (-110, 520), (-122, 640), (-104, 806), (0, 814), (104, 806), (122, 640), (110, 520), (92, 430), (116, 330), (130, 250), (112, 200), (70, 186), (0, 204)]
            F_ = [([(-84, 230), (-60, 380), (-74, 560)], .22, .24, 30, 26), ([(84, 230), (66, 400), (84, 580)], .16, .26, 30, 30)] + ([([(-60, 470), (-20, 520), (-30, 600)], .14, .2, 20, 20)] if man else [([(-50, 540), (-40, 680), (-56, 800)], .2, .2, 24, 20), ([(40, 540), (30, 680), (46, 800)], .18, .2, 24, 20)])
            stuff(T, [(p[0], p[1] + up * (p[1] < 400)) for p in B_], cl, base, F_, None, [((-90, 260), (50, 70), .18, 0)], lit="e8bd86" if cl is SUIT else "93a09a")
            if man and view == "q":
                T.paint(.76, LINEN, T.mask([(-44, 166), (44, 166), (8, 430), (-8, 430)], False, .5)); T.paint(.40, WINE if cl is SUIT else BLACK, T.mask([(-13, 190), (13, 190), (17, 330), (0, 420), (-17, 330)], False, .5))
                for e in (-1, 1): L_ = [(e * 42, 164), (e * 78, 176), (e * 92, 262), (e * 66, 272), (e * 72, 292), (e * 3, 440)]; T.paint(base + .12, cl, T.mask(L_, False, .5)); T.line(L_ + L_[:1], 3.4, DARK, .8, (0, 0), raw=True)
                T.line([(2, 430), (0, 600)], 3, DARK, .7, (0, 0), 6)
            if man and view == "k": T.line([(0, 190), (2, 400), (0, 600)], 3, DARK, .6, (.1, .1), 12); T.paint(.74, LINEN, T.mask([(-46, 150), (46, 150), (50, 172), (-50, 172)], False, .5))
        else:
            st = 78 * a if walk is not None else 0.
            if man:
                shoes(T, "s", (st * .9, -st * .9), k, o, mirror, False); leg(6, 6 - st * .5, 2 - st, 50); leg(0, st * .5, st, 52); B_ = [(-20, 160), (-58, 196), (-82, 280), (-84, 400), (-76, 560), (-66, 598), (70, 600), (88, 470), (94, 320), (84, 214), (44, 162)]
            else:
                for q in (-st, st): T.paint(.32, FLESH, T.mask([(q * .5 - 26, 750), (q * .5 + 28, 750), (q + 14, 968), (q - 14, 968)], False, .6)); T.line([(q * .5 - 26, 750), (q - 14, 968)], 3, BROWN, .6, (0, 0), 4)
                shoes(T, "s", (st,) if s.get("bare") else (st, -st), k, o, mirror, True); F2 = [(-st - 54, 992), (-st - 46, 976), (-st - 12, 962), (-st + 14, 950), (-st + 20, 976), (-st + 14, 994)]; (T.paint(.42, FLESH, T.mask(F2, False, .5)), T.line(F2 + F2[:1], 3, BROWN, .8, (0, 0), raw=True)) if s.get("bare") else None; B_ = [(-26, 184), (-52, 210), (-86, 290), (-62, 370), (-50, 430), (-62, 520), (-64, 640), (-54 - abs(st) * .3, 806), (56 + abs(st) * .3, 806), (76, 640), (88, 530), (56, 420), (62, 310), (56, 220), (34, 178)]
            stuff(T, B_, cl, base, [([(-30, 230), (-10, 380), (-30, 560)], .2, .22, 26, 26), ([(50, 380), (30, 520), (40, 700)], .14, .2, 24, 24)], None, [((-50, 280), (36, 70), .18, 0)], lit="e8bd86" if cl is SUIT else "93a09a")
            if man: T.paint(.80, LINEN, T.mask([(-26, 146), (34, 140), (40, 164), (-24, 176)], False, .5)); L_ = [(-22, 172), (-8, 168), (-14, 300), (-80, 420), (-84, 390), (-62, 250)]; T.paint(base + .14, cl, T.mask(L_, False, .5)); T.line(L_ + L_[:1], 3, DARK, .7, (0, 0), raw=True)
        arm = lambda P_, w=(36, 31, 25), cf=None, sd=2: sleeve(T, P_, w, cl, base + .04, None, 4, sd, cuff=cf, amp=.26, cap=True); sk = "glove" if who == "B" else "flesh"; cf = 9 if man else None
        sl = 1.02 if man else .86; kh = k * (1000 / 176 if man else 1000 / 166) * sl; mt = "glove" if who == "B" else "flesh"; mk = lambda q: dict(q, arm=2.5); sg_ = -1 if mirror else 1; at_ = lambda p: (o[0] + sg_ * k * (p[0] + tilt * (1000 - p[1])), o[1] + k * p[1])
        def paw(x_, y_, d=(0, -1, 0), n=(0, 0, 1), side="R", q=HANG): g_ = T.get(); f = lay_hand(T, mk(q), kh, at_((x_, y_)), (d[0] * sg_, d[1], d[2]), (n[0] * sg_, n[1], n[2]), side if not mirror else ("L" if side == "R" else "R"), mt); T.place(*g_[:3], g_[3]); return f
        if callable(hands): hands(T, arm, paw)
        elif hands == "front" and view == "q": g_ = T.get(); folded(T, kh, at_((4, 520)), (mt, mt), 1., 2.5); T.place(*g_[:3], g_[3]); arm([(-116, 238), (-138, 380), (-104, 456), (-40, 492)], cf=cf); arm([(116, 238), (138, 380), (104, 456), (48, 492)], cf=cf, sd=5)
        elif hands == "front" and view == "s": paw(-74, 488, (-.92, -.36, .1), (.25, .5, .8), "L", CLASP); arm([(6, 236), (20, 380), (-14, 462), (-76, 490)], cf=cf)
        elif view == "s": q = 40 * a; paw(-2 - q, 540, (-.12 - q * .006, -1, 0), (.2, 0, .98), "L"); arm([(6, 236), (14 + q * .3, 380), (2 - q, 546)], cf=cf)
        elif view == "k" and hands == "front": arm([(-116, 238), (-146, 350), (-110, 440)], w=(40, 36, 30)); arm([(116, 238), (146, 350), (110, 440)], w=(40, 36, 30), sd=5)
        else: s_ = ("R", "L") if view == "q" else ("L", "R"); paw(-140, 548, (.05, -1, 0), (-.7, 0, .7), s_[0]); paw(140, 548, (-.05, -1, 0), (.7, 0, .7), s_[1]); arm([(-116, 238), (-146, 380), (-140, 552)], cf=cf); arm([(116, 238), (146, 380), (140, 552)], cf=cf, sd=5)
        nk = lean(np.array([[0. if view != "s" else 10., 178.]]))[0]
    head(T, who, headview or view, x + (-1 if mirror else 1) * nk[0] * k, o[1] + (nk[1] + up) * k, HK * k, s, mirror)
