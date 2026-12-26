"""Offenbach's Galop infernal (1858), played by a small orchestra made of sines and noise. python cancan.py OUT.wav"""
import sys, numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile
SR, Q, T0, DUR = 48000, .375, 15., 28.; r = np.random.default_rng(1); N = int(SR * DUR); BUS = {k: np.zeros((N, 2)) for k in ("music", "foam")}
hz = lambda m: 440 * 2 ** ((m - 69) / 12); flt = lambda x, a, b=None: sosfilt(butter(2, [a, b], "band", fs=SR, output="sos") if a and b else butter(2, a or b, "high" if a else "low", fs=SR, output="sos"), x, axis=0)
def put(bus, t, x, g=1., pan=0.): i = int((T0 + t) * SR); x = x[:max(0, N - i)]; a = (pan + 1) * np.pi / 4; BUS[bus][i:i + len(x)] += g * x[:, None] * [np.cos(a), np.sin(a)]
def tone(m, d, H, att=.008, rel=.06, vib=0., det=(0.,)):
    n = int((d + rel) * SR); t = np.arange(n) / SR; o = np.zeros(n)
    for c in det:
        ph = 2 * np.pi * hz(m + c) * (t + vib * .004 * np.sin(2 * np.pi * 5.6 * t) / 35 * np.minimum(1, t / .15)) + r.uniform(0, 6)
        for k, a in enumerate(H, 1):
            if hz(m) * k < 15000: o += a * np.sin(k * ph)
    return o / len(det) * np.minimum(1, t / att) * np.minimum(1, (d + rel - t) / rel) * (.75 + .25 * np.exp(-t * 6))
STR = [1 / k ** 1.15 for k in range(1, 15)]; PIC = [1, .22, .10, .03]; HRN = [1, .75, .5, .3, .16, .08]; TUB = [1, .8, .35, .15, .06]
def bell(m, d=1.1): t = np.arange(int(d * SR)) / SR; return sum(a * np.sin(2 * np.pi * hz(m) * k * t) * np.exp(-t * q) for k, a, q in ((1, 1, 4), (2.76, .4, 8), (5.4, .2, 14)))
def noise(d, a, b, q): t = np.arange(int(d * SR)) / SR; return flt(r.normal(0, 1, len(t)), a, b) * np.exp(-t * q)
A_ = [(74, 2), (76, .5), (79, .5), (78, .5), (76, .5), (81, 1), (81, 1), (81, .5), (83, .5), (78, .5), (79, .5), (76, 1), (76, 1), (76, .5), (79, .5), (78, .5), (76, .5)]
MEL = A_ + [(74, .5), (86, .5), (85, .5), (83, .5), (81, .5), (79, .5), (78, .5), (76, .5)] + A_ + [(74, .5), (81, .5), (76, .5), (78, .5), (74, 2)]
D_, A7, G_ = (50, (62, 66, 69)), (45, (61, 64, 67)), (43, (62, 67, 71)); H_ = [D_, A7, D_, D_, A7, A7, D_, A7] + [D_, A7, D_, D_, A7, A7, D_, D_]
b = 0.
for m, d in MEL:
    full = b >= 16; L = d * Q * (.62 if d <= 1 else .92); put("music", b * Q, tone(m, L, STR, .010, .05, 1., (-.07, 0, .06)), .20, -.3); put("music", b * Q, tone(m + 12, L, PIC, .01, .05, 1.), .13, .3)
    if full: put("music", b * Q, bell(m + 12), .085, .4); put("music", b * Q, tone(m - 12, L, HRN, .015, .05), .12, .1)
    b += d
print("battute:", b / 2)
for i, (ro, ch) in enumerate(H_):
    for k in range(2):
        t = (i * 2 + k) * Q
        if i == 15 and k: put("music", t, tone(38, .5, TUB), .3); [put("music", t, tone(m, .5, HRN, .01, .3), .10, .2) for m in (62, 66, 69, 74)]; continue
        put("music", t, tone(ro - 12 + (0 if not k else (7 if ro != 45 else -5)), Q * .5, TUB), .34); put("music", t, noise(.25, 40, 110, 16), 1.1); [put("music", t + Q / 2, tone(m, Q * .26, HRN, .008, .04), .085, p) for m, p in zip(ch, (-.4, 0, .4))]; put("music", t + Q / 2, noise(.12, 1500, 7000, 34), .085, .15)
        if i >= 12: [put("music", t + j * Q / 4, noise(.07, 1800, 7000, 48), .05, .15) for j in range(4)]
for i in (0, 8, 12, 14, 15.5): put("music", i * 2 * Q, noise(1.6, 3500, 14000, 3.2), .16, -.2)
M = BUS["music"]; t = np.arange(N) / SR - T0; k = np.clip((t - 1.1) / .8, 0, 1)[:, None]; muff = flt(flt(M, None, 520), None, 700) * .9; M = muff * (1 - k) + M * k      # at first it is the television of the lady downstairs
from prova import WAR, TF
for who, t0, p, r_, sd in WAR:
    side = 1 if who == "A" else -1; put("foam", t0, noise(.16, 300, 1800, 22), .10, -side * .7); put("foam", t0 + TF, noise(.10, 180, 1400, 38), .34 * r_ / 45, side * .7); put("foam", t0 + TF + .02, noise(.5, 5000, 12000, 7), .02, side * .7)
for i in range(4): put("foam", (28 + i) * Q, noise(.5, 200, 2500, 7), .26, (-1) ** i * .4)
put("foam", 11.6, np.concatenate([noise(1.35, 5000, 13000, .6)]), .014); [put("foam", 11.7 + u, bell(100 + int(v), .08), .012, w) for u, v, w in zip(np.sort(r.uniform(0, 1.2, 26)), r.uniform(0, 16, 26), r.uniform(-.8, .8, 26))]
X = M + BUS["foam"]; ir = r.normal(0, 1, (int(.9 * SR), 2)) * np.exp(-np.arange(int(.9 * SR)) / SR * 7.5)[:, None]; ir /= np.sqrt((ir ** 2).sum(0)); wet = np.stack([fftconvolve(flt(X[:, c], 250, 6500), ir[:, c])[:N] for c in (0, 1)], 1); X = X + .22 * wet; X = np.tanh(X * 1.25) ; X *= .80 / np.abs(X).max(); X[-int(.15 * SR):] *= np.linspace(1, 0, int(.15 * SR))[:, None]
wavfile.write(sys.argv[1], SR, (X * 32767).astype(np.int16)); s = X[int(T0 * SR):int((T0 + 12) * SR)].mean(1); print("rms per 1,5 s:", [round(float(np.sqrt((q ** 2).mean())), 3) for q in np.array_split(s, 8)])
