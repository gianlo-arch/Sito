"""«Le condoglianze», theme and variations for a town band, a harpsichord and strings. One tune, seven ways of lying with it:
a violin that weeps to order, a title, a burglary, a funeral march, the same violin when it is true, an embrace, a curtain.

Recorded instruments from VSCO 2 Community Edition and VCSL (both CC0), played by orchestra.py; no synthesiser is left in the score."""
import numpy as np, soundfile as sf
from functools import lru_cache
from config import *
from orchestra import Instrument, Drums, SR
from soundtrack import plate, tape, pan, filt
Q = 1.024 / .75 / 2                                                        # one step of the cortege
#            beat, length, pitch
THEME = [(0, 1, 69), (1, 1, 74), (2, 1.5, 77), (3.5, .5, 76), (4, 1, 79), (5, 1, 76), (6, 2, 73), (8, 1, 70), (9, 1, 74), (10, 1.5, 79), (11.5, .5, 77), (12, .5, 76), (12.5, .5, 77), (13, .5, 76), (13.5, .5, 73), (14, 2, 74)]
TENDER = [(0, 1, 72), (1, 1, 77), (2, 1.5, 81), (3.5, .5, 79), (4, 1, 82), (5, 1, 79), (6, 2, 74), (8, 1, 76), (9, 1, 79), (10, 1, 77), (11, .5, 76), (11.5, .5, 74), (12, 4, 74)]
CADENCE = [(0, 1, 69), (1, 1, 74), (2, 1.5, 77), (3.5, .5, 76), (4, .5, 76), (4.5, .5, 77), (5, .5, 76), (5.5, .5, 73), (6, 2, 74)]          # the tune in one breath
DM, A7, GM, F_, BB, C7 = (62, 65, 69), (61, 64, 67, 69), (62, 67, 70), (60, 65, 69), (62, 65, 70), (60, 64, 67, 70)
class Band:
    """A desk per instrument, a couple of rooms."""
    def __init__(s, seconds, seed=1974): s.T = seconds; s.N = {}; s.rng = np.random.default_rng(seed); s.D = Drums(); s.kit = np.zeros((int(seconds * SR), 2), np.float32); s.x = {}
    def add(s, room, inst, t, d, n, v, det=0., loose=.007): s.N.setdefault((room, inst), []).append((max(0, t + s.rng.normal(0, loose)), d, n + det, float(np.clip(v + s.rng.normal(0, .035), .05, .99))))
    def tune(s, room, inst, t0, q, notes, v=.6, tr=0, leg=.96, det=0., a=0, b=99, loose=.007, swell=0.):
        for u, d, n in notes:
            if a <= u < b: s.add(room, inst, t0 + (u - a) * q, min(d, b - u) * q * leg, n + tr, v + swell * (u - a) / 16, det, loose)
    def chord(s, room, inst, t, d, ns, v, tr=0, det=0., loose=.007): [s.add(room, inst, t, d, n + tr, v, det, loose) for n in ns]
    def hit(s, room, *a, **k): s.x.setdefault(room, np.zeros((int(s.T * SR) + SR * 6, 2), np.float32)); s.D.hit(s.x[room], *a, **k)
@lru_cache(maxsize=None)
def I(n): return Instrument(n)
PAN = {"violins": -.35, "violins_pizz": -.35, "violins_trem": -.35, "violins_spic": -.35, "violas": .15, "violas_pizz": .2, "celli": .38, "celli_pizz": .38, "violin": -.10, "bass": .05, "bass_arco": .3, "tuba": .22, "tuba_sus": .22, "trombone": .34, "trombone_stac": .34, "horn": -.22, "horn_stac": -.2, "trumpet": .12, "trumpet_stac": .12, "trumpet_mute": .30, "clarinet": -.18, "clarinet_stac": -.18, "bassoon": .28, "bassoon_stac": .28, "flute": -.08, "piccolo": -.25, "harpsichord": -.42, "organ": .1}
GAIN = {"violins": 1.0, "violas": .8, "celli": .95, "violin": 1.6, "bass": 1.25, "tuba": 1.15, "tuba_sus": 1.1, "trombone": .75, "trombone_stac": .8, "horn": .8, "horn_stac": .75, "trumpet": .85, "trumpet_stac": .85, "trumpet_mute": .55, "clarinet": .9, "clarinet_stac": .85, "bassoon": .85, "bassoon_stac": .9, "harpsichord": .62, "piccolo": .42, "flute": .7, "violins_pizz": .85, "violas_pizz": .7, "celli_pizz": .95, "organ": .5, "violins_trem": .7}

def oompah(B, room, t0, q, bars, chords, basses, v=.6, det=True, melody=True, drums=True):
    """Tuba on one and three, everybody else on two and four, one of them a little late."""
    for i in range(bars):
        c, (b1, b2) = chords[i % len(chords)], basses[i % len(basses)]; t = t0 + 4 * q * i; k = .12 if det else 0.
        B.add(room, "tuba", t, .62 * q, b1, v + .1, -k); B.add(room, "tuba", t + 2 * q, .62 * q, b2, v, -k)
        for u in (1, 3):
            for n in c[:3]: B.add(room, "horn_stac", t + u * q + .012, .34 * q, n - 12 if n > 64 else n, v - .12, k * .8, .012)
            B.add(room, "trombone_stac", t + u * q + .02, .30 * q, c[0] - 12 if c[0] > 60 else c[0], v - .12, k * 1.3, .012)
        if drums:
            B.hit(room, t, "bd", .74 * v + .2, 1.1); B.hit(room, t + 2 * q, "bd", .60 * v + .2, 1.1); B.hit(room, t + .006, "cy", .35 * v, .9, 0, .5)
            for u, g in ((1, .5), (1.5, .28), (1.75, .28), (2.5, .22), (3, .52), (3.5, .30), (3.75, .36)): B.hit(room, t + u * q + B.rng.normal(0, .006), "sn", g * v + .08, .30, 0 if g < .5 else 1, .55)
def curtain(B, t0, u, v=.95, tuba=True):
    """Title and end card. The tune, twice as fast, with everything that can be hit."""
    m = CADENCE
    for inst, tr, g in (("trumpet", 0, 0), ("clarinet", 0, -.1), ("violins", 0, 0), ("violins", 12, -.05), ("piccolo", 24, -.15), ("harpsichord", 0, 0), ("harpsichord", -12, 0), ("horn", -12, -.05), ("celli", -24, -.1)): B.tune("hall", inst, t0, u, m, v + g, tr, .80 if inst != "harpsichord" else .95, loose=.004)
    for b, n, c in ((0, 38, DM), (2, 33, DM), (4, 33, A7), (5, 37, A7), (6, 38, DM)):
        B.add("hall", "tuba", t0 + b * u, .7 * u, n, v); B.add("hall", "bass", t0 + b * u, .9 * u, n, v); B.chord("hall", "trombone_stac", t0 + b * u + .5 * u * (b != 6), .4 * u, [x - 12 for x in c[:3]], v - .1); B.hit("hall", t0 + b * u, "bd", v, 1.2)
        if b != 6: B.chord("hall", "horn_stac", t0 + (b + 1) * u, .35 * u, c[:3], v - .15)
    for k, g in ((1, .8), (1.5, .4), (1.75, .5), (3, .85), (3.5, .5), (4.5, .5), (5, .7), (5.25, .6), (5.5, .75), (5.75, .85), (6, 1.)): B.hit("hall", t0 + k * u, "sn", g * v, .28, None, .7)
    B.hit("hall", t0, "cy", .8 * v, 1.0, 0, .8); t = t0 + 6 * u; B.hit("hall", t, "cy", v, 1.9, None, 1.1); B.chord("hall", "violins", t, 1.2 * u, (74, 77, 81), v); B.chord("hall", "trombone", t, 1.0 * u, (50, 57, 62), v - .1)
    for i, n in enumerate((62, 65, 69, 74, 77, 81)): B.add("hall", "harpsichord", t + .012 * i, 1.6 * u, n, v, 0, .001)
def gliss(name, t, d, n, semis, v, out, det=0., gain=1.):
    """A trombone that has lost interest."""
    x = I(name).play([(0, d + .4, n + det, v)], d + .6); k = np.arange(int((d + .1) * SR)) / SR; r = 2 ** (-semis * np.clip((k - .10) / d, 0, 1) ** 1.6 / 12); p = np.cumsum(r); p = p[p < len(x) - 2]; j = p.astype(int); f = (p - j)[:, None]; y = x[j] * (1 - f) + x[j + 1] * f; e = np.clip((len(y) - np.arange(len(y))) / (.12 * SR), 0, 1); y = y * e[:, None]; a = int(t * SR); out[a:a + len(y)] += y * gain

def compose(M, seconds=120.):
    """M: the marks of the cut, in seconds of film."""
    B = Band(seconds); q = Q
    # 1. She auditions. So does the orchestra: a solo violin, sobbing in tune, until somebody turns the grief off.
    t = .30; B.tune("near", "violin", t, .80, [(0, 1, 69), (1, 1, 74), (2, 2.4, 77)], .8, leg=1.04, loose=.0); B.chord("near", "celli", t, 3.4, (50, 57), .35); B.chord("near", "violas", t + .8, 2.6, (65,), .3); B.add("near", "bass_arco", t, 3.4, 38, .35)
    # 2. The price goes up
    for d, n in ((0, 50), (.30, 45)): B.add("near", "bassoon_stac", M["much"] + d, .16, n, .55); B.add("near", "celli_pizz", M["much"] + d, .4, n, .6)
    for i, tt in enumerate(M["notes"]): B.add("near", "harpsichord", tt, .5, (62, 65, 69)[i], .6, 0, .001); B.add("near", "violins_pizz", tt, .4, (74, 77, 81)[i], .5, 0, .001)
    for i in range(5): B.hit("hall", M["title"] - .46 + .092 * i, "sn", .28 + .13 * i, .2, None, .7)
    curtain(B, M["title"], q / 2)
    # 3. The plan. Four people in soft shoes.
    t0, bar = M["bag"], 4 * q; low = [(38, 45), (37, 45), (34, 41), (33, 37)]; ch = [DM, A7, GM, A7]; nb = 3
    def plan(t, i, full=True, v=.5):
        a, b = low[i % 4]; c = ch[i % 4]
        for u, n in ((0, a), (1.5, b), (2, a), (3, b), (3.5, a + 1 if i % 4 < 3 else a + 5)): B.add("near", "bass", t + u * q, .7 * q, n, v + .12 * (u == 0))
        for u, k in ((.5, 0), (1, 1), (2.5, 2), (3, 1)): B.add("near", "harpsichord", t + u * q, .4 * q, c[k] + 12, v - .02)
        for u in (1, 3): B.chord("near", "violas_pizz", t + u * q, .3, c[:3], v - .14)
        for u, g in ((.5, .3), (1, .55), (1.5, .3), (2.5, .3), (3, .6), (3.25, .25), (3.5, .35)): B.hit("near", t + u * q, "click", g, .10, int(u * 4) % 4, .28)
    for i in range(nb): plan(t0 + i * bar, i)
    B.tune("near", "clarinet_stac", t0 + bar * 1 + 2 * q, q, [(0, .5, 57), (.5, .5, 62), (1, .8, 65), (1.75, .25, 64)], .42, leg=.7); B.tune("near", "bassoon_stac", t0 + bar * 2 + 2 * q, q, [(0, .5, 45), (.5, .5, 50), (1, .8, 53), (1.75, .25, 52)], .45, leg=.7)
    # 4. The funeral as she imagines it: the Società Filarmonica, 1891
    X = M["march"]; bs = [(38, 33), (37, 33), (34, 38), (33, 38)]
    def parade(t, n, v, a=0, room="square", last=99):
        oompah(B, room, t, q, n, ch[a // 4:] + ch[:a // 4], bs[a // 4:] + bs[:a // 4], v)
        for inst, tr, g, det in (("clarinet", 0, .0, .10), ("trumpet", 0, -.02, -.06), ("clarinet", -12, -.15, -.10)): B.tune(room, inst, t, q, THEME, v + g, tr, .92, det, a, min(a + 4 * n, last), .013)
        B.tune(room, "trombone", t, q, [(0, 3, 57), (3, 1, 58), (4, 3, 57), (7, 1, 55), (8, 3, 58), (11, 1, 57), (12, 2, 55), (14, 2, 57)], v - .10, 0, .95, .14, a, min(a + 4 * n, last), .013)
    parade(X, 3, .62)
    #    and back in the car the same bars go on in soft shoes, until the question
    H = M["hold"]; i = 3
    while X + i * bar < H - .3:
        plan(X + i * bar, i, v=.44); i += 1
    for k in list(B.N): B.N[k] = [e for e in B.N[k] if not (k[0] == "near" and H - .02 < e[0] < M["arrive"] - .5)]
    B.add("near", "violins_trem", H + .05, 1.5, 81, .22); B.add("near", "violins_trem", H + .05, 1.5, 80, .16); B.add("near", "bass", M["never"], 1.2, 38, .6); B.add("near", "harpsichord", M["never"], .9, 50, .5)
    for u, g in ((-.75, .35), (-.5, .45), (-.25, .62)): B.hit("square", M["arrive"] + u * q, "sn", g, .25, None, .8)
    # 5. The funeral. Two bars, forte; then a voice.
    Y, V = M["arrive"], M["scream"]; parade(Y, 1, .92); B.tune("square", "piccolo", Y, q, THEME, .5, 12, .85, .12, 0, 4)
    B.hit("square", V, "bd", .5, .5); B.add("square", "tuba", V, .3, 37, .8, -.12); B.add("square", "clarinet", V + .02, .30, 79, .7, .1); B.add("square", "clarinet_stac", V + .36, .10, 90, .6, .4); B.add("square", "horn_stac", V + .10, .2, 61, .5, .2); B.add("square", "trumpet_stac", V + .52, .12, 76, .5, -.3); B.add("square", "tuba", V + .98, .22, 37, .55, -.2); B.add("square", "tuba", V + 1.42, .30, 31, .40, -.35)
    # 6. The same tune, and this time the violin means it
    t, k = M["man"], .98; n6 = [(0, 1, 69), (1, 1, 74), (2, 1.5, 77), (3.5, .5, 76), (4, 1, 79), (5, 1, 76), (6, 3.0, 73)]; B.tune("hall", "violin", t, k, n6, .62, -0, 1.05, loose=.01); end = M["wall"] + .25
    for u, d, c, lo in ((0, 4, (57, 65), 50), (4, 4.4, (57, 64), 49)): dd = min(d * k * 1.04, end - (t + u * k)); B.chord("hall", "violas", t + u * k, dd, c, .38); B.add("hall", "celli", t + u * k, dd, lo, .42); B.add("hall", "bass_arco", t + u * k, dd, lo - 12, .34)
    B.tune("hall", "celli", t, k, [(2, 2, 57), (4, 2, 61), (6, 2, 64)], .34)
    # 7. He laughs, in time with a bassoon. Then the bassoon is left alone.
    t = M["laugh"]
    for j, (d, n) in enumerate(((0, 57), (.24, 62), (.48, 65), (.84, 64), (1.08, 57), (1.32, 62), (1.56, 65))): B.add("hall", "bassoon_stac", t + d, .14, n - 12, .55); B.add("hall", "celli_pizz", t + d, .3, n - 12, .5); B.add("hall", "violins_pizz", t + d, .3, n + 12, .34)
    # 8. The embrace: F major, horns, everybody. The band puts its instruments back to its mouth.
    c, e = M["cry"], M["place"]; q8 = (M["job"] - .25 - e) / 15.2
    B.chord("hall", "violas", c, e - c + .1, (62, 65), .26); B.add("hall", "celli", c + .2, e - c - .1, 46, .32); B.chord("hall", "violins", c + 1.0, e - c - .9, (70,), .22); B.add("hall", "bass_arco", c + .2, e - c - .1, 34, .28)
    B.tune("hall", "violins", e, q8, TENDER, .80, 0, 1.03, swell=.15); B.tune("hall", "violin", e, q8, TENDER, .55, 0, 1.03, swell=.15); B.tune("hall", "violins", e + 4 * q8, q8, TENDER, .50, 12, 1.03, a=4, swell=.2); B.tune("hall", "celli", e, q8, TENDER, .5, -12, 1.03); B.tune("hall", "clarinet", e + 4 * q8, q8, TENDER, .5, 0, 1., a=4); B.tune("hall", "flute", e + 8 * q8, q8, TENDER, .45, 12, 1., a=8)
    B.tune("hall", "horn", e, q8, [(1, 3, 57), (4, 2, 58), (6, 2, 57), (8, 2, 55), (10, 2, 55), (12, 4, 57)], .5, 0, 1.)
    for u, d, b, cc in ((0, 4, 41, F_), (4, 2, 43, GM), (6, 2, 42, (60, 62, 66)), (8, 2, 43, (58, 62, 64)), (10, 2, 45, A7), (12, 3.2, 38, (62, 66, 69))):
        B.add("hall", "celli", e + u * q8, d * q8 * 1.03, b, .5); B.add("hall", "bass", e + u * q8, 1.4, b, .55); B.chord("hall", "violas", e + u * q8, d * q8 * 1.03, cc[:3], .30)
        for j in range(int(d * 2)):
            cc_ = (cc[0], cc[1], cc[2], cc[1]); B.add("hall", "harpsichord", e + (u + j / 2) * q8, .5 * q8, cc_[j % 4] + 12, .32)
        if u >= 4: B.add("hall", "tuba_sus", e + u * q8, min(d, 2) * q8 * .8, b - 12 if b > 42 else b, .45); B.hit("hall", e + u * q8, "bd", .34 + .02 * u, 1.3)
        if u >= 8: B.hit("hall", e + (u + 1) * q8, "sn", .22, .25, 0, .6)
    # 9. Far away, on the other side of the square, they have started playing again. They stop before she says it
    parade(M["job"] + .80, 2, .55, 0, "far", last=5)
    # 10. Black
    curtain(B, M["black"], .262, .98); B.add("hall", "tuba", M["black"] + 8.15 * .262, .22, 38, .75, -.1)
    return B
def make(M, path, seconds=120.):
    B = compose(M, seconds); n = int(seconds * SR); R = {}
    for (room, inst), notes in B.N.items(): x = I(inst).play(notes, seconds); R.setdefault(room, np.zeros((n, 2))); R[room] += pan(x, PAN.get(inst, 0)) * GAIN.get(inst, .8)
    for room, x in B.x.items(): R.setdefault(room, np.zeros((n, 2))); R[room] += x[:n]
    sq = np.zeros((n, 2)); gliss("trombone", M["scream"] + .02, .95, 57, 7, .7, sq, .14, .7); R["square"] += pan(sq, .34)
    cut = lambda x, t, r=.03: x * np.clip((t - np.arange(n) / SR) / r, 0, 1)[:, None]
    near = R["near"]; a = int(M["off"] * SR); k = int(.012 * SR); near[a:a + k] *= np.linspace(1, 0, k)[:, None]; near[a + k:int((M["off"] + 3.4) * SR)] = 0                      # grief, off
    st = {"near": near + plate(near * .20, 1.1), "hall": R["hall"] + plate(R["hall"] * .42, 1.9)}
    s = filt(filt(R["square"], "high", 70), "low", 7800); slap = np.vstack([np.zeros((int(.105 * SR), 2)), s])[:n] * .20 + np.vstack([np.zeros((int(.19 * SR), 2)), s[:, ::-1]])[:n] * .11; st["square"] = s + filt(slap, "low", 3400) + plate(s * .16, 1.3, .03, 7, 3600)
    f = filt(filt(R["far"], "high", 190), "low", 2300); f = cut(f, M["job"] + .80 + 5 * Q, .04).mean(1, keepdims=True) * [[1.25, .55]]; f = f * .55 + plate(f * .75, 2.4, .05, 9, 2400); st["far"] = cut(f, M["black"] - .02, .02)
    for name in ("near", "square"): st[name] = cut(st[name], M["black"] - .02, .5) if name == "near" else st[name]
    lv = dict(near=.95, hall=.82, square=1.0, far=.36); out = sum(st[k] * lv[k] for k in st); out = filt(out, "high", 34); out = tape(out, 1.25, .0005)[:n]; out *= .82 / np.abs(out).max(); sf.write(path, out, SR, "PCM_24"); return out, st
