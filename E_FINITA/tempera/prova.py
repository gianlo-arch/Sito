"""Ten silent seconds. python prova.py sheet OUT.jpg SHOT:t ... | frames I N | join OUT.mp4"""
import os, subprocess
from bagno import *
FPS = 24; CUT = [("ALPI", 78, 0), ("CARTA", 66, 0), ("VUOTO", 96, 0), ("NINA", 48, 0), ("TEO", 36, 0), ("NINA", 36, 84), ("GUERRA", 312, 0)]; REEL = Path(__file__).resolve().parents[1] / "frames" / "prova"
AT = {}; _n = 0
for _s, _k, _f in CUT: AT[_n] = (_s, _k, _f); _n += _k
def talk(t, *W_):
    """No voices yet: a mouth that opens on syllables between a and b."""
    return max([0.] + [.75 * abs(math.sin((t - a) * 13.5)) ** .8 * min(1, (t - a) * 9, (b - t) * 9) for a, b in W_ if a < t < b])
def ALPI(T, t):
    """Snow at dawn. Then a summit fizzes."""
    k = 1 + .035 * t; T.view = (k, 0., -14 * t); sky(T, t, 560, 5.); fall = ease(t, 1.7, 2.7)
    for P_, b, sz, sd, n in ((((180, 250, 260), (620, 330, 210), (1050, 240, 260), (1500, 360, 230), (1920, 270, 240)), 640, (3, 10), 3, 5200), (((-40, 260, 300), (400, 210, 190), (900, 300 - 120 * fall, 150 + 40 * fall), (1300, 190, 200), (2060, 330, 300)), 740, (4, 17), 5, 5200)): f = peaks(*P_); foam(T, lambda x, f=f, b=b: f(x, b), 748, -160, 2210, t, n, sz, sd, 0., .012, .10, 1.)
    y, x = T.yx(); m = T.mask([(-200, 742), (2250, 742), (2250, 1000), (-200, 1000)], False, 3.); T.lay(ramp(np.clip(.46 + .05 * T.n(90, 3, 4) - .28 * (y - 742) / 140 + .03 * np.sin(y * .5 + 3 * t), 0, 1), STEEL), m); u = 30 * ease(t, 2.3, 3.0)
    for cx, sg in ((700, -1), (1236, 1)):
        c = cx + sg * u; T.im *= (1 - .30 * T.mask(oval((c, 806), 150, 26), soft=9.))[..., None]; h_ = 92 if sg < 0 else 0; V = T.new(.60); T.blob(V, (c - 40, 706 - h_), (60, 60), .28); T.blob(V, (c + 60, 790), (70, 80), -.26); T.paint(V, FLESH, T.mask([(c - 150, 804), (c - 124, 740 - h_ * .4), (c - 74, 668 - h_ * .9), (c - 10, 636 - h_), (c + 48, 654 - h_ * .9), (c + 92, 726 - h_ * .5), (c + 136, 804), (c, 814)], soft=.8), .02); T.line([(c - 150, 804), (c - 124, 740 - h_ * .4), (c - 74, 668 - h_ * .9), (c - 10, 636 - h_), (c + 48, 654 - h_ * .9), (c + 92, 726 - h_ * .5), (c + 136, 804)], 4, BROWN, .9, (.05, .05)); foam(T, lambda x, c=c, h_=h_: 640 - h_ + .0042 * (x - c + 8) ** 2, 668 - h_, c - 66, c + 50, t, 46, (6, 17), 31 + sg, .0, .16, .3); [T.line(oval((c, 806), 136 + 26 * j + 16 * ((t * .8) % 1), 13 + 5 * j), 2.2, hexc("d6dcc0"), .34 - .1 * j, (.2, .2)) for j in range(3)]
    foam(T, lambda x: 832 + 14 * np.sin(x * .011 + 1) + 0 * x, 960, -160, 2210, t, 520, (10, 34), 8, 0., .01, .3)
def gamba(T, sg, e, y0, t):
    """A bent leg seen from the ceiling, 8.6 pixels to the centimetre: thigh 45 cm, shin 42 cm, both foreshortened; only the knee is out of the water."""
    y1 = y0 * e; c, w = LEG(y1); P_ = [(x, y - w_) for (x, y), w_ in zip(c, w)] + [(262, c[-1][1])] + [(x, y + w_) for (x, y), w_ in zip(c[::-1], w[::-1])]
    V = T.new(.60); T.blob(V, (-160, y1 - 12 * sg), (46, 24), .24); T.blob(V, (-60, y1 - 12 * sg), (90, 16), .10); T.tint(V, [(x, y + .72 * w_ * sg) for (x, y), w_ in zip(c, w)], -.26, 20, 20, (.1, .1)); T.tint(V, [(-186, y1 - 20), (-146, y1 - 27), (-108, y1 - 14), (-100, y1), (-108, y1 + 14), (-146, y1 + 27), (-186, y1 + 20)], -.13, 8, 8, (.3, .3)); T.tint(V, [(-84, y1), (20, c[4][1]), (110, c[5][1])], .10, 9, 9, (.3, .3)); T.paint(V, FLESH, T.mask(P_, soft=.8), .02); T.line(P_ + P_[:1], 3.4, BROWN, .9, (0, 0), 140)
    y, x = T.yx(); x = (x - 1024) * sg; y = (y - 429) * sg; q = np.sqrt(((x + 142) / 104) ** 2 + ((y - y1) / 62) ** 2) + .05 * T.n(14, 14, 3) + .015 * np.sin(x * .07 + t * 2); far = np.clip(np.abs(x + 142) / 330, 0, 1)      # out of the water inside q < 1, deeper and bluer away from the knee
    T.lay(hexc("1f4650"), T.mask(P_, soft=1.) * sm(.96, 1.04, q) * (.40 + .42 * far)); T.lay(hexc("cfd9c0"), T.mask(P_, soft=1.) * np.exp(-((q - 1.03) / .035) ** 2) * .55)
def LEG(y1): return [(-330, y1 * .74), (-250, y1 * .88), (-190, y1 * .97), (-142, y1), (-92, y1), (-40, y1 * .985), (30, y1 * .97), (96, y1 * .96), (140, y1 * .96), (186, y1 * .97), (240, y1 * .98)], [64, 59, 51, 46, 40, 43, 38, 28, 24, 31, 21]
def CARTA(T, t, tw=None):
    """King and queen of the same card."""
    def fixed():
        T.im[:] = hexc("2a2119"); flat(T); r = np.random.default_rng(1)
        for i in range(-1, 24):
            for j in range(-1, 11): c = (i * 92 + 12, j * 92 - 20); d = (i + j) % 2; T.paint(float(np.clip((.74 if d else .34) + r.normal(0, .035), 0, 1)), STONE if d else TILE, T.mask([(c[0] - 45, c[1]), (c[0], c[1] - 45), (c[0] + 45, c[1]), (c[0], c[1] + 45)] if 0 else [(c[0], c[1]), (c[0] + 89, c[1]), (c[0] + 89, c[1] + 89), (c[0], c[1] + 89)], False, .7), .03)
        E_ = lambda g: [(330 - g, 429), (350 - g, 240 - g * .6), (480 - g * .5, 128 - g), (1024, 108 - g), (1568 + g * .5, 128 - g), (1698 + g, 240 - g * .6), (1718 + g, 429), (1698 + g, 618 + g * .6), (1568 + g * .5, 730 + g), (1024, 750 + g), (480 - g * .5, 730 + g), (350 - g, 618 + g * .6)]
        shadow(T, [(p[0] + 34, p[1] + 46) for p in E_(44)], .55, 12); V = T.new(.80); q = E_(22); T.tint(V, q + q[:1], .16, 14, 14, (0, 0), 160); q = E_(2); T.tint(V, q + q[:1], -.3, 16, 16, (0, 0), 160); T.paint(V, ENAMEL, T.mask(E_(44), soft=.8), .012); [T.line(E_(g) + E_(g)[:1], w_, hexc("3b3a2c"), .8, (0, 0), 200) for g, w_ in ((44, 4), (0, 3))]
        y, x = T.yx(); T.lay(ramp(np.clip(.34 + .05 * T.n(60, 30, 4), 0, 1), STEEL), T.mask(E_(-3), soft=.8)); T._in = E_
        T.paint(.62, SILVER, T.mask([(1002, 74), (1046, 74), (1040, 168), (1008, 168)], soft=.7)); T.line([(1016, 80), (1014, 160)], 6, hexc("fffbe8"), .8, (.1, .1)); T.line([(1002, 74), (1008, 168), (1040, 168), (1046, 74)], 3, DARK, .8, (0, 0), raw=True); [T.paint(.55, SILVER, T.mask(oval((x_, 84), 19, 15))) for x_ in (944, 1104)]
    back(T, "carta", fixed); inside = T.mask([(334, 429), (354, 244), (482, 132), (1024, 112), (1566, 132), (1694, 244), (1714, 429), (1694, 614), (1566, 726), (1024, 746), (482, 726), (354, 614)], soft=.8); keep = T.im.copy(); sp = 3 * ease(t, .5, 1.1)
    for sg, H, rmp in ((1, "teo", CURLS), (-1, "nina", AUBURN)):
        W_ = lambda p, sg=sg: (np.where(p[:, :1] < -300, p + [50, 0], p) * sg); T.place(1., (1024, 429), False, W_); br = 2 * math.sin(t * 1.9 + sg)
        V = T.new(.66); T.blob(V, (-470, -90), (90, 60), .16); T.blob(V, (-470, 100), (90, 60), -.10); P_ = [(-640, -40), (-590, -150), (-500, -196 - br), (-420, -170), (-400, -60), (-404, 60), (-420, 170), (-500, 196 + br), (-590, 150), (-640, 40)]; T.paint(V, FLESH, T.mask(P_, soft=.8), .02); T.line(P_ + P_[:1], 4, BROWN, .9, (0, 0), 90)
        for e in (-1, 1): gamba(T, sg, e, (185 if sg > 0 else 62) + sp, t)
    flat(T); T.im[:] = keep * (1 - inside[..., None]) + T.im * inside[..., None]; g = T.im.copy()
    foam(T, lambda x: 120 + 0 * x, 742, 330, 1716, t, 1500, (14, 46), 12, 0. if tw is None else .42 * min(1, tw / 10.5), .012, .26); r = np.random.default_rng(5); hole = T.new(0.)
    for c, rx, ry in (((586, 429), 128, 206), ((1462, 429), 128, 206)): hole = np.maximum(hole, T.mask(oval(c, rx, ry), soft=7.))
    for sg, y0 in ((1, 185), (-1, 62)):
        for e in (-1, 1): c, w = LEG(y0 * e); c, w = c[1:-1], w[1:-1]; T.place(1., (1024, 429), False, lambda p, sg=sg: p * sg); hole = np.maximum(hole, T.mask([(x, y - w_ - 7) for (x, y), w_ in zip(c, w)] + [(x, y + w_ + 7) for (x, y), w_ in zip(c[::-1], w[::-1])], soft=6.))
    T.place(1.)
    hole = np.clip(hole + .25 * T.n(9, 9, 6) * (hole > .02) * (hole < .98), 0, 1); T.im[:] = T.im * (1 - hole[..., None]) + g * hole[..., None]; T.im[:] = keep * (1 - inside[..., None]) + T.im * inside[..., None]
    for sg, rmp in ((1, CURLS), (-1, AUBURN)):
        lk = (5 if sg > 0 else -6) * math.sin(t * (1.3 if tw is None else 8.4) + sg); T.place(1., (1024, 429), False, lambda p, sg=sg, lk=lk: (rot(lk, (-560, 0))(p) + [50, 0]) * sg); shadow(T, oval((-548, 14 * sg), 104, 96), .35, 6); T.paint(.70, FLESH, T.mask([(-478, -26), (-438, -8), (-436, 8), (-478, 26)], soft=.6), .02); T.line([(-478, -26), (-438, -8), (-436, 8), (-478, 26)], 3.4, BROWN, .9, (0, 0)); [(T.paint(.6, FLESH, T.mask(oval((-556, e * 92), 20, 12)), .02), T.line(oval((-556, e * 92), 20, 12), 3, BROWN, .8, (0, 0), 24)) for e in (-1, 1)]
        h_ = oval((-560, 0), 98, 86); T.paint(.24, rmp, T.mask(h_, soft=.7)); r = np.random.default_rng(7)
        if sg > 0:
            for i in range(120): a, d = r.uniform(0, 6.28), 88 * math.sqrt(r.random()); c = (-560 + d * 1.08 * math.cos(a), d * .96 * math.sin(a)); R_ = r.uniform(12, 20); T.paint(.16, rmp, T.mask(oval(c, R_, R_), soft=.6) * .9); a0 = r.uniform(0, 6.28); [T.line([(c[0] + R_ * (.95 - .2 * j) * math.cos(a0 + v), c[1] + R_ * (.95 - .2 * j) * math.sin(a0 + v)) for v in np.linspace(0, 4.4, 8)], 2.2, ramp(np.array(np.clip(.42 + .5 * max(0, -math.sin(a0 + 2.2)) + r.normal(0, .06), 0, 1)), rmp), .9, (.2, .4), raw=True) for j in range(4)]
        else:
            for i in range(420): a = r.uniform(0, 6.28); d = 92 * r.uniform(.55, 1.); p0 = np.array([-560 + d * 1.06 * math.cos(a), d * .93 * math.sin(a)]); p1 = np.array([-604., 0.]); u0, u1 = sorted(r.uniform(0, .95, 2)); m_ = (p0 + p1) / 2 + np.array([-(p1 - p0)[1], (p1 - p0)[0]]) * .16; T.line([p0 + (p1 - p0) * u0 + (m_ - (p0 + p1) / 2) * 4 * u0 * (1 - u0), p0 + (p1 - p0) * (u0 + u1) / 2 + (m_ - (p0 + p1) / 2) * (u0 + u1) * (2 - u0 - u1), p0 + (p1 - p0) * u1 + (m_ - (p0 + p1) / 2) * 4 * u1 * (1 - u1)], r.uniform(1.6, 3.4), ramp(np.array(np.clip(.36 + .44 * abs(math.sin(a * 5)) + r.normal(0, .08), 0, 1)), rmp), .85, (.2, .3), 8)
            T.line([(-690, -58), (-520, 54)], 13, hexc("7a4d10"), 1., (0, 0), raw=True); T.line([(-690, -58), (-520, 54)], 9, hexc("e0a92e"), 1., (0, 0), raw=True); q = oval((-606, 0), 40, 36); T.paint(.34, rmp, T.mask(q, soft=.6)); [T.line([(-606 + (38 - 5 * j) * math.cos(v), (34 - 5 * j) * math.sin(v)) for v in np.linspace(j, j + 4.8, 14)], 3, ramp(np.array(.40 + .12 * (j % 3)), rmp), .9, (.2, .3), raw=True) for j in range(7)]; T.line(q + q[:1], 3, DARK, .8, (0, 0), 40)
        T.line(h_ + h_[:1], 3.4, DARK, .85, (0, 0), 60)
    flat(T)
    if tw is not None: above_air(T, tw)
KF, EYE, NOSE = .27, 271, 393                                                      # one scale and one place for both, 14.6 pixels to the centimetre: 86 cm from nose to nose in every shot
CLOSE = 1.72; VIEW = {"VUOTO": (1., 0., 0.), "TEO": (CLOSE, (1024 - 606) * CLOSE, (429 - 398) * CLOSE), "NINA": (CLOSE, (1024 - 1442) * CLOSE, (429 - 398) * CLOSE)}
OA, OB = (NOSE + 114 * KF, EYE), (W - NOSE - 114 * KF, EYE); BEAT = .375; TF = BEAT; PX = 14.6; GRAV = 981 * PX      # a throw lasts one beat of the can-can
def ginocchia(T, t):
    """One knee each, sharp, with a cap of snow: the islands of the first shot."""
    for x, sg in ((780, 1), (1268, -1)):
        q = lambda a, b: (x + sg * a, b); P_ = [q(-150, 800), q(-120, 690), q(-60, 626), q(4, 592), q(40, 602), q(62, 660), q(74, 800)]
        with T.win(x - 170, 520, x + 170, 800): T.place(1.); V = T.new(.60); T.blob(V, q(-14, 640), (46, 30), .22); T.blob(V, (x + 50, 720), (44, 80), -.18); T.paint(V, FLESH, T.mask(P_, soft=.8), .02); T.line(P_, 3, BROWN, .9, (.05, .05)); X, R, g = clump(q(2, 602), 42, 5 + sg, 60, .5); puffs(T, X, R, g)
def bagno(T, t, a, b, who, melt=0., low=0., fa=None, fb=None, air=None):
    """One room, one bath, two people: every shot of the dialogue is this same scene from nearer or farther."""
    T.view = VIEW[who]; room(T, t); T.place(1.)
    if who != "NINA":
        with T.win(0, 110, 480, 800): teo(T, KF, OA, a); T.place(KF, OA, True, side_warp(a)); fa and fa(T)
    T.place(1.)
    if who != "TEO":
        with T.win(W - 480, 110, W, 800): nina(T, KF, OB, b); T.place(KF, OB, False, side_warp(b)); fb and fb(T)
    T.place(1.); ginocchia(T, t); flat(T); u = 1 - low; f = peaks((230, 40, 420), (560, 120, 120), (1024, 300 * u, 120), (890, 215 * u, 80), (1165, 245 * u, 85), (1490, 110, 130), (1820, 40, 420), (1024, 122, 2400), pw=1.7); foam(T, lambda x: f(x, 782), 800, -60, 2110, t, 4600, (4, 21), 21, melt, .008, .14, .55); air and air(T); T.place(1.); rim(T)
# ---------------------------------------------------------------- the soap war: one battle, seen from several places
SPOT = [(170, 500), (520, -130), (330, 920), (650, 560), (760, -190), (320, 30), (700, 720), (470, 910), (900, -80), (590, 640), (420, -90), (620, -230)]
def _war():
    A_, B_ = [0., 2., 4., 5., 6., 7.], [1., 3., 4.5, 5.5, 6.5, 7.5]; A_ += [float(i) for i in range(8, 28)]; B_ += [i + .5 for i in range(8, 28)]; r = np.random.default_rng(4); return [(who, b * BEAT, A(*SPOT[(i * 5 + sh) % 12]) + r.uniform(-30, 30, 2), r.uniform(34, 50), 50 + i * 2 + sh) for who, L, sh in (("A", A_, 0), ("B", B_, 1)) for i, b in enumerate(L)]
WAR = _war()
def onto(who, p): return A(OB[0] + KF * p[0], OB[1] + KF * p[1]) if who == "A" else A(OA[0] - KF * p[0], OA[1] + KF * p[1])      # thrown by A, it lands on B
def flight(p0, p1, u): vy = (p1[1] - p0[1]) / TF - .5 * GRAV * TF; return A(p0[0] + (p1[0] - p0[0]) * u / TF, p0[1] + vy * u + .5 * GRAV * u * u)
FROM = {"A": A(520, 650), "B": A(W - 520, 650)}
def air(tw):
    """Everything that is in flight at time tw, with real gravity."""
    def f(T):
        L = []
        for who, t0, p, r_, sd in WAR:
            u = tw - t0; p1 = onto(who, p); z = np.random.default_rng(sd)
            if 0 <= u < TF: v = flight(FROM[who], p1, u); L.append(clump(v, r_, sd)); w = flight(FROM[who], p1, max(0, u - .035)); L.append(clump(w, r_ * .55, sd + 1, 14))
            for c, n, u_, vel, life in ((FROM[who], 26, u + .02, 150, .5), (p1, 22, u - TF, 95, .6)):      # the splash where it leaves, and where it lands
                if 0 < u_ < life: a, q = z.uniform(-2.7, -.45, n) if vel > 100 else z.uniform(0, 6.28, n), z.uniform(.3, 1., n) * vel * PX; X = np.stack([c[0] + q * np.cos(a) * u_ * .5, c[1] + q * np.sin(a) * u_ + .5 * GRAV * u_ * u_], 1); L.append((X, z.uniform(2.5, 8, n) * (1 - .5 * u_ / life), z.uniform(.34, .5, n)))
        e = tw - 28 * BEAT                                                          # the last four beats: everything goes up
        for i, (x, b) in enumerate(((560, 0), (1488, 0), (800, 1), (1250, 1), (1024, 2), (520, 2), (1530, 2), (900, 3), (1150, 3))):
            u_ = e - b * BEAT; z = np.random.default_rng(900 + i); n = 230
            if 0 < u_ < 1.2: a, q = z.normal(-1.57, .30, n), z.uniform(.35, 1., n) * 262 * PX; X = np.stack([x + q * np.cos(a) * u_, 660 + q * np.sin(a) * u_ + .5 * GRAV * u_ * u_], 1); k = X[:, 1] < 720; L.append((X[k], (z.uniform(3, 17, n))[k], z.uniform(.32, .52, n)[k]))
        if e > .9: z = np.random.default_rng(77); n = 170; y = -60 + z.uniform(-560, 420, n) + 300 * (e - .9); X = np.stack([z.uniform(0, W, n) + 16 * np.sin(e * 3 + z.uniform(0, 6, n)), y], 1); k = (y > -20) & (y < 700); L.append((X[k], z.uniform(3, 9, n)[k], z.uniform(.34, .5, n)[k]))
        T.place(1.)
        if L: puffs(T, *[np.concatenate(q) for q in zip(*L)])
    return f
def stuck(who, tw):
    """What has already landed on this one: it spreads, then slides."""
    def f(T):
        L = []
        for w, t0, p, r_, sd in WAR:
            u = tw - t0 - TF
            if w != who and u > 0: g = ease(u, 0, .09); r = r_ / KF * (.62 + .22 * g) * (1 - .55 * ease(u, 2.5, 6.)); L.append(clump(p + [6 * u, min(60, 14 * u)], r, sd, 44, .8))
        if L: puffs(T, *[np.concatenate(q) for q in zip(*L)])
    return f
def laugh(who, tw):
    """They laugh on the quavers and lean back when hit."""
    h = [tw - t0 - TF for w, t0, *_ in WAR if w != who]; hit = max([0.] + [math.exp(-u / .13) * min(1, u / .04) for u in h if 0 < u < .8]); on = ease(tw, .5 if who == "B" else .85, 1.2 if who == "B" else 1.5); q = abs(math.sin(math.pi * tw / (BEAT / 2) + (.6 if who == "A" else 0)))
    return S(tw, m=on * (.45 + .50 * q) * (1 - .5 * hit), smile=on, b=min(1., .12 + .42 * on + .75 * hit), roll=6.5 * hit + on * (2.2 * math.sin(math.pi * tw / BEAT + (0 if who == "A" else 1.2)) + 1.5), brow=.7 * on, br=2.2 * q * on)
def war(T, tw, who): p = min(1, tw / 10.5); bagno(T, tw, laugh("A", tw), laugh("B", tw), who, .42 * p, .8 * p, stuck("A", tw), stuck("B", tw), air(tw))
def GUERRA(T, t):
    if t < 3: war(T, t, "VUOTO")
    elif t < 4.5: war(T, t, "NINA")
    elif t < 6: war(T, t, "TEO")
    elif t < 9: CARTA(T, t, t)
    else: war(T, t, "VUOTO")
def above_air(T, tw):
    """The same battle from the ceiling: height makes things larger and moves them away from their shadows."""
    c = 8.6 / PX; to = lambda x: 1024 + (x - 1024) * c; L, Z = [], np.random.default_rng(8)
    for w, t0, p, r_, sd in WAR:
        u = tw - t0; e = Z.uniform(-46, 46)
        if 0 <= u < TF: a, b = FROM[w], onto(w, p); v = flight(a, b, u); h = (650 - v[1]) * c; z = 1 + h / 900; X = A(to(v[0]), 429 + e * (1 - u / TF) + (p[1] - 400) * .06); shadow(T, oval(tuple(X + (h * .30, h * .42)), r_ * c * 1.1, r_ * c), .40, 5); L.append(clump(X, r_ * c * z * 1.25, sd))
        if u > TF: d = 1 if w == "B" else -1; k = np.random.default_rng(sd); L.append(clump(A(1024 - d * (510 - 46 + 150 * k.random()), 429 + k.uniform(-80, 80)), r_ * c * 1.05 * (1 - .5 * ease(u, 3, 6)), sd, 30))
        if TF < u < TF + .4: k = np.random.default_rng(sd); n = 16; g = k.uniform(0, 6.28, n); q = k.uniform(60, 330, n) * (u - TF); d = 1 if w == "B" else -1; L.append((np.stack([1024 - d * 440 + q * np.cos(g), 429 + q * np.sin(g)], 1), k.uniform(2, 6, n), k.uniform(.36, .5, n)))
    T.place(1.)
    if L: puffs(T, *[np.concatenate(q) for q in zip(*L)])
def VUOTO(T, t):
    """Two people at the two ends of a bath, and everything that is between them."""
    bagno(T, t, S(t, m=talk(t, (.2, 1.5), (2.55, 3.75)), b=lid(t, .10, 1.4, 3.3), roll=.8 * math.sin(t * .8), brow=.5 * ease(t, 2.3, 2.6)), S(t + .7, m=talk(t, (1.75, 2.15)), b=lid(t, .16, 1.1, 2.4, 3.7), roll=.8 * math.sin(t * .7 + 2), brow=.6 * ease(t, 3.3, 3.6)), "VUOTO")
def NINA(T, t): bagno(T, t, None, S(t, m=talk(t, (.15, 1.75)) if t < 3 else talk(t, (3.7, 4.6)), b=lid(t, .16, 1.85, 3.6), roll=.9 * math.sin(t * .9 + 1), brow=.6 * ease(t, .1, .4) * (1 - ease(t, 3.3, 3.6)), smile=.5 * ease(t, 4.3, 4.7)), "NINA")
def TEO(T, t): bagno(T, t, S(t, m=talk(t, (.15, 1.2)), b=lid(t, .10, .1), roll=.9 * math.sin(t * .9), brow=.6 * ease(t, .1, .5), smile=.4 * ease(t, 1., 1.3)), None, "TEO")
def draw(sid, t, z=1.): T = Tela(z); globals()[sid](T, t); T.view = (1., 0., 0.); T.x0 = T.y0 = 0; return varnish(T, 1.)
def still(a): s, t, z = a; return (np.clip(draw(s, t, z)[..., ::-1], 0, 1) * 255 + .5).astype(np.uint8)
if __name__ == "__main__":
    c = sys.argv[1]; cv2.setNumThreads(1)
    if c == "sheet":
        import multiprocessing as mp; J = [(q.split(":")[0], float(q.split(":")[1]), .5) for q in sys.argv[3:]]
        with mp.get_context("fork").Pool(4) as p: I = p.map(still, J, 1)
        cv2.imwrite(sys.argv[2], np.vstack(I), [1, 90])
    if c == "volti":
        T = Tela(1.); VUOTO(T, float(sys.argv[3])); I = (np.clip(varnish(T, 1.)[..., ::-1], 0, 1) * 255).astype(np.uint8); cv2.imwrite(sys.argv[2], np.hstack([I[0:800, 60:700], I[0:800, 1370:2010]]), [1, 92])
    if c == "frames":
        REEL.mkdir(parents=True, exist_ok=True)
        for n0, (s, n, f0) in AT.items():
            for k in range(int(sys.argv[2]), n, int(sys.argv[3])):
                p = REEL / f"{n0 + k:04d}.jpg"
                if not p.exists(): cv2.imwrite(str(p), still((s, (f0 + k) / FPS, 1.)), [1, 97])
    if c == "join": subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "24", "-i", str(REEL / "%04d.jpg"), "-i", str(REEL.parent / "cancan.wav"), "-c:a", "aac", "-b:a", "256k", "-vf", f"subtitles={Path(__file__).parent}/prova.srt:force_style='Fontname=GFS Didot,Fontsize=17,Outline=1,Shadow=0,MarginV=10',scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-movflags", "+faststart", sys.argv[2]], check=True)
