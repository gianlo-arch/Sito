#!/usr/bin/env python3
"""Colonna sonora e rumori di «Primavera di piombo», sintetizzati da zero (numpy + scipy).

Musica: galop originale per ottoni, timpani e archi, scritto nello spirito delle cavalcate
rossiniane (ritmo a note ribattute «ta-ta-TUM»), più chitarra twang da western all'italiana.
Linea del tempo vincolante (secondi del film):
  0,0–1,0   fruscio del disco, 1,0 la puntina tocca: musica dal juke-box (passa-banda, saturazione)
  31,0      si gonfia all'ingresso di Flora (piena orchestra)
  60,0–77,0 crescendo dello stallo: timpani + ostinato d'archi che accelera
  77,0      tronca di colpo: SILENZIO, solo petali, perle, un respiro
  104,0     galop finale a piena orchestra, chiude con un accordo secco a 118,2
Mix: ducking sotto le battute, compressore e limitatore sul master, nessun clipping.

Uso:  python colonna_sonora.py [--out audio.wav]
"""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt

SR = 44100
DUR = 118.8
HERE = Path(__file__).parent
rng = np.random.default_rng(1975)


def T(t):
    return int(round(t * SR))


def hz(n):  # nota MIDI -> Hz
    return 440.0 * 2 ** ((n - 69) / 12)


def filt(x, kind, f):
    sos = butter(2 if kind != "bandpass" else 2, f, btype=kind, fs=SR, output="sos")
    return sosfilt(sos, x)


def env(n, a=0.005, d=0.08, s=0.7, r=0.08):
    a, d, r = int(a * SR), int(d * SR), int(r * SR)
    e = np.full(n, s, dtype=np.float32)
    e[:a] = np.linspace(0, 1, a) if a else 1
    if d:
        e[a:a + d] = np.linspace(1, s, len(e[a:a + d]))
    if r:
        e[-r:] *= np.linspace(1, 0, len(e[-r:]))
    return e


# ------------------------------------------------------------------ strumenti
def brass(f, dur, vel=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    vib = 1 + 0.004 * np.sin(2 * np.pi * 5.5 * t) * np.clip(t / 0.3, 0, 1)
    ph = 2 * np.pi * f * np.cumsum(vib) / SR
    saw = sum(np.sin(k * ph) / k for k in range(1, 12))
    bright = filt(saw, "lowpass", min(9000, f * (3 + 5 * vel)))
    return (bright * env(n, 0.02, 0.1, 0.75, min(0.12, dur / 3)) * vel * 0.18).astype(np.float32)


def strings(f, dur, vel=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for det in (-0.12, 0.0, 0.11):
        ph = 2 * np.pi * f * (1 + det / 100) * t + rng.uniform(0, 6)
        out += sum(np.sin(k * ph) / k for k in range(1, 8))
    out = filt(out, "lowpass", 5000)
    return (out * env(n, 0.01, 0.05, 0.8, min(0.06, dur / 3)) * vel * 0.05).astype(np.float32)


def timpani(f, vel=1.0, dur=1.2):
    n = int(dur * SR)
    t = np.arange(n) / SR
    fr = f * (1 + 0.12 * np.exp(-t * 30))
    body = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * 3.2)
    hit = filt(rng.standard_normal(n), "lowpass", 900) * np.exp(-t * 40) * 0.6
    return ((body + hit) * vel * 0.5).astype(np.float32)


def twang(f, dur, vel=1.0):  # chitarra western con tremolo
    n = int(dur * SR)
    t = np.arange(n) / SR
    ph = 2 * np.pi * f * t
    x = sum(np.sin(k * ph) * (0.7 ** k) for k in range(1, 9)) * np.exp(-t * 2.5)
    x *= 1 + 0.35 * np.sin(2 * np.pi * 7 * t)
    return (np.tanh(x * 1.5) * vel * 0.12).astype(np.float32)


def snare(vel=1.0):
    n = int(0.18 * SR)
    t = np.arange(n) / SR
    return (filt(rng.standard_normal(n), "highpass", 1800) * np.exp(-t * 28) * vel * 0.12).astype(np.float32)


def add(buf, x, t, gain=1.0):
    i = T(t)
    if i >= len(buf):
        return
    j = min(len(buf), i + len(x))
    buf[i:j] += x[: j - i] * gain


# ------------------------------------------------------------------ composizione (galop originale, Mi maggiore)
E = 64  # Mi4
# Tema A: note ribattute «ta-ta-TUM» e salita; (semitoni da Mi, durata in sedicesimi)
THEME_A = [(7, 1), (7, 1), (7, 2), (7, 1), (7, 1), (7, 2), (7, 1), (7, 1), (12, 2), (14, 2), (16, 4),
           (7, 1), (7, 1), (7, 2), (7, 1), (7, 1), (7, 2), (7, 1), (7, 1), (16, 2), (14, 2), (11, 4),
           (12, 1), (12, 1), (12, 2), (12, 1), (12, 1), (12, 2), (14, 1), (14, 1), (16, 2), (17, 2), (19, 4),
           (16, 2), (14, 2), (12, 2), (11, 2), (9, 2), (11, 2), (7, 4)]
BASS = [0, 7, 5, 7, 0, 7, 2, 7]          # basso «um-pa» per battuta (I, V, IV, V…)
CHORDS = [(0, 4, 7), (-5, -1, 2), (-7, -3, 0), (-5, -1, 2), (0, 4, 7), (-5, -1, 2), (-3, 0, 4), (-5, -1, 2)]


def galop(t0, t1, bpm, gain=1.0, full=True, accel_to=None):
    """Scrive il galop tra t0 e t1 su un buffer proprio (ritornato)."""
    n = T(t1 - t0)
    out = np.zeros(n, dtype=np.float32)
    t = 0.0
    step_i = 0
    bar = 0
    while t < t1 - t0:
        cur_bpm = bpm if accel_to is None else bpm + (accel_to - bpm) * (t / (t1 - t0)) ** 1.5
        six = 60 / cur_bpm / 4
        semi, length = THEME_A[step_i % len(THEME_A)]
        d = length * six
        add(out, brass(hz(E + semi), d * 0.92, 0.9), t, gain)
        if full:
            add(out, brass(hz(E + semi - 12), d * 0.92, 0.6), t, gain * 0.5)
        step_i += 1
        t += d
    # basso, accordi, percussioni per battuta (2/4 → 8 sedicesimi)
    t = 0.0
    while t < t1 - t0:
        cur_bpm = bpm if accel_to is None else bpm + (accel_to - bpm) * (t / (t1 - t0)) ** 1.5
        beat = 60 / cur_bpm
        root = E - 24 + BASS[bar % 8]
        add(out, brass(hz(root), beat * 0.45, 0.8), t, gain * 0.7)
        for c in CHORDS[bar % 8]:
            add(out, strings(hz(E - 12 + c), beat * 0.35, 0.8), t + beat, gain)
            add(out, strings(hz(E - 12 + c), beat * 0.35, 0.8), t + beat * 1.5, gain * 0.8)
        if full:
            add(out, snare(0.9), t + beat, gain)
            add(out, timpani(hz(root + 12), 0.5, 0.6), t, gain * 0.6)
        bar += 1
        t += 2 * beat
    return out


def standoff(t0, t1):
    """Crescendo dello stallo: ostinato d'archi che accelera, timpani a battito, twang."""
    n = T(t1 - t0)
    out = np.zeros(n, dtype=np.float32)
    t = 0.0
    k = 0
    while t < t1 - t0:
        u = t / (t1 - t0)
        bpm = 96 + 110 * u ** 1.6
        six = 60 / bpm / 4
        note = [0, 1, 0, -1, 0, 1, 3, 1][k % 8]
        add(out, strings(hz(E - 12 + note), six * 0.9, 0.5 + 0.9 * u), t)
        if k % 4 == 0:
            add(out, timpani(hz(E - 24), 0.4 + 1.1 * u), t)
        if k % 16 == 0 and u < 0.8:
            add(out, twang(hz(E - 12 + [0, 3, 7, 10][(k // 16) % 4]), 1.8, 0.8), t)
        k += 1
        t += six
    out *= np.linspace(0.5, 1.4, n).astype(np.float32)   # crescendo
    return out


# ------------------------------------------------------------------ rumori (foley sintetico)
def noise(dur):
    return rng.standard_normal(int(dur * SR)).astype(np.float32)


def clink(f=2600, dur=0.5, vel=0.4):
    t = np.arange(int(dur * SR)) / SR
    x = sum(np.sin(2 * np.pi * f * r * t) * np.exp(-t * (8 + 6 * r)) for r in (1, 2.76, 5.4))
    return (x * vel * 0.15).astype(np.float32)


def glass_shatter(dur=2.2):
    t = np.arange(int(dur * SR)) / SR
    crash = filt(noise(dur), "highpass", 2500) * np.exp(-t * 4) * 0.5
    for _ in range(45):
        crash += np.roll(clink(rng.uniform(2500, 7000), dur, rng.uniform(0.1, 0.5)), int(rng.uniform(0, 1.2) * SR))
    return crash.astype(np.float32)


def wind(dur):
    x = filt(noise(dur), "bandpass", [200, 1400])
    t = np.arange(len(x)) / SR
    return (x * (0.6 + 0.4 * np.sin(2 * np.pi * 0.4 * t)) * 0.08 * env(len(x), 0.6, 0, 1, 1.0)).astype(np.float32)


def petal_shot():  # «sparo» di petali: tonfo morbido + soffio
    dur = 1.6
    t = np.arange(int(dur * SR)) / SR
    thump = np.sin(2 * np.pi * 70 * t) * np.exp(-t * 9)
    puff = filt(noise(dur), "lowpass", 2500) * np.exp(-t * 3) * 0.6
    return ((thump + puff) * 0.6).astype(np.float32)


def click(vel=0.5):
    n = int(0.06 * SR)
    t = np.arange(n) / SR
    return (filt(noise(0.06), "highpass", 3000) * np.exp(-t * 120) * vel).astype(np.float32)


def engine(dur):
    t = np.arange(int(dur * SR)) / SR
    f = 45 + 35 * np.clip(t / 3, 0, 1)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sign(np.sin(ph)) * 0.5 + np.sin(2 * ph) * 0.3
    x = filt(x, "lowpass", 600) * env(len(t), 0.3, 0, 1, 2.0)
    return (x * 0.12).astype(np.float32)


def breath():
    x = filt(noise(1.2), "bandpass", [500, 3000])
    return (x * env(len(x), 0.4, 0, 1, 0.7) * 0.05).astype(np.float32)


def crackle(dur):
    x = np.zeros(int(dur * SR), dtype=np.float32)
    idx = rng.integers(0, len(x), int(dur * 40))
    x[idx] = rng.uniform(-0.4, 0.4, len(idx))
    return x + filt(noise(dur), "highpass", 4000) * 0.01


# ------------------------------------------------------------------ mix
def jukebox_fx(x):
    y = filt(x, "bandpass", [280, 3400])
    return np.tanh(y * 2.2) * 0.55


def build():
    n = T(DUR)
    music = np.zeros(n, dtype=np.float32)
    fx = np.zeros(n, dtype=np.float32)

    # juke-box: dalla puntina (1,0 s) fino all'ingresso di Flora, filtrato come un altoparlante piccolo
    jb = galop(1.0, 31.0, 132, full=False)
    music[T(1.0):T(31.0)] += jukebox_fx(jb)[: T(31.0) - T(1.0)] * 0.9
    # 3–7 s titolo: «fuori inquadratura» si allarga a piena orchestra
    full = galop(3.0, 7.0, 132, full=True)
    music[T(3.0):T(7.0)] += full[: T(7.0) - T(3.0)] * np.linspace(0, 1, T(7.0) - T(3.0))[::-1] ** 0.5 * 0.8
    # ingresso di Flora (31 s): l'orchestra si gonfia, poi torna nel juke-box
    sw = galop(31.0, 44.0, 138, full=True)
    e = np.ones(len(sw), dtype=np.float32)
    e[: T(1.5)] = np.linspace(0.2, 1.3, T(1.5))
    e[T(4.0):] = np.linspace(1.0, 0.25, len(e) - T(4.0))
    music[T(31.0):T(44.0)] += sw * e
    music[T(44.0):T(60.0)] += jukebox_fx(galop(44.0, 60.0, 132, full=False)) * np.linspace(0.8, 0.4, T(16.0))
    # stallo: crescendo rossiniano che accelera fino allo sparo
    music[T(60.0):T(77.0)] += standoff(60.0, 77.0)
    # 77,0: taglio netto → silenzio
    # finale: galop a piena orchestra dalla partenza dell'Alfa
    fin = galop(104.0, 118.2, 150, full=True, accel_to=168)
    fin *= np.clip(np.linspace(0, 6, len(fin)), 0, 1)
    music[T(104.0):T(118.2)] += fin
    # accordo secco finale
    for c in (0, 4, 7, 12, -12):
        add(music, brass(hz(E + c), 0.35, 1.0), 117.85, 1.2)
        add(music, timpani(hz(E - 24), 1.3, 0.8), 117.85)
    music[T(118.2):] = 0

    # ducking sotto le battute (-7 dB, rampe 150 ms)
    lines = json.loads((HERE / "shots.json").read_text())["lines"]
    duck = np.ones(n, dtype=np.float32)
    for t0, t1, *_ in lines:
        duck[T(t0 - 0.15):T(t1 + 0.15)] = 0.45
    duck = np.convolve(duck, np.ones(T(0.15)) / T(0.15), mode="same").astype(np.float32)
    music *= duck

    # foley
    add(fx, crackle(1.2), 0.0, 1.0)
    add(fx, click(0.5), 1.0)
    for t in (7.6, 9.2, 15.0, 48.5):
        add(fx, clink(rng.uniform(2200, 3200)), t)                     # tazzine
    add(fx, click(0.4), 10.2)
    add(fx, filt(noise(0.5), "highpass", 1500) * env(T(0.5), 0.01, 0.05, 0.3, 0.3) * 0.08, 10.25)  # accendino
    for t in (14.5, 28.0, 29.6):
        add(fx, filt(noise(0.6), "bandpass", [1500, 5000]) * env(T(0.6), 0.1, 0, 1, 0.3) * 0.05, t)  # bicchiere asciugato
    add(fx, glass_shatter(), 32.9, 1.0)
    add(fx, wind(4.0), 32.8, 1.0)
    add(fx, wind(3.0), 98.5, 0.8)
    for k in range(6):                                                    # sigaretta che rimbalza, scintille
        add(fx, click(0.25 / (k + 1)), 39.0 + k * 0.28)
    add(fx, clink(1800, 0.4, 0.5), 44.0)                                  # conchiglia che si apre
    add(fx, filt(noise(1.2), "lowpass", 400) * env(T(1.2), 0.2, 0, 1, 0.4) * 0.2, 52.6)  # doppietta che striscia
    for t in (56.2, 56.6):
        add(fx, click(0.6), t)                                            # cani armati
    add(fx, click(0.9), 72.0)
    add(fx, click(0.9), 73.1)
    add(fx, clink(4200, 0.8, 0.25), 74.1)                                 # la goccia
    add(fx, petal_shot(), 77.0, 1.3)                                      # lo sparo di petali
    for k in range(14):                                                   # petali che cadono nel silenzio
        add(fx, filt(noise(0.3), "bandpass", [800, 2500]) * np.hanning(T(0.3)) * 0.02, 77.6 + k * 0.4)
    add(fx, breath(), 81.9)
    for k in range(9):                                                    # perle nel bicchiere
        add(fx, clink(rng.uniform(3500, 5200), 0.4, 0.35), 86.8 + k * 0.42 + rng.uniform(0, 0.1))
    add(fx, clink(3000, 0.5, 0.3), 92.0)
    add(fx, engine(14.0), 104.0, 1.0)

    mix = music * 0.85 + fx
    # stereo leggero: ritardo e pan sul foley
    left = mix + np.roll(fx, 220) * 0.15
    right = mix - np.roll(fx, 220) * 0.15
    st = np.stack([left, right], 1)
    # compressore semplice (RMS su 50 ms) + limitatore morbido
    rms = np.sqrt(np.convolve((st ** 2).mean(1), np.ones(T(0.05)) / T(0.05), mode="same")) + 1e-6
    thr = 0.25
    gain = np.where(rms > thr, (thr + (rms - thr) / 3) / rms, 1.0)
    st *= gain[:, None]
    st /= max(1e-6, np.abs(st).max() / 0.89)  # picco -1 dBFS
    st[T(118.2):] = 0
    return st.astype(np.float32)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(HERE / "audio.wav"))
    a = ap.parse_args()
    st = build()
    import wave
    pcm = (np.clip(st, -1, 1) * 32767).astype("<i2")
    with wave.open(a.out, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print(f"{a.out}: {len(st) / SR:.3f} s, picco {np.abs(st).max():.3f}")


if __name__ == "__main__":
    main()
