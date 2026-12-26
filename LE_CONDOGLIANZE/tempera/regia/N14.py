"""N14, the procession from the pavement. A machine of grief: two mirrored ranks of black shoes set their feet in the same
footprints, on the beat of the bass drum, and at every beat the same shoe comes down on the same fallen carnation. Only one
pair of shoes is brown, and half a step late: it stops in the air over the flower, and is put down beyond it. The next black
shoe is punctual. Then the coffin, which has never changed its pace."""
from scene1 import *
from scipy.interpolate import PchipInterpolator
# ---------------------------------------------------------------- the eye, the pace (metres, seconds)
VX, HY, F, EY = 1024., 400., 2200., .15
PACE, BEAT, HIT = .80, .6827, 1.38; CYC, STEP, DUTY = 2 * BEAT, PACE * BEAT, .62                 # HIT: a drum stroke; every second stroke the inner feet land
ZF, XF = 1.19, .37 - .085 + .035                                                                # the carnation: under the toe of the inner foot, right file
LANE = .37; ROW1 = 1.406 + PACE * (HIT + DUTY * CYC / 2); FRONT = 6.55                            # first row and coffin at t = 0
unit_ = lambda a: a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-12)
def eye(P): Z = np.maximum(P[..., 2], .10); return np.stack([VX + F * P[..., 0] / Z, HY + F * (EY - P[..., 1]) / Z], -1)
# ---------------------------------------------------------------- surfaces: rows of curves, and which of them is nearer
@njit(fastmath=True)
def fill(q, z, v, n, m, ident, ZB, VB, IB):
    h, w = ZB.shape
    for a in range(n - 1):
        for b in range(m - 1):
            i00 = a * m + b
            for half in range(2):
                i, j, k = (i00, i00 + 1, i00 + m) if half == 0 else (i00 + 1, i00 + m + 1, i00 + m)
                if z[i] < .12 or z[j] < .12 or z[k] < .12: continue
                ax, ay, bx, by, cx, cy = q[i, 0], q[i, 1], q[j, 0], q[j, 1], q[k, 0], q[k, 1]; d = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
                if abs(d) < 1e-9: continue
                x0, x1 = max(0, int(min(ax, bx, cx) - .5)), min(w - 1, int(max(ax, bx, cx) + .5)); y0, y1 = max(0, int(min(ay, by, cy) - .5)), min(h - 1, int(max(ay, by, cy) + .5))
                if x1 < x0 or y1 < y0: continue
                iza, izb, izc = 1 / z[i], 1 / z[j], 1 / z[k]
                for y in range(y0, y1 + 1):
                    for x in range(x0, x1 + 1):
                        px, py = x + .5 - ax, y + .5 - ay; s = (px * (cy - ay) - (cx - ax) * py) / d; t = ((bx - ax) * py - px * (by - ay)) / d; r = 1 - s - t
                        if s < -1e-4 or t < -1e-4 or r < -1e-4: continue
                        iz = r * iza + s * izb + t * izc
                        if iz > ZB[y, x]: ZB[y, x] = iz; VB[y, x] = r * v[i] + s * v[j] + t * v[k]; IB[y, x] = ident
def normals(P, C):
    """Outward normals of a surface given as rows of closed curves around the points C."""
    a = np.gradient(P, axis=0); Q = np.concatenate([P[:, -2:-1], P, P[:, 1:2]], 1); b = (Q[:, 2:] - Q[:, :-2]); N = unit_(np.cross(a, b)); s = np.sign((N * (P - C[:, None])).sum()); return N * (s if s else 1)
SUN = unit_(np.array([-.50, .66, -.56])); LOW = unit_(np.array([-.80, .25, .55]))                   # the light of the film, from the left; and the horizon behind them
def tone(P, N, mat):
    v = unit_(np.array([0, EY, 0]) - P); d = np.clip(N @ SUN, 0, 1); r = np.clip(N @ LOW, 0, 1) ** 2; h = unit_(SUN + v); s = np.clip((N * h).sum(-1), 0, 1); f = np.clip(1 - (N * v).sum(-1), 0, 1); y = P[..., 1]
    if mat == "wool": V = .20 + .46 * d ** 1.3 + .20 * r - .10 * sm(.35, 1., y)
    elif mat == "brown": V = .24 + .46 * d ** 1.2 + .14 * r - .06 * sm(.35, 1., y)
    elif mat == "calf": V = .20 + .30 * d + .62 * s ** 30 + .16 * s ** 6 + .20 * f ** 3 - .10 * sm(.03, .0, y)
    elif mat == "tan": V = .26 + .32 * d + .42 * s ** 26 + .10 * f ** 3 - .08 * sm(.03, .0, y)
    elif mat == "sole": V = .52 + .15 * np.clip(-N[..., 1], 0, 1) + 0 * d; return V
    else: V = .30 + .5 * d
    return np.where((N * v).sum(-1) < -.02, .05, V)
class Stage:
    """Everything that stands on the same side of the coffin is judged together: at each point of the panel, the nearest."""
    M = {1: ("calf", GLOVE), 2: ("sole", LEATHER), 3: ("wool", BLACK), 4: ("tan", LEATHER), 5: ("brown", SUIT)}
    def __init__(s, T): s.T = T; s.q = 2; s.z = T.z * s.q; h, w = T.h * s.q, T.w * s.q; s.iz = np.zeros((h, w), np.float32); s.v = np.zeros((h, w), np.float32); s.i = np.zeros((h, w), np.int32); s.n = 0; s.any = False; s.lines = []
    def add(s, P, N, mat, ident):
        n, m = P.shape[:2]; q = (eye(P) * s.z).reshape(-1, 2); fill(q, P[..., 2].ravel(), np.asarray(tone(P, N, s.M[mat][0]), float).ravel(), n, m, ident * 8 + mat, s.iz, s.v, s.i); s.any = True
    def thread(s, P, wd, col, al, taper=(.2, .2)): s.lines.append((np.asarray(P, float), wd, col, al, taper))
    def paint(s):
        if not s.any: return
        T, sz = s.T, (s.T.w, s.T.h); flat(T); V = cv2.resize(s.v, sz, interpolation=cv2.INTER_AREA); part = s.i & 7; V = V + .030 * T.n(26, 38, 61) + .010 * T.n(.9, 4.4, 31)
        for k, (_, rmp) in s.M.items():
            b = (part == k)
            if b.any(): T.paint(V, rmp, cv2.resize(b.astype(np.uint8) * 255, sz, interpolation=cv2.INTER_AREA).astype(np.float32) / 255, .014)
        for P, wd, col, al, tp in s.lines:                                                        # a line shows only where nothing stands before it
            Z = P[:, 2]
            if Z.min() < .2: continue
            q = eye(P); a = np.round(q * s.z).astype(int); ok = (a[:, 0] >= 0) & (a[:, 1] >= 0) & (a[:, 0] < s.iz.shape[1]) & (a[:, 1] < s.iz.shape[0]); see = np.zeros(len(P), bool); see[ok] = s.iz[a[ok, 1], a[ok, 0]] < 1 / Z[ok] + .012 / Z[ok] ** 2; j = 0
            while j < len(P):
                if not see[j]: j += 1; continue
                e = j
                while e + 1 < len(P) and see[e + 1]: e += 1
                if e - j > 1: T.line(q[j:e + 1], wd * F / Z.mean() / 1000, col, al, tp, raw=True)
                j = e + 1
        i = s.i; e = np.zeros(i.shape, np.uint8); d = i[:, 1:] != i[:, :-1]; e[:, 1:] |= d; d = i[1:] != i[:-1]; e[1:] |= d; ys, xs = np.flatnonzero(e.any(1)), np.flatnonzero(e.any(0))
        if not len(ys): return
        p = int(8 * s.z) // 2 * 2; y0, y1, x0, x1 = max(0, ys[0] - p) // 2 * 2, min(i.shape[0], ys[-1] + p + 1), max(0, xs[0] - p) // 2 * 2, min(i.shape[1], xs[-1] + p + 1); y1 += (y1 - y0) % 2; x1 += (x1 - x0) % 2; c = np.s_[y0:y1, x0:x1]
        D = cv2.distanceTransform(1 - e[c], cv2.DIST_L2, 3); r = max(3, int(4 * s.z)) | 1; near_ = cv2.dilate(cv2.resize(s.iz[c], None, fx=.5, fy=.5, interpolation=cv2.INTER_NEAREST), np.ones((r, r), np.uint8)); near_ = cv2.resize(near_, (x1 - x0, y1 - y0), interpolation=cv2.INTER_NEAREST)
        w = np.clip(1.5 + 2.7 * near_, 1.9, 6.0) * s.z / 2; a = np.clip(w + .5 - D, 0, 1); m = np.zeros((T.h, T.w), np.float32); m[y0 // 2:y1 // 2, x0 // 2:x1 // 2] = cv2.resize(a, ((x1 - x0) // 2, (y1 - y0) // 2), interpolation=cv2.INTER_AREA); T.lay(DARK, m * np.clip(.90 + .06 * T.n(14, 14, 9), 0, 1))
# ---------------------------------------------------------------- a shoe, 30 cm; l = from the heel to the toe
pc = lambda *k: PchipInterpolator([a for a, b in k], [b for a, b in k])
WIDE = pc((0, .010), (.006, .022), (.03, .033), (.08, .034), (.13, .037), (.17, .044), (.21, .050), (.245, .048), (.27, .041), (.287, .029), (.296, .017), (.30, .004)); TOP = pc((0, .070), (.02, .098), (.08, .106), (.12, .100), (.15, .087), (.18, .071), (.21, .060), (.24, .054), (.265, .048), (.283, .039), (.294, .029), (.30, .018)); RISE = pc((0, .030), (.06, .029), (.15, .014), (.20, .010), (.24, .010), (.30, .020))
LS = np.r_[np.linspace(0, .03, 5)[:-1], np.linspace(.03, .24, 16)[:-1], .24 + .06 * np.sin(np.linspace(0, np.pi / 2, 14))]
def last():
    """The upper, the edge of the sole, what is under it, the heel: (l, height, side)."""
    f = np.linspace(-.12, np.pi + .12, 27); l = LS[:, None]; w, y0, y1 = WIDE(l), RISE(l), TOP(l); c, s_ = np.cos(f)[None], np.sin(f)[None]; ex = .72 + .5 * sm(.20, .13, l); side = w * np.sign(c) * np.abs(c) ** ex; up = np.stack([l + 0 * side, y0 + (y1 - y0) * np.sign(s_) * np.abs(s_) ** .86, side], -1)
    def rim(e, ya, yb): o = np.stack([np.stack([LS, ya, -(WIDE(LS) + e)], -1), np.stack([LS, yb, -(WIDE(LS) + e)], -1)], 1); r = o[:, ::-1] * [1, 1, -1]; return o, r
    a, b = rim(.0045, RISE(LS) + .003, RISE(LS) - .010); g = np.linspace(-1, 1, 9)[None]; under = np.stack([l + 0 * g, RISE(l) - .010 + 0 * g, (WIDE(l) + .0045) * g], -1)
    hl = np.linspace(0, .074, 8); hw = WIDE(hl) + .004; heel = np.stack([np.stack([hl, 0 * hl + y, k * hw], -1) for y, k in ((.024, -1), (.0, -1), (.0, 1), (.024, 1))], 1); fr = np.array([[[.074, y, k * hw[-1]] for k in (-1, 0, 1)] for y in (.0, .024)]); return up, a, b, under, heel, fr
LAST = last(); BALL = .21
def shoe(st, ident, X, Zb, pitch, toe, lift, sd, brown=False, splay=5.):
    """Zb: where the ball of the foot is. pitch > 0: toe up; < 0: heel up, and the toe bends by its own angle. The lowest point is `lift` above the ground."""
    def bend(p):
        a = np.radians(pitch + (toe - pitch) * sm(.185, .235, p[..., 0])); u, y = p[..., 0] - BALL, p[..., 1]; return np.stack([u * np.cos(a) - y * np.sin(a), u * np.sin(a) + y * np.cos(a), p[..., 2]], -1)
    low = min(bend(LAST[3])[..., 1].min(), bend(LAST[4])[..., 1].min()); an = math.radians(splay * sd); ca, sa = math.cos(an), math.sin(an)
    def world(p, plain=True): q = bend(p); w = q[..., 2] - (sd * .007 * sm(.2, .3, p[..., 0]) if plain else 0); return np.stack([X + w * ca + q[..., 0] * sa, q[..., 1] - low + lift, Zb - q[..., 0] * ca + w * sa], -1)
    m = 4 if brown else 1; up, a, b, under, heel, fr = [world(p) for p in LAST]; mid = world(np.stack([LS, (RISE(LS) + TOP(LS)) / 2, 0 * LS], -1)); N = unit_(np.cross(np.gradient(up, axis=0), np.gradient(up, axis=1))); N *= np.sign((N * (up - mid[:, None])).sum()); st.add(up, N, m, ident)
    dn = np.zeros(3); dn[1] = -1; dn = unit_(dn + np.array([0, 0, -1.]) * math.sin(math.radians(max(0, pitch))))
    for o, k in ((a, -1), (b, 1)): st.add(o, np.broadcast_to(unit_(np.array([k * .8, .05, -.6])), o.shape), m, ident)
    st.add(under, np.broadcast_to(dn, under.shape), 2, ident); st.add(heel, np.broadcast_to(unit_(np.array([.1, -.2, -1.])), heel.shape), m, ident); st.add(fr, np.broadcast_to(unit_(np.array([.0, -.5, -1.])), fr.shape), m, ident)
    if Zb < 4.2:                                                                                  # the seam of the toe cap, the laces, the welt
        f = np.linspace(.05, np.pi - .05, 25); on = lambda l, f, e=.0008: world(np.stack([l, RISE(l) + (TOP(l) + e - RISE(l)) * np.sin(f) ** .86, (WIDE(l) + e) * np.sign(np.cos(f)) * np.abs(np.cos(f)) ** (.72 + .5 * sm(.20, .13, l))], -1))
        lt, dk = ramp(np.array(.80), LEATHER if brown else GLOVE), DARK if brown else hexc("020203"); st.thread(on(.236 + 0 * f, f), 2.6, dk, .9); st.thread(on(.2395 + 0 * f, f), 1.7, lt, .55)
        for l0 in (.192, .176, .160): g = np.linspace(1.15, np.pi - 1.15, 9); st.thread(on(l0 + .006 * np.cos(g), g, .003), 4.4, dk, .9, (.1, .1)); st.thread(on(l0 - .001 + .006 * np.cos(g), g, .005), 2., lt, .55, (.1, .1))
    c = world(np.array([[.07, .088, 0.]]))[0]; foot = under.reshape(-1, 3); return c, foot
# ---------------------------------------------------------------- the leg above it
TH = np.linspace(-np.pi, np.pi, 41); AX = pc((0, .080), (.12, .073), (.34, .078), (.55, .087), (.95, .108)); BX = pc((0, .112), (.12, .093), (.34, .083), (.55, .093), (.95, .118))
def trouser(st, ident, A, Hp, sd, mat, load, seed, t):
    """From the hem, that breaks on the shoe, to the hip. A: ankle, Hp: hip; the knee is found between them."""
    L1, L2 = .43, .405; u = Hp - A; d = min(np.linalg.norm(u), .832); u = unit_(u); fw = unit_(np.array([0, 0, -1.]) - u * -u[2]); a = (L2 ** 2 - L1 ** 2 + d * d) / 2 / d; b = math.sqrt(max(0, L2 ** 2 - a * a)); K = A + u * a + fw * b; Hp = A + u * d if np.linalg.norm(Hp - A) > .832 else Hp; flex = min(1., b / .20)
    q = np.array([A - unit_(K - A) * .028, A, K, Hp, Hp + unit_(Hp - K) * .06]); s0 = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; s = np.r_[np.linspace(0, .19, 24)[:-1], np.linspace(.19, s0[-1], 26)]; g = np.linspace(-.05, .05, 5); C = np.mean([np.stack([np.interp(np.clip(s + e * sm(0, .1, s) * sm(0, .06, s0[-1] - s), 0, s0[-1]), s0, q[:, j]) for j in range(3)], -1) for e in g], 0)
    dr = unit_(np.gradient(C, s, axis=0)); fr = unit_(np.array([0, 0, -1.])[None] + dr * dr[:, 2:3]); lt = np.cross(dr, fr); lt *= np.sign(lt[:, :1]); S_, TT = s[:, None], TH[None]; sk = s0[2]; r = np.random.default_rng(seed); w1, w2, w3 = r.uniform(-1, 1, 3)
    ga = lambda x, w: np.exp(-(x / w) ** 2); fro = np.cos(TT / 2) ** 2; A1 = .0035 + .0085 * load
    D = .0075 * ga(TT, .17) * sm(0, .02, S_)                                                                   # the crease
    D = D + A1 * fro * (ga(S_ - .100 - .022 * np.sin(TT + w1), .017) - 1.1 * ga(S_ - .066 - .022 * np.sin(TT + w1), .013))    # the break above the shoe
    D = D + .55 * A1 * fro * (ga(S_ - .165 + .035 * np.sin(TT - .6 * w2), .018) - ga(S_ - .137 + .035 * np.sin(TT - .6 * w2), .014)) * ga(TT + .5 * sd * np.sign(w2), 1.1)
    D = D + (.003 + .010 * flex) * sm(.5, 1.5, np.abs(TT)) * (ga(S_ - sk - .05 + .05 * np.cos(TT), .018) - ga(S_ - sk - .015 + .05 * np.cos(TT), .016) + .7 * ga(S_ - sk + .055 + .04 * np.cos(TT), .018) - .7 * ga(S_ - sk + .025 + .04 * np.cos(TT), .015))
    D = D + .0035 * np.sin(TT * 2 + S_ * 11 + 3 * w3) * sm(.15, .4, S_) + .006 * ga(TT - .9 * w3 - 2.2 * (S_ - .3), .20) * sm(.12, .3, S_) * sm(.75, .5, S_) - .007 * ga(TT - .9 * w3 - .33 - 2.2 * (S_ - .3), .16) * sm(.12, .3, S_) * sm(.75, .5, S_)
    ax, bx = AX(s)[:, None] + D, BX(s)[:, None] + D; tip = -.040 * (1 - np.cos(TT)) / 2 * np.exp(-S_ / .07) + .004 * np.sin(3 * TT + w1) * np.exp(-S_ / .03); P = C[:, None] + lt[:, None] * (ax * np.sin(TT))[..., None] + fr[:, None] * (bx * np.cos(TT) + .012 * np.exp(-S_ / .15))[..., None] + dr[:, None] * tip[..., None]
    P[..., 1] = np.maximum(P[..., 1], .006); st.add(P, normals(P, C), mat, ident)
    if A[2] < 5.5:
        c = 20; e = np.array([0, 0, -.001]); hi, dk = (hexc("77858a"), hexc("020203")) if mat == 3 else (hexc("e0a86c"), hexc("2a1208")); st.thread(P[1:, c] + e, 1.9, hi, .55, (.05, .5)); st.thread(P[1:, c + 1] + e, 2.6, dk, .60, (.05, .5)); st.thread(P[1, 6:35] + e, 1.6, dk, .55, (.2, .2))
    return P
def coat(st, ident, X, Zb, y0, mat):
    """Jacket, arms behind the back: only the far ones are seen so high."""
    y = np.linspace(.80, 1.42, 12); C = np.stack([X + 0 * y, y + y0, Zb + 0 * y], -1); a = np.interp(y, [.8, .95, 1.1, 1.3, 1.42], [.205, .185, .185, .215, .20]); b = np.interp(y, [.8, 1.1, 1.42], [.135, .12, .12]); P = C[:, None] + np.stack([a[:, None] * np.sin(TH), .012 * np.cos(TH) * (y[:, None] < .81), -b[:, None] * np.cos(TH)], -1); st.add(P, normals(P, C), mat, ident)
    for k in (-1, 1): q = spline([(X + k * .235, 1.42 + y0, Zb), (X + k * .275, 1.14 + y0, Zb + .05), (X + k * .20, .92 + y0, Zb + .15)], 12); P = q[:, None] + np.stack([.052 * np.sin(TH[::4]), 0 * TH[::4], -.055 * np.cos(TH[::4])], -1); st.add(P, normals(P, q), mat, ident + 1 + (k > 0))
# ---------------------------------------------------------------- the step
PITCH = pc((0, 19.), (.085, 0.), (.33, 0.), (.52, -22.), (.62, -47.), (.68, -56.), (.78, -30.), (.88, 4.), (.96, 19.), (1., 19.)); TOE = pc((0, 19.), (.085, 0.), (.33, 0.), (.54, 0.), (.62, -12.), (.68, -42.), (.78, -28.), (.88, 4.), (.96, 19.), (1., 19.))
def tread(t, Z0, late, inner):
    """One foot of the machine: where the ball is, pitch, toe, height, weight on it. On the ground it does not slide: the ground is ours."""
    u = (t - late - HIT + (0 if inner else BEAT)) / CYC; n = math.floor(u); u -= n; hit = n * CYC + HIT + late - (0 if inner else BEAT); heel = Z0 - PACE * (hit + DUTY * CYC / 2) + .07; p, q = float(PITCH(u)), float(TOE(u)); c0 = BALL * math.cos(math.radians(19)); w = max(0., (u - DUTY) / (1 - DUTY)); load = float(sm(0, .12, u) * sm(.66, .45, u))
    if u < DUTY: return heel - BALL * math.cos(math.radians(max(p, 0))), p, q, 0., load
    k = float(sm(0, 1, w)); return (heel - BALL) + (-2 * STEP + BALL - c0) * k, p, q, .026 * math.sin(math.pi * w) ** 2, load
# Alberto: the same step, .28 s late, until the foot is over the flower
AZ, LATE = ROW1 + 4 * STEP - .10, .28; t0 = HIT + 2 * CYC + LATE; HB = ZF + .035                       # t0: when it should have landed; HB: the ball of the foot while it waits
A_LAND = 5.08; a_heel = AZ - PACE * (t0 + DUTY * CYC / 2) + .07; a_out = AZ - PACE * (t0 - BEAT + DUTY * CYC / 2) + .07; TK = t0 - (1 - DUTY) * CYC
A_BODY = pc((3.70, AZ - PACE * 3.70), (3.85, AZ - PACE * 3.85), (4.05, AZ - PACE * 4.03), (4.30, AZ - PACE * 4.17), (4.72, AZ - PACE * 4.21), (5.08, AZ - PACE * 4.46), (5.50, AZ - PACE * 4.96), (5.95, AZ - PACE * 5.50), (7.9, AZ - PACE * 7.6))
A_BALL = pc((TK, a_heel + 2 * STEP - BALL), (TK + .07, a_heel + 2 * STEP - BALL - .055), (TK + .30, HB + .12), (4.32, HB + .012), (4.52, HB), (4.74, HB - .008), (4.90, HB - .10), (A_LAND, a_heel - BALL * .985), (A_LAND + .1, a_heel - BALL)); A_PIT = pc((TK, -47), (TK + .08, -55), (TK + .24, -20), (4.28, 9), (4.44, 3), (4.60, 6), (4.74, 4), (4.92, 12), (A_LAND, 9), (A_LAND + .11, 0), (5.42, 0), (5.70, -30)); A_LIFT = pc((TK, 0), (TK + .16, .030), (4.28, .082), (4.45, .070), (4.62, .076), (4.76, .080), (4.90, .060), (A_LAND, 0), (6, 0))
def alberto(t, inner):
    if inner:
        if t < TK: return tread(t, AZ, LATE, True)
        p = float(A_PIT(min(t, 5.7))); return float(A_BALL(min(t, A_LAND + .1))), p, p if t < 5.2 else 0., float(A_LIFT(min(t, 6))), float(sm(A_LAND, A_LAND + .15, t))
    a, b = 5.16, 5.76
    if t < t0 - BEAT + .33 * CYC: return tread(t, AZ, LATE, False)
    if t < a: p = -47 * float(sm(4.62, a, t)) ** 1.3; return a_out - BALL, p, min(0., p + 35), 0., float(sm(5.1, 4.7, t))
    w = (t - a) / (b - a); k = float(sm(0, 1, min(1, w))); return a_out - BALL - 1.05 * k - max(0, w - 1) * .5, -47 + 65 * k, -12 + 30 * k, .03 * math.sin(math.pi * min(1, w)) ** 2, 0.
def person(t, X, Z0, ident, kind="m", late=0.):
    """What there is of a mourner at second t: a list of things to put on the stage, sorted by nobody."""
    side = 1 if X > 0 else -1; al = kind == "A"; Zb = float(A_BODY(t)) if al and t > 3.70 else Z0 - PACE * t; out = []
    if Zb < -.30 or Zb > 13: return None
    ph = 2 * math.pi * (t - late - HIT) / CYC; bob = .010 * math.cos(2 * ph - 1.6); sway = -side * .014 * math.sin(ph + .3)          # the weight goes over the foot that stands
    if al: bob -= .012 * float(sm(4.0, 4.3, t) * sm(5.1, 4.8, t))
    for sd in (-1, 1):
        inner = sd == -side; out.append((sd, X + sd * .085, *(alberto(t, inner) if al else tread(t, Z0, late, inner))))
    return dict(X=X, Zb=Zb, hip=.885 + bob, sway=sway, feet=out, ident=ident, kind=kind)
def put_on(st, p, t):
    m = 5 if p["kind"] == "A" else 3; meshes, soles = [], []
    for sd, x, zb, pit, toe, lift, load in p["feet"]:
        i = p["ident"] * 8 + (sd > 0) * 4; A_, foot = shoe(st, i, x, zb, pit, toe, lift, sd, m == 5); soles.append(foot); Hp = np.array([p["X"] + sd * .085 + p["sway"], p["hip"], p["Zb"]]); meshes.append(trouser(st, i + 1, A_, Hp, sd, m, load, p["ident"] * 3 + (sd > 0), t))
    if p["Zb"] > 2.9: coat(st, p["ident"] * 8 + 128 * 8, p["X"] + p["sway"] * .6, p["Zb"], p["hip"] - .885, m)
    return meshes, soles
# ---------------------------------------------------------------- shadows: to the right and towards us
SX, SZ = .42, .50
def cast(T, meshes, soles, Zc):
    z = max(.4, T.z * .5); h, w = int(H * z), int(W * z); iz, v, i = np.zeros((h, w), np.float32), np.zeros((h, w), np.float32), np.zeros((h, w), np.int32)
    for P in meshes: P = P[::2, ::2]; Y = P[..., 1]; q = np.stack([P[..., 0] + SX * Y, 0 * Y, np.maximum(P[..., 2] - SZ * Y, .13)], -1); fill((eye(q) * z).reshape(-1, 2), q[..., 2].ravel(), np.ones(Y.size), *Y.shape, 1, iz, v, i)
    m = i.astype(np.float32)
    if Zc > .2: c = [(-.40, 0), (-.40, .64), (-.30, .80), (-.20, 1.05), (.20, 1.05), (.30, .80), (.40, .64), (.40, 0)]; q = np.array([(x + SX * y, 0, max(.13, Zc - SZ * y)) for x, y in c]); cv2.fillPoly(m, [np.round(np.clip(eye(q) * z, -9e3, 9e3)).astype(np.int32)], 1.)
    m = cv2.resize(G(m, 5 * z), (T.w, T.h), interpolation=cv2.INTER_LINEAR); k = np.zeros((h, w), np.float32)
    for f in soles:                                                                               # where the leather touches the stone
        near_ = f[f[:, 1] < .010]
        if len(near_) > 2 and near_[:, 2].min() > .25: g = near_.copy(); g[:, 1] = 0; c = g.mean(0); g = c + (g - c) * [1.22, 1, 1.05] + [.006, 0, -.006]; cv2.fillConvexPoly(k, cv2.convexHull(np.round(eye(g) * z).astype(np.int32)), 1.)
    k = cv2.resize(G(k, 3.5 * z), (T.w, T.h), interpolation=cv2.INTER_LINEAR); T.im *= ((1 - .50 * m) * (1 - .62 * k))[..., None] * np.array([1, 1, 1], np.float32); return m
# ---------------------------------------------------------------- the carnation
_r = np.random.default_rng(12); PET = [(i / 38, _r.uniform(0, 6.283), _r.uniform(.86, 1.14), _r.uniform(-1, 1), _r.uniform(0, 6.28)) for i in range(38)]; LOOSE = [(-.075, -.012, .4, 0), (.066, -.030, 2.2, 0), (-.050, -.048, 1.2, 1), (.082, .012, 5.0, 1), (.020, -.062, 3.6, 2)]
CR = [HIT + .055 + k * CYC for k in (0, 1, 3)]                                                          # the three punctual shoes
def flower(T, st, t, shade):
    e = [float(sm(c, c + .11, t)) for c in CR]; q = .62 * e[0] + .22 * e[1] + .12 * e[2]; go = [float(1 - (1 - np.clip((t - c - .04) / .34, 0, 1)) ** 3) for c in CR]; dim = 1 - .45 * shade; flat(T); c = np.array([XF, .034, ZF]); ax = unit_(np.array([.30, .62, -.72])); e1 = unit_(np.cross(ax, [0, 1, 0])); e2 = np.cross(ax, e1)
    sq = lambda P: np.stack([c[0] + (P[..., 0] - c[0]) * (1 + .50 * q), np.maximum(.002, P[..., 1] * (1 - .93 * q)), c[2] + (P[..., 2] - c[2]) * (1 + .55 * q)], -1); a = eye(np.array([XF - .29, 0, ZF - .05])); b = eye(np.array([XF + .15, .13, ZF])); sh = [c + [0, 0, 0]]
    with T.win(min(a[0], 1200), b[1] - 20, b[0] + 10, eye(np.array([0, 0, ZF - .12]))[1]):
        w = np.s_[T.y0 * 2:(T.y0 + T.h) * 2, T.x0 * 2:(T.x0 + T.w) * 2]; iz = st.iz[w]; clip = lambda z: cv2.resize((iz < 1 / z + .008).astype(np.uint8) * 255, (T.w, T.h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        g = np.linspace(0, 6.283, 20)[:-1]; k_ = clip(ZF); T.im *= (1 - .50 * T.mask(eye(np.stack([XF + .018 + .050 * (1 + .35 * q) * np.cos(g), 0 * g, ZF - .012 + .045 * (1 + .3 * q) * np.sin(g)], -1)), False, 5.) * k_)[..., None]
        stem = spline([(XF - .010, .022 * (1 - .8 * q), ZF + .006), (XF - .07, .012, ZF - .004), (XF - .15, .006, ZF - .020), (XF - .235, .004, ZF - .012)], 24); T.line(eye(stem * [1, 0, 1] + [.006, 0, -.008]), 9, hexc("2a2010"), .35 * dim, (.1, .3), raw=True, clip=k_); T.line(eye(stem), 11, hexc("16220f"), .95, (0, .05), raw=True, clip=k_); T.line(eye(stem + [0, .0015, 0]), 6.5, hexc("4f6a38") * dim, .95, (0, .05), raw=True, clip=k_); T.line(eye(stem + [0, .003, 0]), 2, hexc("9aa565") * dim, .7, (.1, .2), raw=True, clip=k_)
        for x, l, s_ in ((-.115, .055, 1), (-.16, .05, -1)): p0 = np.array([XF + x, .007, ZF - .014]); L_ = eye(np.array([p0, p0 + [-l * .45, .010, -.016 * s_], p0 + [-l, .003, -.030 * s_], p0 + [-l * .5, .004, -.024 * s_]])); T.paint(.55 * dim, [(0., "141f0e"), (.5, "3d5630"), (1., "8d9c5c")], T.mask(L_, soft=.5) * k_); T.line(np.vstack([L_[:3]]), 2.2, hexc("141f0e"), .8, (.1, .4), 12, clip=k_)
        def petal(P, V, z):
            Q = eye(P); m = T.mask(Q, False, .4) * clip(z); T.paint(np.clip(V * dim, .06, .95), RED, m); T.line(np.vstack([Q, Q[:1]]), 1.8, hexc("2a0304"), .75, (0, 0), raw=True, clip=clip(z)); n = len(Q); T.line(Q[2:n - 1], 1.9, hexc("f0a080") * dim, .5, (.1, .1), raw=True, clip=m); T.line([Q[0], (Q[0] + Q[n // 2]) / 2, Q[n // 2]], 1.8, hexc("4a0706"), .6, (.1, .6), 6, clip=m)
        o = []
        for u, az, ln, j, f in PET:
            ps = math.radians(94 * (1 - u) ** .8 + 6 * j); dr = ax * math.cos(ps) + (e1 * math.cos(az) + e2 * math.sin(az)) * math.sin(ps); sd = unit_(np.cross(dr, ax) + 1e-6); g = np.linspace(-1, 1, 9); R = .041 * ln * (1 - .22 * u) * (1 - .10 * np.abs(g) ** 2 + .07 * (np.arange(9) % 2)); wd = .021 * (1 - .3 * u); P = np.vstack([c + dr * .004, c + dr * .018 - sd * .007, c + dr[None] * R[:, None] + sd[None] * (g * wd)[:, None] + ax[None] * (.003 * np.sin(g * 5 + f))[:, None], c + dr * .018 + sd * .007]); P = sq(P); nn = unit_(ax * .7 + dr * .5 + [0, .2, 0]); o.append((P[:, 2].mean() - .5 * P[:, 1].mean() - .012 * u, P, .30 + .26 * float(nn @ SUN) + .10 * j + .16 * u, float(P[:, 2].mean())))
        for x, z, a, k in LOOSE:
            if go[k] <= 0: continue
            d = go[k]; p0 = np.array([XF + x * (.35 + .65 * d), .003, ZF + z * (.35 + .65 * d) - .004]); a = a + 1.2 * d; dr = np.array([math.cos(a), 0, math.sin(a)]); sd = np.array([-dr[2], 0, dr[0]]); g = np.linspace(-1, 1, 7); P = np.vstack([p0 - dr * .014, p0 - dr * .004 - sd * .006, p0[None] + dr[None] * (.013 + .004 * (np.arange(7) % 2))[:, None] + sd[None] * (.012 * g)[:, None], p0 - dr * .004 + sd * .006]); P[:, 1] = .002 + .004 * np.abs(np.sin(P[:, 0] * 260)); o.append((P[:, 2].mean() + .02, P, .52, float(P[:, 2].mean())))
        for _, P, V, z in sorted(o, key=lambda k: -k[0]): petal(P, V, z)
# ---------------------------------------------------------------- the coffin
def bier(T, Z, t):
    k = F / Z / 1000; gy = HY + F * EY / Z; T.place(k, (VX, gy)); w = lambda x, y: 5 * math.sin(t * 2.3 + x * .009) * (1 + y / 640.)
    C = [(-235, -640), (-300, -790), (-262, -900), (-190, -985), (190, -985), (262, -900), (300, -790), (235, -640)]
    if gy - 980 * k > -60:
        flowers(T, VX, gy - 960 * k, 250 * k, 215 * k, 74, 31 * k, 3); T.place(k, (VX, gy))
    if gy - 640 * k > -20:
        V = T.new(.44); T.tint(V, [(-262, -900), (262, -900)], .3, 14, 34, (0, 0), 6); T.tint(V, [(-300, -790), (300, -790)], .22, 10, 20, (0, 0), 6); T.blob(V, (-130, -850), (150, 100), .16); T.blob(V, (230, -760), (110, 160), -.16); V += .05 * T.n(16, 2, 21); T.paint(V, WOOD, T.mask(C, False, .6)); T.line(C + C[:1], 8, DARK, .9, (0, 0), raw=True); T.line([(-262, -900), (262, -900)], 6, DARK, .8, (0, 0), 4); T.line([(-300, -790), (300, -790)], 4, DARK, .5, (0, 0), 4)
        q = [(-186, -862), (186, -862), (186, -742), (-186, -742)]; T.paint(.86, LINEN, T.mask(q, False, .5)); T.line(q + q[:1], 13, hexc("c99a35"), 1., (0, 0), raw=True); T.line(q + q[:1], 3, hexc("fdf0b4"), .9, (0, 0), raw=True); T.lay(hexc("1a100a"), letters(T, "VITTORIO", VX, gy - 800 * k, 66 * k, .05, ROMAN))
    X = np.linspace(-400, 400, 12); hem = lambda x: -9 + 7 * math.cos(x * .0785) + w(x, 0) * .4; xs = np.linspace(-412, 412, 90); D_ = [(-402, -640), (402, -640)] + [(x + w(x, 0), hem(x)) for x in xs[::-1]]; V = T.new(.33)
    for i, x in enumerate(X):                                                                      # pleats: a thread of light with the dark next to it
        j = 14 * math.sin(i * 2.1); L_ = [(x, -640), (x + j * .5, -420), (x + j + w(x, -200) * .6, -200), (x * 1.03 + w(x, 0), 0)]; T.tint(V, L_, -.26, 2, 34, (.02, 0), 14); T.tint(V, L_, .42 * (1 - .35 * i / 11), 36, 3, (.05, 0), 14)
    T.tint(V, [(-402, -640), (402, -640)], -.25, 90, 6, (0, 0), 4); m = T.mask(D_, False, .8); T.paint(V + .02 * T.n(26, 38, 61), BLACK, m, .014)
    for i, x in enumerate(X): j = 14 * math.sin(i * 2.1); L_ = [(x - 3, -628), (x - 3 + j * .5, -420), (x - 3 + j + w(x, -200) * .6, -200), (x * 1.03 - 3 + w(x, 0), -4)]; T.line(L_, 3, hexc("020203"), .7, (.1, 0), 20, m); T.line([(a + 6, b) for a, b in L_], 2.2, hexc("6d7a7e"), .40, (.2, .1), 20, m)
    T.line(D_[2:], 6, DARK, .85, (0, 0), raw=True); T.line([(-402, -640), D_[-1]], 6, DARK, .8, (0, 0), 4); T.line([(402, -640), D_[2]], 6, DARK, .8, (0, 0), 4)
    if gy - 560 * k > -10:
        for X_ in np.linspace(-396, 396, 42): T.line([(X_, -628), (X_ + 1 + 1.5 * math.sin(t * 4 + X_), -590)], 6.5, hexc("a97c25"), .95, (0, .2), 4)
        T.line([(-404, -634), (404, -634)], 22, hexc("c99a35"), 1., (0, 0), 4); T.line([(-404, -642), (404, -642)], 5, hexc("fdf0b4"), .9, (0, 0), 4); T.line([(-404, -623), (404, -623)], 4, DARK, .7, (0, 0), 4)
    flat(T)
def avenue(T, t):
    """One point, on the axis; the cypresses in pairs."""
    sky(T, t, HY); hills(T, HY); cam = (VX, HY, F, EY); low_wall(T, cam, -40, 40, 62, 2.0)
    for Z, h in ((52, 5.2), (36, 5.2), (26, 5.2), (19, 5.2), (14, 5.2)):
        for k in (-1, 1): cypress(T, VX + k * F * 5.6 / Z, HY + F * EY / Z + 1, F * h / Z, t, k * .4)
def floor_(T):
    y, x = T.yx(); d = np.maximum(y - HY, .5); Z = F * EY / d; X = (x - VX) * Z / F; a, b = np.floor(X / .74).astype(int), np.floor((Z - 1.476) / STEP).astype(int); r = np.random.default_rng(4).normal(0, 1, (64, 64)); V = .72 + .040 * r[np.clip(a + 32, 0, 63), np.clip(b + 8, 0, 63)] * sm(HY + 12, HY + 40, y) + .045 * T.n(60, 9, 8) + .026 * T.n(3.4, 1.4, 9) - .13 * np.clip((y - HY) / 458, 0, 1)
    m = sm(HY + 1, HY + 3, y); keep = T.im.copy(); T.paint(V, STONE, m); cam = (VX, HY, F, EY)
    for Z_ in 1.476 + STEP * np.arange(-2, 22): q = at(cam, 0, 0, Z_)[1]; w = min(3.4, 1.0 + 2.6 / Z_); seg(T, (-300, q), (W + 300, q), w, EDGE, .46); seg(T, (-300, q + w), (W + 300, q + w), w * .7, hexc("f2e6c0"), .25)
    for i in range(-14, 15): T.line([at(cam, i * .74, 0, z) for z in (.5, 1.2, 3, 60)], 2.4, EDGE, .46, (0, 0), 4, raw=True)
@shot("N14")
def N14(T, t, f):
    """The punctual shoes, the late one, and the coffin."""
    avenue(T, t); back_ = T.im.copy(); back(T, "N14 floor", lambda: floor_(T)); y = T.yx()[0]; m = sm(HY + 1, HY + 3, y)[..., None]; T.im[:] = back_ * (1 - m) + T.im * m; Zc = FRONT - PACE * t; A_, B_ = Stage(T), Stage(T); ps = []
    for r in range(4):
        for s in (-1, 1): ps.append(person(t, s * LANE, AZ, 20 + r, "A", LATE) if (r, s) == (2, 1) else person(t, s * LANE, ROW1 + 2 * STEP * r, 1 + 2 * r + (s > 0)))
    for r, x in enumerate((.70, .70, .74, .62)):
        for s in (-1, 1): ps.append(person(t, s * x, ROW1 + 2 * STEP * (4 + r) + .42, 30 + 2 * r + (s > 0)))
    M, S_ = [], []
    for p in ps:
        if p: a, b = put_on(B_ if p["Zb"] < Zc else A_, p, t); M += a; S_ += b
    sh = cast(T, M, S_, Zc); c = eye(np.array([XF, 0, ZF])) * T.z; dim = float(sh[int(c[1]), int(c[0])]); A_.paint()
    if Zc > 1.05: B_.paint()
    if Zc > .2: bier(T, Zc, t) if Zc > ZF else None
    B_.paint() if Zc <= 1.05 else None
    flower(T, B_, t, dim)
    if .2 < Zc <= ZF: bier(T, Zc, t)
    T.im *= 1 - .97 * ease(t, 7.28, 7.64)
