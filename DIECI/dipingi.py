"""DIECI: the referee counts the seconds, he counts his life. Oil on film, all code. python dipingi.py reel I N | sheet OUT t..."""
import sys, subprocess; A0 = sys.argv[1:]
from pathlib import Path
src = (Path(__file__).parent.parent / "DESYAT/dipingi.py").read_text().split('if __name__')[0].replace("g = G[i]; q.P(F([g - v * 6 + n * 3.4", "g = G[i]; v = v * GS; n = n * GS; q.P(F([g - v * 6 + n * 3.4"); GS = 1.; exec(src.replace("cache=True, ", ""))
base = frame; c_ = lambda *a: np.array(a[::-1], np.float32); SK, SD = c_(238, 190, 150), c_(150, 92, 76); NI, BL, GO, RO, OR, HA, CRM, DK = c_(24, 34, 66), c_(62, 96, 138), c_(250, 206, 120), c_(214, 120, 110), c_(226, 132, 62), c_(110, 34, 22), c_(250, 236, 206), c_(30, 22, 30)
CUT = [5.3, 8.6, 13, 16.5, 20, 23.5, 28.3, 31.8, 35.8, 41.2]
TXT = ["Una finestra accesa.", "Noi due, all'alba.", "Tre rampe di scale, sotto la pioggia.", "Quattro mura e un sacco.", "Cinque sacchi sulle spalle, per pagare la palestra.", "Sei.", "Sette volte a terra.", "Otto volte in piedi.", "Nove mesi.", "Dieci."]
def run(p, k=1.): s, c = math.sin(p), math.cos(p); a, b = 176 - 42 * s * k, 176 + 42 * s * k; return np.array([13, 8, a, a + 22 + 50 * max(0, c) * k, b, b + 22 + 50 * max(0, -c) * k, 182 + 42 * s * k, 100 + 42 * s * k, 182 - 42 * s * k, 100 - 42 * s * k])
def him(q, p, x, y, s, **k):
    global GS; GS = .5; man(q, p, x, y, s, **{**dict(light=SK, dark=SD, trunk=c_(70, 84, 110), glove=SK, hair=DK), **k}); GS = 1.
def glow(q, x, y, r, c, a=.5): Y, X = np.ogrid[:H, :W]; m = np.exp(-((X - x) ** 2 + (Y - y) ** 2) / (r * r))[..., None].astype(np.float32) * a; q.img = q.img * (1 - m) + c * m
def her(q, x, y, s, belly=0., sit=False, f=1, sway=0., dress=RO):              # hair, face, dress: she is always in the light
    P = lambda L: [(x + f * a * s, y - b * s) for a, b in L]
    if not sit: q.P(P([(-9, 2), (-7, 34), (-6, 54), (-5, 72), (4, 72), (7 + belly, 54), (9 + belly * 1.25, 44), (7 + belly * .7, 34), (12 + sway, 2)]), dress, c_(130, 52, 66), 0 if f < 0 else 180); q.L(*P([(-3, 2), (-3, -6)]), 2.6 * s, 2 * s, SK); q.L(*P([(4, 2), (5, -6)]), 2.6 * s, 2 * s, SK)
    else: q.P(P([(-8, 40), (-5, 72), (4, 72), (6, 46), (26, 38), (30, 22), (14, 26), (-6, 34)]), dress, c_(130, 52, 66), 180); q.L(*P([(24, 32), (20 + 5 * math.sin(sway), 8 + 5 * math.cos(sway))]), 4 * s, 2.6 * s, SK)
    q.P(P([(-6, 90), (-11 - 3 * math.sin(sway + 1), 78), (-14 - 6 * math.sin(sway), 62), (-7, 60), (-2, 76)]), HA, DK, 90); q.L(*P([(-.5, 70), (.5, 80)]), 4 * s, 4 * s, SK, SD); q.P(P([(-5, 84), (-3, 93), (3, 94), (6, 89), (6.4, 86), (8, 83), (6, 82), (6.4, 80), (5, 77), (1, 76.5), (-3, 80)]), SK, SD, 180); q.P(P([(-6, 80), (-7, 90), (-2, 96), (4, 96), (6, 91), (1, 89), (-1, 83), (-3, 79)]), HA, DK, 60); q.L(*P([(4, 86.3), (6.2, 86.6)]), .7 * s, .5 * s, DK); q.L(*P([(4.6, 80.6), (6.3, 80.8)]), .9 * s, .5 * s, c_(190, 50, 50))
    e = P([(8 + (18 if sit else 2), 52)])[0]; q.L(P([(0, 69)])[0], e, 3 * s, 2.2 * s, SK, SD)
def scene(q, k, u, t, n):
    q.cam(960, 402, 1.02 + .035 * u / n, 0)
    if k == 0:
        q.bg(NI, BL * 1.05, 90, 0); q.C(1500, 170, 46, CRM); glow(q, 1500, 170, 190, CRM, .35); r = np.random.default_rng(4)
        for l, c in ((0, NI * 1.25), (1, NI * .6)):
            x = -60
            while x < 2000: w = r.integers(130, 260); h = r.integers(180, 400) - 60 * l; q.P([(x, 830), (x, 640 - h), (x + w * .5, 600 - h - r.integers(0, 50)), (x + w, 640 - h), (x + w, 830)], c, NI * .4, 90); x += w - 4
        a = ease(u / .7); q.P([(600, 380), (668, 380), (668, 474), (600, 474)], lerp(NI, GO, a)); q.L((634, 380), (634, 474), 6, 6, NI); a and glow(q, 634, 427, 230, GO, .6 * a); q.P([(-100, 720), (2100, 720), (2100, 900), (-100, 900)], NI * .8, BL * .5, 270); (u > .9) and him(q, run(u * 9), 560 + (u - .9) * 330, 775, 2.3, light=BL * 1.5, dark=NI, trunk=NI * 1.4, glove=BL * 1.4)
    elif k == 1:
        q.bg(c_(120, 124, 170), OR, 90, 0); q.C(1220, 400, 120, CRM, GO); glow(q, 1220, 400, 520, GO, .7); q.P([(-100, 440), (2100, 440), (2100, 660), (-100, 660)], BL, RO, 90)
        for i in range(26): y = 452 + i * 7.6; w = 30 + 90 * abs(math.sin(i * 1.7 + t * 2)); q.L((1220 - w + 20 * math.sin(i + t), y), (1220 + w, y), 5, 3, GO)
        q.P([(-100, 640), (2100, 640), (2100, 900), (-100, 900)], c_(116, 74, 84), DK, 90); x = 1010 + 60 * math.sin(u * .5); B = t * 7
        for w in (x - 64, x + 104): q.RING(w, 706, 52, 7, DK); [q.L((w, 706), (w + 48 * math.cos(B + j * 1.05), 706 + 48 * math.sin(B + j * 1.05)), 2, 2, CRM) for j in range(6)]
        [q.L(a, b, 7, 7, c_(170, 40, 40)) for a, b in (((x - 64, 706), (x - 4, 640)), ((x - 4, 640), (x + 82, 640)), ((x - 4, 640), (x + 14, 706)), ((x + 14, 706), (x + 82, 640)), ((x + 104, 706), (x + 80, 612)))]; her(q, x - 6, 762, 3.6, sit=True, sway=B, dress=CRM * .92); him(q, run(t * 8.5), 660, 765, 4.1)
    elif k == 2:
        q.bg(BL * .7, NI, 90, 2); q.cam(960, 402, 1.05, 0); o = u * 210
        for j in range(3): X, Y = 200 + j * 620 - o, 860 - j * 330 + o * .53; [q.P([(X + i * 62, Y - i * 33), (X + (i + 1) * 62, Y - i * 33), (X + (i + 1) * 62, Y + 700), (X + i * 62, Y + 700)], BL * (1.25 - .1 * (i % 2)), NI, 90) for i in range(11)]
        q.L((1440, 90), (1440, 330), 10, 10, DK); q.C(1440, 90, 30, CRM, GO); glow(q, 1440, 90, 420, GO, .75); him(q, run(t * 9.5, 1.1), 760, 860 - .533 * 560 - 2, 4., light=SK * .9, dark=NI * 1.6, tilt=0); r = np.random.default_rng(int(t * 12))
        for x, y in r.uniform((-50, -50), (2000, 850), (120, 2)): q.L((x, y), (x - 16, y + 64), 2.5, 1, CRM, al=.4)
    elif k == 3:
        q.bg(c_(96, 74, 62), DK, 0, 3); q.P([(1300, -50), (1720, -50), (1050, 850), (260, 850)], GO, OR, 100, al=.38); [q.P([(1380 + i * 120, 40), (1470 + i * 120, 40), (1470 + i * 120, 210), (1380 + i * 120, 210)], CRM, GO) for i in range(3)]; q.P([(-50, 690), (2000, 690), (2000, 900), (-50, 900)], c_(120, 70, 44), DK, 90); p = (t * 1.6) % 1; b = max(0, 1 - abs(p - .32) / .2) ** .7; sw = .30 * math.exp(-((p - .32) % 1) * 3) * math.cos(((p - .32) % 1) * 7); q.L((1130, -40), (1130 + 330 * sw, 250), 8, 8, DK); a = np.array([1130 + 330 * sw, 240]); d = np.array([math.sin(sw), math.cos(sw)]); q.L(a, a + d * 330, 128, 140, c_(150, 62, 40), DK, ang=0); him(q, lerp(GUARD, HIT, b), 815, 740, 5.4, glove=c_(190, 40, 32), trunk=DK * 1.8)
        r = np.random.default_rng(3); [q.C(400 + (x * 900 + t * 12) % 1000, y * 700 + 12 * math.sin(t + x * 9), 3, GO, al=.8) for x, y in r.random((40, 2))]
    elif k == 4:
        q.bg(OR, GO, 90, 0); q.C(1560, 330, 95, CRM); glow(q, 1560, 330, 480, GO, .8); q.P([(-50, 150), (520, 110), (430, 560), (-50, 600)], c_(70, 44, 62), DK, 90); [q.L((x, 60), (x, -50), 14, 10, DK) for x in (120, 330)]; q.P([(-50, 610), (2000, 610), (2000, 900), (-50, 900)], c_(150, 86, 86), c_(60, 52, 90), 90); q.L((250, 560), (2000, 730), 26, 26, DK)
        for j in range(5): x = 1560 - j * 270 + 75 * u; y = 560 + (x - 250) * .097 - 12; me = j == 4; p = run(t * 4.4 + j * 1.3, .5); p[[0, 1, 6, 7, 8, 9]] = [26, 30, 40, -30, 30, -40]; c = SK if me else c_(92, 56, 66); him(q, p, x, y, 3.2, light=c, dark=SD if me else DK, trunk=DK * 1.6, glove=c, hair=DK); q.P([(x - 100, y - 268), (x - 40, y - 318), (x + 70, y - 316), (x + 112, y - 276), (x + 60, y - 236), (x - 70, y - 226)], CRM if me else c_(170, 120, 100), c_(140, 96, 80), 90)
    elif k == 5:                                                            # sei: six, and you are
        q.bg(c_(170, 96, 110), GO, 90, 0); q.cam(960, 402, 1.05 + .10 * ease(u / n), 0); g = 34 * (1 - ease(u / 2.6)); q.C(960, 420, 215, CRM, GO); glow(q, 960, 420, 700, GO, .85); sh = .10 * math.sin(t * 2.2)
        q.P([(1210 + g, 60), (1420 + g, 20), (1650, 190), (1840 + 50 * sh * 9, 480), (1760, 900), (1380 + g, 900), (1450 + g, 520)], HA, DK, 30); face(q, 610 - g, 430, 640, 3, SK * .93, SD, DK, 0, .5 - .46 * ease((u - 1.6) / .8)); s_ = 1. if u < .5 else 0; face(q, 1310 + g, 440, 600, -3, c_(246, 204, 166), c_(236, 176, 138), HA, .35 * math.exp(-((u - .75) / .22) ** 2), .75 - .7 * ease((u - 2.0) / .8), -1); R_ = math.radians(-3); q.P([(1310 + g + 600 * (-a * math.cos(R_) + b * math.sin(R_)), 440 + 600 * (-a * math.sin(R_) - b * math.cos(R_))) for a, b in ((.09, .10), (.22, .13), (.43, .10), (.43, .175), (.22, .212), (.09, .155))], c_(246, 204, 166), rough=0)
        q.P([(1180 + g, 130), (1330 + g, 60), (1500 + g, 110), (1560 + g, 420), (1480 + g, 640), (1430 + g, 420), (1360 + g, 220), (1250 + g, 190)], HA, DK, 60); [q.L((1300 + g + i * 26, 110 + i * 6), (1470 + g + i * 24 + 20 * math.sin(t * 2 + i), 760), 5, 2, OR, al=.6) for i in range(9)]; glow(q, 965, 430, 260, GO, .45)
    elif k == 6:
        q.bg(DK * 1.2, c_(110, 40, 36), 90, 0); q.P([(-50, 660), (2000, 660), (2000, 900), (-50, 900)], c_(196, 160, 116), c_(120, 66, 52), 90); [glow(q, 150 + i * 270, 30, 170, GO, .5) for i in range(7)]
        for i in range(7):
            v = min(1, max(0, (u - i * .34) / .6)); (u > i * .34 - .2) and man(q, lerp(BLOW, LIE, v ** 2), 330 + i * 235, 735, 2.9, lerp(SK, BL, .75 - .125 * i), lerp(SD, NI, .75 - .125 * i), c_(150, 40, 40), c_(170, 44, 36), DK, al=.45 + .09 * i)
    elif k == 7:                                                            # the rope draws the number
        q.bg(c_(70, 60, 120), RO, 90, 0); q.C(960, 640, 230, GO, OR); glow(q, 960, 600, 700, OR, .6); q.P([(-50, 690), (2000, 690), (2000, 900), (-50, 900)], c_(84, 50, 74), DK, 90); q.L((-50, 210), (2000, 250), 4, 4, DK)
        for i in range(8): x = 60 + i * 250; w = 16 * math.sin(t * 2 + i); (3 <= i <= 4) or q.P([(x, 214 + i * 4), (x + 150, 218 + i * 4), (x + 150 + w, 400), (x + w, 392)], (CRM, RO, BL, GO)[i % 4], c_(150, 90, 100), 60)
        j = abs(math.sin(t * 6)); y = 700 - 70 * j; a = np.linspace(0, 2 * np.pi, 60); ph = math.sin(t * 6) * .12; X = 960 + 250 * np.sin(2 * a) * .8 * (1 + ph); Y = y - 225 - 300 * np.cos(a); [q.L((X[i], Y[i]), (X[i + 1], Y[i + 1]), 9, 9, CRM, rough=0) for i in range(59)]; him(q, np.array([4, 4, 160 - 14 * j, 196 + 12 * j, 176 - 14 * j, 214 + 12 * j, 150, 100, 205, 255.]), 960, y + 36, 4.3, glove=SK); her(q, 1560, 760, 3.7, f=-1, sway=2 * math.sin(t * 3), dress=CRM * .95)
    elif k == 8:                                                            # nine months: the same knee
        q.bg(c_(120, 84, 84), DK, 180, 0); q.P([(1240, 60), (1650, 60), (1650, 560), (1240, 560)], CRM, GO, 90); q.L((1445, 60), (1445, 560), 12, 12, c_(120, 84, 84)); q.L((1240, 300), (1650, 300), 12, 12, c_(120, 84, 84)); glow(q, 1445, 310, 640, GO, .6); q.P([(-50, 700), (2000, 700), (2000, 900), (-50, 900)], c_(140, 84, 60), DK, 180); her(q, 1130, 770, 6.6, 7 + .5 * math.sin(t * 2), f=-1, dress=CRM * .96); p = KNEE.copy(); p[[0, 1]] = [22 + 4 * ease(u / 1.5), 34]; p[[6, 7, 8, 9]] = [-255, -262, -258, -268]; him(q, p, 905, 770, 6.1, trunk=c_(70, 84, 110))
def ring(q, pose, t, u, a=0.):
    q.bg(DK, c_(86, 32, 30), 90, 0); q.cam(960, 402, 1.02 + .03 * u, 0); glow(q, 1240, 230, 560, GO, .5 + .3 * a); q.C(1240, 230, 150, CRM, GO); q.C(1240, 230, 78, lerp(GO, CRM, .4), OR) if a else None; ropes(q, c_(120, 40, 34), 430, 62, 7); q.P([(-50, 690), (2000, 690), (2000, 900), (-50, 900)], c_(206, 170, 124), c_(120, 74, 58), 90); q.P([(700, 762), (1120, 762), (1200, 790), (640, 790)], DK, al=.35); man(q, pose, 905, 770, 6.1, SK, SD, c_(190, 40, 32), c_(200, 44, 34), DK)
UPK = mix((40.3, KNEE), (41.4, KNEE), (43, RISE), (44.4, GUARD), (60, GUARD))
def guide(f):
    t = f / FPS; q = Q(f)
    if t < 1.6: return base(int((t + .4) * 24)).astype(np.float32)
    if t < 2.4: return base(int((2 + (t - 1.6) * 1.2) * 24)).astype(np.float32)
    if t < 4.1: return base(int(min(143, (4 + (t - 2.4) * 1.3) * 24))).astype(np.float32)
    if t < CUT[0]: u = t - 4.1; EYE(q, t, .15 + .75 * ease(u / 1.0), 0, z=1 + .25 * u); return q.img
    if t < 40.4: k = max(i for i in range(9) if t >= CUT[i]); n = CUT[k + 1] - CUT[k]; scene(q, k, t - CUT[k], t, n); return q.img
    if t < 47: b = 1.5 * math.sin(t * 5); ring(q, UPK(t) + b * np.array([1, 1, 0, 0, 0, 0, 1, 1, 1, 1]), t, t - 40.4, ease((t - 41.2) / 2.5)); return q.img
    q.bg(DK * .7, DK, 90, 0); q.C(1010, 380, 120, CRM, GO); q.C(1010, 380, 62, DK * .8); q.L((800, 262), (800, 498), 52, 52, CRM, GO); q.P([(776, 262), (776, 330), (720, 350), (730, 312)], CRM); return q.img
@njit(fastmath=True)
def strokes(out, hgt, g, vx, vy, err, thr, r, st, ln, seed, nz):
    np.random.seed(seed)
    for gy in range(0, g.shape[0] + st, st):
        for gx in range(0, g.shape[1] + st, st):
            x = gx + np.random.randint(-st // 2, st // 2 + 1); y = gy + np.random.randint(-st // 2, st // 2 + 1); s0 = np.random.randint(0, 3000); jt = 1 + .10 * (np.random.random() - .5)
            if not (0 <= x < g.shape[1] and 0 <= y < g.shape[0]) or err[y, x] < thr: continue
            c, s = vx[y, x], vy[y, x]; L = ln * r; R = int(L + r)
            for Y in range(max(0, y - R), min(g.shape[0], y + R)):
                for X in range(max(0, x - R), min(g.shape[1], x + R)):
                    u = (X - x) * c + (Y - y) * s; v = -(X - x) * s + (Y - y) * c; e = abs(v) / r + max(0., abs(u) - L + r) / r
                    if e >= 1 or abs(u) > L: continue
                    b = nz[(s0 + int((v + r) * 2.2)) % 4096]; a = min(1., (1 - e) * 3) * (.55 + .45 * b)
                    for k in range(3): out[Y, X, k] += (g[y, x, k] * jt * (.94 + .12 * b) - out[Y, X, k]) * a
                    hgt[Y, X] += (b + .5 * (1 - e) - hgt[Y, X]) * a
NZ = _r.random(4096).astype(np.float32)
def oil(I, f):
    G = cv2.GaussianBlur(I, (0, 0), 2.2); L = cv2.cvtColor(cv2.GaussianBlur(I, (0, 0), 3) / 255, cv2.COLOR_BGR2GRAY); gx, gy = cv2.Sobel(L, 5, 1, 0), cv2.Sobel(L, 5, 0, 1); a, b, c = [cv2.GaussianBlur(z, (0, 0), 9) for z in (gx * gx, gy * gy, gx * gy)]; th = .5 * np.arctan2(2 * c, a - b) + np.pi / 2; w = np.clip((a + b) * 900, 0, 1); Y, X = np.mgrid[:H, :W].astype(np.float32); fl = .5 * np.sin(X / 310 + f * .002) + .6 * np.cos(Y / 170 + X / 700); vx = np.cos(th) * w + np.cos(fl) * (1 - w) * np.sign(np.cos(th) + 1e-6); vy = np.sin(th) * w + np.sin(fl) * (1 - w) * np.sign(np.cos(th) + 1e-6); n = np.sqrt(vx * vx + vy * vy) + 1e-6; vx, vy = (vx / n).astype(np.float32), (vy / n).astype(np.float32)
    o = cv2.GaussianBlur(I, (0, 0), 14); h = np.zeros((H, W), np.float32); on = np.ones((H, W), np.float32)
    strokes(o, h, cv2.GaussianBlur(I, (0, 0), 6), vx, vy, on, 0., 15, 12, 3.4, f // 6 + 1, NZ); d = cv2.GaussianBlur(np.abs(o - G).mean(2), (0, 0), 4); strokes(o, h, G, vx, vy, d, 5., 7, 6, 3.2, f // 4 + 2, NZ); d = cv2.GaussianBlur(np.abs(o - I).mean(2), (0, 0), 1.6); strokes(o, h, cv2.GaussianBlur(I, (0, 0), .8), vx, vy, d, 9., 3, 3, 2.6, f // 4 + 3, NZ)
    return o * (1 + 1.1 * (cv2.Sobel(cv2.GaussianBlur(h, (0, 0), .8), 5, 1, 1, ksize=3) * .25 + .10 * cv2.Sobel(h, 5, 0, 1)))[..., None].clip(-.25, .3) if False else o * np.clip(1 + .13 * cv2.Sobel(cv2.GaussianBlur(h, (0, 0), .9), 5, 0, 1), .72, 1.3)[..., None]
FNT = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf", 50)
def caption(t):
    for k in range(10):
        a = t - CUT[k] - (.25 if k != 5 else .7); e = (CUT[k + 1] if k < 9 else 46.6) - .25 - t
        if a > 0 and e > 0: im = Image.new("L", (W, 90)); d = ImageDraw.Draw(im); w = d.textlength(TXT[k], font=FNT); d.text(((W - w) / 2, 10), TXT[k], 235, font=FNT); return np.array(im, np.float32) / 255 * min(1, a / .4, e / .25)
YY, XX = np.mgrid[:H, :W].astype(np.float32); _e = np.maximum(np.abs(XX - W / 2) - W / 2 + 60, 0) ** 2 + np.maximum(np.abs(YY - H / 2) - H / 2 + 60, 0) ** 2; GATE = np.clip((46 - np.sqrt(_e)) / 5, 0, 1)[..., None]; VIG = (1 - .42 * (((XX / W - .5) * 2) ** 2 * .55 + ((YY / H - .5) * 2) ** 2 * .5) ** 1.3)[..., None]
def film(P, i):                                                             # an old 35 mm camera: halation, weave, grain, dust, leaks
    t = i / FPS; r = np.random.default_rng(i); I = P.copy(); m = caption(t)
    if m is not None: y0 = 690; s = I[y0:y0 + 90]; s *= 1. if CUT[5] <= t < CUT[6] else (1 - .55 * cv2.GaussianBlur(m, (0, 0), 9) * 1.5).clip(.3, 1)[..., None]; s += ((c_(70, 16, 20) if CUT[5] <= t < CUT[6] else CRM) - s) * m[..., None]
    S = cv2.resize(I, (W // 6, H // 6), interpolation=cv2.INTER_AREA); hl = cv2.resize(cv2.GaussianBlur(np.maximum(S - 168, 0), (0, 0), 7), (W, H)); I = I + hl * np.array([.25, .5, 1.15], np.float32); I = 255 * (np.clip(I / 255, 0, 1.2) ** .93); I = I * np.array([.86, .98, 1.05], np.float32) + np.array([13, 9, 12], np.float32) * (1 - I / 255).clip(0, 1)
    for c in CUT:                                                           # memory burns in
        d = t - c
        if -.17 < d < .42: a = math.exp(-abs(d) * (9 if d > 0 else 16)); x = (XX / W + .25 * math.sin(YY[:1, :1].item() + c * 7)); I = I + a * (np.exp(-((x - (.15 + 1.2 * ((c * .37) % 1) + d)) / .38) ** 2))[..., None] * np.array([50, 150, 270], np.float32)
    dx, dy = 1.6 * math.sin(i * .9) + r.normal(0, .7), 1.8 * math.sin(i * .61) + r.normal(0, .9); I = cv2.warpAffine(I, np.float32([[1.012, 0, dx - 11], [0, 1.012, dy - 5]]), (W, H)); g = cv2.GaussianBlur(cv2.resize(r.normal(0, 1, (H // 2 + 1, W // 2 + 1)).astype(np.float32), (W, H)), (0, 0), .7) * 11 + r.normal(0, 1, (H, W)).astype(np.float32) * 4; I = I * VIG * (1 + .022 * r.normal()) + g[..., None]
    for _ in range(r.poisson(1.2)): x, y = r.integers(0, W), r.integers(0, H); cv2.ellipse(I, (int(x), int(y)), (int(r.integers(1, 6)), int(r.integers(1, 3))), float(r.integers(0, 180)), 0, 360, (225, 235, 240) if r.random() < .5 else (12, 12, 14), -1, cv2.LINE_AA)
    if (i // 40) % 3 == 1: x = 300 + (i // 40 * 397) % 1300 + 2 * math.sin(i); cv2.line(I, (int(x), 0), (int(x + 2), H), (205, 220, 225), 1, cv2.LINE_AA)
    return np.clip(I * GATE * min(1, max(0, (50 - t) / .8)), 0, 255).astype(np.uint8)
if __name__ == "__main__":
    if A0[0] == "reel":
        I, N = int(A0[1]), int(A0[2]); a, b = [int(round(600 * k / N)) * 2 for k in (I, I + 1)]; p = subprocess.Popen(f"ffmpeg -y -loglevel error -f rawvideo -pix_fmt bgr24 -s {W}x{H} -r 24 -i - -c:v libx264 -preset veryfast -crf 20 -maxrate 14M -bufsize 20M -pix_fmt yuv420p r{I:02d}.mp4".split(), stdin=subprocess.PIPE)
        for f in range(a, b, 2): P = oil(guide(f), f); [p.stdin.write(film(P, f + j).tobytes()) for j in (0, 1)]
        p.stdin.close(); p.wait()
    else: T = [cv2.resize(film(oil(guide(int(float(a) * 12) * 2), int(float(a) * 12) * 2), int(float(a) * 24)), (640, 268), interpolation=cv2.INTER_AREA) for a in A0[2:]]; T += [T[0] * 0] * (-len(T) % 3); cv2.imwrite(A0[1], np.vstack([np.hstack(T[i:i + 3]) for i in range(0, len(T), 3)]), [1, 88])
