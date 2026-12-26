"""Tools shared by the scenes: letters, smoke, light, layers that can be turned, busts from the side."""
from figure import *
from PIL import Image, ImageDraw, ImageFont
SHOTS = {}; LINEN_W = hexc("f2e8cc")
def shot(sid, flip=False, vig=1.):
    def d(f): SHOTS[sid] = (f, flip, vig); return f
    return d
DIDOT = "/usr/share/fonts/opentype/didot/GFSDidotBold.otf"; ROMAN = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
def letters(T, s, x, y, size, spacing=0., font=DIDOT, warp=None):
    """Matte of a line of capitals centred on (x, y), in panel units; warp = 2x3 matrix instead (letters laid out in their own units)."""
    f = ImageFont.truetype(font, max(4, int(200))); xs, w = [], 0.
    for c in s: xs.append(w); w += f.getlength(c) + spacing * 200
    w -= spacing * 200; im = Image.new("L", (int(w) + 80, 300), 0); d = ImageDraw.Draw(im)
    for c, q in zip(s, xs): d.text((40 + q, 150), c, 255, font=f, anchor="lm")
    a = np.asarray(im, np.float32) / 255; k = size / 200; M = np.array([[k, 0, x - (w / 2 + 40) * k], [0, k, y - 150 * k]], float) if warp is None else np.asarray(warp, float) @ np.array([[k, 0, x - (w / 2 + 40) * k], [0, k, y - 150 * k], [0, 0, 1]], float)
    v = T.view; B = np.array([[v[0] * T.z, 0, ((-W / 2) * v[0] + W / 2 + v[1]) * T.z - T.x0], [0, v[0] * T.z, ((-H / 2) * v[0] + H / 2 + v[2]) * T.z - T.y0], [0, 0, 1]]); M = B[:2] @ np.vstack([M, [0, 0, 1]]); sc = math.sqrt(abs(np.linalg.det(M[:, :2]))); a = G(a, .45 / sc) if sc < .6 else a; return np.clip(cv2.warpAffine(a, M, (T.w, T.h), flags=cv2.INTER_LINEAR), 0, 1)
def layer(T, fn):
    """Paint something apart; returns colour and matte (painted on black and on white)."""
    out = []
    for c in (0., 1.): U = Tela(T.z, T.view); U.im[:] = c; fn(U); out.append(U.im)
    a = np.clip(1 - (out[1] - out[0]).mean(-1), 0, 1); return out[0], a
def put(T, L, M=None, shade=1.):
    """Lay a layer back, moved by a 2x3 matrix in panel units."""
    c, a = L
    if M is not None:
        v = T.view; s = v[0] * T.z; b = np.array([(-W / 2 * v[0] + W / 2 + v[1]) * T.z, (-H / 2 * v[0] + H / 2 + v[2]) * T.z]); Mm = np.asarray(M, float).copy(); R = Mm[:, :2]; q = np.c_[R, R @ (-b) + Mm[:, 2] * s + b]; c, a = (cv2.warpAffine(i, q, (T.fw, T.fh), flags=cv2.INTER_LINEAR) for i in (c, a))
    z = np.s_[T.y0:T.y0 + T.h, T.x0:T.x0 + T.w]; T.im[:] = T.im * (1 - a[z][..., None]) + c[z] * shade
def turn(c, deg, k=1., d=(0, 0)): a = math.radians(deg); R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]) * k; return np.c_[R, A(*c) - R @ A(*c) + A(*d)]
def rot(deg, c=(0, 0), k=1., d=(0, 0)): M = turn(c, deg, k, d); return lambda p: p @ M[:, :2].T + M[:, 2]
def smoke(T, x, y, t, h=420., al=.5, n=6, seed=0, w=1.):
    """A thread that rises and loses its way."""
    flat(T)
    for i in range(n):
        u = np.linspace(0, 1, 16); f = lambda q: math.sin(q); ph = i * 1.7 + seed; X = x + w * (u ** 1.3 * (26 + 10 * i) * np.sin(u * 7 - t * 2.6 + ph) + u ** 2 * 40 * np.sin(t * .9 + ph) + (i - n / 2) * 5 * u); Y = y - h * u * (1 - .03 * i); P_ = np.c_[X, Y]; T.line(P_, 16 + 12 * i * w, hexc("c9c7b0"), al * .16, (.05, .7), 50); T.line(P_, 3.4, hexc("ece6cc"), al * (.75 - .08 * i), (.05, .7), 50)
def puff(T, c, r, t, al, seed=5):
    y, x = T.yx(); n_ = turned(T.n(96, 54, seed), 0, -60 * t * T.z, -18 * t * T.z) + .55 * turned(T.n(40, 22, seed + 1), 0, -90 * t * T.z, 0) + .25 * turned(T.n(15, 9, seed + 2), 0, -110 * t * T.z, 0); m = np.exp(-(((x - c[0]) / r[0]) ** 2 + ((y - c[1]) / r[1]) ** 2)) * (.52 + .42 * np.tanh(.75 * n_)) * al; T.im[:] = T.im * (1 - m[..., None]) + hexc("a9a898") * m[..., None]
def light(T, spots, amb=(.05, .06, .08)):
    """Darkness, and the lamps that open it: (x, y, radius, strength, colour)."""
    y, x = T.yx(); L = np.ones((T.h, T.w, 3), np.float32) * np.array(amb, np.float32)
    for X, Y, r, a, c in spots: L += (a / (1 + (((x - X) ** 2 + (y - Y) ** 2) / (r * r))) ** 1.5)[..., None] * hexc(c)
    T.im *= L
def glow(T, X, Y, r, a, c): y, x = T.yx(); g = a * np.exp(-((x - X) ** 2 + (y - Y) ** 2) / (r * r)); T.im += g[..., None] * hexc(c)
def dress_side(T, s, tex, v=False):
    P_ = [(424, 1190), (330, 1290), (214, 1470), (170, 1640), (230, 1800), (262, 1960), (250, 2300), (1330, 2300), (1380, 1900), (1400, 1560), (1330, 1300), (1180, 1150), (1080, 1100), (820, 1190), (600, 1214)]
    stuff(T, P_, BLACK, .42, [([(520, 1260), (420, 1500), (400, 1800), (440, 2200)], .24, .24, 70, 60), ([(1240, 1260), (1300, 1600), (1260, 2100)], .22, .22, 70, 70), ([(300, 1700), (460, 1760), (640, 1720)], .2, .22, 50, 50)], tex, [((330, 1520), (150, 170), .22, 20)], lit="93a09a", grain=.02); T.line([(424, 1190), (600, 1214), (820, 1190), (1080, 1100)], 5, hexc("6b7674"), .55, (.1, .1), 60)
def suit_side(T, s, tex):
    P_ = [(440, 1190), (330, 1300), (230, 1500), (180, 1760), (176, 2300), (1480, 2300), (1500, 1800), (1450, 1420), (1330, 1200), (1190, 1080), (1080, 1090), (800, 1190)]
    stuff(T, P_, SUIT, .52, [([(1180, 1220), (1290, 1520), (1300, 2000)], .22, .26, 80, 70), ([(420, 1700), (560, 1760), (740, 1720)], .2, .26, 54, 54), ([(300, 1900), (460, 2000), (700, 1980)], .2, .26, 54, 54)], tex, [((1100, 1240), (220, 120), .16, 20), ((330, 1500), (110, 220), .10, 10)])
    C = [(452, 1110), (520, 1090), (760, 1080), (980, 1000), (1110, 960), (1180, 1070), (1100, 1140), (820, 1230), (560, 1330), (440, 1400), (410, 1260)]; stuff(T, C, LINEN, .66, [([(560, 1150), (520, 1240), (450, 1370)], .1, .2, 30, 40)], tex, [((500, 1240), (70, 100), .14, 0)], lit="fbf4dc", spline_=False)
    stuff(T, [(420, 1270), (446, 1330), (430, 1500), (380, 1800), (300, 2300), (240, 2300), (290, 1800), (350, 1500), (380, 1330)], WINE, .46, [([(420, 1330), (390, 1600), (330, 1900)], .24, .1, 20, 30)], tex, lit="c98a70")
    L_ = [(1180, 1070), (1100, 1140), (820, 1240), (570, 1360), (470, 1500), (420, 1800), (380, 2300), (560, 2300), (620, 2000), (700, 1800), (640, 1640), (760, 1600), (700, 1500), (960, 1330), (1180, 1200)]; stuff(T, L_, SUIT, .62, [([(620, 1500), (560, 1800), (500, 2200)], .18, .2, 50, 50)], tex, spline_=False)
def seat(T, P_, t=0, base=.5): stuff(T, P_, LEATHER, base, [], None, [((P_[0][0] + 60, P_[0][1] + 60), (160, 120), .22, 0)], lit="f1c78e")
# ---------------------------------------------------------------- the photograph
def snapshot(T, c, k, deg, torn=True, plain=False, half="L"):
    """The seaside, August 1973. (c = centre in panel units; a print is 900 x 640 units.) torn: only his half is left, and the hand of the other; half="R" is the other."""
    g = T.get(); wp = rot(deg); pl = lambda: T.place(k, c, False, wp); pl(); x1 = 96 if torn else 450; edge = [(x1, -320), (x1 + 16, -240), (x1 - 8, -160), (x1 + 14, -70), (x1 - 12, 20), (x1 + 12, 110), (x1 - 6, 200), (x1 + 14, 260), (x1, 320)] if torn else [(450, -320), (450, 320)]
    rt = torn and half == "R"; torn = torn and not rt; x1 = 96 if rt else x1; edge = [(x1, -320), (x1 + 16, -240), (x1 - 8, -160), (x1 + 14, -70), (x1 - 12, 20), (x1 + 12, 110), (x1 - 6, 200), (x1 + 14, 260), (x1, 320)] if rt else edge
    out = ([(450, -320)] if rt else [(-450, -320)]) + edge + ([(450, 320)] if rt else [(-450, 320)]); m0 = T.mask([(x + 10, y + 16) for x, y in out], False, 5.); T.im *= (1 - .5 * m0)[..., None]; T.paint(.88, LINEN, T.mask(out, False, .5), .01); inn = [((416 if rt else -416), -286)] + [(min(416, x), max(-286, min(286, y))) for x, y in edge] + [((416 if rt else -416), 286)]; mi = T.mask(inn, False, .5); y, x = T.yx(); keep = T.im.copy(); v = T.P([(0, -286), (0, 286)]); 
    L_ = lambda P_, rmp, b, sp=True, s_=.6: T.paint(b, rmp, T.mask(P_, sp, s_) * 1.)
    L_([(-470, -340), (470, -340), (470, 20), (-470, 20)], [(0., "5f8077"), (1., "cfd0a8")], .78, False); L_([(-470, -90), (-330, -150), (-170, -110), (-20, -176), (160, -120), (320, -170), (470, -110), (470, 0), (-470, 0)], [(0., "3f5a52"), (1., "a5b396")], .52); L_([(-470, -30), (470, -30), (470, 130), (-470, 130)], [(0., "16343a"), (1., "6fa093")], .62, False)
    for i, q in enumerate((0, 34, 66, 96)): T.line([(-460, q), (-200, q + 6 * (-1) ** i), (100, q - 5), (460, q + 3)], 4, hexc("dfe3c2"), .55, (0, 0), 30)
    L_([(-470, 118), (-100, 108), (200, 122), (470, 112), (470, 340), (-470, 340)], [(0., "8f7443"), (1., "ecd9a2")], .70, False)
    if not plain:
        def man():
            sk = lambda P_, b, sh=(): stuff(T, P_, FLESH, b, sh, None, [], BROWN, 3.4, lit="fff0cf")
            if not torn: # the other one: brown suit, open collar, thirty years of patience
                pl(); T.warp = lambda p: wp(p * .56 * [-1, 1] + [222, -196]) ; stuff(T, [(-140, 560), (150, 560), (156, 960), (10, 960), (4, 660), (-6, 960), (-150, 960)], SUIT, .42, [([(-70, 620), (-76, 940)], .2, .2, 26, 26), ([(80, 620), (86, 940)], .2, .2, 26, 26)], spline_=False); B_ = [(-60, 168), (-150, 196), (-186, 270), (-168, 440), (-156, 636), (0, 652), (160, 636), (168, 440), (186, 270), (150, 196), (60, 168)]; stuff(T, B_, SUIT, .5, [([(-70, 260), (-50, 420), (-64, 620)], .2, .26, 40, 40), ([(90, 260), (74, 420), (92, 620)], .2, .26, 40, 40)]); T.paint(.8, LINEN, T.mask([(-54, 150), (54, 150), (10, 420), (-10, 420)], False, .5)); T.line([(0, 420), (6, 640)], 7, DARK, .7, (0, 0), 4); sleeve(T, [(-160, 260), (-200, 420), (-180, 620)], [52, 46, 38], SUIT, .54, cap=True, cuff=9)
            pl(); q = [(-222, 300), (-226, 120), (-200, 96), (-60, 96), (-40, 120), (-44, 300), (-118, 300), (-134, 170), (-150, 300)]; sk(q, .60)
            sk([(-150, -130), (-222, -112), (-246, -60), (-226, 20), (-216, 110), (-46, 110), (-36, 20), (-14, -60), (-36, -112), (-106, -130)], .68, [([(-130, -100), (-134, 0), (-130, 90)], .1, .16, 22, 20), ([(-210, -40), (-170, -20), (-136, -30)], .12, .16, 16, 14), ([(-120, -30), (-80, -20), (-46, -42)], .12, .16, 16, 14), ([(-170, 40), (-130, 46), (-90, 40)], .06, .10, 10, 10)])
            stuff(T, [(-220, 84), (-42, 84), (-36, 150), (-34, 206), (-116, 210), (-132, 160), (-150, 210), (-230, 206), (-226, 150)], RED, .5, [([(-190, 100), (-196, 150), (-190, 196)], .2, .2, 14, 14), ([(-128, 92), (-132, 130), (-132, 160)], .2, .2, 8, 8)], spline_=False); T.line([(-218, 92), (-44, 92)], 5, LINEN_W, .9, (0, 0), 4)
            kp = 4.6 * k; g_ = T.get(); lay_hand(T, dict(HANG, arm=1.5), kp, tuple(wp(np.array([[-256., 66.]]))[0] * k + c), (.86, -.42, 0), (-.2, .2, .95), "R", contour=.8); T.place(*g_[:3], g_[3]); sleeve(T, [(-206, -92), (-262, -30), (-284, 24), (-252, 66)], [25, 22, 18, 14], FLESH, .64, None, 0, edge=BROWN, cap=True, amp=0)
        man(); pl()
        c0 = wp(np.array([[-128., -128.]]))[0] * k + c; s = S(.4, smile=1., m=.35, b=.45, hair=DARKHAIR, lod=min(1, k * .3), gx=6, brow=.4); T._tx = getattr(T, "_tx", None) or Tex(T); hk = .145 * k; T.place(hk, (c0[0] + 760 * hk, c0[1] - 1080 * hk), True, head_warp(dict(s, roll=-6 - deg))); alberto_bust_head(T, s)
        if not torn: c1 = wp(np.array([[226., -118.]]))[0] * k + c; s2 = S(.8, smile=.8, b=.35, lod=min(1, k * .3), brow=.6); T.place(hk, (c1[0] - 760 * hk, c1[1] - 1080 * hk), False, head_warp(dict(s2, roll=5 + deg))); alberto_bust_head(T, s2)
        kp = 4.9 * k; f = lay_hand(T, dict(SOFT, arm=6), kp, tuple(wp(np.array([[18., -150.]]))[0] * k + c), (-.70, -.62, 0), (.1, .3, .95), "L", contour=.8); watch(T, f, kp)
        cuffed(T, f, kp, tuple(wp(np.array([[190., -210.] if torn else [166., -112.]]))[0] * k + c), SUIT, .4, start=-3.4)
    pl(); T.im[:] = keep * (1 - mi[..., None]) + T.im * mi[..., None]; T.im[:] = T.im * (1 - .10 * mi[..., None]) + hexc("e8d9a8") * .10 * mi[..., None]; T.line(out + out[:1], 3., EDGE, .6, (0, 0), raw=True); T.place(*g[:3], g[3])
def rot_m(d): a = math.radians(d); return np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
def alberto_bust_head(T, s): tx = T._tx; hair(T, s, True); neck(T, s, tx); face(T, s, tx); hair(T, s); ear(T, s, tx)
def note(T, c, k, deg, n=0):
    """Ten thousand lire, 1000 x 480."""
    wp = rot(deg); T.place(k, c, False, wp); P_ = [(-500, -240), (500, -240), (500, 240), (-500, 240)]; T.im *= (1 - .45 * T.mask([(x + 14, y + 22) for x, y in P_], False, 4.))[..., None]; T.paint(.74 + .02 * (n % 3), [(0., "4a4a3a"), (.5, "a9a27e"), (1., "ece2ba")], T.mask(P_, False, .5), .02); ink = hexc("6b2f22"); g_ = hexc("4d5a48")
    for d, w in ((22, 5), (38, 2.5), (54, 2.5)): q = [(-500 + d, -240 + d), (500 - d, -240 + d), (500 - d, 240 - d), (-500 + d, 240 - d)]; T.line(q + q[:1], w, g_, .8, (0, 0), raw=True)
    for i in range(40): x = -440 + i * 22.5; T.line([(x, -196), (x + 11, -210), (x + 22, -196)], 2, g_, .6, (0, 0), 5); T.line([(x, 196), (x + 11, 210), (x + 22, 196)], 2, g_, .6, (0, 0), 5)
    for i in range(9): T.line(oval((250, 0), 150 - i * 7, 160 - i * 8, 14) + [(400 - i * 7, 0)], 2, g_, .5, (0, 0), 60)
    T.paint(.55, [(0., "4a4a3a"), (.5, "a9a27e"), (1., "ece2ba")], T.mask(oval((250, 20), 60, 84), soft=.5)); T.line([(226, -30), (214, 10), (232, 26), (226, 60)], 5, g_, .8, (.1, .1), 14); T.line([(300, -40), (320, 20), (300, 90)], 14, g_, .6, (.2, .2), 14)
    a = math.radians(deg); M = np.array([[math.cos(a) * k, -math.sin(a) * k, c[0]], [math.sin(a) * k, math.cos(a) * k, c[1]]])
    for s, x, y, z in (("LIRE", -190, -112, 74), ("DIECIMILA", -190, -16, 100), ("10000", -270, 118, 120), ("10000", 410, -150, 56)): T.lay(ink, letters(T, s, x, y, z, .02, DIDOT, M) * .9)
_STILL = {}
def back(T, key_, fn):
    """What does not move is painted once."""
    key_ = (key_, T.im.shape)
    if key_ not in _STILL: fn(); _STILL[key_] = T.im.copy()
    T.im[:] = _STILL[key_]; flat(T)
def still(T, key_, fn):
    key_ = (key_, "l", T.fw)
    if key_ not in _STILL: _STILL[key_] = layer(T, fn)
    return _STILL[key_]
