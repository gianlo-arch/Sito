"""Original score, 150 bpm, E minor. The tune every child sings to tease (sol sol mi, la sol mi), first as an epic, then as itself, then alone."""
import sys; sys.path.insert(0, "/home/user/Sito/LE_CONDOGLIANZE"); import numpy as np, soundfile as sf
from pathlib import Path
src = (Path(__file__).resolve().parent.parent / "TRENO/suona.py").read_text(); exec(src[src.index("import numpy"):src.index("ost(0,")].replace('import sys; sys.path', '#')); q = .4
CH.update(e=(40, 59, 64, 67), C=(36, 60, 64, 67), G=(43, 59, 62, 67), D=(38, 57, 62, 66), a=(33, 57, 60, 64), B=(35, 59, 63, 66), b=(35, 59, 62, 66))
TH[:] = [(0, 1.5, 79), (1.5, .5, 79), (2, 2, 76), (4, 1.5, 81), (5.5, .5, 79), (6, 2, 76), (8, 1.5, 83), (9.5, .5, 83), (10, 2, 79), (12, 1.5, 84), (13.5, .5, 83), (14, 2, 79), (16, 1.5, 88), (17.5, .5, 86), (18, 2, 83), (20, 1.5, 84), (21.5, .5, 83), (22, 2, 81), (24, 1.5, 79), (25.5, .5, 81), (26, 1, 78), (27, 1, 75), (28, 4, 76)]
V = ("violins", 0, 1.); V8 = ("violins", 12, .7); C_ = ("celli", -12, .95); HN = ("horn", -12, .9); TB = ("trombone", -24, .75); TP = ("trumpet", -12, .8); VS = ("violin", 0, 1.); CHANT = [(0, 1, 79), (1, 1, 79), (2, 2, 76), (4, 1, 81), (5, 1, 79), (6, 2, 76)]
def hits(b, *k): [D.hit(K, b * q, w, v, d, gain=g) for w, v, d, g in k]
def cresc(b0, ns, v0, v1, k="violins"): [add(k, (b0 + i) * q, q * 1.08, m, v0 + (v1 - v0) * i / len(ns)) for i, m in enumerate(ns)]
# the fight
ost(0, "eCG", .86, .95, .92); tune(0, 0, 9, .92, V, V8, C_, HN, TB, TP); hits(0, ("cy", .9, 3, .9), ("bd", .95, 2, 1.4)); hits(9, ("bd", .95, 3, 1.6), ("cy", .9, 3.5, .9)); hits(13, ("bd", .95, 3, 1.7))
# one: the floor; the game
[add("celli", 5.3, 3.0, m, .20) for m in (40, 47)]
for i, c in enumerate("CGCG"):                                               # beats 21..37, the yard: the tune is happy here
    b = 21 + i * 4; add("bass", b * q, .8, CH[c][0], .5)
    for j in (1, 2, 3): [add("violins_pizz" if j == 2 else "violas_pizz", (b + j) * q, .5, m, .38 + .05 * i) for m in CH[c][1:]]
for rep in (0, 1): [(add("flute", (21 + 8 * rep + u) * q, d * q * .92, m, .55), rep and add("violins", (29 + u) * q, d * q, m, .6), rep and add("violins", (29 + u) * q, d * q, m + 12, .5), rep and add("celli", (29 + u) * q, d * q, m - 24, .6)) for u, d, m in CHANT]
[add("horn", 33 * q, 1.7, m, .7) for m in (59, 62, 67)]
# four: the ring, autumn
ost(37, "eC", .62, .55, .55); [add("clarinet", (41 + u) * q, d * q, m - 12, .55) for u, d, m in CHANT[:4]]
# five: the bed. she sings it alone, and does not finish
[add("violin", 18.05 + u * .46, d * .46 * 1.02, m, .46) for u, d, m in ((0, 1, 79), (1, 1, 79), (2, 1.4, 76))]
[add("celli", 19.65, 1.7, m, .20) for m in (40, 52)]
# six: winter; seven: every sheet
ost(53, "ea", .40, .62, .35, True); cresc(53, (64, 67, 71, 67, 69, 72, 76, 79), .4, .75); [add("horn", (57 + i * 2) * q, .8, m, .7) for i, m in enumerate((57, 60))]
ost(61, "eCG", .92, .98, .95); tune(61, 0, 12, .96, V, V8, C_, HN, TB, TP); [hits(b, ("bd", .95, .5, 1.3), ("sn", .95, .25, .8)) for b in range(61, 73)]; [hits(b, ("cy", .85, 1.5, .7)) for b in (61, 65, 69)]
# eight, nine: get up
ost(73, "CaB", .90, .98, .95); tune(73, 16, 28, .97, V, V8, C_, HN, TB, TP); hits(73, ("cy", .85, 2, .8)); cresc(77, (72, 74, 76, 78, 79, 81, 83, 87), .7, .98, "trumpet"); hits(83, ("roll", .8, .8, 1.4), ("cy", .9, 2, .9))
# silence, and the tune from behind a sheet
[add("violins_pizz", 34.55 + u * .5, .5, m, .34) for u, d, m in ((0, 1, 79), (1, 1, 79), (2, 1, 76))]; [add("violins_pizz", 36.9 + u * .5, .5, m, .22) for u, d, m in ((0, 1, 81), (1, 1, 79))]
hits(95, ("bdm", .7, 2, 1.3)); hits(97.3, ("bd", .9, 3, 1.4))
# ten: found
for i, (c, d) in enumerate((("C", 1.7), ("G", 1.7), ("a", 1.2))): t = 39.6 + sum((1.7, 1.7, 1.2)[:i]); [(add("violins", t, d * 1.05, m + 12, .34 + .14 * i), add("violas", t, d * 1.05, m, .36 + .1 * i)) for m in CH[c][1:]]; add("bass_arco", t, d * 1.05, CH[c][0], .5); add("celli", t, d * 1.05, CH[c][0] + 12, .5 + .1 * i)
[(add("violin", 39.9 + u * .44, d * .46, m, .62), add("horn", 39.9 + u * .44, d * .46, m - 12, .4), u >= 4 and add("violins", 39.9 + u * .44, d * .46, m + 12, .62)) for u, d, m in ((0, 1, 79), (1, 1, 79), (2, 2, 76), (4, 1, 81), (5, 1, 79), (6, 1.4, 84), (7.4, 1.8, 83))]
[add("violins", 44.1, 1.9, m, .28) for m in (67, 71, 74)]; [add("celli", 44.1, 1.9, m, .3) for m in (43, 50)]
[add("violin", 46.2 + u * .52, d * .54, m, .40) for u, d, m in ((0, 1, 81), (1, 1, 79), (2, 3, 76))]; [add("celli", 47.2, 1.9, m, .18) for m in (40, 47)]
G = dict(violin=1.2, violins=1.0, violins_spic=.8, violins_trem=.45, violins_pizz=.8, violas=.55, violas_pizz=.6, celli=.85, celli_spic=.85, bass=.9, bass_arco=.55, horn=.8, trombone=.75, trumpet=.55, flute=.7, clarinet=.7); PN = dict(violins=-.35, violins_spic=-.3, violins_trem=-.35, violins_pizz=-.2, violas=.15, violas_pizz=.25, celli=.35, celli_spic=.35, horn=-.45, trombone=.45, trumpet=.2, bass=.1, bass_arco=.2, violin=-.05, flute=.1, clarinet=.15); M = np.zeros((N, 2)); LV = {}
for k, n in P.items(): y = np.asarray(Instrument(k).play(n, 50.), float)[:N]; y = y if y.ndim == 2 else np.repeat(y[:, None], 2, 1); y = y / (np.percentile(np.abs(y), 99.9) + 1e-9); M[:len(y)] += G[k] * .34 * y * [np.sqrt(1 - PN[k]), np.sqrt(1 + PN[k])]
E = np.zeros((N + 6 * SR, 2)); T = lambda d: np.arange(int(d * SR)) / SR
def put(t, x, g, p=0.): i = int(t * SR); x = x[:len(E) - i]; E[i:i + len(x)] += g * x[:, None] * [1 - p, 1 + p]
def thud(d=.5, h=54): t = T(d); return np.sin(2 * np.pi * (h * t + 2.4 * (1 - np.exp(-t * 30)))) * np.exp(-t * 9) + .5 * f(r.normal(0, 1, len(t)), 200, 1500) * np.exp(-t * 34)
def crowd(d, a=.3): t = T(d); n = f(r.normal(0, 1, len(t)), 300, 1500); m = 1 + .5 * f(r.normal(0, 1, len(t)), None, 5) / .01 * .004; return n * m * np.minimum(1, t / a) * np.minimum(1, (d - t) / a)
def rip(d=.36): t = T(d); return f(r.normal(0, 1, len(t)), 900, 7000) * np.exp(-((t - .12) / .09) ** 2)
def bell(h=880, d=3.): t = T(d); return sum(a * np.sin(2 * np.pi * h * p * t) * np.exp(-t * 1.8 * p ** .5) for p, a in ((1, 1), (2.01, .5), (2.75, .4), (5.4, .2)))
put(0, bell(), .10); put(0, crowd(5.6, .15), .20)
for a in (.35, .75, 1.15, 1.5, 2.9, 3.3): put(a, thud(), .5)
put(3.62, thud(1.2, 40), 1.1); put(4.95, thud(1.4, 36), 1.0)
for k, (a, d) in enumerate(((14.8, 1.6), (29.2, 4.8))): put(a, crowd(d, .4), (.16, .30)[k])
for k in range(12): put(24.4 + .4 * k, rip() if k % 2 == 0 else thud(), .35 if k % 2 == 0 else .6)
for a, h in ((5.4, 9), (34.1, 5)):
    for k in range(3 if h == 9 else 6): b = a + k * (.95 if h == 9 else .92 + .05 * k); put(b, thud(.35, 46), .42); put(b + .22, thud(.3, 42), .26)
bd = T(3.0)                                                                  # birds in the yard, twice: then and now
for a, d, g in ((8.4, 4.8, .035), (39.6, 4.4, .04)):
    for x in r.uniform(a, a + d - .4, 9): t = T(r.uniform(.07, .16)); put(x, np.sin(2 * np.pi * np.cumsum(r.uniform(2900, 4200) + 700 * np.sin(2 * np.pi * r.uniform(9, 18) * t)) / SR) * np.sin(np.pi * t / t[-1]), g, r.uniform(-.8, .8))
for a, d, g in ((19.6, 5., .05), (21.2, 3.2, .06), (46, 4., .02)): t = T(d); put(a, f(r.normal(0, 1, len(t)), 200, 800) * (.6 + .4 * np.sin(t * 1.7)) * np.minimum(1, t / .5) * np.minimum(1, (d - t) / .5), g)
X = M + .55 * K[:N].astype(float)
def gate(a, b, k=16.): i, j = int(a * SR), int(b * SR); X[i:j] *= np.exp(-np.arange(j - i) / SR * k)[:, None]
gate(34.0, 34.5); r2 = np.interp(np.arange(N) / SR, [0, 17.9, 18.0, 21.1, 21.2, 50], [1, 1, 1, 1, 1, 1]); n = int(2.6 * SR); ir = r.normal(0, 1, (n, 2)) * np.exp(-np.arange(n) / SR * 2.4)[:, None]; ir = f(ir, 180, 5200); ir /= np.sqrt((ir ** 2).sum(0)); Y = X + E[:N] + np.stack([fftconvolve(.27 * X[:, c] + .3 * E[:N, c], ir[:, c])[:N] for c in (0, 1)], 1); Y = f(Y, 32, 14500); Y[-int(.5 * SR):] *= np.linspace(1, 0, int(.5 * SR))[:, None]; Y = np.tanh(Y / np.percentile(np.abs(Y), 99.6) * .8) * .8; sf.write("suono.wav", Y, SR, subtype="PCM_24"); print("livelli", [(round(a, 1), round(20 * np.log10(np.sqrt((Y[int(a * SR):int((a + 1.6) * SR)] ** 2).mean()) + 1e-6))) for a in np.arange(0, 49, 1.6)])
