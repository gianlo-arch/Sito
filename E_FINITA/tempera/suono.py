"""Everything one hears in È FINITA. One tune only, Offenbach's, at five different speeds. python suono.py OUT.wav"""
import sys; OUT_ = sys.argv[1]; sys.argv = ["", "/dev/null"]
import numpy as np, soundfile as sf, math
from pathlib import Path
from corto import SHOTS, LINES, TOTAL, VOCI, parla, T_, N_, TF, ease
SR = 48000; N = int((TOTAL + .5) * SR); rg = np.random.default_rng(4); from scipy.signal import butter, sosfilt, fftconvolve
FR = Path(__file__).resolve().parents[1] / "frames"; BUS = {k: np.zeros((N, 2), np.float32) for k in ("voce", "musica", "fatti", "aria", "sotto")}
def flt(x, a=None, b=None): return sosfilt(butter(2, [a, b], "band", fs=SR, output="sos") if a and b else butter(2, a or b, "high" if a else "low", fs=SR, output="sos"), x, axis=0)
def put(bus, t, x, g=1., pan=0.):
    i = int(t * SR); x = x if x.ndim == 2 else x[:, None] * [math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4)]
    if i < 0: x = x[-i:]; i = 0
    x = x[:max(0, N - i)]; BUS[bus][i:i + len(x)] += (g * x).astype(np.float32)
tt = lambda d: np.arange(int(d * SR)) / SR
def noise(d, a, b, q=0.): return flt(rg.normal(0, 1, int(d * SR)), a, b) * np.exp(-tt(d) * q)
def fade(x, a, b): n = len(x); e = np.minimum(1, np.arange(n) / (a * SR + 1)) * np.minimum(1, (n - np.arange(n)) / (b * SR + 1)); return x * (e if x.ndim == 1 else e[:, None])
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def piano(m, d, v=1.): t = tt(d + 1.4); f = hz(m); return sum((1 / k ** 1.5) * np.sin(2 * np.pi * f * k * math.sqrt(1 + .0004 * k * k) * t) * np.exp(-t * (1.1 + .55 * k) * (f / 262) ** .4) for k in range(1, 9)) * np.minimum(1, t / .004) * np.where(t < d, 1, np.exp(-(t - d) * 5)) * v
def archi(m, d, v=1.): t = tt(d + .5); o = sum(sum((1 / k ** 1.35) * np.sin(2 * np.pi * hz(m + c) * k * t + .10 * k * np.sin(2 * np.pi * 5.2 * t + c * 9) * np.minimum(1, t / .7) + c * 40) for k in range(1, 9)) for c in (-.07, .0, .06)) / 3; return fade(flt(o, None, 3200), .22, .5) * v
def marimba(m, d=.4): t = tt(d); f = hz(m); return (np.sin(2 * np.pi * f * t) * np.exp(-t * 11) + .3 * np.sin(2 * np.pi * f * 3.9 * t) * np.exp(-t * 40)) * np.minimum(1, t / .002)
def goccia(f=1100, s=0): t = tt(.35); return np.sin(2 * np.pi * np.cumsum(f * (1 + 1.1 * np.minimum(1, t / .05) ** 2)) / SR) * np.exp(-t * 26) * np.minimum(1, t / .002) + .25 * np.r_[noise(.02, 3000, 9000, 160), np.zeros(len(t) - int(.02 * SR))]
def tonfo(f=90, q=22, d=.3): t = tt(d); return np.sin(2 * np.pi * (f * t + 14 * (1 - np.exp(-t * 30)) / 10)) * np.exp(-t * q)
def acqua(d, v=1.):                                                                 # many small bubbles
    o = np.zeros(int((d + .3) * SR))
    for u in np.sort(rg.uniform(0, 1, int(26 * d * v))): f = rg.uniform(350, 1500); t = tt(rg.uniform(.02, .07)); x = np.sin(2 * np.pi * f * (t + 5 * t * t)) * np.sin(np.pi * t / t[-1]) ** 2 * rg.uniform(.2, 1); i = int(u * d * SR); o[i:i + len(x)] += x[:len(o) - i]
    return o
def lento(x, d):
    """Stretched to d seconds, same pitch."""
    import subprocess; k = max(.5, min(1., (len(x) / SR / d) ** .5)); return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af", f"atempo={k:.3f},atempo={k:.3f}", "-f", "f32le", "-"], input=x.astype(np.float32).tobytes(), capture_output=True).stdout, np.float32)
def tuffo(up): d = 1.1; x = noise(d, 250, 3500, 3.2 if up else 5.) * np.minimum(1, tt(d) / (.03 if up else .25)); return x * .5 + np.pad(acqua(d, 2.) * .25, (0, 0))[:len(x)]
MEL = [(74, 2), (76, .5), (79, .5), (78, .5), (76, .5), (81, 1), (81, 1), (81, .5), (83, .5), (78, .5), (79, .5), (76, 1), (76, 1), (76, .5), (79, .5), (78, .5), (76, .5), (74, .5), (81, .5), (76, .5), (78, .5), (74, 2)]; ARM = [(50, (57, 62, 66)), (45, (57, 61, 67)), (50, (57, 62, 66)), (50, (57, 62, 66)), (45, (57, 61, 64)), (45, (55, 61, 64)), (50, (57, 62, 66)), (50, (57, 62, 66))]
def tema(t0, q, ins, g, end=99., tr=0, harm=True, pan=0.):
    b = 0.
    for m, d in MEL:
        if b * q < end: put("musica", t0 + b * q, ins(m + tr, d * q * .96), g, pan)
        b += d
    if harm:
        for i, (ro, ch) in enumerate(ARM):
            if i * 2 * q < end: put("musica", t0 + i * 2 * q, ins(ro + tr, 1.9 * q), g * .7, -.2); [put("musica", t0 + (i * 2 + k_) * q, ins(m + tr, 1.0 * q), g * .28, .25) for k_ in (.5, 1., 1.5) for m in ch]
def giu_(t0, t1, dst="aria"): i, j = int(t0 * SR), int(t1 * SR); return slice(i, j)
C = sf.read(FR / "cancan.wav")[0]; k_ = next(q for q in SHOTS if q["kind"] == "GUERRA"); W = k_["g"]; put("musica", W, fade(C[15 * SR:], .02, .1), 1.); TV = flt(flt(C[17 * SR:27 * SR], 150, 700), None, 620)
# the air of each place
T = np.arange(N) / SR; n1 = flt(rg.normal(0, 1, (N, 2)), 60, 420); n2 = flt(rg.normal(0, 1, (N, 2)), 2500, 9000); wind = np.zeros(N); bagno = np.ones(N); schiu = np.zeros(N); lav = np.zeros(N)
for q in SHOTS:
    s, e = int(q["g"] * SR), int((q["g"] + q["dur"]) * SR); k = q["kind"]
    if k == "ALPI": wind[s:e] = 1; bagno[s:e] = np.clip((T[s:e] - q["lines"][0]["t"] - .8) / 1.6, 0, 1); wind[s:e] = 1 - .85 * bagno[s:e]
    if k == "MONTI": wind[s:e] = .75; bagno[s:e] = 0
    if k in ("SOTTO", "NERO", "FINE"): bagno[s:e] = 0
    if k == "OBLO": lav[s:e] = np.clip((T[s:e] - q["g"] - .6) / .9, 0, 1); bagno[s:e] = .4
sm_ = lambda x, a=.12: np.convolve(x[::480], np.ones(max(1, int(a * 100))) / max(1, int(a * 100)), "same").repeat(480)[:N] if len(x[::480]) * 480 >= N else x
wind, bagno, lav = (sm_(x) for x in (wind, bagno, lav)); gust = .6 + .4 * np.sin(T * .9) * np.sin(T * .37 + 1); BUS["aria"] += (n1 * .010 * bagno[:, None] + n2 * .0022 * bagno[:, None] + flt(rg.normal(0, 1, (N, 2)), 260, 900) * (.10 * wind * gust ** 2)[:, None]).astype(np.float32)
drum = np.sin(2 * np.pi * 49 * T) * (.6 + .4 * np.sin(2 * np.pi * 2.6 * T)) + .5 * flt(rg.normal(0, 1, N), 90, 700) * (.5 + .5 * np.sin(2 * np.pi * 1.3 * T) ** 6) * 2; BUS["aria"] += (drum * .10 * lav)[:, None].astype(np.float32)
x = rg.uniform(0, TOTAL, int(TOTAL * 9))
for u in x: b = bagno[min(N - 1, int(u * SR))]; b > .3 and put("aria", u, marimba(rg.uniform(98, 118), .03), .010 * b, rg.uniform(-.8, .8))
u = 6.
while u < TOTAL: put("aria", u, fade(acqua(rg.uniform(.5, 1.2), .5), .1, .2), .030 * bagno[int(min(u * SR, N - 1))], rg.uniform(-.6, .6)); u += rg.uniform(3, 8)
for j, u in enumerate(np.arange(.5, 5.6, .47)): put("aria", u + rg.uniform(0, .15), flt(sum(a * np.sin(2 * np.pi * f * tt(1.)) * np.exp(-tt(1.) * z) for f, a, z in ((620, 1, 7), (1510, .5, 11), (2320, .3, 16))), 300, None), .022 * rg.uniform(.4, 1) * (1 if u < 3.6 else .4), .5 + .3 * math.sin(j))
# the facts
P = lambda t, f=1100, g=.34, pan=0.: put("fatti", t, goccia(f), g, pan)
for q in SHOTS:
    g, k, d = q["g"], q["kind"], q["dur"]
    if k == "GOCCIA": P(g + q["fall"] + .30)
    if k == "RUBIN": P(g + d - .95 + .30, 900)
    if q.get("giu"): put("fatti", g + d - 1.6, tuffo(False), .22, -.6 if q["giu"] == "A" else .6)
    if q.get("su"): put("fatti", g + .1, tuffo(True), .30, -.6 if q["su"] == "A" else .6)
    if k == "TELEFONO": [put("fatti", g + a, fade(np.sign(np.sin(2 * np.pi * 172 * tt(b))) * .3 + noise(b, 150, 900) * .3, .01, .02), .16) for a, b in ((1.45, .5), (2.15, .45))]
    if k == "SPACCATO":
        dn = q["lines"][2]["at"] + q["lines"][2]["dur"] - 1.3; G2 = 9810 * .73; a = math.sqrt(2 * 214 / G2); b = math.sqrt(2 * 748 / G2)
        for j in range(-1, int(d / 1.15) + 1):
            u = j * 1.15 + a
            if u > 0 and u < dn + 1.4: P(g + u, 1250, .20)
            u = j * 1.15 + .34 + b
            if u > dn + 1.: put("fatti", g + u, tonfo(210, 34, .2) + noise(.2, 600, 3000, 60) * .5, .30)
        x = np.r_[TV, TV[: int(2 * SR)]]; n = int((d - dn - 1.) * SR); put("musica", g + dn + 1., fade(x[:n], 1.5, .25), .55, .5)
    if k == "SOTTO":
        x = flt(rg.normal(0, 1, (int(d * SR), 2)), 40, 220) * .12; put("sotto", g, fade(x, .08, .1)); [put("sotto", g + v, flt(acqua(.5, 1.5), None, 900), .20, rg.uniform(-.7, .7)) for v in np.arange(.2, d - .5, .6)]; put("sotto", g + 4.15, marimba(76, .3), .30)
        z = VOCI / "T_ti-amo.wav"
        if z.exists(): v = lento(sf.read(z)[0], 2.0); put("sotto", g + 1.52, flt(flt(v, 80, 420), None, 480), 2.6)
        else: [put("sotto", g + c - .16, fade(flt(np.sign(np.sin(2 * np.pi * f * tt(.34))), 90, 330), .08, .12), .16) for c, f in ((1.7, 112), (2.5, 126), (3.3, 104))]
        tema(g + .3, .62, lambda m, d_: flt(piano(m, d_), None, 900), .05, d - .6, -12, False)
    if k == "MANOTEL": [put("fatti", g + v, noise(.03, 1500, 7000, 150), .10) for v in (1.2, 1.75)]
    if k == "MANOTEL" or k == "DUETEL":
        a, b = (g + d - 1.35, g + d) if k == "MANOTEL" else (g + .12, g + d - 1.45); u = a; j = 0
        while u < b: m, l = [(86, 1), (86, 1), (88, .5), (91, .5), (90, .5), (88, .5), (93, 1), (93, 1)][j % 8]; put("fatti", u, marimba(m), .13, -.3); k == "DUETEL" and j % 4 < 2 and put("fatti", u, fade(np.sign(np.sin(2 * np.pi * 168 * tt(.2))), .01, .02), .035, .4); u += l * .24; j += 1
    if q.get("palla"): put("fatti", g + q["palla"], noise(.16, 300, 1800, 22), .10, .6); put("fatti", g + q["palla"] + TF, noise(.14, 180, 1400, 30), .5, -.6)
    if k == "GUERRA": t = tt(.3); put("fatti", g + 9.75 + TF, (np.sin(2 * np.pi * 640 * t) + .6 * np.sin(2 * np.pi * 1730 * t)) * np.exp(-t * 30), .42, -.6); put("fatti", g + 9.75 + TF * 3.1, tuffo(False)[:int(.6 * SR)], .15, -.2)
    if q.get("neve"): [put("fatti", g + v, tonfo(74, 16) + tonfo(148, 30) * .5 + noise(.3, 80, 500, 30) * .4, .55) for v in (1.0, 1.34, 1.68)]
    if k == "MIGNOLI": [put("fatti", g + d - 1.0 + o, np.sin(2 * np.pi * f * tt(2.)) * np.exp(-tt(2.) * 2.6) + .4 * np.sin(2 * np.pi * f * 2.76 * tt(2.)) * np.exp(-tt(2.) * 6), .09, .1) for o, f in ((0, 659.3), (.45, 523.3))]; tema(g + .5, .78, piano, .075, d - 2.2)
    if k == "MONTI": tema(g + .4, .62, archi, .055, d - 1.2, -5)
    if k == "NERO": P(g + .45, 1000, .4)
    if k == "FINE":
        for i in range(8): u = g + .5 + .26 * i; t = tt(.2); put("fatti", u, fade(np.sin(2 * np.pi * np.cumsum(1900 + 500 * np.sin(t * 40 + i)) / SR) * .3 + noise(.2, 2500, 7000) * .4, .03, .05), .035, -.4 + .1 * i)
        [put("musica", g + 2.75 + .1875 * b * 2, piano(m, .15 if j < 6 else 1.2) + .5 * piano(m + 12, .15 if j < 6 else 1.2), .11) for j, (m, b) in enumerate(((74, 0), (81, .5), (76, 1), (78, 1.5), (74, 2), (57, 2), (50, 2)))]
for l in LINES:
    p = VOCI / (l["id"] + ".wav")
    if p.exists():
        v = sf.read(p)[0]; v = v if v.ndim == 1 else v.mean(1); q = next(x for x in SHOTS if x["g"] <= l["t"] < x["g"] + x["dur"]); far = l["who"] == "VOCE"; put("voce", l["t"], flt(v, 180, 1300) * 1.2 if far else v, 1., 0. if far else (-.22 if l["who"] == T_ else .22) * (1 if q["kind"] == "BAGNO" else .4))
ri = sf.read(VOCI / "RISO.wav")[0]; h = len(ri) // 3
for u, x, pan, v in ((.9, ri, 0., .8), (4.6, ri[2 * h:], -.35, .7), (5.5, ri[:h], -.2, .6), (7.4, np.r_[ri[h:2 * h], ri[:h]], .1, .55), (10.25, ri, 0., .9)): put("voce", W + u, fade(x, .01, .08), v, pan)
ir = rg.normal(0, 1, (int(.8 * SR), 2)) * np.exp(-np.arange(int(.8 * SR)) / SR * 8.5)[:, None]; ir /= np.sqrt((ir ** 2).sum(0)); rev = lambda X: np.stack([fftconvolve(flt(X[:, c], 250, 5200), ir[:, c])[:N] for c in (0, 1)], 1)
vo = BUS["voce"]; e = np.sqrt(sosfilt(butter(1, 3, "low", fs=SR, output="sos"), (vo ** 2).sum(1))); duck = 1 - .55 * np.clip(e / .05, 0, 1)[:, None]
X = vo + .13 * rev(vo) + BUS["musica"] * duck + .10 * rev(BUS["musica"]) + BUS["fatti"] + .30 * rev(BUS["fatti"]) + BUS["aria"] * (.6 + .4 * duck) + BUS["sotto"]; i = int(TOTAL * SR); X = np.tanh(X * 1.05); X[i:] = 0; sf.write(OUT_, X[:i], SR, subtype="PCM_16"); print("picco", round(float(np.abs(X).max()), 3), "rms", [round(float(np.sqrt((z ** 2).mean())), 4) for z in np.array_split(X[:i], 12)])
