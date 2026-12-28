"""Original score, 150 bpm, D minor: the train is the orchestra's metronome. Recorded instruments (VSCO 2 CE, CC0); engine, whistle and steam by code."""
import sys; sys.path.insert(0, "/home/user/Sito/LE_CONDOGLIANZE"); import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve
from orchestra import Instrument, Drums, SR
r = np.random.default_rng(8); N = 50 * SR; q = .4; P = {}; D = Drums(); K = np.zeros((N + 6 * SR, 2), np.float32)
def f(x, lo=None, hi=None): return sosfilt(butter(2, [lo, hi] if lo and hi else (lo or hi), "band" if lo and hi else ("high" if lo else "low"), fs=SR, output="sos"), x, axis=0)
add = lambda k, t, d, m, v: P.setdefault(k, []).append((max(0, t + r.normal(0, .005)), d, m, float(np.clip(v + r.normal(0, .03), .05, .98))))
CH = dict(d=(38, 57, 62, 65), B=(34, 58, 62, 65), F=(41, 57, 60, 65), C=(36, 55, 60, 64), g=(43, 58, 62, 67), A=(33, 57, 61, 64), E=(39, 58, 63, 67), D=(38, 57, 62, 66))
TH = [(0, 1.5, 69), (1.5, .5, 74), (2, 2, 77), (4, 1.5, 82), (5.5, .5, 81), (6, 2, 77), (8, 1.5, 81), (9.5, .5, 79), (10, 2, 77), (12, 1.5, 79), (13.5, .5, 77), (14, 2, 76), (16, 1.5, 74), (17.5, .5, 77), (18, 2, 82), (20, 1.5, 81), (21.5, .5, 79), (22, 2, 77), (24, 1.5, 76), (25.5, .5, 77), (26, 1, 79), (27, 1, 73), (28, 4, 74)]; HARM = "dBFCgdAd"
def ost(b0, chords, v0, v1, drums=0., trem=False):                           # the wheels: long-short-short
    n = len(chords) * 4
    for k in range(n * 4):
        b = b0 + k / 4; t = b * q; c = CH[chords[k // 16]]; v = v0 + (v1 - v0) * k / (n * 4); s = k % 4
        if s != 1: add("celli_spic", t, .16, c[1 + (k // 4) % 3] - (12 if s else 0), v * (1.05 if s == 0 else .8)); add("violins_spic", t, .14, c[1 + (k // 2) % 3] + 12, v * (.9 if s == 0 else .65))
        if s == 0: add("bass", t, .35, c[0], v); (k // 4) % 2 == 0 and add("bass_arco", t, .7, c[0], v * .9)
        if drums:
            if k % 8 == 0: D.hit(K, t, "bd", min(.95, drums), 1.2, gain=1.1)
            if k % 8 == 6: D.hit(K, t, "bdm", drums * .8, .5, gain=.8)
            if s != 1: D.hit(K, t, "sn", drums * (.75 if s == 0 else .42), .16, gain=.42)
    for i, h in enumerate(chords): c = CH[h]; [add("violins_trem" if trem else "violas", (b0 + i * 4) * q, 1.62, m, (v0 + v1) * .42) for m in c[1:]]
def tune(b0, a, b, v, *w):
    for u, d, m in TH:
        if a <= u < b:
            for k, tr, g in w: add(k, (b0 + u - a) * q, d * q * 1.04, m + tr, v * g + .10 * np.sin(np.pi * ((u % 4) / 4)))
V = ("violins", 0, 1.); V8 = ("violins", 12, .8); C_ = ("celli", -12, .9); HN = ("horn", -12, .85); TB = ("trombone", -12, .7); TP = ("trumpet", 0, .75); VS = ("violin", 0, 1.)
ost(0, "d", .28, .42); ost(4, "dBFCgdAd", .42, .82, 0.); tune(4, 0, 8, .5, VS); tune(12, 8, 16, .55, VS, V, C_); tune(20, 16, 32, .76, V, V8, C_, HN)
for k in range(24, 36): D.hit(K, k * q, "bd" if k % 2 == 0 else "bdm", .6, 1., gain=1.)
ost(36, "dEgA", .5, .92, .62, True); [add("violins", (36 + i) * q, q * 1.05, m, .45 + .03 * i) for i, m in enumerate((74, 75, 74, 77, 75, 77, 79, 77, 79, 82, 81, 82, 85, 86, 88, 85))]; [add(k, (44 + i * 2) * q, .8, m, .6 + .06 * i) for k in ("trombone", "horn") for i, m in enumerate((46, 48, 49, 57))]
ost(52, "dBFCgd", .86, .92, .9); tune(52, 0, 24, .88, V, V8, C_, HN, TB, TP); D.hit(K, 52 * q, "cy", .8, 3., gain=.8); D.hit(K, 60 * q, "cy", .7, 2.5, gain=.6)
ost(76, "Ag", .5, .4, .0); tune(76, 24, 28, .5, V, C_)                         # they all go home
[add("violins_trem", 78 * q, 6 * q, m, .4) for m in (69, 76)]; [add("violins", (78 + i) * q, q * 1.1, m, .45 + .09 * i) for i, m in enumerate((69, 74, 76, 78, 81, 86))]; [add("celli", 80 * q, 4 * q, m, .7) for m in (50, 57)]; [add("horn", 82 * q, 2 * q, m, .85) for m in (62, 66, 69)]; D.hit(K, 82 * q - .02, "roll", .6, .85, gain=1.2)
S0 = 35.2; [add("violin", S0 + u * .82, d * .82 * 1.02, m, .5) for u, d, m in ((0, 1.5, 69), (1.5, .5, 74), (2, 1.4, 77), (3.4, .5, 76), (3.9, 1.8, 73))]; [add("celli", 37.6, 2.3, m, .26) for m in (45, 52)]
ost(100, "dBgA", .92, .98, .95); ost(116, "A", .98, .98, .98); tune(100, 0, 8, .95, V, V8, C_, HN, TB, TP); tune(108, 16, 20, .96, V, V8, C_, HN, TB, TP); tune(112, 24, 28, .97, V, V8, C_, HN, TB, TP); [add(k, 116 * q, 1.62, m, .97) for k, m in (("violins", 85), ("violins", 81), ("violins", 88), ("trumpet", 73), ("horn", 64), ("horn", 57), ("trombone", 45), ("celli", 57), ("tuba_sus", 33))]
for t in (40., 41.6, 43.2, 46.4): D.hit(K, t, "cy", .85, 3., gain=.8); D.hit(K, t, "bd", .95, 2., gain=1.4)
add("violin", 48.35, 1.6, 74, .32)
G = dict(violin=1.15, violins=1.0, violins_spic=.8, violins_trem=.45, violas=.55, celli=.85, celli_spic=.85, bass=.9, bass_arco=.55, horn=.8, trombone=.75, trumpet=.6, tuba_sus=.7); PN = dict(violins=-.35, violins_spic=-.3, violins_trem=-.35, violas=.15, celli=.35, celli_spic=.35, horn=-.45, trombone=.45, trumpet=.2, bass=.1, bass_arco=.2, tuba_sus=.3, violin=-.05); M = np.zeros((N, 2))
for k, n in P.items(): y = np.asarray(Instrument(k).play(n, 50.), float)[:N]; y = y if y.ndim == 2 else np.repeat(y[:, None], 2, 1); y = y / (np.percentile(np.abs(y), 99.9) + 1e-9); M[:len(y)] += G[k] * .34 * y * [np.sqrt(1 - PN[k]), np.sqrt(1 + PN[k])]
E = np.zeros((N + 6 * SR, 2)); T = lambda d: np.arange(int(d * SR)) / SR
def put(t, x, g, p=0.): i = int(t * SR); x = x[:len(E) - i]; E[i:i + len(x)] += g * x[:, None] * [1 - p, 1 + p]
def chuff(d=.16): t = T(d); return f(r.normal(0, 1, len(t)), 180, 2600) * np.minimum(1, t / .012) * np.exp(-t * 19)
def whistle(d, m=(74, 77, 81)): t = T(d); e = np.minimum(1, t / .12) * np.minimum(1, (d - t) / .25); return (sum(np.sin(2 * np.pi * 440 * 2 ** ((k - 69 + .25 * np.sin(2 * np.pi * 5 * t) * .4 - .8 * np.exp(-t * 9)) / 12) * t) for k in m) + .7 * f(r.normal(0, 1, len(t)), 900, 3200)) * e
def hiss(d): t = T(d); return f(r.normal(0, 1, len(t)), 1800, 9000) * np.minimum(1, t / .2) * np.minimum(1, (d - t) / (d * .6))
put(.2, hiss(4), .05, -.4); put(6.4, whistle(.9), .05, -.3); t = 7.2; dt = .8
while t < 14.2: put(t, chuff(.3), .30 * np.interp(t, [7, 10, 14.3], [1, 1, .15]), -.3); dt = max(.2, dt * .86); t += round(dt / .1) * .1
for a, b, g in ((14.4, 16, .26), (18.8, 19.2, .3), (20.8, 23.2, .4), (41.6, 48, .3)):
    for t in np.arange(a, b, .1): k = int(round((t - a) / .1)) % 4; k != 1 and put(t, chuff(.12), g * (1 if k == 0 else .6) * (np.interp(t, [20.8, 23.2], [.3, 1.6]) if a == 20.8 else np.interp(t, [43, 48], [1, .25]) if a > 41 else 1), 0)
put(21.6, whistle(1.5, (74, 77, 81, 86)), .07); t = T(1.1); put(24., np.sin(2 * np.pi * np.cumsum(2900 - 900 * t + 60 * np.sin(2 * np.pi * 31 * t)) / SR) * np.minimum(1, t / .05) * (1 - t / 1.1), .045); put(24.2, hiss(5), .07, -.4); put(43.0, whistle(1.2), .06)
for k in range(7): b = np.sin(2 * np.pi * (46 * T(.35) + 2 * (1 - np.exp(-T(.35) * 26)))) * np.exp(-T(.35) * 10); put(33.6 + k * .92, b, .55); put(33.6 + k * .92 + .21, b, .33)
wd = T(8.2); put(32.6, f(r.normal(0, 1, len(wd)), 200, 900) * (.6 + .4 * np.sin(wd * 1.3)) * np.minimum(1, wd / 1.5) * np.minimum(1, (8.2 - wd) / .8), .05); put(48.5, whistle(1.3, (69, 74, 77)), .012, -.2)
for k in range(1, 6): pass
X = M + .55 * K[:N].astype(float); X[int(33.6 * SR):int(35.1 * SR)] *= np.exp(-np.arange(int(35.1 * SR) - int(33.6 * SR)) / SR * 14)[:, None]; X[int(48 * SR):int(48.3 * SR)] *= np.exp(-np.arange(int(.3 * SR)) / SR * 16)[:, None]
n = int(2.4 * SR); ir = r.normal(0, 1, (n, 2)) * np.exp(-np.arange(n) / SR * 2.6)[:, None]; ir = f(ir, 180, 5200); ir /= np.sqrt((ir ** 2).sum(0)); Y = X + E[:N] + np.stack([fftconvolve(.26 * X[:, c] + .3 * E[:N, c], ir[:, c])[:N] for c in (0, 1)], 1); Y = f(Y, 32, 14500); Y[-int(.4 * SR):] *= np.linspace(1, 0, int(.4 * SR))[:, None]; Y = np.tanh(Y / np.percentile(np.abs(Y), 99.6) * .8) * .8; sf.write("suono.wav", Y, SR, subtype="PCM_24"); print("livelli", [round(20 * np.log10(np.sqrt((Y[int(a * SR):int((a + 1.6) * SR)] ** 2).mean()) + 1e-6)) for a in np.arange(0, 49, 1.6)])
