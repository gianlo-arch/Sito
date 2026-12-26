"""The pictures of È FINITA that are not the bath seen from the side."""
from prova import *
from mani import *
from mano import Hand, hand
from pose import ASK, SOFT, THUMB, lay_hand, holding, cuffed
import volti
CHROME = [(0., "0c1110"), (.25, "3a4643"), (.5, "87938c"), (.75, "d5d8c6"), (1., "fffdf0")]; NIGHT = [(0., "050a0c"), (.4, "13282e"), (.7, "2e5558"), (1., "7fa79c")]; UMB = [(0., "1c0505"), (.4, "5e1712"), (.7, "a2392a"), (1., "e08a63")]
def V(cam): z, X, Y = cam; return (z, (1024 - X) * z, (429 - Y) * z)
_FOG = {}
def giro(c, a, b): v = np.linspace(0, 2 * math.pi, 33); return [(c[0] + a * math.cos(q), c[1] + b * math.sin(q)) for q in v]
def fog_field(T, seed):
    k = (seed, T.fh)
    if k not in _FOG: r = np.random.default_rng(seed); a = sum(cv2.resize(r.normal(0, 1, (int(12 * f), int(26 * f))).astype(np.float32), (1200, 520), interpolation=cv2.INTER_CUBIC) / f ** .8 for f in (1, 2, 4)); _FOG[k] = G(a, 4) / a.std()
    return _FOG[k]
def vapore(T, t, am=.2, y0=640., col="d9dcc6"):
    """Steam: two veils that slide over each other, thickest above the water."""
    h, w = T.h // 4 + 1, T.w // 4 + 1; f = lambda s, dx, dy, k: cv2.warpAffine(fog_field(T, s), np.array([[k, 0, 40 + dx], [0, k, 60 + dy]], float), (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT); s = 512 / w
    m = np.clip(.5 + .42 * f(1, 7 * t, 11 * t, s), 0, 1.3) * np.clip(.5 + .42 * f(2, -6 * t + 300, 8 * t, s * .8), 0, 1.3); y = ((np.arange(h) * 4 / T.z - H / 2 - T.view[2]) / T.view[0] + H / 2); m = m * np.clip(1 - (y0 - y) / 620, .18, 1)[:, None] * am; m = cv2.resize(m.astype(np.float32), (T.w, T.h), interpolation=cv2.INTER_LINEAR); T.im[:] = T.im * (1 - m[..., None]) + hexc(col) * m[..., None]
def luce(T, am=1.):
    """A warm lamp over the door, a cold evening from the window."""
    y, x = T.yx(); w = np.exp(-((x - 900) / 760) ** 2 - ((y - 120) / 520) ** 2)[..., None] * am; c = np.exp(-((x - 1760) / 420) ** 2 - ((y - 260) / 460) ** 2)[..., None] * am; T.im *= .80 + w * np.array([.36, .30, .18], np.float32) + c * np.array([.14, .20, .24], np.float32)
# ---------------------------------------------------------------- letters written with a finger on steam
ST = {"F": [[(.1, 1), (.08, 0), (.72, .03)], [(.1, .5), (.58, .48)]], "I": [[(.3, 0), (.28, 1)]], "N": [[(.08, 1), (.1, 0), (.7, 1), (.72, 0)]], "T": [[(0, .03), (.8, 0)], [(.4, 0), (.38, 1)]], "O": [[(.42, 0), (.06, .32), (.1, .78), (.44, 1), (.78, .7), (.74, .24), (.42, 0)]], "A": [[(.02, 1), (.38, 0), (.76, 1)], [(.16, .64), (.62, .62)]], "L": [[(.12, 0), (.1, 1), (.68, .97)]], "S": [[(.7, .12), (.36, 0), (.1, .22), (.4, .5), (.7, .76), (.4, 1), (.06, .88)]], "H": [[(.1, 0), (.08, 1)], [(.7, 0), (.68, 1)], [(.1, .5), (.7, .48)]], "M": [[(.04, 1), (.12, 0), (.44, .62), (.78, 0), (.84, 1)]], "P": [[(.1, 1), (.1, 0), (.62, .06), (.66, .4), (.12, .54)]], "È": [[(.7, .02), (.1, 0), (.08, 1), (.72, .98)], [(.1, .5), (.58, .49)], [(.22, -.34), (.46, -.17)]]}
def scritta(T, s, x, y, h, n=99., w=.115, al=.8, gap=.34):
    """n = how many letters have come out so far."""
    W_ = {" ": .5, "I": .56}; X = x - h * .5 * sum(W_.get(c, .8) * .82 + gap * .42 for c in s); r = np.random.default_rng(len(s)); m = T.new(0.); k = 0
    for c in s:
        a = W_.get(c, .8)
        if c != " ":
            v = min(1., max(0., n - k)); k += 1
            for st in ST[c]:
                if v > 0: q = [(X + p * h * .82 + r.normal(0, .012) * h, y + (z - .5) * h + r.normal(0, .012) * h) for p, z in st]; q_ = T.P(spline(q, 40) if c in "OSP" else q); cv2.polylines(m, [np.round(q_ * 16).astype(np.int32)], False, float(v), max(1, int(w * h * T.k)), cv2.LINE_AA, 4)
            if v > 0 and r.random() < .55: xx = X + r.uniform(.1, .6) * h; l = r.uniform(.2, .8) * h * v; cv2.line(m, *[tuple(int(u) for u in p) for p in T.P([(xx, y + .5 * h), (xx + 1, y + .5 * h + l)])], float(.8 * v), max(1, int(.03 * h * T.k)), cv2.LINE_AA)
        X += h * (a * .82 + gap * .42)
    m = G(m, 1.2 * T.k); e = np.clip(G(m, 3. * T.k) - m, 0, 1); T.lay(hexc("2d3c39"), m * al); T.lay(hexc("f3f1dc"), np.clip(e * 1.5, 0, 1) * al * .5)
# ---------------------------------------------------------------- the tap
def rubinetto(T, t, fall, scene, wob=0.):
    """Chrome, enormous; the whole story is in it, bent. scene = the bath, small. fall = when the drop lets go."""
    T.view = V((1 + .03 * t / 3, 1024, 429)); T.im[:] = hexc("22332f"); y, x = T.yx(); T.im[:] = ramp(np.clip(.34 + .10 * T.n(60, 60, 3) + .16 * (y / 858 - .5), 0, 1), TILE); T.place(1.)
    for x_ in (260, 760, 1330, 1830): T.line([(x_, -40), (x_ + 10, 900)], 7, hexc("172420"), .6, (0, 0), raw=True)
    P_ = [(560, -60), (1490, -60), (1500, 160), (1440, 330), (1330, 430), (1024, 462), (720, 430), (610, 330), (550, 160)]; shadow(T, [(p[0] + 70, p[1] + 60) for p in P_], .5, 26); m = T.mask(P_, soft=1.); u = (x - 1024) / 480; q = np.clip(.42 + .34 * np.cos(u * 2.6 + .7) - .5 * np.clip(np.abs(u) - .72, 0, 1) + .10 * np.sin(u * 11), 0, 1); T.paint(q.astype(np.float32), CHROME, m, .01)
    r2 = ((x - 1024) / 400) ** 2 + ((y - 170) / 232) ** 2; k = np.clip(1 - r2, 0, 1); f = .60 + .40 * r2; sh, sw = scene.shape[:2]; mx = ((x - 1024) / 400 * f * .54 + .5) * sw; my = ((y - 170) / 232 * f * .54 + .50) * sh; R = cv2.remap(scene, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); a = m * sm(1.0, .82, r2) * .86; T.im[:] = T.im * (1 - a[..., None]) + R * (.55 + .55 * k[..., None]) * a[..., None]
    T.line([(700, 40), (690, 200), (760, 330)], 20, hexc("fffef2"), .75, (.4, .5)); T.line([(1420, 60), (1410, 240)], 9, hexc("fffef2"), .5, (.4, .5)); T.line(P_ + P_[:1], 5, DARK, .85, (0, 0), 200)
    for i, d in enumerate((fall, fall + 60)):
        s = t - d; g = ease(t, d - 2.2, d); Y = 462 + 74 * g; rr = 74 * (.25 + .75 * g)
        if s > 0: Y += .5 * 9810 * s * s * .5; rr = 70
        if i or Y > 1000 or rr < 22: continue
        nk = 1. if s <= 0 else 0.; D = [(1024 - rr * .5 * nk - (0 if nk else 2), Y - rr * (.9 if nk else 1.7)), (1024 - rr * .86, Y + rr * .05), (1024 - rr * .6, Y + rr * .72), (1024, Y + rr), (1024 + rr * .6, Y + rr * .72), (1024 + rr * .86, Y + rr * .05), (1024 + rr * .5 * nk + (0 if nk else 2), Y - rr * (.9 if nk else 1.7))]; m = T.mask(D, soft=.8)
        mx = (.5 - (x - 1024) / rr * .46) * sw; my = (.5 - (y - Y) / rr * .46) * sh; R = cv2.remap(scene, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); T.im[:] = T.im * (1 - m[..., None]) + np.clip(R * 1.12 + .05, 0, 1) * m[..., None]; T.line(D + D[:1], 3.4, hexc("10201f"), .8, (0, 0), 90); T.line([(1024 - rr * .52, Y - rr * .1), (1024 - rr * .5, Y + rr * .35)], 9, hexc("ffffff"), .9, (.3, .3)); T.line([(1024 - rr * .3, Y + rr * .84), (1024 + rr * .4, Y + rr * .8)], 5, hexc("ffffff"), .6, (.4, .4))
# ---------------------------------------------------------------- telephones
def schermo(T, w, h, on, fn, warp, c, rf=None):
    """A telephone w x h centred on c. fn paints the lit screen in its own units."""
    rr = lambda a, b, r_: [(x, y) for sx, sy in ((1, -1), (1, 1), (-1, 1), (-1, -1)) for x, y in [(sx * (a - r_) + r_ * math.cos(v), sy * (b - r_) + r_ * math.sin(v)) for v in np.linspace({(1, -1): -1.57, (1, 1): 0, (-1, 1): 1.57, (-1, -1): 3.14}[(sx, sy)], {(1, -1): 0, (1, 1): 1.57, (-1, 1): 3.14, (-1, -1): 4.71}[(sx, sy)], 7)]]
    pl = lambda: T.place(1., c, False, warp); pl(); O_ = rr(w / 2, h / 2, 46); T.im *= (1 - .5 * T.mask([(x + 14, y + 22) for x, y in O_], False, 12.))[..., None]; T.paint(.30, CHROME, T.mask(O_, False, .7), .01); T.line(O_ + O_[:1], 4, hexc("d9dcc9"), .7, (0, 0), raw=True); I_ = rr(w / 2 - 14, h / 2 - 14, 34); m = T.mask(I_, False, .6); keep = T.im.copy(); T.lay(hexc("0a1012"), T.mask(I_, False, .6))
    if rf: rf(); T.im[:] = keep * (1 - m[..., None]) + T.im * m[..., None]; pl()
    if on > 0: old = T.im.copy(); fn(); pl(); n_ = m * on; T.im[:] = old * (1 - n_[..., None]) + T.im * n_[..., None]
    pl(); T.lay(hexc("e8efe0"), T.mask([(-w / 2 + 14, -h / 2 + 14), (w * .02, -h / 2 + 14), (-w * .22, h / 2 - 14), (-w / 2 + 14, h / 2 - 14)], False, 2.) * m * .06)
def testo(T, s, x, y, size, col, warp, c, al=1., font=ROMAN): M = None if warp is None else np.c_[np.array([warp(A((1, 0), (0, 0)))[0] - warp(A((1, 0), (0, 0)))[1], warp(A((0, 1), (0, 0)))[0] - warp(A((0, 1), (0, 0)))[1]]).T, warp(A((0, 0), (0, 1)))[0] + A(*c)]; T.lay(hexc(col), letters(T, s, x, y, size, .02, font, M) * al)
def legno(T, seed=4): T.im[:] = ramp(np.clip(.46 + .10 * T.n(220, 7, seed) + .05 * T.n(40, 3, seed + 1), 0, 1), OCHRE)
def bottiglia(T, c, k, deg=0., level=.16):
    """The shampoo: a finger left."""
    T.place(k, c, False, rot(deg)); P_ = [(-60, 150), (-60, 146), (-66, -40), (-50, -92), (-24, -112), (24, -112), (50, -92), (66, -40), (60, 146), (60, 150)]; V_ = T.new(.60); T.blob(V_, (-36, 10), (14, 110), .3); T.blob(V_, (46, 20), (18, 130), -.22); T.paint(V_, [(0., "0f2a2c"), (.4, "2f6a66"), (.7, "79a898"), (1., "e2ecd2")], T.mask(P_, soft=.7), .01); T.paint(.7, GOLD, T.mask([(-60, 150 - 250 * level), (60, 150 - 250 * level), (60, 148), (-60, 148)], False, .7) * .85); T.paint(.62, UMB, T.mask([(-26, -112), (-26, -168), (26, -168), (26, -112)], False, .7)); T.paint(.86, LINEN, T.mask([(-54, -30), (54, -30), (54, 60), (-54, 60)], False, .6)); [T.line([(-40 + 0 * j, -8 + 20 * j), (40 - 10 * j, -8 + 20 * j)], 6, hexc("7a2a1e"), .85, (0, 0), raw=True) for j in range(3)]; T.line(P_, 3.4, DARK, .85, (0, 0)); T.line([(-26, -112), (-26, -168), (26, -168), (26, -112)], 3.4, DARK, .85, (0, 0), raw=True)
def TELEFONO(T, t, sh, st):
    """A black screen is a mirror; then somebody writes, and the face is gone."""
    T.view = V((1.0 + .012 * t, 1024, 429)); back(T, "sgabello", lambda: legno(T)); T.im[:] = T.im; on = ease(t, 1.5, 1.62); bz = math.sin(t * 190) * 3.4 * (1 if 1.45 < t < 1.95 or 2.15 < t < 2.6 else 0); c = (900 + bz, 440 + bz * .4); w_ = rot(-7 + .10 * bz)
    T.place(1.); shadow(T, oval((1690, 690), 160, 46), .5, 16); bottiglia(T, (1650, 420), 1.75)
    def rf(): s = S(t, b=lid(t, .10, .7), roll=1.2 * math.sin(t)); teo(T, .40, (1080, 250), s); T.lay(hexc("0a1012"), T.new(.46))
    def fn():
        T.place(1.); T.im[:] = ramp(np.clip(.50 + .12 * T.n(200, 90, 5), 0, 1), NIGHT); T.place(1., c, False, w_); T.lay(hexc("f2ecd4"), T.mask([(-430, -120), (430, -120), (430, 130), (-430, 130)], False, 1.2) * .95); testo(T, "IDRAULICO", -120, -62, 62, "20302c", w_, c); testo(T, "Passo quando vuoi", -110, 48, 66, "3a2a1c", w_, c); T.place(1., c, False, w_); f = oval((330, 44), 52, 52); T.paint(.72, GOLD, T.mask(f, soft=.6)); T.line(f + f[:1], 3, DARK, .7, (0, 0), 50); T.line([(312, 26), (312, 42)], 9, DARK, .95, (0, 0), raw=True); T.line([(336, 36), (346, 30), (358, 36)], 6, DARK, .95, (0, 0)); T.line([(304, 58), (330, 76), (356, 56)], 6, DARK, .95, (.1, .1)); testo(T, "21:14", 0, -178, 60, "e9ecd8", w_, c)
    schermo(T, 1060, 500, on, fn, w_, c, rf); T.place(1.); r = np.random.default_rng(3)
    for i in range(26): x, y, q = r.uniform(80, 1960), r.uniform(60, 820), r.uniform(5, 17); T.im *= (1 - .22 * T.mask(oval((x + 3, y + 4), q, q * .8), soft=2.))[..., None]; T.line([(x - q * .4, y - q * .3), (x - q * .1, y - q * .5)], 3.4, hexc("fffbe6"), .85, (.2, .2)); T.line(giro((x, y), q, q * .8), 1.6, hexc("f0e6c0"), .4, (0, 0), 20)
    if on: glow(T, 900, 440, 620, .10 * on, "bcd8c8")
def DUETEL(T, t, sh, st):
    """The two screens, a diptych. They go out together."""
    T.view = V((1.0 + .010 * t, 1024, 429)); back(T, "sgabello2", lambda: legno(T, 14)); e = sh["dur"] - 1.5; on = ease(t, .12, .2) * (1 - ease(t, e, e + .07)); bz = math.sin(t * 190) * 2.6 * on * (1 if t % 1.2 < .7 else 0)
    for cx, name, two, sg in ((704, "NINA", None, 1), (1344, "NON", "RISPONDERE", -1)):
        c = (cx + bz * sg, 429); w_ = rot(.12 * bz)
        def fn(name=name, two=two, c=c, w_=w_):
            T.place(1.); T.im[:] = ramp(np.clip(.52 + .12 * T.n(160, 160, 5 + len(name)), 0, 1), NIGHT if two is None else UMB); testo(T, name, 0, -170, 92, "fbf3d8", w_, c); T.place(1., c, False, w_)
            if two: testo(T, two, 0, -86, 62, "fbf3d8", w_, c)
            else: T.paint(.62, UMB, T.mask([(0, -28), (-44, -72), (-40, -104), (-18, -108), (0, -88), (18, -108), (40, -104), (44, -72)], soft=.8))
            T.place(1., c, False, w_); q = (t * 1.1) % 1; T.line(giro((0, 150), 70 + 60 * q, 70 + 60 * q), 5, hexc("f3ecd0"), .7 * (1 - q), (0, 0), 60); T.paint(.66, [(0., "0c2a18"), (.6, "3f8a52"), (1., "bfe0a8")] if two is None else UMB, T.mask(oval((0, 150), 66, 66), soft=.7)); T.line([(-28, 138), (-14, 168), (14, 168), (28, 138)], 15, hexc("fbf6e2"), 1., (.05, .05))
        schermo(T, 520, 770, on, fn, w_, c)
    T.place(1.); [(T.paint(.62, GOLD, T.mask([(1004, y), (1044, y), (1044, y + 90), (1004, y + 90)], False, .7)), T.line([(1024, y), (1024, y + 90)], 4, DARK, .8, (0, 0), raw=True), T.line([(1004, y), (1044, y), (1044, y + 90), (1004, y + 90), (1004, y)], 3, DARK, .8, (0, 0), raw=True)) for y in (190, 578)]
    if on > 0: glow(T, 704, 420, 460, .08 * on, "a8d0c0"); glow(T, 1344, 420, 460, .08 * on, "e0a080")
def MANOTEL(T, t, sh, st):
    """A wet thumb on a telephone."""
    T.view = V((1.0 + .02 * t, 1060, 429)); back(T, "piastrelle", lambda: (tiles(T, 6, 210., 8), T.im.__imul__(.62))); T._tx = Tex(T); c = (1010 + 3 * math.sin(t * 1.3), 420 + 4 * math.sin(t * 1.7)); w_ = rot(-9 + .5 * math.sin(t)); sl = ease(t, 1.2, 1.75) - .0; e = sh["dur"] - 1.35; call = ease(t, e, e + .08); th = dict(THUMB, tr=84 - 7 * math.sin(min(1, max(0, (t - .9) / .9)) * 3.14)); gr = holding(T, 60., (c[0] + 90 + 18 * sl, c[1] + 210 - 70 * sl), (-.62, .78, 0), "R", "flesh", th)
    def fn():
        T.place(1.); T.im[:] = hexc("efe8cf"); T.place(1., c, False, w_)
        if call < .5:
            T.lay(hexc("2f5a55"), T.mask([(-240, -400), (240, -400), (240, -240), (-240, -240)], False, .5)); testo(T, "Andrea tubi", 0, -292, 52, "f6f0d8", w_, c); dy = -130 * sl
            for i, (y, s_, g) in enumerate(((-170, "Perde sempre?", 1), (-60, "Sempre.", 0), (50, "Passo quando vuoi", 1), (160, "Domenica?", 0), (270, "Anche di notte", 1), (380, "Grazie Andrea", 0))):
                y += dy
                if y > -210: T.place(1., c, False, w_); x_ = -60 if g else 70; T.paint(.80 if g else .62, LINEN if g else [(0., "18382c"), (.6, "7fae8a"), (1., "e2f0cc")], T.mask([(x_ - 165, y - 40), (x_ + 165, y - 40), (x_ + 165, y + 40), (x_ - 165, y + 40)], False, 2.)); testo(T, s_, x_, y, 38, "2a241a", w_, c)
        else: T.place(1.); T.im[:] = ramp(np.clip(.5 + .1 * T.n(120, 120, 3), 0, 1), NIGHT); testo(T, "NINA", 0, -170, 92, "fbf3d8", w_, c); T.place(1., c, False, w_); T.paint(.62, UMB, T.mask([(0, -28), (-44, -72), (-40, -104), (-18, -108), (0, -88), (18, -108), (40, -104), (44, -72)], soft=.8)); q = (t * 1.1) % 1; T.line(giro((0, 110), 60 + 60 * q, 60 + 60 * q), 5, hexc("f3ecd0"), .7 * (1 - q), (0, 0), 60)
    schermo(T, 500, 780, 1., fn, w_, c); gr(); luce(T, .8); T.place(1.); r = np.random.default_rng(4)
    for i in range(12): x, y, q = r.uniform(820, 1220), r.uniform(120, 780), r.uniform(5, 13); T.line([(x - q * .4, y - q * .3), (x - q * .1, y - q * .5)], 3.4, hexc("fffdf0"), .9, (.2, .2)); T.line(giro((x, y), q, q), 1.8, hexc("4a5a50"), .5, (0, 0), 20)
# ---------------------------------------------------------------- hands on the rim
def bordo(T):
    def f():
        T.im[:] = ramp(np.clip(.30 + .05 * T.n(80, 30, 4), 0, 1), STEEL); y, x = T.yx(); foam(T, lambda x: 0 * x + 30 + 26 * np.sin(x * .006), 300, -80, 2130, 0., 900, (14, 52), 5, 0., 0., .2, .5); V_ = T.new(.82); T.place(1.); T.tint(V_, [(-60, 268), (2110, 268)], .16, 40, 16, (0, 0)); T.tint(V_, [(-60, 700), (2110, 700)], -.42, 150, 60, (0, 0)); T.tint(V_, [(-60, 250), (2110, 250)], -.3, 10, 24, (0, 0)); T.paint(V_, ENAMEL, T.mask([(-80, 246), (2130, 246), (2130, 900), (-80, 900)], False, 1.), .012); T.line([(-80, 246), (2130, 246)], 4, hexc("3b3a2c"), .8, (0, 0), raw=True); T.im *= (1 - .55 * sm(720, 860, y))[..., None]
    import attrezzi; [attrezzi._STILL.pop(x) for x in list(attrezzi._STILL) if isinstance(x[0], tuple) and x[0][0] == "bordo"]        # the camera moves: yesterday's rim is of no use, and it weighs 21 MB
    back(T, ("bordo", T.view), f)
def gocce(T, L, seed=2):
    for x, y, q in L: T.im *= (1 - .25 * T.mask(oval((x + 4, y + 5), q, q * .75), soft=2.))[..., None]; T.line(giro((x, y), q, q * .75), 1.8, hexc("7d8272"), .6, (0, 0), 20); T.line([(x - q * .4, y - q * .25), (x, y - q * .45)], 4, hexc("ffffff"), .95, (.2, .2))
def MANO(T, t, sh, st):
    """Fingertips of eighty years."""
    T.view = V((1.02 + .016 * t, 1000, 429)); bordo(T); T.place(1.); T._tx = Tex(T); up = ease(t, 0, .7); c = (1230, 900 + 260 * (1 - up) + 5 * math.sin(t * 1.4)); wg = 4 * math.sin(max(0, t - 1.) * 3.2) * ease(t, 1., 1.3) * (1 - ease(t, 2.6, 3.2)); q = dict(ASK, slim=.82, mcp=(6 + wg, 9 - wg, 13 + wg, 18 - wg), pip=(10, 13, 16, 20)); f = lay_hand(T, q, 49., c, (-.52, .85, .06), (.02, .08, -1), "R", tone=.07); h = f.h; g = T.get()
    for i in range(4):
        a, b = A(*f(h.joint(i, 2) - 0))[:2] if False else None, None
    for i in range(5):
        p = np.array([c[0] + (h.tip(i)[0] - f.o[0]) * 49., c[1] - (h.tip(i)[1] - f.o[1]) * 49.]); j = h.joint(i, 1 if i == 4 else 2); j = np.array([c[0] + (j[0] - f.o[0]) * 49., c[1] - (j[1] - f.o[1]) * 49.]); d = p - j; L_ = np.linalg.norm(d); d = d / L_; n = A(-d[1], d[0]); r = np.random.default_rng(i)
        for k in range(6): u = r.uniform(-14, 14); s0, s1 = sorted(r.uniform(.05, 1.0, 2)); s1 = max(s1, s0 + .35); P_ = [j + d * L_ * (s0 + (s1 - s0) * v) + n * (u + 5 * math.sin(v * 7 + k)) for v in np.linspace(0, 1, 6)]; T.line(P_, 3.4, BROWN, .55, (.35, .35)); T.line([p_ + n * 4 for p_ in P_], 2.6, hexc("fbe6bd"), .5, (.35, .35))
    gocce(T, [(420, 420, 17), (520, 610, 12), (1660, 470, 15), (1770, 600, 21), (300, 560, 9), (1560, 660, 11)]); luce(T, .9); vapore(T, st["T"], .16, 500)
def MIGNOLI(T, t, sh, st):
    """Two centimetres, as large as a square. Only a little finger crosses them."""
    T.view = V((1.0 + .014 * t, 1024, 440)); bordo(T); T.place(1.); T._tx = Tex(T); u = ease(t, sh["dur"] - 2.9, sh["dur"] - 1.7); k = 45.; br = 2.5 * math.sin(t * 1.5)
    f = lay_hand(T, dict(SOFT, ab=(3, 1, -1, -4), ta=44), k, (640, 860 + br), (.10, 1, .04), (-.04, .10, 1), "R"); g = lay_hand(T, dict(SOFT, slim=.80, ab=(3, 1, -1, -5 - 17 * u), mcp=(14, 18, 22, 28 - 16 * u), ta=44), k, (1352 - 30 * u, 880 - br), (-.10 - .03 * u, 1, .04), (.04, .10, 1), "L", tone=.07)
    gocce(T, [(300, 460, 15), (1024, 700, 12), (1780, 520, 17), (1700, 700, 10), (380, 660, 11)]); luce(T, .9); vapore(T, st["T"], .12, 500)
# ---------------------------------------------------------------- eyes as large as the world
def occhio(T, t, who, inside, pup=1., blink=0., lookx=0.):
    M_ = who == "A"; T.view = V((1.0 + .014 * t, 1024, 429)); V_, R = T.new(.70), T.new(); T.place(1.); T._tx = Tex(T); T.blob(V_, (1024, 120), (900, 130), -.18); T.blob(V_, (300, 420), (220, 300), -.12); T.blob(V_, (1024, 860), (900, 120), .06); T.blob(R, (1500, 820), (500, 200), .3)
    U = A((210, 520), (520, 210), (1040, 90), (1560, 220), (1880, 480)); L_ = A((210, 520), (520, 700), (1040, 790), (1540, 720), (1880, 480)); U = U + (L_ - U) * blink * .98; T.tint(V_, U + A(0, -70), -.26, 70, 18, (.1, .1)); T.tint(V_, L_ + A(0, 50), -.10, 40, 60, (.1, .1)); flesh(T, V_, T.new(1.), R, T._tx); o = np.vstack([spline(U, 60), spline(L_, 60)[::-1]]); mo = T.mask(o, False, 1.); W_ = T.new(.86); T.tint(W_, U, -.40, 110, 110, (.03, .03)); T.blob(W_, (260, 520), (120, 80), -.2); T.blob(W_, (1840, 480), (120, 80), -.2); T.paint(W_, [(0., "3a2417"), (.35, "8a6f56"), (.65, "cdbd9c"), (1., "f6efd8")], mo)
    r = np.random.default_rng(5); [T.line([(x0, y0), (x0 + 60 * sg, y0 + r.uniform(-20, 20)), (x0 + 150 * sg, y0 + r.uniform(-50, 50))], r.uniform(1.5, 3), hexc("a84a38"), .35, (.1, .8), clip=mo) for sg, x0 in ((1, 300), (-1, 1780)) for y0 in r.uniform(400, 620, 7)]
    c = (1024 + lookx, 440); ro = 338; ring = T.mask(oval(c, ro, ro), soft=2.) * mo; y, x = T.yx(); q = np.hypot(x - c[0], y - c[1]) / ro; an = np.arctan2(y - c[1], x - c[0]); fib = .5 + .22 * np.sin(an * 61 + 3 * np.sin(q * 9)) + .16 * np.sin(an * 137 + 2) + .12 * T.n(5, 5, 4); I_ = [(0., "120804"), (.35, "42270f"), (.65, "8a5a22"), (1., "e0b060")] if M_ else [(0., "07140f"), (.35, "1f4a3a"), (.65, "5b9070"), (1., "d2e2a0")]; T.paint((fib * (1.12 - .85 * np.clip((q - .72) / .28, 0, 1)) - .26 * np.exp(-((y - (c[1] - ro)) / 150) ** 2)).astype(np.float32), I_, ring)
    rp = ro * .40 * pup; keep = T.im.copy(); inside and inside(c, ro, rp); T.im[:] = keep * (1 - ring[..., None]) + T.im * ring[..., None]; T.place(1.)
    T.line(giro(c, ro, ro), 10, hexc("0e0b08"), .8, (0, 0), 160, clip=mo); T.lay(hexc("fffef4"), T.mask([(c[0] - 190, c[1] - 200), (c[0] - 70, c[1] - 232), (c[0] - 60, c[1] - 130), (c[0] - 180, c[1] - 96)], False, 3.) * mo * .88); T.line([(c[0] - 126, c[1] - 220), (c[0] - 120, c[1] - 110)], 6, hexc("4a5a54"), .5, (0, 0), raw=True, clip=mo); T.line([(300, 610), (700, 752), (1040, 778), (1500, 716)], 9, hexc("fff8e4"), .5, (.3, .3)); T.line(U, 30, DARK, .97, (.02, .2)); T.line(L_, 7, BROWN, .8); T.line([(200, 380), (560, 80 + 200 * blink), (1040, -20 + 200 * blink), (1600, 90 + 200 * blink), (1930, 380)], 9, BROWN, .7, (.1, .1)); su, sl = spline(U, 70), spline(L_, 70)
    for i in range(6, 68, 2): a = su[i]; w_ = (i - 35) / 35; l = (120 if M_ else 175) * (1 - .3 * abs(w_)); T.line([a, a + A(w_ * 60, -l * .5 + l * blink), a + A(w_ * 150, -l * (1 - 1.6 * blink))], 13, DARK, .95, (0, .9), 10)
    for i in range(10, 66, 5): a = sl[i]; w_ = (i - 35) / 35; T.line([a, a + A(w_ * 40, 34), a + A(w_ * 90, 60)], 6, DARK, .7, (0, .9), 8)
def OBLO(T, t, sh, st):
    """In the eye, a washing machine begins to turn."""
    g = ease(t, .7, 1.6); w = 5.2 * max(0, t - .7) * g
    def inside(c, ro, rp):
        R_ = ro * (.40 + .40 * g); T.place(1.); T.lay(hexc("0b1518"), T.mask(oval(c, R_, R_), soft=2.)); r = np.random.default_rng(2); D = T.mask(oval(c, R_ * .97, R_ * .97), soft=2.)
        if g > .02:
            T.lay(hexc("33626a"), D * (.55 * g) * (T.yx()[0] > c[1] + 40 * math.sin(w)).astype(np.float32))
            for i, (rm, s_) in enumerate(((UMB, 1.0), (LINEN, 1.25), (NAVY, .9), (LINEN, .8), (GOLD, .7), (UMB, .7), (STEEL, 1.))):
                a = w + i * .9; d = R_ * (.42 + .22 * math.sin(i * 2.1)); fl = max(0, -math.sin(a)) * 60; p = A(c[0] + d * math.cos(a), c[1] + d * math.sin(a) + fl); k = R_ * .27 * s_; P_ = [p + k * A(math.cos(v + a * 1.3), .72 * math.sin(v + a * 1.3)) * (1 + .28 * math.sin(3 * v + i + w)) for v in np.linspace(0, 6.28, 11)[:-1]]; V_ = T.new(.62); T.blob(V_, tuple(p - k * .3), (k * .6, k * .5), .24); T.paint(V_, rm, T.mask(P_, soft=1.) * D * g, .02); T.line(P_ + P_[:1], 4, DARK, .7 * g, (0, 0), 60, clip=D); T.line([p - k * A(.5, .1), p, p + k * A(.4, .3)], 4, DARK, .4 * g, (.2, .4), clip=D)
        T.line(giro(c, R_ + 16, R_ + 16), 34 * g + 2, hexc("8d978d"), g, (0, 0), 160); T.line(giro((c[0] - 3, c[1] - 4), R_ + 22, R_ + 22), 8 * g + 1, hexc("f4f4e2"), .8 * g, (0, 0), 160); T.line(giro(c, R_, R_), 6, DARK, .9, (0, 0), 160)
    occhio(T, t, "A", inside, 1., math.exp(-((t - .45) / .07) ** 2))
def IRIDE(T, t, sh, st):
    """What she reads. The pupil, at last, opens."""
    p = 1 + .75 * ease(t, .9, 1.7)
    def inside(c, ro, rp): T.place(1.); T.lay(hexc("050807"), T.mask(oval(c, rp, rp), soft=5.)); y, x = T.yx(); T.lay(hexc("c9d2c0"), T.mask([(c[0] - 215, c[1] - 78), (c[0] + 215, c[1] - 78), (c[0] + 205, c[1] + 96), (c[0] - 205, c[1] + 96)], False, 5.) * .62); scritta(T, "È FINITO", c[0], c[1] - 22, 62, 99, .13, .95); scritta(T, "LO SHAMPOO", c[0], c[1] + 58, 38, 99, .14, .95)
    occhio(T, t, "B", inside, p, math.exp(-((t - .5) / .07) ** 2))
# ---------------------------------------------------------------- two mountain ranges
def tela_alta(z, w, h, view): U = Tela(z, view); U.fw, U.fh = int(round(w * z)), int(round(h * z)); U.w, U.h, U.x0, U.y0 = U.fw, U.fh, 0, 0; U.im = np.zeros((U.h, U.w, 3), np.float32); return U
def MONTI(T, t, sh, st):
    """The world turned by ninety degrees: his face is one range, hers another, hung from the sky. Between them, the washing."""
    push = 1 + .012 * t; T.view = (1., 0., 0.); sky(T, t, 500, 7.); y, x = T.yx(); T.im[:] = T.im * (1 - .0) ; glow(T, 1500, 430, 620, .34, "f0b060"); T.place(1.); K = 1.26 * push; w, h = 858, 2048; L = []
    a, b = st["a"], st["b"]
    for bg in (0., 1.):
        U = tela_alta(T.z, w, h, (1., 0., 0.)); U.im[:] = bg; cy = 1024 - 470 * K
        U.x0, U.y0, U.w, keep = 0, 0, int(400 * T.z), U.im; U.im = keep[:, :U.w].copy(); teo(U, K, (232 + 118 * K, cy), a); keep[:, :U.w] = U.im; x0 = int(458 * T.z); U.x0, U.w = x0, U.fw - x0; U.im = keep[:, x0:].copy(); nina(U, K, (w - 232 - 150 * K, cy), b); keep[:, x0:] = U.im; L.append(np.rot90(keep).copy())
    al = np.clip(1 - (L[1] - L[0]).mean(-1), 0, 1); c = L[0]; hh, ww = min(c.shape[0], T.h), min(c.shape[1], T.w); T.place(1.)
    sag = lambda x: 402 + 34 * (1 - ((x - 1024) / 1100) ** 2) + 3 * math.sin(t * 1.4 + x * .01); T.line([(x_, sag(x_)) for x_ in np.linspace(-60, 2110, 40)], 3, hexc("2a1c10"), .95, (0, 0), raw=True)
    for i, (x_, kind) in enumerate(((330, "s"), (372, "s"), (640, "m"), (860, "s"), (902, "s"), (1160, "m"), (1390, "s"), (1432, "s"), (1700, "s"), (1742, "s"))):
        q = sag(x_); sw = .10 * math.sin(t * 1.7 + x_ * .02) + .05; w_ = lambda p, x_=x_, q=q, sw=sw: np.stack([x_ + p[:, 0] + sw * p[:, 1], q + p[:, 1]], 1); T.place(1., (0, 0), False, w_); rm = [UMB, LINEN, GOLD, NAVY, LINEN][(i // 2) % 5] if kind == "s" else [LINEN, STEEL][i % 2]; P_ = [(-9, 0), (10, 0), (11, 34), (26, 46), (24, 58), (4, 58), (-9, 44)] if kind == "s" else [(-46, 0), (46, 0), (78, 34), (58, 52), (42, 36), (44, 84), (-44, 84), (-42, 36), (-58, 52), (-78, 34)]; V_ = T.new(.66); T.blob(V_, (-6, 20), (18, 30), .16); T.paint(V_, rm, T.mask(P_, False, .8), .02); T.line(P_ + P_[:1], 2.4, DARK, .8, (0, 0), raw=True); [T.line([(p, -7), (p, 7)], 4, hexc("d8b070"), 1., (0, 0), raw=True) for p in ((0,) if kind == "s" else (-36, 36))]
    T.im[:hh, :ww] = T.im[:hh, :ww] * (1 - al[:hh, :ww, None]) + c[:hh, :ww]; T.place(1.); y, x = T.yx(); T.im *= 1 + .16 * np.exp(-((y - 429) / 190) ** 2)[..., None] * np.array([1., .72, .35], np.float32); vapore(T, st["T"], .16, 520, "ecd9b0")
# ---------------------------------------------------------------- one drop, three worlds
def SPACCATO(T, t, sh, st):
    """The camera falls with the water: bath, floor, the lady downstairs."""
    Ht = 2700; d0 = st["down"]; Y = 429 + (Ht - 858) * ease(t, d0, d0 + 2.6); vw = (1., 0., 429 - Y)
    def paint():
        U = tela_alta(T.z, 2048, Ht, (1., 0., 0.)); U.place(1.); U.view = (1., 0., 0.); y, x = U.yx(); U.im[:] = ramp(np.clip(.34 + .06 * U.n(70, 70, 3), 0, 1), TILE); r = np.random.default_rng(3)
        for j in range(5):
            for i in range(15): U.paint(float(np.clip(.44 + r.normal(0, .04), 0, 1)), TILE, U.mask([(i * 146 + 4, j * 146 - 60), (i * 146 + 142, j * 146 - 60), (i * 146 + 142, j * 146 + 80), (i * 146 + 4, j * 146 + 80)], False, .8), .03)
        shadow(U, [(180, 560), (1880, 560), (2000, 640), (60, 640)], .6, 20); V_ = U.new(.78); P_ = [(-60, -60), (2110, -60), (2010, 130), (1840, 300), (1560, 384), (480, 384), (210, 300), (40, 130)]; U.tint(V_, [(-60, 60), (300, 330), (1024, 392), (1740, 330), (2110, 60)], -.44, 150, 40, (0, 0)); U.paint(V_, ENAMEL, U.mask(P_, soft=.8), .012); U.line(P_[1:] + P_[:1], 4, hexc("3b3a2c"), .8, (0, 0), 120)
        for x_, sg in ((420, -1), (1630, 1)): Q = [(x_ - 60, 330), (x_ + 60, 330), (x_ + 70, 420), (x_ + 40 + 50 * sg, 540), (x_ + 60 + 40 * sg, 590), (x_ - 50 + 40 * sg, 590), (x_ - 30 + 20 * sg, 480), (x_ - 70, 410)]; U.paint(.62, GOLD, U.mask(Q, soft=.8), .02); U.line(Q + Q[:1], 4, DARK, .85, (0, 0), 90); [U.line([(x_ - 30 + 30 * k + 40 * sg, 560), (x_ - 32 + 30 * k + 40 * sg, 590)], 4, DARK, .7, (0, 0), raw=True) for k in range(3)]
        U.line([(1024, 384), (1024, 470), (1110, 500), (1110, 640)], 44, hexc("4a5552"), 1., (0, 0)); U.line([(1016, 384), (1016, 470), (1100, 496), (1100, 640)], 14, hexc("d8dccb"), .7, (0, 0)); U.paint(.30, STEEL, U.mask(oval((1000, 612), 250, 22), soft=2.) * .9); U.line([(840, 606), (1010, 600), (1170, 608)], 4, hexc("f2f2dc"), .6, (.3, .3))
        for y0, y1, rm, v in ((630, 664, TILE, .62), (664, 730, STONE, .5), (730, 1010, OCHRE, .30), (1010, 1044, STONE, .8)): U.paint(v, rm, U.mask([(-20, y0), (2070, y0), (2070, y1), (-20, y1)], False, .7), .07); U.line([(-20, y0), (2070, y0)], 4, DARK, .8, (0, 0), raw=True)
        for i in range(8): x_ = 60 + i * 270; U.paint(.52, OCHRE, U.mask([(x_, 744), (x_ + 120, 744), (x_ + 120, 1002), (x_, 1002)], False, .8), .08); [U.line(giro((x_ + 60, 873), 14 + 13 * k, 26 + 24 * k), 2.6, DARK, .4, (0, 0), 40) for k in range(4)]; U.line([(x_, 744), (x_ + 120, 744), (x_ + 120, 1002), (x_, 1002), (x_, 744)], 3.4, DARK, .8, (0, 0), raw=True)
        U.paint(.34, SILVER, U.mask([(230, 972), (250, 936), (300, 924), (336, 944), (344, 980), (300, 1000), (246, 998)], soft=.8)); U.line([(340, 980), (380, 996), (420, 984)], 5, hexc("8a6a5a"), .9, (0, .6)); U.line([(238, 962), (228, 956)], 4, DARK, .9, (0, 0), raw=True); U.paint(.5, FLESH, U.mask(oval((262, 928), 12, 13), soft=.6))                    # somebody lives there too
        U.lay(ramp(np.clip(.32 + .08 * U.n(120, 120, 9) + .06 * np.sin(x * .06), 0, 1), [(0., "120d12"), (.5, "4a2f2c"), (1., "a87850")]), (y > 1044).astype(np.float32)); shadow(U, [(-20, 1044), (2070, 1044), (2070, 1110), (-20, 1110)], .5, 26); st_ = oval((1010, 1070), 330, 44); U.im *= (1 - .35 * U.mask(st_, soft=26.))[..., None]
        U.paint(.52, GOLD, U.mask([(300, 1420), (620, 1420), (620, 1660), (300, 1660)], False, .7)); U.paint(.45, TILE, U.mask([(326, 1446), (594, 1446), (594, 1634), (326, 1634)], False, .7), .1); U.line([(330, 1600), (420, 1530), (480, 1580), (590, 1500)], 5, hexc("d8d0a0"), .8, (0, 0))
        C_ = [(640, 2720), (610, 2300), (660, 2140), (800, 2100), (1220, 2100), (1370, 2140), (1420, 2300), (1400, 2720)]; V_ = U.new(.50); U.blob(V_, (860, 2220), (200, 90), .2); U.paint(V_, [(0., "0c1c14"), (.5, "3c6a4a"), (1., "a8c08a")], U.mask(C_, soft=1.), .03); U.line(C_, 5, DARK, .9, (0, 0), 120); D_ = [(760, 2720), (740, 2460), (830, 2330), (960, 2290), (1090, 2300), (1210, 2360), (1280, 2500), (1270, 2720)]; V_ = U.new(.46); U.blob(V_, (930, 2420), (130, 120), .2); U.paint(V_, NAVY, U.mask(D_, soft=1.), .03); U.line(D_, 4, DARK, .9, (0, 0), 100); r = np.random.default_rng(5)
        for i in range(60): x_, y_ = r.uniform(800, 1230), r.uniform(2370, 2690); U.paint(.74, LINEN, U.mask(oval((x_, y_), 6, 6), soft=.6) * U.mask(D_, soft=1.))
        U.paint(.36, OCHRE, U.mask([(1600, 2500), (2070, 2500), (2070, 2720), (1600, 2720)], False, .8), .05); U.line([(1600, 2500), (2070, 2500)], 5, DARK, .8, (0, 0), raw=True); U.paint(.30, OCHRE, U.mask([(1650, 2230), (2030, 2230), (2030, 2496), (1650, 2496)], False, 1.), .05); U.line([(1650, 2230), (2030, 2230), (2030, 2496), (1650, 2496), (1650, 2230)], 5, DARK, .9, (0, 0), raw=True); U.line([(1800, 2230), (1740, 2090)], 5, hexc("a8a890"), .9, (0, 0), raw=True); U.line([(1840, 2230), (1920, 2100)], 5, hexc("a8a890"), .9, (0, 0), raw=True); return U.im.copy()
    k = ("spaccato", T.fh)
    if k not in _FOG: _FOG[k] = paint()
    I = _FOG[k]; y0 = (Y - 429) * T.z; T.im[:] = cv2.warpAffine(I, np.array([[1, 0, 0], [0, 1, y0]], float), (T.w, T.h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE); T.view = vw; T.place(1.); tv = .5 + .25 * math.sin(t * 9) + .25 * math.sin(t * 23)
    T.lay(ramp(np.clip(.62 + .22 * T.n(26, 18, 3 + int(t * 8) % 5) + .2 * (tv - .5), 0, 1), NIGHT), T.mask([(1676, 2254), (1930, 2254), (1930, 2470), (1676, 2470)], False, 5.)); glow(T, 1800, 2360, 620, .13 + .10 * tv, "8fb8d0"); G2 = 9810 * .73; per = 1.15; tip = 4 * math.sin(t * 1.2)
    if Y > 1000:                                                                    # the umbrella, open indoors
        wp = rot(-4 + tip * .5, (1010, 2470)); T.place(1., (0, 0), False, wp); T.line([(1010, 1840), (1010, 2480)], 13, hexc("2a1a10"), 1., (0, 0), raw=True); T.line([(1006, 1840), (1006, 2480)], 4, hexc("c89a5c"), .8, (0, 0), raw=True)
        X = np.linspace(-1, 1, 9); arc = [(1010 + 560 * v, 2130 - 330 * math.sqrt(max(0, 1 - v * v * .94))) for v in np.linspace(-1, 1, 25)]; low = [p for i in range(8) for p in ((1010 + 560 * X[8 - i], 2050), (1010 + 560 * (X[8 - i] + X[7 - i]) / 2, 2018))] + [(450, 2050)]; O_ = arc + low; V_ = T.new(.50); T.blob(V_, (840, 1880), (240, 110), .28); T.blob(V_, (1400, 2010), (240, 130), -.24); T.paint(V_, UMB, T.mask(O_, False, .8), .02); [T.line([(1010, 1800), (1010 + 560 * v * .72, 1880 + 40 * abs(v)), (1010 + 560 * v, 2050)], 3.4, DARK, .6, (0, 0)) for v in X[1:-1]]; T.line(O_ + O_[:1], 4.4, DARK, .9, (0, 0), raw=True); T.line([(1010, 1804), (1010, 1770)], 11, DARK, 1., (0, 0), raw=True); T.place(1.); T._tx = Tex(T); lay_hand(T, dict(POSE_G, slim=.86), 14.5, (1096, 2500), (-.80, .60, .05), (.1, .1, 1), "R")
    for j in range(-1, int(sh["dur"] / per) + 1):
        for x_, ya, yb, ph in ((1000, 392, 606, 0.), (1010, 1052, 1800, .34)):
            s = t - (j * per + ph); L_ = yb - ya; tf = math.sqrt(2 * L_ / G2)
            if 0 < s < tf: yy = ya + .5 * G2 * s * s; T.line([(x_, yy - 26 - 30 * s), (x_, yy + 4)], 12, hexc("eaf2e4"), .95, (.8, .05)); T.line([(x_ - 3, yy - 8), (x_ - 3, yy)], 4, hexc("ffffff"), 1., (0, 0))
            u = s - tf
            if 0 < u < .32: [T.line(giro((x_ + v * u * 240, yb - (70 + 30 * abs(v)) * math.sin(u / .32 * 3.14)), 4, 4), 3, hexc("f4f7e8"), .9 * (1 - u / .32), (0, 0), 12) for v in (-1., -.5, .4, .9)]
            if -.55 < s <= 0: q = 1 + s / .55; T.paint(.8, STEEL, T.mask(oval((x_, ya + 7 * q), 8 * q + 1, 10 * q + 1), soft=.6))
    y, x = T.yx(); T.im *= (1 - .3 * sm(1100, 2700, y))[..., None]
POSE_G = dict(ASK, mcp=(62, 66, 70, 72), pip=(80, 84, 84, 82), dip=(40, 42, 42, 42), ta=24, te=48, tr=62, t1=36, t2=38, cup=.6)
# ---------------------------------------------------------------- from under the water
def SOTTO(T, t, sh, st):
    """Three syllables that nobody hears. A bubble arrives exactly on his lips."""
    T.view = (1., 0., 0.); y, x = T.yx(); q = np.hypot((x - 1024) / 900, (y - 380) / 520); T.im[:] = ramp(np.clip(.86 - .52 * q + .05 * T.n(80, 80, 3), 0, 1), [(0., "03161c"), (.35, "0f4650"), (.65, "4c978f"), (1., "f0f0cc")]); T.place(1.); a = st["a"]
    with T.win(420, 0, 1560, 858): K = .60; T.place(K, (1180, 60), True, side_warp(a)); teo(T, K, (1200, 40 - 6 * math.sin(t)), a)
    T.im[:] = T.im * np.array([.80, .93, .88], np.float32) + np.array([.02, .06, .075], np.float32); T.place(1.); r = np.random.default_rng(7)
    for i in range(80):                                                             # the foam from below: pale rafts with dark edges
        an = r.uniform(0, 6.28); d = r.uniform(.92, 1.5); c = (1024 + 1000 * d * math.cos(an) + 8 * math.sin(t + i), 400 + 520 * d * math.sin(an) + 6 * math.cos(t * .8 + i)); R_ = r.uniform(40, 120); m = T.mask(oval(c, R_, R_ * .9), soft=2.); T.lay(hexc("9cc4b4"), m * .55); T.line(giro(c, R_, R_ * .9), 4, hexc("0d3a40"), .55, (0, 0), 50); T.line(giro((c[0] - R_ * .2, c[1] - R_ * .2), R_ * .5, R_ * .4), 3, hexc("e8f4dc"), .35, (.3, .3), 30)
    n1, n2 = T.n(52, 30, 21), T.n(110, 60, 22); dx = .55 * 13 * np.sin(y * .021 + t * 2.3 + 2 * n1) + .55 * 9 * np.sin(x * .013 - t * 1.7 + 2 * n2); dy = .55 * 10 * np.sin(x * .017 + t * 1.9 + 2 * n2) + 6 * np.sin(y * .03 - t * 2.6 + n1); X = np.arange(T.w, dtype=np.float32)[None] + (dx * T.z).astype(np.float32); Y = np.arange(T.h, dtype=np.float32)[:, None] + (dy * T.z).astype(np.float32); T.im[:] = cv2.remap(T.im, X, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    ca = np.abs(np.sin(x * .012 + 2.2 * n2 + t * .9) + np.sin(y * .019 + 2.4 * n1 - t * 1.1)); T.im += (np.exp(-(ca / .16) ** 2) * .13)[..., None] * hexc("e8f8d8"); T.place(1.); lips = A(1200 - 178 * .60, 40 + 690 * .60); hit = st["pop"]
    for i in range(16):
        s = t - r.uniform(-3, sh["dur"]); R_ = r.uniform(5, 20); x0 = r.uniform(300, 1750); yy = 900 - s * (170 + 6 * R_); xx = x0 + 16 * math.sin(s * 5 + i)
        if 0 < yy < 900: T.line(giro((xx, yy), R_, R_ * .92), 2.6, hexc("eafbe6"), .8, (0, 0), 30); T.line([(xx - R_ * .5, yy - R_ * .2), (xx - R_ * .2, yy - R_ * .55)], 4, hexc("ffffff"), .9, (.2, .2)); T.lay(hexc("bfe8dc"), T.mask(oval((xx, yy), R_, R_), soft=1.) * .16)
    s = hit - t
    if 0 <= s < 3: P_ = A(lips[0] + 30 * math.sin(s * 4) * min(1, s), lips[1] + s * 210); R_ = 46; T.lay(hexc("c8efe2"), T.mask(oval(tuple(P_), R_, R_ * .92), soft=1.) * .24); T.line(giro(tuple(P_), R_, R_ * .92), 4.4, hexc("f2ffee"), .95, (0, 0), 60); T.line([(P_[0] - 26, P_[1] - 8), (P_[0] - 10, P_[1] - 28)], 8, hexc("ffffff"), .95, (.2, .2))
    elif -.35 < s < 0: u = -s / .35; [T.line([lips + A(math.cos(v), math.sin(v)) * (46 + 40 * u), lips + A(math.cos(v), math.sin(v)) * (56 + 90 * u)], 5, hexc("f2ffee"), 1 - u, (.2, .5), 6) for v in np.linspace(0, 6.28, 13)[:-1]]
