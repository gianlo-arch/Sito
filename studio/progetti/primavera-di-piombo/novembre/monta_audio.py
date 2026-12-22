#!/usr/bin/env python3
"""Primavera di piombo, versione di novembre corretta: audio.

Musica ed effetti restano quelli di novembre; le voci vecchie vengono tolte
sottraendo la presa diretta di ogni scena, e al loro posto entrano quelle rifatte.
Uso: monta_audio.py CARTELLA
"""
import glob, subprocess, sys
from pathlib import Path
import numpy as np

R = Path(sys.argv[1]).resolve(); SR = 48000; FPS = 24; DUR = 2877 / FPS

def leggi(f, filtro="anull", ch=2):
    d = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-af", filtro, "-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(d, np.float32).reshape(-1, ch).astype(np.float64)

F = leggi(R / "79703587.mp4"); N = int(DUR * SR); F = np.pad(F, ((0, max(0, N - len(F))), (0, 0)))[:N]
Vt = leggi(R / "audio/tutte_voc.flac"); Nt = leggi(R / "audio/tutte_novoc.flac"); Fn = leggi(R / "audio/film_novoc.flac")
Fn = np.pad(Fn, ((0, max(0, N - len(Fn))), (0, 0)))[:N]
# clip: secondo d'inizio nel film, secondo d'inizio nel nastro delle voci, durata
CLIP = {"911a7d98": (17.7917, 0, 11.0), "ecd15d5e": (32.8333, 14.976, 11.968), "a3820e81": (44.875, 26.944, 14.976),
        "af85e0dd": (59.9167, 41.92, 14.976), "9cfbba44": (74.9583, 56.896, 9.952), "2bafb8c8": (85.0, 66.848, 14.976), "9f5e4d64": (100.0417, 81.824, 14.976)}

def finestra(n, a, b, sf=.04):
    t = np.arange(n) / SR
    return np.clip(np.minimum((t - a) / sf + 1, (b - t) / sf + 1), 0, 1)

def media(x, n):
    """media mobile centrata su n campioni"""
    c = np.cumsum(np.pad(x, (n // 2 + 1, n - n // 2 - 1))); return np.maximum((c[n - 1:] - np.concatenate([[0], c[:-n]]))[:len(x)] / n, 0)

def media_s(x, n):
    return media(np.maximum(x, 0), n) - media(np.maximum(-x, 0), n)

def banda(x, lo=250, hi=5000):
    X = np.fft.rfft(x, axis=0); f = np.fft.rfftfreq(len(x), 1 / SR); X[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(X, len(x), axis=0)

def volume(a, f, tratti, n=2400):
    """rapporto film/clip nelle finestre da 50 ms piu' energiche dei tratti indicati"""
    x, y = banda(a, 300, 5000), banda(f, 300, 5000); r = []
    for p, q in tratti:
        for i in range(max(0, int(p * SR)), min(len(a), int(q * SR)) - n, n):
            e = (x[i:i + n] ** 2).sum(); r.append((e, (x[i:i + n] * y[i:i + n]).sum() / (e + 1e-9)))
    r = np.array(sorted(r, reverse=True)[:max(6, len(r) // 3)]); m = np.median(r[:, 1]); return m, np.median(np.abs(r[:, 1] - m))

def allinea(a, i, m):
    """tratto di presa diretta lungo m che combacia al campione col film dal campione i (indice nella clip, indice nel film)"""
    i, j = i; f = F[j:j + m].mean(1); k0 = max(0, i - 480); x = a[k0:i + m + 480].mean(1); n = 2 ** int(np.ceil(np.log2(len(x) + m)))
    c = np.fft.irfft(np.fft.rfft(x, n) * np.conj(np.fft.rfft(f, n)), n)[:961]; lag = k0 + int(np.argmax(c)) - i
    return lag if abs(lag) <= 6 else 0

letto = F.copy(); effetti = {}
# tratti con le vecchie voci (secondi del film)
VOCI = [("911a7d98", 18.4, 21.45), ("911a7d98", 21.75, 22.75), ("911a7d98", 25.3, 28.46),
        ("ecd15d5e", 43.35, 44.875), ("a3820e81", 44.875, 49.35), ("a3820e81", 57.8, 59.5),
        ("af85e0dd", 69.0, 70.4), ("af85e0dd", 70.9, 72.1), ("2bafb8c8", 90.4, 93.1),
        ("9f5e4d64", 107.6, 111.0)]
for c, (o, tn, d) in CLIP.items():
    a = leggi(glob.glob(str(R / f"src/*_{c}.mp4"))[0])[:int(d * SR)]; i0 = round(o * SR); L = min(len(a), N - i0); a = a[:L]
    # le tracce separate vengono riallineate al campione
    nn, vv = [np.pad(x[int(tn * SR):int(tn * SR) + L + 4800], ((0, 4800), (0, 0))) for x in (Nt, Vt)]
    s = (nn + vv)[:L].mean(1); X = np.fft.irfft(np.fft.rfft(a.mean(1), 2 * L) * np.conj(np.fft.rfft(s, 2 * L))); k = int(np.argmax(X)); k = k - 2 * L if k > L else k
    vv = np.roll(vv, k, 0)[:L]; nn = np.roll(nn, k, 0)[:L]
    # volume della presa diretta: mediana sui momenti in cui la voce e' forte
    t = [(p, q) for cc, p, q in VOCI if cc == c] or [(o, o + L / SR)]; g, disp = volume(a, F[i0:i0 + L], [(p - i0 / SR, q - i0 / SR) for p, q in t])
    print(c, "guadagno %.3f +- %.3f" % (g, disp), "lag", k)
    effetti[c] = (i0, g, nn, vv, a)
for c, p, q in VOCI:
    i0, g, nn, vv, a = effetti[c]; L = len(a); j = int(p * SR) - i0; m = min(L, int(q * SR) - i0) - j
    lag = allinea(a, (max(j, 0), i0 + max(j, 0)), m + min(j, 0)); b = np.roll(a, -lag, 0)
    g, d = volume(b, F[i0:i0 + L], [(p - i0 / SR, q - i0 / SR)])
    # via tutta la presa diretta vecchia: sotto le battute nuove resta solo la musica
    prima = banda(letto[i0 + max(j, 0):i0 + j + m]); letto[i0:i0 + L] -= g * b * finestra(L, p - i0 / SR, q - i0 / SR)[:, None]
    dopo = banda(letto[i0 + max(j, 0):i0 + j + m]); print("  %s %6.2f scarto %+d volume %.3f +- %.3f  residuo %.1f dB" % (c, p, lag, g, d, 20 * np.log10(dopo.std() / prima.std())))
# la battuta fuori campo sul barista non viene dalla clip: qui si usa la separazione del film
w = finestra(N, 28.50, 32.80)[:, None]; letto = letto * (1 - w) + Fn * w

# triello: musica pura e suoni delle dita spostati dopo il «Tre»
A, Z = 1726 / FPS, 1836 / FPS
mus = F.copy()
for c in ("af85e0dd", "9cfbba44"):
    # dove il film era limitato (colpi, scatti) il volume si misura istante per istante
    i0, g, nn, vv, a = effetti[c]; a = np.roll(a, -2 if c == "af85e0dd" else 0, 0); f = F[i0:i0 + len(a)]; x, y = banda(a, 150, 9000), banda(f, 150, 9000)
    den = media((x * x).sum(1), 960); num = media_s((x * y).sum(1), 960); lam = .6 * den.mean()
    mus[i0:i0 + len(a)] -= np.clip((num + lam * g) / (den + lam), 0, g * 1.05)[:, None] * a
def pezzo(c, ini, dur, dove):
    i0, g, nn, vv, a = effetti[c]; x = .55 * np.tanh(g * nn[int(ini * SR):int((ini + dur) * SR)] / .55); f = int(.008 * SR)
    x[:f] *= np.linspace(0, 1, f)[:, None]; x[-f:] *= np.linspace(1, 0, f)[:, None]; j = round(dove * SR); mus[j:j + len(x)] += x
pezzo("af85e0dd", 8.75 + 131 / 24, 20 / 24, 1768 / 24)
pezzo("af85e0dd", 8.75 + 80 / 24, 8 / 24, 1816 / 24); pezzo("af85e0dd", 8.75 + 90 / 24, 6 / 24, 1824 / 24); pezzo("af85e0dd", 8.75 + 100 / 24, 6 / 24, 1830 / 24)
w = finestra(N, A, Z, .015)[:, None]; letto = letto * (1 - w) + mus * w

# battute rifatte: (file, da, a, inizio nel film, velocita')
B = [("24", .38, 2.29, 18.66, .94), ("24", 2.76, 3.52, 20.72, 1.12), ("5", .03, .68, 21.93, 1.05),
     ("21", .40, 1.88, 25.50, 1.12), ("22", .02, 1.56, 27.36, 1.20), ("22", 2.0, 3.51, 28.74, 1.10),
     ("23", .24, 1.08, 30.26, 1.06), ("23", 1.30, 2.10, 31.12, 1.06), ("23", 2.58, 3.54, 31.98, 1.10),
     ("32", 0, None, 43.52, 1.0), ("33", 0, 1.80, 46.12, 1.12), ("33", 2.05, None, 47.72, 1.14), ("31", 0, None, 57.95, 1.10),
     ("8", .01, .52, 69.27, .86), ("8", 1.9, 2.5, 71.10, .90), ("8", 3.97, 4.44, 74.93, 1.0),
     ("9", .02, .78, 91.16, 1.0), ("9", 1.09, 2.2, 92.66, 1.02), ("4", .38, 1.30, 106.98, 1.0), ("6", .02, .88, 109.95, 1.0)]
ECO = np.zeros(int(.32 * SR)); rng = np.random.default_rng(7); te = np.arange(len(ECO)) / SR
ECO = rng.normal(0, 1, len(ECO)) * np.exp(-te / .07) * (te > .006); ECO *= .16 / np.sqrt((ECO ** 2).sum())
voci = np.zeros((N, 2))
for f, a, b, t, v in B:
    filtro = "atrim=%s%s,asetpts=PTS-STARTPTS,highpass=f=75,rubberband=tempo=%s:formant=preserved:pitchq=quality" % (a, "" if b is None else f":{b}", v)
    x = leggi(R / f"vo/{f}.wav", filtro, 1)[:, 0]
    att = np.where(np.abs(x) > .02)[0]; e = x[att[0]:att[-1] + 1]
    e = media(e ** 2, 4800); liv = np.sqrt(e[e > e.max() * .1].mean()); x = x * (10 ** (-17.5 / 20) / liv)
    n = int(.012 * SR); x[:n] *= np.linspace(0, 1, n); x[-n:] *= np.linspace(1, 0, n)
    y = np.concatenate([x, np.zeros(len(ECO))]); r = np.fft.irfft(np.fft.rfft(x, 2 ** 19) * np.fft.rfft(ECO, 2 ** 19))[:len(y)]; y = y + r
    j = round(t * SR); y = y[:N - j]; voci[j:j + len(y)] += y[:, None]; print("%-3s %7.2f -> %7.2f" % (f, t, t + len(x) / SR))
# la musica si abbassa appena sotto le battute
e = np.sqrt(media(voci[:, 0] ** 2, 4800)); d = np.clip(e / .03, 0, 1)
d = media(media(d, int(.16 * SR)), int(.16 * SR)); riduz = 10 ** (-6.5 * d / 20)
mix = letto * riduz[:, None] + voci * .95
f = int(.35 * SR); mix[-f:] *= np.linspace(1, 0, f)[:, None]
for nome, x in (("mix", mix), ("letto", letto), ("voci", voci)):
    p = np.abs(x).max(); x = x / max(1, p / .98)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_s24le", str(R / f"{nome}.wav")], input=x.astype(np.float32).tobytes(), check=True)
