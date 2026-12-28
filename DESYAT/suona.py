"""Original score, by code: whistle, plucked guitar, whip, anvil, choir, drums, brass. 120 bpm, D minor."""
import numpy as np, soundfile as sf, os
from scipy.signal import butter, sosfilt, fftconvolve
SR = 48000; N = int(50 * SR); r = np.random.default_rng(3); X = np.zeros((N + 3 * SR, 2)); WET = np.zeros_like(X); C = [6, 12, 17.5, 22, 26, 29.5, 32.5, 35, 37, 41]
def f(s, x, lo=None, hi=None): return sosfilt(butter(2, [lo, hi] if lo and hi else (lo or hi), "band" if lo and hi else ("high" if lo else "low"), fs=SR, output="sos"), x)
def put(t, x, g=1., pan=0., wet=.25): i = int(t * SR); x = x[:max(0, len(X) - i)]; p = np.array([np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)]); X[i:i + len(x)] += g * x[:, None] * p; WET[i:i + len(x)] += g * wet * x[:, None] * p
T = lambda d: np.arange(int(d * SR)) / SR
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def pluck(m, d=.9, br=.5):
    n = int(SR / hz(m)); b = r.uniform(-1, 1, n); b = br * b + (1 - br) * np.convolve(b, np.ones(6) / 6, "same"); y = np.zeros(int(d * SR)); y[:n] = b
    k = n
    while k < len(y): e = min(n, len(y) - k); p = y[k - n:k - n + e]; y[k:k + e] = .996 * .5 * (p + np.r_[y[k - n - 1] if k > n else 0, p[:-1]]); k += e
    return np.tanh(2.2 * y) * np.minimum(1, (len(y) - np.arange(len(y))) / 2400)
def whistle(m, d, m0=None): t = T(d); g = np.minimum(1, t / .09); mm = (m0 or m) + (m - (m0 or m)) * g; v = .22 * np.sin(2 * np.pi * 5.6 * t) * np.minimum(1, t / .5); ph = 2 * np.pi * np.cumsum(hz(mm + v)) / SR; e = np.minimum(1, t / .05) * np.minimum(1, (d - t) / .12); return (np.sin(ph) + .06 * np.sin(2 * ph) + .10 * f(None, r.normal(0, 1, len(t)), hz(m) * .8, hz(m) * 1.25)) * e
def brass(m, d, b=1.): t = T(d); e = np.minimum(1, t / .045) * np.minimum(1, (d - t) / .09); br = 6 * np.minimum(1, t / .12) * b; ph = 2 * np.pi * np.cumsum(hz(m + .12 * np.sin(2 * np.pi * 5.2 * t) * np.minimum(1, t / .4))) / SR; return sum(np.sin(k * ph) * np.exp(-k / (br + .4)) for k in range(1, 15)) * e
def choir(m, d, a=.02): t = T(d); y = sum(((t * hz(m + q + .05 * np.sin(2 * np.pi * (4 + j * .3) * t + j)) + j * .17) % 1 - .5) for j, q in enumerate((-.12, 0, .1, -.05, .07))); y = f(None, y, 480, 760) + .7 * f(None, y, 950, 1300) + .3 * f(None, y, 2300, 2900); return y * np.minimum(1, t / a) * np.minimum(1, (d - t) / .1)
def boom(d=1.6, h=48): t = T(d); return np.sin(2 * np.pi * (h * t + 26 * (1 - np.exp(-t * 26)) / 9)) * np.exp(-t * 3.2) + .5 * f(None, r.normal(0, 1, len(t)), None, 900) * np.exp(-t * 26)
def anvil(h=523, d=3.5, k=1.7): t = T(d); return sum(a * np.sin(2 * np.pi * h * q * t + q) * np.exp(-t * k * (1 + q * .35)) for q, a in ((.5, .7), (1, 1), (1.19, .6), (1.56, .5), (2.01, .5), (2.66, .35), (3.76, .25), (5.2, .16)))
def whip(): t = T(.42); n = r.normal(0, 1, len(t)); return f(None, n, 2500) * (np.exp(-((t - .2) / .07) ** 2) * .25) + f(None, n, 900) * np.where(t > .235, np.exp(-(t - .235) * 60), 0) * 1.8
def snare(d=.16): t = T(d); return f(None, r.normal(0, 1, len(t)), 1300, 8000) * np.exp(-t * 26) + .6 * np.sin(2 * np.pi * 190 * t) * np.exp(-t * 34)
def tick(h): t = T(.05); return np.sin(2 * np.pi * h * t) * np.exp(-t * 130) + .4 * f(None, r.normal(0, 1, len(t)), 3000) * np.exp(-t * 260)
for k in range(4, 82):                                                    # the pocket watch
    if k * .5 < 2 or 6 <= k * .5 < 41: put(k * .5, tick(2100 if k % 2 else 1650), .16 if k * .5 < 38.5 else .42, .3 if k % 2 else -.3, .3)
t = T(2); put(0, f(None, r.normal(0, 1, len(t)), 150, 900) * (t / 2) ** 4, .5); put(0, np.sin(2 * np.pi * 36.7 * t) * (t / 2) ** 2, .5)
put(1.76, whip(), .9); put(2.0, boom(2.2, 42), 1.3); put(2.0, snare(.3), .9); put(2.02, choir(38, 1.1), .9); t = T(2.8); put(3.2, np.sin(2 * np.pi * np.cumsum(620 * np.exp(-t * .75)) / SR) * np.minimum(1, t / .4) * .5 * (1 - t / 2.8) ** .3, .16, 0, .6)
put(6, boom(2.6, 38), 1.5)
for j, c in enumerate(C):                                                      # the bell of each second, one step higher every time
    if j < 9: put(c, anvil(hz(62 + [0, 0, 1, 3, 3, 5, 7, 8, 9][j])), .34, 0, .55); put(c, boom(1.2, 44 + j), .8); put(max(0, c - .235), whip(), .55, .5 * (-1) ** j, .5)
M = [(9, 69, 1.4), (10.5, 74, .45), (11, 77, .95), (12, 76, 1.4), (13.5, 74, .45), (14, 72, .9), (15, 69, 2.2), (17.5, 69, .95), (18.5, 74, .45), (19, 77, .95), (20, 81, 1.9), (22, 79, .95), (23, 77, .45), (23.5, 76, .45), (24, 74, 1.9)]
for a, (t0, m, d) in enumerate(M): put(t0, whistle(m, d + .12, M[a - 1][1] if a else m - 2), .24, -.1, .7)
ROOT = lambda t: [38, 38, 34, 36, 38, 43, 34, 33][int((t - 6) // 2) % 8]
for k in range(int(12 / .125), int(38.5 / .125)):                          # the gallop
    t0 = k * .125; s = k % 4; lv = np.clip((t0 - 11) / 26, .15, 1)
    if s in (0, 2, 3): m = ROOT(t0) + (12 if s == 3 else 0) + 12; put(t0, pluck(m, .45, .6), .30 + .2 * lv, .35, .2)
    if t0 >= 22 and s in (0, 2, 3): put(t0, snare(.09), (.10 + .30 * lv) * (1.2 if s == 0 else .7), -.2, .15)
    if t0 >= 17.5 and k % 8 == 0: put(t0, boom(.6, 52), .55 + .3 * lv)
    if t0 >= 17.5 and k % 8 == 4: put(t0, choir(ROOT(t0) + 12, .2, .008), .55 + .5 * lv, .0, .4); put(t0, anvil(hz(74), .6, 7), .10 + .08 * lv, .5, .3)
    if t0 >= 35: put(t0, snare(.08), .3 + .25 * (t0 - 35) / 3.5, .2, .1)
for t0, m, d in [(26, 74, .9), (27, 77, .45), (27.5, 81, 1.4), (29, 79, .45), (29.5, 77, .45), (30, 76, .45), (30.5, 74, .9), (31.5, 73, .9), (32.5, 74, .9), (33.5, 77, .45), (34, 82, .9), (35, 81, .45), (35.5, 82, .45), (36, 84, .45), (36.5, 85, .45), (37, 86, 1.45)]: put(t0, choir(m - 12, d + .1), .55, -.4, .6); put(t0, brass(m - 12, d, .5 + (t0 - 26) / 16), .11 + .006 * (t0 - 26), .4, .4); put(t0, whistle(m, d + .1), .14, 0, .7)
t = T(2.4); put(38.55, np.sin(2 * np.pi * hz(86 + .25 * np.sin(2 * np.pi * 6 * t)) * t * 0 + 2 * np.pi * np.cumsum(hz(86 + .2 * np.sin(2 * np.pi * 6 * t))) / SR) * (.3 + .7 * t / 2.4) * np.minimum(1, (2.4 - t) / .02), .035, 0, .8)
for k in range(4): put(38.6 + k * .62, boom(.3, 50), .7); put(38.6 + k * .62 + .17, boom(.25, 44), .45)
put(40.76, whip(), 1.); put(41, boom(3, 36), 1.6); put(41, anvil(hz(62), 5, 1.), .42, 0, .6)
for t0, m, d in [(41, 74, .95), (42, 81, .7), (42.75, 79, .2), (43, 77, .45), (43.5, 76, .45), (44, 77, .7), (44.75, 81, .2), (45, 86, .95)]:
    for q, g in ((0, 1), (-12, .8), (-5 if m in (81, 86) else -4, .6)): put(t0, brass(m + q, d, 1.25), .15 * g, .3 if q else -.3, .4)
    put(t0, choir(m - 12, d), .8, 0, .6); put(t0, whistle(m + 12 if m < 80 else m, d), .1, 0, .7)
for k in range(int(41 / .125), int(46 / .125)):
    t0 = k * .125; s = k % 4; ro = [38, 34, 36, 38, 33][int(t0 - 41)]
    if s in (0, 2, 3): put(t0, pluck(ro + 12, .45, .7), .5, .35); put(t0, snare(.1), .42 if s == 0 else .26, -.2, .2)
    if k % 4 == 0: put(t0, boom(.6, 50), .8); put(t0, brass(ro, .42, 1.1), .28)
put(45.77, whip(), .9); put(46, anvil(hz(50), 6, .55), 1.0, 0, .6); put(46, anvil(hz(62), 5, .8), .5, .2, .6); put(46, boom(3.5, 34), 1.7); put(46, choir(50, 1.6), .7); put(48.6, tick(1650), .4); put(49.1, tick(2100), .4); put(49.6, tick(1650), .4)
for j, c in enumerate(C):                                                      # the referee
    p = f"/home/user/Sito/DESYAT/voci/{j + 1}.wav"
    if os.path.exists(p):
        v = sf.read(p)[0]; e = np.abs(v) > .04 * np.abs(v).max(); v = v[np.argmax(e):len(v) - np.argmax(e[::-1])]; v = np.tanh(f(None, v / np.abs(v).max(), 320, 3800) * 3); put(c + (.05 if j < 9 else .12), v, .62, 0, .5); print(j + 1, round(len(v) / SR, 2), end=" | ")
ir = r.normal(0, 1, (int(2.4 * SR), 2)) * np.exp(-np.arange(int(2.4 * SR)) / SR * 2.6)[:, None]; ir = np.stack([f(None, ir[:, c], 220, 5200) for c in (0, 1)], 1); ir /= np.sqrt((ir ** 2).sum(0)); Y = X + .75 * np.stack([fftconvolve(WET[:, c], ir[:, c])[:len(X)] for c in (0, 1)], 1); Y = Y[:N]; Y[-int(.25 * SR):] *= np.linspace(1, 0, int(.25 * SR))[:, None]; Y = np.tanh(Y / np.percentile(np.abs(Y), 99.7) * .62) * .80; sf.write("/home/user/Sito/DESYAT/frames/suono.wav", Y, SR, subtype="PCM_24"); print("picco", abs(Y).max())
