"""What the hands of this film do: they ask, they pay, they hold, they greet."""
from mani import *
from mano import *
FLAT = pose(mcp=(4, 6, 8, 12), pip=(8, 10, 12, 14), dip=(4, 5, 6, 6), ab=(3, 0, -2, -5), ta=50, te=18, tr=62, t1=4, t2=2, cup=.1)
ASK = pose(mcp=(8, 12, 16, 22), pip=(14, 18, 22, 26), dip=(8, 8, 10, 12), ab=(3, 0, -2, -4), ta=52, te=30, tr=58, t1=6, t2=6, cup=.45)
FIST = pose(mcp=(78, 82, 84, 86), pip=(92, 94, 94, 90), dip=(48, 50, 50, 50), ab=(1, 0, -1, -2), ta=22, te=48, tr=62, t1=42, t2=44, cup=.6)
POINT = pose(mcp=(4, 72, 78, 82), pip=(6, 92, 94, 90), dip=(3, 50, 50, 50), ab=(2, 0, -1, -2), ta=24, te=50, tr=62, t1=36, t2=38, cup=.6)
def tips(q, at, n=2, loose=0.):
    """Thumb below, n fingers above, something thin between them at the point `at`; the other fingers follow."""
    key_ = (repr(q), tuple(np.round(at, 3)), n, loose)
    if key_ in _TIPS: return _TIPS[key_]
    q = grab(q, 4, np.array(at) + [0, 0, -.07 - loose])
    for i in range(n): q = grab(q, i, np.array(at) + [(.45, -.95, -2.2)[i] * (1 if n > 1 else 0), (.0, .25, .1)[i], .07 + loose])
    _TIPS[key_] = q; return q
_TIPS = {}
PINCH = tips(pose(mcp=(46, 52, 56, 60), pip=(44, 46, 50, 50), dip=(20, 22, 24, 24), ab=(1, 0, -2, -5), ta=36, te=46, tr=58, t1=16, t2=18, cup=.4), (2.0, 12.4, -4.6), 2)                    # flat things: banknotes, photographs, a pair of glasses
CIG = pose(mcp=(24, 30, 44, 50), pip=(18, 22, 42, 46), dip=(8, 10, 22, 24), ab=(5, -1, -3, -6), ta=34, te=40, tr=56, t1=16, t2=18, cup=.35)
CLASP = pose(mcp=(34, 38, 42, 46), pip=(34, 38, 42, 44), dip=(16, 18, 20, 20), ab=(-1, 0, 1, 3), ta=46, te=44, tr=60, t1=10, t2=16, cup=.5)
OVER = pose(mcp=(30, 34, 38, 42), pip=(46, 50, 52, 52), dip=(24, 26, 28, 28), ab=(-2, 0, 2, 5), ta=30, te=40, tr=58, t1=20, t2=22, cup=.4)
HANG = pose(mcp=(20, 26, 32, 38), pip=(34, 38, 40, 40), dip=(16, 18, 18, 18), ab=(-2, 0, 2, 5), ta=28, te=34, tr=54, t1=14, t2=16, cup=.3)
SOFT = pose(mcp=(14, 18, 24, 32), pip=(18, 22, 26, 30), dip=(8, 10, 12, 14), ab=(1, 0, 0, 0), ta=36, te=26, tr=54, t1=8, t2=10, cup=.2)
def PAD(q=PINCH): B = bones(q); return (B[0][0][-1] - B[0][1][-1][1] * B[0][2][-1] * .9 + B[4][0][-1] - B[4][1][-1][1] * B[4][2][-1] * .9) / 2                                                 # where the thing is, in the frame of the hand
def pinching(T, k, c, d, n, side="R", mat="glove", q=PINCH, thing=None, wrist=None, lit=None):
    """The hand holds the thing at c. thing() is painted between the fingers behind it and those in front."""
    h = Hand(q, d, n, side, mat=mat); o = h.w(PAD(q)); hand(T, h, k, c, o, None, lit)
    if thing: thing(); hand(T, h, k, c, o, o[2] + .05, lit)
    return lambda p: (c[0] + (h.w(p)[0] - o[0]) * k, c[1] - (h.w(p)[1] - o[1]) * k)
GRIP = {}
def grip(mats=("flesh", "flesh"), sl=(1., 1.), tilt=.42, web=(1.9, 5.9)):
    """Two right hands, web against web, palm against palm; the fingers close until they touch the other's hand."""
    key_ = (mats, sl, tilt, web)
    if key_ in GRIP: return GRIP[key_]
    op = pose(mcp=(2, 2, 2, 2), pip=(4, 4, 4, 4), dip=(2, 2, 2, 2), ab=(0, 0, 0, -1), ta=40, te=62, tr=72, t1=-8, t2=0, cup=.35)
    a = Hand(dict(op, slim=sl[0]), (1, -tilt, 0), (0, .10, 1), "R", mat=mats[0]); b = Hand(dict(op, slim=sl[1]), (-1, -tilt, 0), (0, .10, -1), "R", mat=mats[1]); wa, wb = a.w((*web, 0)), b.w((*web, 0)); a.at = -wa; b.at = -wb; z = 4.5; pa = [a.w(p) for p in ((0, 3, -1.6), (0, 6, -1.4), (1.8, 4, -2.0), (-1.8, 4, -1.7), (-2, 7, -1.2), (1.6, 7.8, -1.2))]
    palm = lambda h: (lambda c, s: (c, s[:1]))(*sorted_cones(h))
    while z > .5:
        b.at = -wb + np.array([0, 0, -z]); CS = palm(b)
        if min(dist(*p, *CS)[0] for p in pa) < -.10: break
        z -= .05
    b1 = close(b, palm(a)); a1 = close(a, sorted_cones(b1)); GRIP[key_] = (a1, b1, wa * 0); return GRIP[key_]
def shake(T, k, c, mats=("flesh", "flesh"), g=1., sl=(1., 1.), dy=0., apart=11., tone=0.):
    """g: 0 = the hands are still travelling, 1 = held. Returns where each wrist is."""
    a, b, _ = grip(mats, sl); O_ = dict(FLAT, ta=52, te=34, tr=66); u = 1 - g
    if u > .001: a, b = (Hand(mix(h.q, dict(O_, slim=h.q["slim"]), min(1, u * 1.6)), h.M[:, 1] + [0, .30 * u, 0], h.M[:, 2], "R", h.at + np.array([sg * (apart[sg > 0] if isinstance(apart, tuple) else apart) * u, -.6 * u, 0]), h.mat) for h, sg in ((a, -1), (b, 1)))
    hand(T, [a, b], k, (c[0], c[1] + dy), tone=tone); f = lambda h: (lambda p: (c[0] + h.w(p)[0] * k, c[1] + dy - h.w(p)[1] * k)); return f(a), f(b)
HOLD = tips(pose(mcp=(40, 44, 50, 54), pip=(30, 34, 40, 44), dip=(12, 14, 20, 20), ab=(1, 0, -2, -5), ta=36, te=44, tr=58, t1=10, t2=10, cup=.4), (1.6, 13.2, -3.9), 3)
THUMB = pose(mcp=(10, 12, 14, 18), pip=(14, 16, 18, 20), dip=(6, 8, 8, 8), ab=(0, 0, 0, 1), ta=26, te=46, tr=84, t1=-12, t2=-14, cup=.3)
def holding(T, k, c, d, side, mat, q=THUMB, lit=None):
    """As one holds a photograph: the fingers behind, the thumb on it. c = where the thumb presses. Paints the hand; returns what paints the thumb again, over the thing."""
    h = Hand(q, d, (0, .05, -1), side, mat=mat); o = h.tip(4); hand(T, h, k, c, o, None, lit); return lambda: hand(T, h, k, c, o, h.w((0, 0, -2.75))[2], lit, thumb=True)
def cuffed(T, f, k, elbow, rmp=BLACK, cuff=None, base=.46, bend=None, slim=1., seed=5, start=-1.6, wide=1.):
    """The sleeve, drawn after the hand, from the elbow (panel units) to the wrist."""
    w = np.array(f((0, start, 0))); e = np.array(elbow, float); g = T.get(); T.place(1.); m = (e + w) / 2 if bend is None else np.array(bend, float); q = np.array(f((0, start - 3, 0))); sleeve(T, [tuple(e), tuple(m), tuple(q), tuple(w)], [5.4 * k * slim * wide, 4.8 * k * slim * wide, 3.9 * k * slim * wide, 3.5 * k * slim * wide], rmp, base, None, 5, seed, cuff=None if cuff is None else cuff * k, amp=.26); T.place(*g[:3], g[3])
def lay_hand(T, q, k, c, d, n, side="R", mat="flesh", o=(0, 0, 0), front=None, **kw):
    """One hand, the wrist (or the point o of the hand) at c."""
    h = Hand(q, d, n, side, mat=mat); w = h.w(o); hand(T, h, k, c, w, front, **kw); f = lambda p: (c[0] + (h.w(p)[0] - w[0]) * k, c[1] - (h.w(p)[1] - w[1]) * k); f.h = h; f.o = w; return f
def folded(T, k, c, mats=("flesh", "flesh"), slim=1., arm=4, up=0., press=0.):
    """One hand asleep on the other, in front of the body. Returns the two wrists."""
    a = Hand(dict(OVER, slim=slim, arm=arm, mcp=(20 + press, 24 + press, 28 + press, 32 + press), pip=(34, 36, 38, 40)), (.88, -.44 + up, .05), (-.12, .30, .94), "R", mat=mats[0]); b = Hand(dict(OVER, slim=slim, arm=arm, mcp=(40, 44, 48, 52), pip=(50, 54, 56, 56), ta=40), (-.94, -.24 + up, -.05), (.12, .30, .94), "L", mat=mats[1]); a.at = -a.w((0, 6.2, 0)) + np.array([0, 0, 2.5]); b.at = -b.w((0, 9.4, 0)); hand(T, [a, b], k, c); return tuple((lambda p, h=h: (c[0] + h.w(p)[0] * k, c[1] - h.w(p)[1] * k)) for h in (a, b))
def watch(T, f, k):
    """A steel watch on a leather strap, on the wrist."""
    g = T.get(); T.place(1.); th = np.linspace(-.15, math.pi + .15, 24); P_ = lambda y, e=1.: [tuple(f((-math.cos(a) * 2.75 * e, y, math.sin(a) * 1.75 * e))) for a in th]; b = P_(-1.5) + P_(-2.7)[::-1]; stuff(T, b, LEATHER, .52, [], None, [], spline_=False)
    for y in (-1.62, -2.58): T.line(P_(y), .06 * k, hexc("e2b27a"), .6, (.05, .05))
    o = f((0, -2.1, 1.9)); ex = np.array(f((1, -2.1, 1.9))) - o; ey = np.array(f((0, -1.1, 1.9))) - o; q = lambda R_, a: tuple(np.array(o) + ex * R_ * math.sin(a) + ey * R_ * math.cos(a)); ring = lambda R_: [q(R_, a) for a in np.linspace(0, 2 * math.pi, 25)[:-1]]; stuff(T, ring(1.55), GOLD, .6, [], None, [(ring(1.4)[20], (.5 * k, .5 * k), .3, 0)]); T.paint(.86, LINEN, T.mask(ring(1.18), soft=.5)); T.line(ring(1.18) + ring(1.18)[:1], .07 * k, EDGE, .8, (0, 0))
    for i in range(12): a = i * math.pi / 6; T.line([q(.92, a), q(1.08, a)], .08 * k, DARK, .9, (0, 0), 3)
    for R_, a, w in ((.62, 5.3, .13), (.95, 1.1, .09)): T.line([o, q(R_, a)], w * k, DARK, .95, (0, 0), 3)
    T.place(*g[:3], g[3])
def through(q=HOLD, dir2=(-.6, .8), side="R", front="thumb"):
    """Turn the hand so that the thing it pinches lies flat in the picture, with the thumb (or the fingers) nearest to us. dir2 = where the fingertips point."""
    B = bones(q); a = unit(B[0][0][-1] - B[4][0][-1]) * (1 if front == "thumb" else -1); e = PAD(q) - np.array([0, 1., 0]); e = unit(e - a * np.dot(e, a)); c = np.cross(a, e); F = np.stack([a, e, c], 1); za = np.array([0, 0, -1.]); ye = unit((dir2[0], dir2[1], 0)); xc = np.cross(za, ye) * (1 if side == "L" else -1); M = np.stack([za, ye, xc], 1) @ F.T; return tuple(M[:, 1]), tuple(M[:, 2])
def round_stick(d, x, side):
    """Fingers towards d, the stick in the fist towards x."""
    d = unit(d); x = np.asarray(x, float); x = unit(x - d * np.dot(x, d)); return tuple(d), tuple(np.cross(d, x) if side == "R" else np.cross(x, d))
