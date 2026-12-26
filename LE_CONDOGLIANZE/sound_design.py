"""Foley and air, synthesised from scratch: nothing here is a recording.

Each event is (time, generator, level dB, pan, space). Spaces follow the camera: inside the car, inside the handbag, against a wall, across a square.
"""
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly
from config import *

N = SR * DURATION; R = np.random.default_rng(1974)
def filt(x, kind, f, order=2): return sosfilt(butter(order, f, kind, fs=SR, output="sos"), x, axis=0)
def T(d): return np.arange(int(d * SR)) / SR
def ns(d): return R.normal(size=int(d * SR))
def env(d, a, r, p=1.): t = T(d); return np.clip(t / max(a, 1e-4), 0, 1) * np.clip((d - t) / max(r, 1e-4), 0, 1) ** p
def dec(d, tau): return np.exp(-T(d) / tau)
def norm(x): return x / (np.abs(x).max() + 1e-9)
def put(o, t, x, g=1.):
    i = int(t * SR); a, b = max(0, -i), min(len(x), len(o) - i)
    if b > a: o[i + a:i + b] += g * x[a:b]
def slow(d, f, lo=0., hi=1., p=1.):
    """slow random curve"""
    n = max(4, int(d * f) + 4); k = R.random(n); x = np.linspace(0, n - 3, int(d * SR)); i = x.astype(int); u = x - i; u = u * u * (3 - 2 * u); return lo + (hi - lo) * (k[i] * (1 - u) + k[i + 1] * u) ** p
def reson(x, fs, qs, gs): return sum(g * filt(x, "band", [f * (1 - .5 / q), f * (1 + .5 / q)], 1) for f, q, g in zip(fs, qs, gs))

# ------------------------------------------------------------------ objects
def click(f=3200, tau=.004, body=700, d=.06): x = ns(d) * dec(d, tau); return norm(filt(x, "band", [f * .6, f * 1.6]) + .5 * reson(ns(d) * dec(d, tau * 2.2), [body, body * 2.7], [9, 11], [1, .6]))
def lighter():
    """A wheel, a flint, no flame."""
    d = .34; o = np.zeros(int(d * SR)); put(o, .0, click(2400, .003, 900), .5)
    w = ns(.075) * (np.sin(2 * np.pi * np.cumsum(np.linspace(330, 520, int(.075 * SR))) / SR) > .1) * env(.075, .004, .03); put(o, .045, norm(filt(w, "band", [1900, 8200])), 1.); put(o, .055, norm(filt(ns(.09) * dec(.09, .018), "high", 5200)), .32); put(o, .20, click(1700, .005, 520), .45); return norm(o)
def match():
    d = 3.6; o = np.zeros(int(d * SR)); s = ns(.36) * env(.36, .02, .06) * (.6 + .4 * (R.random(int(.36 * SR)) > .5)); s = filt(s, "band", [1500, 6800]) * np.linspace(.5, 1, len(s)); put(o, 0, norm(s), .55)
    f = ns(3.1); t = T(3.1); a = (1 - np.exp(-t / .02)) * (np.exp(-t / .16) * 1.0 + .10 * np.exp(-t / 1.3)); put(o, .34, norm(filt(f, "band", [500, 7200]) * a), 1.)
    for c in np.sort(R.uniform(.45, 3.2, 26)): put(o, c, click(R.uniform(2500, 6000), .0015, 1500, .02), R.uniform(.02, .09))
    return norm(o)
def crackle(d=1.1): 
    o = filt(ns(d), "band", [2800, 9000]) * env(d, .25, .4) * .05
    for c in R.uniform(.05, d - .08, int(95 * d)): put(o, c, filt(ns(.006) * dec(.006, .0012), "high", 2400), R.uniform(.02, .20) * np.interp(c / d, [0, .4, 1], [.3, 1, .4]))
    return norm(o)
def breath_(d=1., out=False, f=1.): x = ns(d) * env(d, d * (.25 if out else .55), d * (.6 if out else .25), 1.4); return norm(reson(x, np.array([480, 1150, 2500, 4300]) * f * (.85 if out else 1.1), [1.6, 2.2, 2.4, 2.], [1., .8, .5, .30]))
def paper(d=.5, crisp=1., n=60):
    """Buckling facets: a cloud of small sharp pops over a dry hiss."""
    o = filt(ns(d), "band", [1800, 9500]) * slow(d, 22, 0, 1, 3) * env(d, .02, .1) * .22
    for c in np.sort(R.beta(1.4, 1.8, int(n * d / .5))) * (d - .03): f = R.uniform(1400, 6500); m = R.uniform(.004, .014); put(o, c, filt(ns(.03) * dec(.03, m * .35), "band", [f * .6, min(f * 1.8, 20000)], 1), R.pareto(2.2) * .22 * crisp)
    return norm(np.tanh(o * 2.2))
def note_snap(): o = np.zeros(int(.42 * SR)); put(o, 0, paper(.30, 1.3, 34), .8); put(o, .10, norm(filt(ns(.05) * dec(.05, .009), "band", [900, 5200])), .9); return norm(o)
def clasp(op=True):
    o = np.zeros(int(.4 * SR)); put(o, 0, click(2600, .0035, 1250, .09), 1.); put(o, .028 if op else .012, click(1900, .006, 840, .12), .8); t = T(.3); put(o, .03, np.sin(2 * np.pi * 2380 * t) * np.exp(-t / .045) + .5 * np.sin(2 * np.pi * 3710 * t) * np.exp(-t / .03), .10); return norm(o)
def leather(d=.6, f=300):
    """Stick-slip creak."""
    ph = np.cumsum(slow(d, 5, 28, 95)) / SR; g = (np.diff(np.floor(ph), prepend=0) > 0) * R.uniform(.4, 1, int(d * SR)); x = reson(fftconvolve(g, dec(.03, .004) * np.random.default_rng(3).normal(size=int(.03 * SR)))[:len(g)], [f, f * 2.3, f * 4.6], [5, 6, 5], [1, .8, .45]); return norm(x * env(d, .06, .2) + .012 * filt(ns(d), "band", [700, 3500]) * env(d, .1, .2))
def cloth(d=.5, f=2600): return norm(filt(ns(d), "band", [f * .35, f * 1.5], 1) * slow(d, 9, .1, 1, 2) * env(d, d * .3, d * .5))
def step(kind="heel", v=1.):
    if kind == "heel": o = np.zeros(int(.22 * SR)); put(o, 0, click(R.uniform(2700, 3600), .0030, R.uniform(900, 1200), .08), 1.); put(o, .0, norm(reson(ns(.12) * dec(.12, .018), [210, 460], [3, 5], [1, .7])), .45); put(o, R.uniform(.055, .075), norm(filt(ns(.06) * dec(.06, .012), "band", [900, 4200])), .22)
    else: o = np.zeros(int(.30 * SR)); put(o, 0, norm(reson(ns(.14) * dec(.14, .017), [130, 310, 820], [2.5, 4, 5], [1, .8, .5])), 1.); put(o, 0, click(1500, .005, 500, .06), .35); put(o, R.uniform(.09, .12), norm(filt(ns(.12) * env(.12, .02, .09), "band", [700, 4800])), .24)
    return norm(o) * v
def thud(f=70, d=.6, soft=.5): t = T(d); return norm(np.sin(2 * np.pi * (f * t - f * .18 * t * t)) * np.exp(-t / .075) + soft * filt(ns(d) * dec(d, .035), "low", 420) * 3 + .25 * filt(ns(d) * dec(d, .02), "band", [500, 2500]))
def shoe(): o = np.zeros(int(.75 * SR)); [put(o, a, step("heel"), g) for a, g in ((0, 1.), (.135, .55), (.225, .34), (.285, .22), (.325, .14))]; put(o, .02, norm(filt(ns(.25) * env(.25, .02, .2), "band", [900, 3800])), .12); return norm(o)
def cicada(d, f0, rate, seed):
    r = np.random.default_rng(seed); t = T(d); w = 1 + .012 * np.sin(2 * np.pi * r.uniform(.1, .3) * t + r.uniform(0, 6)); ph = 2 * np.pi * np.cumsum(rate * w) / SR; p = np.maximum(0, np.sin(ph)) ** 3 * (.55 + .45 * (np.sin(ph / 4 + 1) > -.2)); c = np.sin(2 * np.pi * np.cumsum(f0 * w) / SR + 2.2 * r.normal(size=len(t)).cumsum() * .01) + .5 * r.normal(size=len(t)); return filt(p * c, "band", [f0 * .78, min(f0 * 1.3, 15000)]) 
def bell(f=146.8, d=7.): t = T(d); return norm(sum(a * np.sin(2 * np.pi * f * m * t + p) * np.exp(-t / q) for m, a, q, p in ((.5, .5, 3.4, 0), (1, 1, 2.4, 1), (1.19, .7, 1.9, 2), (1.5, .35, 1.4, .5), (2, .8, 1.3, 0), (2.52, .3, .8, 1), (3.0, .3, .6, 2), (4.1, .2, .35, 0))) * np.clip(t / .003, 0, 1))
def flutter(d=1.2, f=17): t = T(d); return norm(filt(ns(d), "band", [500, 5200]) * np.maximum(0, np.sin(2 * np.pi * np.cumsum(slow(d, 3, f * .6, f * 1.4)) / SR)) ** 2 * env(d, .1, .25) + .5 * paper(d, .8, 26))

# ------------------------------------------------------------------ rooms
def ir(kind):
    r = np.random.default_rng(11); n = int(2.4 * SR); h = np.zeros((n, 2)); h[0] = 1.
    def tail(t60, g, a, lo, hi): t = np.arange(n) / SR; x = r.normal(size=(n, 2)) * np.exp(-6.9 * t / t60)[:, None] * np.clip((t - a) / .012, 0, 1)[:, None]; x = filt(filt(x, "low", hi), "high", lo); return x * g / np.sqrt((x ** 2).sum(0))
    if kind == "square":                                    # colonnade in front, wall to the left, wall behind
        for d, g, p in ((.052, .20, -.5), (.118, .22, .4), (.171, .20, -.7), (.262, .13, .6), (.351, .10, -.2), (.468, .06, .3)): i = int(d * SR); w = r.normal(size=(int(.018 * SR), 2)) * np.exp(-np.arange(int(.018 * SR)) / (.005 * SR))[:, None]; h[i:i + len(w)] += w * g * np.array([1 - p, 1 + p]) / np.sqrt((w ** 2).sum(0)) 
        h += tail(1.7, .34, .05, 180, 3600)
    elif kind == "car":
        for d, g in ((.0021, .34), (.0034, -.26), (.0052, .20), (.0083, .12)): h[int(d * SR)] += g * np.array([1, .8])
        h += tail(.13, .22, .002, 120, 2600)
    elif kind == "wall":                                    # they talk to a stone one metre away
        for d, g in ((.0061, .42), (.0094, .20), (.139, .06), (.262, .05)): h[int(d * SR)] += g * np.array([.9, 1])
        h += tail(1.3, .15, .03, 200, 3000)
    elif kind == "ground": h[int(.0011 * SR)] += .45; h += tail(1.5, .13, .05, 200, 3200)
    return h
_IR = {}
def room(x, kind, wet=1.):
    if kind not in _IR: _IR[kind] = ir(kind)
    h = _IR[kind].copy(); h[1:] *= wet; x = x if x.ndim == 2 else np.stack([x, x], 1); return np.stack([fftconvolve(x[:, c], h[:, c]) for c in (0, 1)], 1)
def eq(x, space):
    if space == "bag": return filt(filt(x, "low", 1500, 2), "high", 90) * 1.25
    if space == "car_far": return filt(filt(x, "band", [240, 3600], 2), "low", 4200) * 1.2
    return x

# ------------------------------------------------------------------ the film
CUT = 3.62                                                                      # the instant Lidia stops crying
def _tears(a, b, _x=[]):
    if not _x:
        x, sr = sf.read(str(AUDIO / "pianto.wav"), dtype="float64"); x = x.mean(1) if x.ndim > 1 else x; g = np.gcd(sr, SR); _x.append(resample_poly(x, SR // g, sr // g))
    y = _x[0][int(a * SR):int(b * SR)].copy(); n = int(.006 * SR); y[:n] *= np.linspace(0, 1, n); y[-n:] *= np.linspace(1, 0, n); return y
def crying():
    """Lidia's performance for the opening, cut to the frame: three gasps, one long wail, and nothing."""
    o = np.zeros(int(CUT * SR)); g, w = _tears(.47, 1.36), _tears(2.86, 5.59); o[:len(g)] += g * 1.9; o[-len(w):] += w; return norm(o)
def sniff(): return norm(_tears(6.0, 6.78))
def events():
    E = []; e = lambda t, x, db, pan=0., space="car", wet=1.: E.append((t, x, db, pan, space, wet))
    e(0., crying(), 1.5, -.04, "car", .22); e(5.88, sniff(), -21, -.05)                          # an audition: the grief stops with the breath of a switch
    e(6.20, match(), -9, .1); e(8.05, crackle(1.15), -17, -.05); e(8.02, breath_(1.0, False, 1.15), -29); e(9.40, filt(ns(.22) * env(.22, .02, .15), "band", [300, 2600]) * .5, -22, .15); e(9.52, breath_(.52, True, 1.15), -20)
    e(11.02, breath_(.42, True, 1.15), -27, -.25); e(11.10, leather(.6, 260), -29, -.3); e(12.10, leather(.4, 330), -31, .3); e(15.10, clasp(False), -25, .0); e(15.28, leather(.4, 240), -30, -.2)
    e(22.12, clasp(True), -14, .05); e(22.35, leather(.5, 420), -24)
    for t, g in ((22.62, -11), (22.95, -9.5), (23.28, -9)): e(t, note_snap(), g, R.uniform(-.15, .15))
    e(24.12, paper(.62, 1.3, 90), -11); e(24.40, leather(.4, 480), -25)
    e(27.02, clasp(True), -10, 0, "bag"); e(27.25, leather(.8, 210), -17, 0, "bag"); e(28.05, cloth(.8, 1400), -17, .1, "bag"); e(28.55, click(1700, .005, 640), -20, .2, "bag"); e(29.42, paper(.45, .8, 24), -15, 0, "bag"); e(30.5, cloth(.6, 1600), -22, 0, "bag")
    e(32.30, paper(.4, .7, 18), -20); e(33.86, click(900, .006, 330, .05), -23); e(34.2, cloth(.7, 3400), -31)
    e(37.75, leather(.6, 260), -28, -.3); e(38.10, click(2100, .004, 980), -21, .05); e(38.32, cloth(.22, 3000), -29); e(45.72, click(1900, .005, 860), -21, .05); e(42.7, leather(.8, 230), -31, .3); e(43.62, breath_(.35, False, 1.2), -31, -.2)
    e(46.12, click(3100, .003, 1500), -21, .1); e(46.24, click(2700, .003, 1300), -23, -.05); e(46.93, cloth(.2, 3600), -29); e(48.7, breath_(.9, True, .95), -31)
    # the square
    for t in (50.1, 53.6): e(t, bell(), -31, -.6, "square", 1.6)
    for k in range(16):                                                                        # fourteen people who are not in step
        p, h, ph, z = 1.02 + R.uniform(-.05, .05), ("heel" if k % 2 else "flat"), R.uniform(0, .5), R.uniform(-9, 0); t = 49.75 + ph
        while t < 58.35: e(t + R.normal(0, .015), step(h, R.uniform(.7, 1)), (-35 if t < 56.25 else -31) + z * .6, np.interp(t, [49.75, 58], [.45, -.25]) + R.uniform(-.3, .3), "square"); t += p / 2 * 1.0
    e(51.2, flutter(1.5, 13), -24, .2, "square"); e(53.0, flutter(1.8, 16), -22, -.1, "square"); e(55.0, paper(.7, .8, 30), -26, -.3, "square")
    t = 55.95
    while t < 58.0: e(t, step("heel"), -13 - 5 * (56.25 - t > 0), np.interp(t, [55.9, 58], [-.55, .05]), "square"); t += .182 + R.uniform(-.01, .01)
    e(58.05, thud(95, .5, .8), -13, .05, "square"); e(58.10, cloth(.5, 2200), -21, 0, "square"); e(58.2, paper(.6, .4, 26), -25, 0, "square"); e(57.75, breath_(.4, False, 1.2), -25, 0, "ground"); e(60.45, breath_(.55, False, 1.25), -21, 0, "ground"); e(62.75, breath_(.5, False, 1.2), -23, 0, "ground")
    for t, g in ((63.12, -20), (63.42, -21), (63.70, -20)): e(t, click(2300, .003, 1250, .04), g, .05, "ground", .3)
    e(67.02, cloth(.35, 4200), -27, 0, "ground"); e(67.30, click(1900, .004, 420, .06), -15, 0, "ground", .5); e(68.98, breath_(.16, True, 1.9), -19, .1, "ground")
    e(71.2, breath_(.55, False, 1.25), -20, 0, "square"); e(71.7, cloth(.8, 1900), -24, 0, "square"); e(72.38, thud(110, .35, .9), -17, .05, "square"); e(72.70, thud(62, .7, .7), -9, -.05, "square"); e(72.78, cloth(.4, 1800), -18, 0, "square"); e(72.97, thud(180, .2, 1.4), -19, -.3, "square"); e(73.24, shoe(), -11, .35, "square")
    # Alberto walks out of the picture
    t = 76.55; i = 0
    while t < 84.9: e(t + R.normal(0, .01), step("flat", R.uniform(.85, 1)), np.interp(t, [76.5, 80, 83.9, 84, 84.9], [-24, -28, -33, -22, -23]), np.interp(t, [76.5, 84], [.1, .55]) if t < 84 else 0, "square", 1. if t < 84 else .6); t += .53
    e(85.16, thud(170, .16, 1.6), -23, -.05, "wall"); e(85.4, breath_(1.1, False, .75), -23, 0, "wall"); e(86.62, cloth(.55, 2400), -20, 0, "wall"); e(86.95, flutter(1.25, 11), -19, .1, "wall"); e(87.55, breath_(.32, False, .8), -22, 0, "wall"); e(87.95, breath_(.26, False, .8), -23, 0, "wall"); e(88.35, breath_(.9, True, .75), -21, 0, "wall")
    e(89.0, flutter(.5, 12), -20, 0, "ground"); e(89.55, click(1300, .006, 520, .08), -10, 0, "ground"); e(89.57, paper(.22, .9, 12), -15, 0, "ground"); e(90.6, cloth(.8, 1500), -26, -.3, "ground"); e(91.45, leather(.7, 520), -20, -.1, "ground"); e(92.22, paper(.35, .9, 14), -15, 0, "ground"); e(92.5, norm(filt(ns(.4) * env(.4, .05, .25), "band", [1500, 6000])), -27, 0, "ground")
    e(94.15, paper(.55, .9, 26), -18, 0, "wall"); e(97.6, breath_(.7, False, .95), -30, 0, "wall")
    e(105.72, leather(.35, 480), -27, -.1, "wall"); e(106.0, paper(.35, .7, 14), -21, .05, "wall"); e(107.05, click(2300, .003, 1150, .05), -27, .1, "wall"); e(107.4, cloth(.9, 2600), -29, 0, "wall"); e(108.95, click(2500, .003, 1350), -22, .1, "wall"); e(109.05, click(2100, .003, 1100), -24, .05, "wall")
    e(113.2, cloth(.6, 1800), -27, -.2, "wall"); e(114.0, cloth(.7, 1700), -25, .2, "wall")
    for t0, k, g in ((114.75, "heel", -25), (114.82, "flat", -25)):
        t = t0
        while t < 119.0: e(t, step(k, R.uniform(.8, 1)), g - 3.2 * (t - 114.7) - (5 if t > 117 else 0), .15, "square"); t += .60
    return E

def bed():
    """Air: wind in stone and in cypresses, cicadas, a road somewhere behind the hills. Returns outside and inside versions."""
    r = R; d = DURATION; out = np.zeros((N, 2)); g1, g2 = slow(d, .22, .25, 1, 1.5), slow(d, .35, .1, 1, 2.)
    for c in (0, 1): lo = filt(ns(d), "band", [70, 420], 1) * g1 * .55; mid = filt(ns(d), "band", [500, 1900], 1) * np.roll(g1, int(.4 * SR)) ** 2 * .22; hiss = filt(ns(d), "band", [2200, 7800], 1) * g2 ** 2 * .10; out[:, c] = lo + mid + hiss
    road = np.stack([filt(ns(d), "low", 150, 2)] * 2, 1) * slow(d, .08, .1, 1)[:, None] * .5; cic = np.zeros((N, 2))
    for k, (f, rt, p) in enumerate(((4650, 118, -.7), (5230, 141, .5), (4980, 96, .9), (6150, 163, -.2), (5600, 127, .1))): x = cicada(d, f, rt, 40 + k) * slow(d, .16, 0, 1, 2.2); cic += np.stack([x * (1 - p), x * (1 + p)], 1) * .5
    cic /= np.sqrt((cic ** 2).mean()) / .1; w = out / np.sqrt((out ** 2).mean()) * .1; return w, cic, road / np.sqrt((road ** 2).mean()) * .1
SCENE = [(0, 4, -52, -70, -60), (4, 9, -44, -52, -48), (9, 16, -41, -48, -46), (16, 22, -27, -27, -36), (22, 25, -42, -50, -46), (25, 27, -60, -60, -60), (27, 32.25, -46, -58, -50), (32.25, 49.75, -41, -48, -46), (49.75, 56.55, -26, -37, -38), (56.55, 63, -27, -36, -39), (63, 71, -29, -40, -42), (71, 76, -26, -33, -40), (76, 84, -25, -36, -42), (84, 94, -24, -40, -42), (94, 99, -25, -40, -44), (99, 112.5, -25, -36, -42), (112.5, 117, -23, -30, -38), (117, 119, -25, -28, -38), (119, 120, -90, -90, -90)]      # dB: wind, cicadas, road (rms)
def curve(j, fade=.012):
    a = np.zeros(N)
    for s in SCENE: i0, i1 = int(s[0] * SR), int(s[1] * SR); a[i0:i1] = 10 ** ((s[2 + j] + 20) / 20)
    n = int(fade * SR); return np.convolve(np.pad(a, n, "edge"), np.ones(2 * n + 1) / (2 * n + 1), "valid")
BLACK, DIR = 118.99, AUDIO                                                                    # when the last picture goes, every noise goes with it
def make():
    o = np.zeros((N + 3 * SR, 2)); bus = {}
    for t, x, db, pan, sp, wet in events():
        key = (sp, wet); b = bus.setdefault(key, np.zeros((N + SR * 8, 2))); a = (np.clip(pan, -1, 1) + 1) * np.pi / 4; y = np.stack([x * np.cos(a), x * np.sin(a)], 1) * 1.2 * 10 ** (db / 20); i = int(t * SR); b[i:i + len(y)] += y[:len(b) - i]
    for (sp, wet), b in bus.items(): y = room(b, "car", .7) if sp == "bag" else room(b, sp, wet); y = eq(y, sp); n = min(len(y), len(o)); o[:n] += y[:n]
    fx = o[:N]; k = int(BLACK * SR); fx[k:] *= np.exp(-np.arange(N - k) / (.02 * SR))[:, None]; w, c, r = bed(); air = w * curve(0)[:, None] + c * curve(1)[:, None] + r * curve(2)[:, None]
    sf.write(DIR / "foley.wav", fx, SR, "PCM_24"); sf.write(DIR / "ambience.wav", air, SR, "PCM_24"); return fx, air
if __name__ == "__main__":
    fx, air = make(); q = lambda x, a, b: round(20 * np.log10(np.sqrt((x[int(a * SR):int(b * SR)] ** 2).mean()) + 1e-9), 1); print([(a, b, q(fx, a, b), q(air, a, b)) for a, b in ((0, 4), (4, 9), (16, 22), (22, 25), (49.75, 56), (63, 71), (72, 74), (74, 76), (89, 91), (99, 106))], np.abs(fx).max(), np.abs(air).max())
