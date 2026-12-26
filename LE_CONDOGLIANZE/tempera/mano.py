"""Hands. Not outlines of hands: bones first (27 of them, near enough), then flesh, then the brush.
A hand is a skeleton in centimetres; joints bend; each pixel asks how far it is from the flesh; the answer is painted in tempera, with a contour where one form passes in front of another."""
from gente import *
from numba import njit
from functools import lru_cache
MCP = np.array([(2.55, 8.75, .30), (.60, 9.15, .50), (-1.30, 8.70, .28), (-2.95, 7.75, -.15)]); CAR = np.array([(1.25, 1.2, .1), (.45, 1.1, .25), (-.45, 1.1, .2), (-1.25, 1.2, .0)])
LEN = [(4.5, 2.75, 1.75), (5.0, 3.15, 1.85), (4.6, 2.95, 1.85), (3.6, 2.15, 1.65)]; RAD = [(1.04, .90, .79, .66), (1.06, .92, .81, .67), (1.01, .87, .77, .64), (.90, .76, .67, .57)]
def rx(v, ax, a): c, s = math.cos(a), math.sin(a); return v * c + np.cross(ax, v) * s + ax * np.dot(ax, v) * (1 - c)
def unit(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
REST = dict(mcp=(18, 22, 26, 30), pip=(24, 28, 30, 30), dip=(12, 14, 14, 14), ab=(2, 0, -1, -2), ta=38, te=32, tr=50, t1=12, t2=14, cup=.25, slim=1., tmcp=0.)
def pose(**k): return dict(REST, **k)
def mix(a, b, u): return {k: (tuple(x + (y - x) * u for x, y in zip(a[k], b[k])) if isinstance(a[k], tuple) else a[k] + (b[k] - a[k]) * u) for k in a}
def bones(q):
    """Joints and frames in the frame of the hand: x to the thumb, y to the fingertips, z out of the back."""
    out = []; X, Y, Z = np.eye(3); cu = q["cup"]; nar = np.array([.35 + .65 * q["slim"], 1, 1])
    for i in range(4):
        o = MCP[i] * nar + np.array([0, 0, (0, 0, -.55, -1.25)[i] * cu]); a = -math.radians(q["ab"][i]); d = rx(Y, Z, a); ax = rx(X, Z, a); d = rx(d, d, 0); up = Z.copy(); J, F_ = [o], []
        roll = math.radians((-4, 0, 7, 14)[i]) * (1 + cu); ax = rx(ax, d, roll); up = rx(up, d, roll)
        for l, f in zip(LEN[i], (q["mcp"][i], q["pip"][i], q["dip"][i])): f = -math.radians(f); d = rx(d, ax, f); up = rx(up, ax, f); J.append(J[-1] + d * l); F_.append((d, up, np.cross(d, up)))
        out.append((J, F_, RAD[i]))
    a, e, r = (math.radians(q[k]) for k in ("ta", "te", "tr")); d = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), -math.sin(e)]); up = np.array([math.sin(r), 0, math.cos(r)]); up = unit(up - d * np.dot(up, d)); ax = np.cross(d, up); J, F_ = [np.array([1.75, 1.7, -.75])], []; J.append(J[0] + d * 4.3); F_.append((d, up, ax))
    for l, f in zip((3.3, 2.15), (q["t1"], q["t2"])): f = -math.radians(f); d = rx(d, ax, f); up = rx(up, ax, f); J.append(J[-1] + d * l); F_.append((d, up, ax))
    out.append((J, F_, (1.28, 1.02, .92, .76))); return out
def flesh_of(q, glove=False):
    """Round cones: (group, part, a, b, ra, rb). group 0 = palm, 1..4 fingers, 5 thumb."""
    B = bones(q); L = []; sl = q["slim"]; add = lambda g, p, a, b, ra, rb: L.append((g, p, *a, *b, ra * sl, rb * sl))
    for i in range(4):
        J, F_, R = B[i]; m = J[0]; z = np.array([0, 0, 1.]); add(0, 0, CAR[i] + [0, 0, -.25], m + [0, -.7, -.42], 1.22, .98 if i < 3 else .92); add(0, 0, m + [0, -.25, .06], m + [0, .05, .06], .90 - .04 * i, .86 - .04 * i)
        add(0, 0, CAR[i] * [.7, 1, 1] + [0, .6, .72], m + [0, -.9, .58], .28, .30)                                                                               # tendon
        add(0, 0, m + [0, -1.5, -.75], m + [0, -.2, -.72], .72, .66)                                                                                              # the pad below each finger
        for j in range(3):
            d, up, lt = F_[j]; add(i + 1, j, J[j], J[j + 1], R[j] * (.96 if j else .94), R[j + 1] * (.96 if j < 2 else 1.)); l = LEN[i][j]
            add(i + 1, j, J[j] + d * l * .34 - up * R[j] * .24, J[j] + d * l * .66 - up * R[j] * .24, R[j] * .80, R[j] * .78)                                      # pad
            if j < 2: add(i + 1, j, J[j + 1] - d * .22 + up * .09, J[j + 1] + d * .16 + up * .08, R[j + 1] * .95, R[j + 1] * .92)                                  # knuckle
    J, F_, R = B[4]; add(0, 0, J[0], J[1], 1.22, 1.0); d, up, lt = F_[0]; add(0, 0, J[0] + d * .7 - up * .45, J[0] + d * 2.9 - up * .42, 1.32, 1.08); add(0, 0, J[1] * .55 + J[0] * .45, B[0][0][0] + [-.3, -2.6, -.5], .72, .72)
    add(0, 0, J[0] + (B[0][0][0] - J[0]) * .3 + [-.6, .3, -.4], np.array([-.3, 4.6, -.7]), 1.1, 1.05); add(0, 0, (-1.7, 2.0, -.75), (-2.25, 5.4, -.85), 1.12, .98)       # heel of the hand
    for j in (1, 2): d, up, lt = F_[j]; add(5, j, J[j], J[j + 1], R[j], R[j + 1]); l = (3.3, 2.15)[j - 1]; add(5, j, J[j] + d * l * .35 - up * R[j] * .22, J[j] + d * l * .7 - up * R[j] * .2, R[j] * .84, R[j] * .84); add(5, j, J[j] - d * .2 + up * .14, J[j] + d * .2 + up * .12, R[j] * .95, R[j] * .93)
    add(0, 0, (.95, .9, -.05), (1.15, -q.get("arm", 4), -.1), 1.42, 1.42 + .053 * q.get("arm", 4)); add(0, 0, (-.95, .9, -.05), (-1.2, -q.get("arm", 4), -.1), 1.36, 1.36 + .054 * q.get("arm", 4)); add(0, 0, (-1.5, -.7, .62), (-1.5, -.5, .62), .72, .72)     # wrist and the little bone on it
    return np.array(L), B
@njit(cache=True, fastmath=True)
def cone(px, py, pz, c):
    ax, ay, az, bx, by, bz, r1, r2 = c[2], c[3], c[4], c[5], c[6], c[7], c[8], c[9]; bax, bay, baz = bx - ax, by - ay, bz - az; l2 = bax * bax + bay * bay + baz * baz + 1e-9; rr = r1 - r2; a2 = l2 - rr * rr; il = 1. / l2; x, y, z = px - ax, py - ay, pz - az; yy = x * bax + y * bay + z * baz; zz = yy - l2; qx, qy, qz = x * l2 - bax * yy, y * l2 - bay * yy, z * l2 - baz * yy; x2 = qx * qx + qy * qy + qz * qz; y2 = yy * yy * l2; z2 = zz * zz * l2; k = (1. if rr > 0 else (-1. if rr < 0 else 0.)) * rr * rr * x2
    if (1. if zz > 0 else -1.) * a2 * z2 > k: return math.sqrt(x2 + z2) * il - r2
    if (1. if yy > 0 else -1.) * a2 * y2 < k: return math.sqrt(x2 + y2) * il - r1
    return (math.sqrt(max(x2 * a2 * il, 0.)) + yy * rr) * il - r1
@njit(cache=True, fastmath=True)
def smin(a, b, k): h = max(k - abs(a - b), 0.) / k; return min(a, b) - h * h * k * .25
@njit(cache=True, fastmath=True)
def dist(px, py, pz, C, S):
    """Distance from the flesh, and to which finger it belongs. C = cones sorted hand, group, part; S = rows (hand, group, first, last, cx, cy, cz, r)."""
    best = 1e9; who = -1; palm = 1e9; h0 = -1
    for s in range(S.shape[0]):
        h, g, i0, i1 = int(S[s, 0]), int(S[s, 1]), int(S[s, 2]), int(S[s, 3])
        if g == 0:
            palm = 1e9
            for i in range(i0, i1): palm = smin(palm, cone(px, py, pz, C[i]), .85)
            if palm < best: best = palm; who = h * 6
        else:
            b = math.sqrt((px - S[s, 4]) ** 2 + (py - S[s, 5]) ** 2 + (pz - S[s, 6]) ** 2) - S[s, 7]
            if b > best + .4: continue
            pr = 1e9; f = 1e9; lo = 0. if g < 5 else 1.
            for i in range(i0, i1):
                d = cone(px, py, pz, C[i])
                if C[i, 1] == lo: pr = smin(pr, d, .30)
                f = smin(f, d, .30)
            d = min(f, smin(pr, palm, .75))
            if d < best:
                if f < palm + .05: who = h * 6 + g
                best = d
    return best, who
@njit(cache=True, fastmath=True)
def march(w, h, x0, y0, px, zt, zb, C, S, bx):
    B = 8; bh, bw = h // B + 1, w // B + 1; Z0 = np.full((bh, bw), zb - 1., np.float32); rad = px * B * .75
    for j in range(bh):
        y = y0 - (j * B + B * .5) * px
        for i in range(bw):
            x = x0 + (i * B + B * .5) * px
            if x < bx[0] - rad or x > bx[1] + rad or y < bx[2] - rad or y > bx[3] + rad: continue
            z = zt
            for _ in range(60):
                d = dist(x, y, z, C, S)[0] - rad
                if d < .02: break
                z -= d * .96
                if z < zb: break
            Z0[j, i] = z + .02
    Z = np.full((h, w), -99., np.float32); N = np.zeros((h, w, 3), np.float32); I = np.full((h, w), -1, np.int32); O = np.zeros((h, w), np.float32); e = .012
    for j in range(h):
        y = y0 - j * px; last = zt
        for i in range(w):
            x = x0 + i * px
            if x < bx[0] or x > bx[1] or y < bx[2] or y > bx[3]: continue
            z = Z0[j // B, i // B]
            if z < zb: continue
            for _ in range(70):
                d, k = dist(x, y, z, C, S)
                if d < .006: break
                z -= d * .96 + .001
                if z < zb: break
            if z < zb or d > .02: continue
            Z[j, i] = z; I[j, i] = k; a = dist(x + e, y - e, z - e, C, S)[0]; b = dist(x - e, y - e, z + e, C, S)[0]; c = dist(x - e, y + e, z - e, C, S)[0]; f = dist(x + e, y + e, z + e, C, S)[0]; nx, ny, nz = a - b - c + f, -a - b + c + f, -a + b - c + f; l = 1. / math.sqrt(nx * nx + ny * ny + nz * nz + 1e-12); nx *= l; ny *= l; nz *= l; N[j, i, 0] = nx; N[j, i, 1] = ny; N[j, i, 2] = nz; o = 0.
            for q in (.35, .8, 1.5): o += max(0., q - dist(x + nx * q, y + ny * q, z + nz * q, C, S)[0]) / q
            O[j, i] = o / 3.
    return Z, N, I, O
class Hand:
    """side R or L; d = where the fingers point, n = where the back of the hand looks, in the picture (x right, y up, z towards us); at = where the wrist is, in centimetres."""
    def __init__(s, q, d=(0, 1, 0), n=(0, 0, 1), side="R", at=(0, 0, 0), mat="flesh"):
        s.q, s.side, s.mat = q, side, mat; Y = unit(d); Z = np.asarray(n, float); Z = unit(Z - Y * np.dot(Z, Y)); X = np.cross(Y, Z) * (1 if side == "L" else -1); s.M = np.stack([X, Y, Z], 1); s.at = np.asarray(at, float); s.C, s.B = flesh_of(q)
    def w(s, p): return np.asarray(p, float) @ s.M.T + s.at
    def tip(s, i, back=0.): J, F_, R = s.B[i]; return s.w(J[-1] - F_[-1][1] * R[-1] * back)
    def joint(s, i, j): return s.w(s.B[i][0][j])
    def cones(s): C = s.C.copy(); C[:, 2:5] = s.w(C[:, 2:5]); C[:, 5:8] = s.w(C[:, 5:8]); return C
def grab(q, i, target, H=None, keep=0.):
    """Bend finger i of pose q until its pad touches target (in the frame of the hand)."""
    from scipy.optimize import least_squares
    t = np.asarray(target, float)
    def put(v):
        r = dict(q)
        if i < 4:
            for k, x in zip(("mcp", "pip", "ab"), v): l = list(r[k]); l[i] = x; r[k] = tuple(l)
            l = list(r["dip"]); l[i] = max(0, v[1] * .55); r["dip"] = tuple(l)
        else: r.update(ta=v[0], te=v[1], t1=v[2], t2=v[3])
        return r
    v0 = np.array([q["mcp"][i], q["pip"][i], q["ab"][i]] if i < 4 else [q["ta"], q["te"], q["t1"], q["t2"]], float); f = lambda v: np.r_[(lambda B: B[0][-1] - B[1][-1][1] * B[2][-1] * .9 - t)(bones(put(v))[i]), (v - v0) * .004]; lo, hi = ((-20, 0, -25), (95, 110, 25)) if i < 4 else ((-20, -15, -15, -20), (75, 85, 60, 80)); v0c = np.clip(v0, np.array(lo) + .1, np.array(hi) - .1); return put(least_squares(f, v0c, bounds=(lo, hi)).x)
def sorted_cones(h):
    c = h.cones(); c = c[np.lexsort((c[:, 1], c[:, 0]))]; S = []
    for g in range(6): i = np.where(c[:, 0] == g)[0]; P_ = np.vstack([c[i, 2:5], c[i, 5:8]]); m = (P_.max(0) + P_.min(0)) / 2; S.append((0, g, i[0], i[-1] + 1, *m, np.linalg.norm(P_ - m, axis=1).max() + c[i, 8:].max()))
    return c, np.array(S)
def gap(h, i, CS, js=(0, 1, 2)):
    """How much air is left between finger i of h and something else."""
    J, F_, R = h.B[i]; o = 1e9; js = js if i < 4 else [j + 1 for j in js if j < 2]
    for j in js:
        for u in (.25, .5, .75, 1.): p = h.w(J[j] + (J[j + 1] - J[j]) * u); o = min(o, dist(p[0], p[1], p[2], *CS)[0] - (R[j] + (R[j + 1] - R[j]) * u) * h.q["slim"])
    return o
def close(h, CS, lim=((88, 100, 55), (50, 65)), press=.12, only=range(5), start=None):
    """Each joint bends until it touches. That is all a grip is."""
    q = dict(h.q); mk = lambda q: Hand(q, h.M[:, 1], h.M[:, 2], h.side, h.at, h.mat)
    for i in only:
        for j, kn in enumerate(("mcp", "pip", "dip") if i < 4 else ("t1", "t2")):
            a = q[kn][i] if i < 4 else q[kn]; top = lim[0][j] if i < 4 else lim[1][j]
            while a < top:
                n = dict(q); n[kn] = tuple(a + 3 if m == i else v for m, v in enumerate(q[kn])) if i < 4 else a + 3
                if gap(mk(n), i, CS, tuple(range(j, 3 if i < 4 else 2))) < -press: break
                q, a = n, a + 3
    return mk(q)
LIGHT = unit((-.52, .60, .62))
CREASES = [[(3.3, 7.0), (1.6, 6.6), (.4, 5.4), (-.1, 3.6), (.2, 1.6)], [(3.2, 7.1), (1.0, 6.2), (-1.2, 5.6), (-2.9, 4.7)], [(-3.6, 6.5), (-1.8, 7.0), (0, 7.5), (1.3, 8.6)], [(-1.8, .8), (0, 1.0), (1.8, .8)]]
_MEMO = {}
def model(hands, k, lit=LIGHT, z_=1., see=None):
    """The hands as maps of tone, red, line, matte and depth, k pixels to the centimetre. Same pose, same maps: painted once."""
    key_ = (round(k, 3), z_, see, tuple(np.round(lit, 3)), tuple((h.side, h.mat, tuple(np.round(h.M, 4).ravel()), tuple(np.round(h.at, 3)), repr(sorted((a, np.round(b, 2).tolist()) for a, b in h.q.items()))) for h in hands))
    if key_ in _MEMO: return _MEMO[key_]
    ss = float(np.clip(42 / k, 1.3, 3)); px = 1 / (k * ss); C, S = [], []; n0 = 0
    for hi, h in enumerate(hands):
        c = h.cones(); o = np.lexsort((c[:, 1], c[:, 0])); c = c[o]; C.append(c)
        for g in range(6): i = np.where(c[:, 0] == g)[0]; P_ = np.vstack([c[i, 2:5], c[i, 5:8]]); m = (P_.max(0) + P_.min(0)) / 2; S.append((hi, g, n0 + i[0], n0 + i[-1] + 1, *m, np.linalg.norm(P_ - m, axis=1).max() + c[i, 8:].max()))
        n0 += len(c)
    C, S = np.vstack(C), np.array(S); lo, hi_ = np.minimum(C[:, 2:5], C[:, 5:8]).min(0) - 2, np.maximum(C[:, 2:5], C[:, 5:8]).max(0) + 2; lo[:2] = np.maximum(lo[:2], see[:2]) if see else lo[:2]; hi_[:2] = np.maximum(lo[:2] + .1, np.minimum(hi_[:2], see[2:])) if see else hi_[:2]; w, hh = int((hi_[0] - lo[0]) / px) + 4, int((hi_[1] - lo[1]) / px) + 4; x0, y0 = lo[0], hi_[1]
    Z, N, I, O = march(w, hh, x0, y0, px, hi_[2], lo[2], C, S, np.array([lo[0], hi_[0], lo[1], hi_[1]])); hit = I >= 0; X = x0 + np.arange(w) * px; Y = y0 - np.arange(hh) * px; P3 = np.stack([np.broadcast_to(X, Z.shape), np.broadcast_to(Y[:, None], Z.shape), Z], -1)
    lam = np.clip(N @ lit, 0, 1); rim = 1 - np.clip(N[..., 2], 0, 1); V = .20 + .70 * lam ** .9 - .30 * np.clip(O * 1.5 - .12, 0, 1) - .10 * rim ** 3; R = np.zeros_like(V); A_ = np.zeros_like(V); Hl = np.zeros_like(V); Nl = np.zeros_like(V); G_ = np.zeros_like(V)
    aa = lambda f, wd: np.clip(wd / 2 / (px * 1.0) + .5 - np.abs(f) / px, 0, 1)                                                                               # a line where f = 0, f in centimetres
    lw = 1.8 * z_ / k * float(np.clip(k / (15 * z_), .28, 1))                                                                                                                                                # a thin line, in centimetres
    for hi, h in enumerate(hands):
        gl = h.mat == "glove"; L_ = (P3 - h.at) @ h.M; z0 = hit & (I // 6 == hi)
        if gl: G_[z0] = 1
        for f in range(5):
            J, F_, Rr = h.B[f]; m = z0 & (I % 6 == f + 1)
            if not m.any(): continue
            q = L_[m]; js = (0, 1, 2) if f < 4 else (1, 2); al, sd, ds = [], [], []
            for j in js: d, up, lt = F_[j]; r = q - J[j]; ln = np.linalg.norm(J[j + 1] - J[j]); a = r @ d; al.append((a, ln)); sd.append(r @ lt); ds.append(r @ up)
            dj = [np.maximum(np.maximum(-a, a - ln), 0) for a, ln in al]; best = np.argmin(np.array(dj), 0); a_ = np.choose(best, [a for a, _ in al]); s_ = np.choose(best, sd); u_ = np.choose(best, ds); vv, rr, ll = np.zeros(len(q)), np.zeros(len(q)), np.zeros(len(q)); dors = u_ > .10
            a, ln = al[-1]; r_ = Rr[-1]; rr += .55 * np.exp(-((a - ln) / .55) ** 2)
            for jn in range(len(js) - 1):                                                                                                                       # joints: redder, wrinkled on the back, creased inside
                b, lb = al[jn]; e = b - lb; bend = (h.q["pip"][f], h.q["dip"][f])[jn] if f < 4 else h.q["t2"]; op = max(.25, 1 - max(bend, 0) / 55); rr += .42 * np.exp(-(e / .55) ** 2) * np.clip((u_ + .15) / .55, 0, 1)
                if gl:
                    for o_ in (-.34, .30): ll = np.maximum(ll, -.75 * aa(e - o_ + .10 * s_ * (1 if o_ > 0 else -1) + .25 * s_ ** 2, lw * 1.6) * (np.abs(s_) < Rr[js[jn] + 1] * .85))
                    continue
                for o_, st in ((-.30, .55), (-.10, .9), (.12, .8), (.33, .45)): ll = np.maximum(ll, st * op * .75 * aa(e - o_ * (1 + .3 * op) - np.sign(o_) * .16 * s_ ** 2, lw) * dors * np.clip(1.25 - np.abs(s_) / Rr[js[jn] + 1] * 1.1, 0, 1))
                ll = np.maximum(ll, .55 * aa(e + .05 - .06 * s_ ** 2, lw * 1.2) * (u_ < -.05))
            if not gl and f < 4: ll = np.maximum(ll, .5 * aa(al[0][0] - 1.55 - .05 * s_ ** 2, lw * 1.2) * (u_ < -.15) * (best == 0))
            if not gl:                                                                                                                                          # the nail
                nl = 1.05 if f < 4 else 1.25; nw = r_ * (.80 if f < 4 else .86); c0 = ln - .18; y_ = (a - c0) / (nl * .62); x_ = s_ / nw; last = (best == len(js) - 1) & (u_ > .05); fn = (np.abs(x_) ** 2.6 + np.abs(np.where(y_ < 0, y_ * .92, y_ * 1.02)) ** 2.6) ** (1 / 2.6) - 1; ff = fn * min(nw, nl * .62); inn = np.clip(.5 - ff / px, 0, 1) * last; tmp = np.zeros_like(V); tmp[m] = inn; Nl = np.maximum(Nl, tmp); ll = np.maximum(ll, .8 * aa(ff, lw * 1.1) * last); vv += .10 * inn + .20 * inn * np.exp(-((x_ + .25) / .16) ** 2); vv -= .13 * np.exp(-(np.clip(ff, 0, 9) / .12) ** 2) * last * (ff > 0)
            tmp = np.zeros_like(V); tmp[m] = vv; V += tmp; tmp = np.zeros_like(V); tmp[m] = rr; R += tmp; tmp = np.zeros_like(V); tmp[m] = np.maximum(ll, 0); A_ = np.maximum(A_, tmp); tmp = np.zeros_like(V); tmp[m] = np.maximum(-ll, 0); Hl = np.maximum(Hl, tmp)
        m = z0 & (I % 6 == 0) | z0 & (I % 6 > 0) & (L_[..., 1] < 9.5)
        if m.any():
            q = L_[m]; Nn = N[m] @ h.M; vol = Nn[:, 2] < -.15; ll = np.zeros(len(q)); vv = np.zeros(len(q)); rr = np.zeros(len(q))
            if vol.any() and not gl:
                for ci, c in enumerate(CREASES): c = spline(np.array(c, float), 60); d = np.min(np.stack([np.hypot(q[:, 0] - a, q[:, 1] - b) for a, b in c]), 0); uu = np.argmin(np.stack([np.hypot(q[:, 0] - a, q[:, 1] - b) for a, b in c]), 0) / 59.; tp = np.clip(np.minimum(uu, 1 - uu) * 6, 0, 1); on = vol & (I[m] % 6 == 0); Df = np.full(V.shape, 3., np.float32); Df[m] = d; gy, gx = np.gradient(cv2.GaussianBlur(Df, (0, 0), 1.)); g_ = np.clip(np.hypot(gx, gy)[m], px * .6, px * 5); ll = np.maximum(ll, (.62, .55, .55, .4)[ci] * np.clip(lw * .75 / px + .5 - d / g_, 0, 1) * on * tp); vv -= .10 * np.exp(-(d / .30) ** 2) * on * tp
                rr += .30 * np.exp(-(((q[:, 0] - 2.6) / 1.4) ** 2 + ((q[:, 1] - 3.2) / 2.0) ** 2)) * vol + .26 * np.exp(-(((q[:, 0] + 2.6) / 1.0) ** 2 + ((q[:, 1] - 4) / 2.6) ** 2)) * vol
                for c in MCP: rr += .22 * np.exp(-(((q[:, 0] - c[0]) / .8) ** 2 + ((q[:, 1] - c[1] + .8) / .7) ** 2)) * vol
            if not gl:
                for c in MCP: e = q[:, 1] - c[1]; rr += .30 * np.exp(-(((q[:, 0] - c[0]) / .7) ** 2 + (e / .7) ** 2)) * ~vol
            for M_, v in ((V, vv), (R, rr)): tmp = np.zeros_like(V); tmp[m] = v; M_ += tmp
            tmp = np.zeros_like(V); tmp[m] = ll; A_ = np.maximum(A_, tmp)
    # contour: wherever something nearer stops
    Zf = np.where(hit, Z, -30.); near_ = np.zeros(Z.shape, bool); jump = .16
    for ax, sh in ((0, 1), (0, -1), (1, 1), (1, -1)):
        q = np.roll(Zf, sh, ax); ii = np.roll(I, sh, ax); nn = np.roll(N, sh, ax); near_ |= hit & (Zf - q > np.maximum(jump, 2.2 * px * np.abs(rim) / np.maximum(1 - rim, .12) * 1.4)) | hit & (ii != I) & (ii >= 0) & ((N * nn).sum(-1) < .72)
    dd = cv2.distanceTransform((~near_).astype(np.uint8), cv2.DIST_L2, 5) * px; th = lw * (1.15 + .9 * np.clip(.62 - G(np.where(hit, lam, .5).astype(np.float32), 3 * ss), 0, 1)); C_ = np.clip(th / px - dd / px + .5, 0, 1) * (hit | (dd < th)); C_ = cv2.GaussianBlur(C_.astype(np.float32), (0, 0), .55 * ss)
    mk = np.where(hit, 1., 0.).astype(np.float32); f3 = lambda a: a.astype(np.float32); st = np.dstack([f3(V), f3(R), f3(A_), f3(Hl), f3(C_), mk, f3(Nl), f3(G_)]); Zs = cv2.dilate(f3(Zf), np.ones((3, 3))); fg = ((I % 6 >= 1) & (I % 6 <= 4)).astype(np.uint8); fg = cv2.dilate(fg, np.ones((3, 3))) * (1 - ((I % 6 == 5) & hit).astype(np.uint8)); Zs = Zs + 1j * fg
    if ss > 1: sz = (int(round(w / ss)), int(round(hh / ss))); st = np.dstack([cv2.resize(st[..., a:a + 4], sz, interpolation=cv2.INTER_AREA) for a in (0, 4)]); Zs = cv2.resize(Zs.real.astype(np.float32), sz, interpolation=cv2.INTER_NEAREST) + 1j * cv2.resize(Zs.imag.astype(np.float32), sz, interpolation=cv2.INTER_NEAREST); mm = np.maximum(st[..., 5:6], 1e-3); st[..., :4] = st[..., :4] / mm; st[..., 6:] = st[..., 6:] / mm
    out = (st, Zs, x0, y0)
    if sum(m[0].nbytes for m in _MEMO.values()) > 3e8: _MEMO.clear()
    _MEMO[key_] = out; return out
def hand(T, hands, k, c, o=(0, 0, 0), front=None, lit=None, tex=None, tone=0., clip=None, contour=1., thumb=False):
    """Paint hands, k panel units to the centimetre, so that the point o (centimetres) falls on c. front = z: only what is nearer than z (what closes over the thing that is held)."""
    if not isinstance(hands, (list, tuple)): hands = [hands]
    v = T.view; kk = k * v[0] * T.z; cx = ((c[0] - W / 2) * v[0] + W / 2 + v[1]) * T.z - T.x0; cy = ((c[1] - H / 2) * v[0] + H / 2 + v[2]) * T.z - T.y0; q = 2.; see = (math.floor((o[0] - cx / kk) / q) * q - q, math.floor((o[1] + (cy - T.h) / kk) / q) * q - q, math.ceil((o[0] + (T.w - cx) / kk) / q) * q + q, math.ceil((o[1] + cy / kk) / q) * q + q)
    if min(h.cones()[:, 2].min() for h in hands) > see[2]: return
    st, Zs, x0, y0 = model(hands, kk, LIGHT if lit is None else unit(lit), T.z * v[0], see); tx, ty = cx + (x0 - o[0]) * kk, cy + (o[1] - y0) * kk; M = np.array([[1, 0, tx], [0, 1, ty]], float)
    if front is not None: fm = G(((Zs.real > front) & ((Zs.imag < .5) | (not thumb))).astype(np.float32), .6)
    wa = lambda a: cv2.warpAffine(a, M, (T.w, T.h), flags=cv2.INTER_LINEAR)
    a, b = wa(st[..., :4]), wa(st[..., 4:]); m, cl = b[..., 1], b[..., 0]; f = 1. if front is None else wa(fm)
    if clip is not None: f = f * clip
    m, cl = m * f, cl * f; tx_ = tex or getattr(T, "_tx", None) or Tex(T); T._tx = tx_; V, R = a[..., 0] + tone, np.clip(a[..., 1], 0, 1); g = b[..., 3]; keep = T.im.copy()
    if g.max() > .5: Vg = np.clip(.10 + (V - .22) * .98, 0, 1) + .30 * np.clip((V - .70) / .2, 0, 1) ** 2 + .16 * a[..., 3]; T.paint(Vg, GLOVE, m * (g > .5), .012)
    if (m * (g <= .5)).max() > .01:
        mf = m * (g <= .5); flesh(T, V, mf, R, tx_); n = b[..., 2]
        if n.max() > .01: T.paint(np.clip(V + .06, 0, .96), [(0., "5a2e18"), (.4, "a9703f"), (.7, "e0ae7c"), (1., "fbe6c4")], n * mf * .8, .008)
    ln = np.clip(a[..., 2] * m, 0, 1) * .8; T.im[:] = T.im * (1 - ln[..., None]) + BROWN * ln[..., None]; cc = np.clip(cl * contour, 0, 1) * .94; col = np.where((g > .5)[..., None], hexc("050506"), BROWN * .8); T.im[:] = T.im * (1 - cc[..., None]) + col * cc[..., None]
