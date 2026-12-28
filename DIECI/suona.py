"""Original waltz for a man on the floor: recorded strings, horn, pizzicato (VSCO 2 CE, CC0), a camera that purrs, a referee."""
import sys, os; sys.path.insert(0, "/home/user/Sito/LE_CONDOGLIANZE"); import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve
from orchestra import Instrument, SR
r = np.random.default_rng(5); T_ = 50.; N = int(T_ * SR); C = [5.3, 8.6, 13, 16.5, 20, 23.5, 28.3, 31.8, 35.8, 41.2]; q = .72; t0 = 5.3
def f(x, lo=None, hi=None): return sosfilt(butter(2, [lo, hi] if lo and hi else (lo or hi), "band" if lo and hi else ("high" if lo else "low"), fs=SR, output="sos"), x, axis=0)
MEL = [(0, 1, 69), (1, 1, 74), (2, 1, 77), (3, 2, 81), (5, 1, 79), (6, 1, 77), (7, 1, 76), (8, 1, 72), (9, 3, 74), (12, 1, 70), (13, 1, 74), (14, 1, 77), (15, 2, 82), (17, 1, 81), (18, 1, 79), (19, 1, 77), (20, 1, 76), (21, 3, 81),
       (24, 1, 77), (25, 1, 81), (26, 1, 84), (27, 2, 86), (29, 1, 84), (30, 1, 82), (31, 1, 81), (32, 1, 77), (33, 2, 79), (35, 1, 77), (36, 1, 76), (37, 1, 77), (38, 1, 79), (39, 2, 81), (41, 1, 73), (42, 1, 74), (43, 1, 77), (44, 1, 81), (45, 3, 86), (48, 1, 81), (49, 1, 82), (50, 1, 85), (51, 6, 86)]
CH = [(38, 62, 65, 69), (38, 62, 65, 69), (36, 60, 64, 67), (38, 62, 65, 69), (34, 58, 62, 65), (34, 58, 62, 65), (36, 60, 64, 67), (33, 57, 61, 64), (41, 60, 65, 69), (34, 62, 65, 70), (34, 58, 62, 65), (43, 58, 62, 67), (36, 60, 64, 67), (33, 57, 61, 64), (38, 62, 65, 69), (34, 62, 65, 70), (33, 61, 64, 67), (38, 62, 66, 69), (38, 62, 66, 69)]
at = lambda b: t0 + b * q; sw = lambda b: .34 + .5 * min(1, b / 46) ** 1.2; P = {}
add = lambda k, t, d, m, v: P.setdefault(k, []).append((max(0, t + r.normal(0, .008)), d, m, float(np.clip(v + r.normal(0, .03), .05, .97))))
for b, d, m in MEL:
    v = sw(b); add("violin" if b < 24 else "violins", at(b), d * q * 1.02, m, v + .08)
    if b >= 24: add("violin", at(b), d * q, m, v * .7); add("celli", at(b), d * q * 1.02, m - 24 + (12 if m < 74 else 0), v * .8)
    if b >= 36: add("horn", at(b), d * q, m - 12 if m - 12 < 74 else m - 24, v * .75)
for i, (ba, *ch) in enumerate(CH):
    b = i * 3; v = sw(b); L = 3 * q * 1.03; add("bass", at(b), 1.2, ba, .5 + .3 * v)
    for j in (1, 2): [add("violas_pizz", at(b + j) + k * .018, .8, m, .32 + .25 * v) for k, m in enumerate(ch)]
    if i >= 4: [add("violas", at(b), L, m, .22 + .5 * v) for m in ch[:2]]
    if i >= 8: [add("violins_trem" if i in (15, 16) else "violins", at(b), L, m, .16 + .4 * v) for m in ch[1:]]; add("bass_arco", at(b), L, ba, .3 + .4 * v)
G = dict(violin=1.25, violins=.95, violas=.6, celli=.8, horn=.6, bass=1., bass_arco=.6, violas_pizz=.7, violins_trem=.55); PN = dict(violin=-.1, violins=-.35, violas=.2, celli=.35, horn=.45, bass=.05, bass_arco=.2, violas_pizz=.3, violins_trem=-.3); M = np.zeros((N, 2))
for k, n in P.items(): y = np.asarray(Instrument(k).play(n, T_), float)[:N]; y = y if y.ndim == 2 else np.repeat(y[:, None], 2, 1); y = y / (np.abs(y).max() + 1e-9); M[:len(y)] += G[k] * .4 * y * [np.sqrt(1 - PN[k]), np.sqrt(1 + PN[k])]
E = np.zeros((N + 4 * SR, 2)); W = np.zeros_like(E)
def put(t, x, g, wet=.3, pan=0.): i = int(t * SR); E[i:i + len(x)] += g * x[:, None] * [1 - pan, 1 + pan]; W[i:i + len(x)] += wet * g * x[:, None]
T = lambda d: np.arange(int(d * SR)) / SR
def boom(d=1.6, h=46): t = T(d); return np.sin(2 * np.pi * (h * t + 2.6 * (1 - np.exp(-t * 26)))) * np.exp(-t * 3.4) + .4 * f(r.normal(0, 1, len(t)), None, 700) * np.exp(-t * 28)
def bell(h, d=5, k=.9): t = T(d); return sum(a * np.sin(2 * np.pi * h * p * t) * np.exp(-t * k * (1 + p * .4)) for p, a in ((.5, .6), (1, 1), (1.19, .5), (1.56, .4), (2, .5), (2.66, .3), (3.76, .2)))
t = T(1.6); put(0, f(r.normal(0, 1, len(t)), 200, 1800) * (.10 + .25 * (t / 1.6) ** 3), .5); put(1.6, boom(2.4, 40), 1.); t = T(3.); put(1.7, np.sin(2 * np.pi * 3100 * t) * np.exp(-t * 1.1) * np.minimum(1, t / .3), .03); put(4.05, boom(2., 36), 1.)
for k in range(9): put(4.4 + k * .9, boom(.35, 52), .42 * (1 - k / 11)); put(4.4 + k * .9 + .2, boom(.3, 46), .28 * (1 - k / 11))
put(41.2, bell(293.7), .16, .6); put(47., bell(293.7, 3.6), .10, .7)
for j, c in enumerate(C):
    p = f"voci/{j + 1}.wav"
    if os.path.exists(p): v = sf.read(p)[0]; e = np.abs(v) > .05 * np.abs(v).max(); v = v[np.argmax(e):len(v) - np.argmax(e[::-1])]; v = v / np.abs(v).max(); put(c + (.3 if j == 5 else .06), v if j == 5 else f(v, 300, 3400), .62 if j == 5 else .5, .35 if j == 5 else .85); print(j + 1, round(len(v) / SR, 2), end=" ")
cam = f(r.normal(0, 1, N), 900, 5200); ph = (np.arange(N) / SR * 24) % 1; cam *= np.exp(-ph * 11) + .5 * np.exp(-((ph - .45) % 1) * 16); lev = np.interp(np.arange(N) / SR, [0, 5.1, 5.6, 40.2, 40.8, 50], [.012, .012, .030, .030, .010, .010]); E[:N] += (cam * lev)[:, None]
n = int(2.6 * SR); ir = r.normal(0, 1, (n, 2)) * np.exp(-np.arange(n) / SR * 2.3)[:, None]; ir = f(ir, 180, 4600); ir /= np.sqrt((ir ** 2).sum(0)); Y = M + E[:N] + np.stack([fftconvolve(.30 * M[:, c] + W[:N, c], ir[:, c])[:N] for c in (0, 1)], 1)
Y = f(Y, 32, 13500) * np.interp(np.arange(N) / SR, [0, 48.6, 50], [1, 1, 0])[:, None]; Y = np.tanh(Y / np.percentile(np.abs(Y), 99.6) * .75) * .80; sf.write("suono.wav", Y, SR, subtype="PCM_24"); L = [20 * np.log10(np.sqrt((Y[int(a * SR):int((a + 2) * SR)] ** 2).mean()) + 1e-6) for a in range(0, 50, 2)]; print("\nlivelli", [round(x) for x in L])
