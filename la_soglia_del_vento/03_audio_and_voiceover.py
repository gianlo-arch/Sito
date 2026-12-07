#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
La Soglia del Vento -- Agente 3: colonna sonora originale + voce narrante italiana.

Tutto e' sintetizzato qui (numpy/scipy), nessun campione esterno, nessuna citazione
melodica.  Unica fonte di verita' per tempi/testi/cue/ducking/sezioni/seed:
config/production.json.

Output (48 kHz, 24 bit, stereo, esattamente duration_s * 48000 campioni):
  audio/stem_music.wav, audio/stem_sfx.wav, audio/stem_vo.wav, audio/colonna_sonora.wav
  audio/vo/vo_1..5.wav, subs/la_soglia_del_vento.it.srt, audio/spectrogram.png,
  NOTES_agente3.md

Esecuzione:  .venv/bin/python 03_audio_and_voiceover.py
"""
import os
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import json
import re
import shutil
import subprocess
import sys
import tempfile
import time

import numpy as np
import soundfile as sf
from scipy import signal
from scipy.ndimage import gaussian_filter1d

ROOT = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(ROOT, "config", "production.json"), encoding="utf-8"))

SR = 48000
FPS = CFG["format"]["fps"]
DUR = float(CFG["format"]["duration_s"])
N = int(round(DUR * SR))
SEED = int(CFG["seeds"]["music"])
VO_CFG = CFG["voiceover"]
PROC = VO_CFG["processing"]
DUCK = VO_CFG["ducking"]
MUST_END = float(VO_CFG["must_end_before_s"])
AUDIO_DIR = os.path.join(ROOT, "audio")
VO_DIR = os.path.join(AUDIO_DIR, "vo")
SUBS_PATH = os.path.join(ROOT, CFG["format"]["subtitles"]["file"])
OUT_MIX = os.path.join(ROOT, CFG["music"]["output"])
VOICE = os.path.join(ROOT, "assets", "voices", "it-riccardo_fasol-x-low.onnx")

# design parameters of this agent (not present in the config)
PIPER_LENGTH_SCALE = 1.12        # ~ rate -10 %
PIPER_MIN_SCALE = PIPER_LENGTH_SCALE * 0.95   # at most 5 % faster
PITCH_CENTS = -60                # ~ "-4Hz" on a ~110 Hz male voice
SENTENCE_GAP_S = 0.50
FINAL_BELL_S = 112.0
SILENCE_FROM_S = 119.8
TARGET_MIX_LUFS = -17.0
PEAK_CEIL_DBFS = -1.2
SUB_MAX_CHARS = 42

T0 = time.time()


def log(*a):
    print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)


def f2s(frame):
    """frame f (1-based) starts at (f-1)/fps seconds"""
    return (frame - 1) / FPS


# ----------------------------------------------------------------------------- config parsing
SECTIONS = []
for i, s in enumerate(CFG["music"]["sections"]):
    a, b = s["frames"]
    item = {"idx": i + 1, "t0": f2s(a), "t1": b / FPS, "content": s["content"], "events": {}}
    for c in s["content"]:
        if "@" in c:
            name, fr = c.split("@")
            if "-" in fr:
                x, y = fr.split("-")
                item["events"][name] = (f2s(int(x)), f2s(int(y)))
            else:
                item["events"][name] = f2s(int(fr))
    item["timpani_hits"] = [f2s(f) for f in s.get("timpani_hits", [])]
    SECTIONS.append(item)
S = SECTIONS
BELL_1 = S[1]["events"]["campana_tubolare"]           # 15.000
DOOR_T0, DOOR_T1 = S[1]["events"]["cigolio_portale"]  # 9.958 .. 17.458
BELL_2 = S[4]["events"]["campana"]                    # 68.000
TRUMPET_T = S[4]["events"]["tromba_solista"]          # 70.792
TIMPANI_HITS = S[2]["timpani_hits"]                   # 35.833 40.833 45.000
BULB_PERIOD = CFG["set"]["bulb"]["pendulum_period_s"]
BULB_DAMP = CFG["set"]["bulb"]["damping"]
FADE_IN_S = CFG["format"]["fade_in"][1] / FPS         # 1.0 s

# ----------------------------------------------------------------------------- DSP helpers


def rng_for(*keys):
    return np.random.default_rng([SEED] + [int(k) for k in keys])


def midi_hz(m):
    return 440.0 * 2.0 ** ((np.asarray(m, dtype=float) - 69.0) / 12.0)


def sos_lp(fc, order=2):
    return signal.butter(order, fc, "lowpass", fs=SR, output="sos")


def sos_hp(fc, order=2):
    return signal.butter(order, fc, "highpass", fs=SR, output="sos")


def sos_bp(lo, hi, order=2):
    return signal.butter(order, [lo, hi], "bandpass", fs=SR, output="sos")


def filt(sos, x):
    return signal.sosfilt(sos, x, axis=-1)


def peaking(f0, gain_db, q):
    A = 10 ** (gain_db / 40.0)
    w = 2 * np.pi * f0 / SR
    al = np.sin(w) / (2 * q)
    b = np.array([1 + al * A, -2 * np.cos(w), 1 - al * A])
    a = np.array([1 + al / A, -2 * np.cos(w), 1 - al / A])
    return b / a[0], a / a[0]


def peq(x, f0, g, q):
    b, a = peaking(f0, g, q)
    return signal.lfilter(b, a, x, axis=-1)


def resonator(x, f0, q):
    b, a = signal.iirpeak(f0, q, fs=SR)
    return signal.lfilter(b, a, x)


def pan_gains(p):
    p = np.clip(p, -1, 1)
    ang = (p + 1) * np.pi / 4
    return np.cos(ang), np.sin(ang)


def to_stereo(mono, pan=0.0):
    gl, gr = pan_gains(pan)
    return np.vstack([mono * gl, mono * gr])


def place(bus, sig, t0):
    """add (2,n) or (n,) signal into bus (2,N) at time t0 (s)."""
    if sig.ndim == 1:
        sig = np.vstack([sig, sig]) * np.sqrt(0.5)
    i0 = int(round(t0 * SR))
    n = sig.shape[1]
    a, b = max(i0, 0), min(i0 + n, N)
    if b <= a:
        return
    bus[:, a:b] += sig[:, a - i0:b - i0]


def smooth_noise(n, rate_hz, rng, ctrl=200.0):
    """band-limited random curve (~rate_hz), unit std, length n samples"""
    k = int(n / SR * ctrl) + 4
    v = rng.standard_normal(k)
    v = gaussian_filter1d(v, sigma=max(ctrl / (rate_hz * 2.5), 1.0), mode="wrap")
    v = (v - v.mean()) / (v.std() + 1e-12)
    x = np.arange(n) / SR * ctrl
    return np.interp(x, np.arange(k), v)


def keyframes(points, n=N):
    """piecewise-linear (dB or linear) automation curve from [(t, value), ...]"""
    ts = np.array([p[0] for p in points], float)
    vs = np.array([p[1] for p in points], float)
    return np.interp(np.arange(n) / SR, ts, vs)


def db(x):
    return 20 * np.log10(np.maximum(x, 1e-12))


def undb(x):
    return 10 ** (np.asarray(x) / 20.0)


def env_ar(n, a, r, sustain_until=None, shape="cos"):
    """attack a (s), hold until sustain_until (s, default n-r), release r (s)"""
    e = np.ones(n)
    na = max(int(a * SR), 1)
    nr = max(int(r * SR), 1)
    na = min(na, n)
    e[:na] = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, na)) if shape == "cos" else np.linspace(0, 1, na)
    su = n - nr if sustain_until is None else min(int(sustain_until * SR), n)
    su = max(su, 0)
    rel_len = n - su
    if rel_len > 0:
        e[su:] *= np.exp(-np.linspace(0, 7.0, rel_len)) * np.linspace(1, 0, rel_len) ** 0.3
    return e


def saw_blep(freq, phase0=0.0):
    dt = np.asarray(freq, float) / SR
    ph = (phase0 + np.cumsum(dt)) % 1.0
    y = 2.0 * ph - 1.0
    m = ph < dt
    t = ph[m] / dt[m]
    y[m] -= t + t - t * t - 1.0
    m = ph > 1.0 - dt
    t = (ph[m] - 1.0) / dt[m]
    y[m] -= t * t + t + t + 1.0
    return y


def make_ir(rt60, length, predelay, rng, hf_ratio=0.45, lo_split=1800.0, early=6):
    n = int(length * SR)
    t = np.arange(n) / SR
    irs = []
    for ch in range(2):
        w = rng.standard_normal(n)
        lo = filt(sos_lp(lo_split), w)
        hi = w - lo
        ir = lo * 10 ** (-3 * t / rt60) + 0.8 * hi * 10 ** (-3 * t / (rt60 * hf_ratio))
        ir *= 1 - np.exp(-t / 0.010)
        # sparse early reflections
        for _ in range(early):
            ti = int(rng.uniform(0.004, 0.06) * SR)
            ir[ti] += rng.uniform(-1, 1) * 6.0 * np.exp(-ti / SR / (rt60 * 0.3))
        ir = np.concatenate([np.zeros(int(predelay * SR)), ir])
        ir /= np.sqrt(np.sum(ir ** 2))
        irs.append(ir)
    m = max(len(i) for i in irs)
    return np.vstack([np.pad(i, (0, m - len(i))) for i in irs])


def convolve_stereo(x, ir):
    out = np.zeros_like(x)
    for ch in range(2):
        y = signal.oaconvolve(x[ch], ir[ch])[: x.shape[1]]
        out[ch] = y
    return out


def pingpong(mono, delay_s, fb, taps, lp_hz, hp_hz=150.0, start_ch=0):
    """wide ping-pong echo of a mono bus -> (2, n)"""
    n = len(mono)
    out = np.zeros((2, n))
    d = int(delay_s * SR)
    cur = filt(sos_hp(hp_hz), mono)
    sos = sos_lp(lp_hz, 1)
    for k in range(1, taps + 1):
        cur = filt(sos, cur) * fb
        sh = k * d
        if sh >= n:
            break
        ch = (start_ch + k - 1) % 2
        out[ch, sh:] += cur[: n - sh]
        out[1 - ch, sh:] += 0.12 * cur[: n - sh]
    return out


def control_env(x, hop, mode="rms"):
    """block envelope at SR/hop rate"""
    nb = len(x) // hop + 1
    xp = np.pad(x, (0, nb * hop - len(x)))
    blk = xp.reshape(nb, hop)
    return np.sqrt(np.mean(blk ** 2, axis=1)) if mode == "rms" else np.max(np.abs(blk), axis=1)


def ballistics(target, ctrl_hz, att_s, rel_s, hold_s=0.0, start=None):
    """one-pole gain smoother: 'attack' when target < g (more reduction), 'release' otherwise"""
    ca = np.exp(-1.0 / (max(att_s, 1e-4) * ctrl_hz))
    cr = np.exp(-1.0 / (max(rel_s, 1e-4) * ctrl_hz))
    hold_n = int(hold_s * ctrl_hz)
    g = target[0] if start is None else start
    out = np.empty_like(target)
    hold = 0
    for i, tv in enumerate(target):
        if tv < g:
            g = ca * g + (1 - ca) * tv
            hold = hold_n
        else:
            if hold > 0:
                hold -= 1
            else:
                g = cr * g + (1 - cr) * tv
        out[i] = g
    return out


def ctrl_to_samples(c, hop, n):
    x = (np.arange(n) + 0.5) / hop - 0.5
    return np.interp(x, np.arange(len(c)), c)


# ----------------------------------------------------------------------------- loudness (BS.1770-4)
def lufs_integrated(x):
    b1 = [1.53512485958697, -2.69169618940638, 1.19839281085285]
    a1 = [1.0, -1.69065929318241, 0.73248077421585]
    b2 = [1.0, -2.0, 1.0]
    a2 = [1.0, -1.99004745483398, 0.99007225036621]
    y = signal.lfilter(b2, a2, signal.lfilter(b1, a1, x, axis=-1), axis=-1)
    blk, hop = int(0.4 * SR), int(0.1 * SR)
    p2 = y ** 2
    cs = np.concatenate([np.zeros((p2.shape[0], 1)), np.cumsum(p2, axis=1)], axis=1)
    starts = np.arange(0, p2.shape[1] - blk + 1, hop)
    z = (cs[:, starts + blk] - cs[:, starts]) / blk
    zz = z.sum(axis=0)
    l = -0.691 + 10 * np.log10(np.maximum(zz, 1e-20))
    g1 = l > -70
    if not np.any(g1):
        return -np.inf
    rel = -0.691 + 10 * np.log10(np.mean(zz[g1])) - 10
    g2 = g1 & (l > rel)
    return -0.691 + 10 * np.log10(np.mean(zz[g2]))


# ============================================================================= INSTRUMENTS

def string_note(f0, dur, amp, rng, voices=6, detune=9.0, attack=0.8, release=1.6,
                cutoff=2600.0, pan=0.0, spread=0.6, tremolo=None, vib_depth=7.0, amp_curve=None):
    """ensemble of detuned band-limited saws with slow drift (chorus) + delayed vibrato"""
    n = int((dur + release) * SR)
    t = np.arange(n) / SR
    out = np.zeros((2, n))
    vib_on = np.clip((t - 0.5) / 1.0, 0, 1)
    for v in range(voices):
        cents = rng.uniform(-detune, detune)
        drift = 3.0 * np.sin(2 * np.pi * rng.uniform(0.08, 0.3) * t + rng.uniform(0, 6.3)) \
            + 2.0 * np.sin(2 * np.pi * rng.uniform(0.3, 0.7) * t + rng.uniform(0, 6.3))
        vib = vib_depth * vib_on * np.sin(2 * np.pi * rng.uniform(4.8, 5.9) * t + rng.uniform(0, 6.3))
        f = f0 * 2 ** ((cents + drift + vib) / 1200.0)
        s = saw_blep(f, rng.random())
        s += 0.35 * saw_blep(f * 1.0007, rng.random())  # thickening
        if tremolo is not None:
            r = tremolo * rng.uniform(0.92, 1.08)
            tr = np.abs(np.sin(np.pi * r * t + rng.uniform(0, 3.1))) ** 0.6
            s *= 0.25 + 0.75 * tr
        p = pan + spread * ((v / max(voices - 1, 1)) * 2 - 1)
        out += to_stereo(s, p)
    out /= voices * 1.2
    out = filt(sos_lp(cutoff, 2), out)
    out = filt(sos_hp(max(f0 * 0.6, 30.0), 1), out)
    e = env_ar(n, attack, release, sustain_until=dur)
    if amp_curve is not None:
        e *= np.interp(t, amp_curve[0], amp_curve[1])
    return out * e * amp


def chord_pad(bus, notes, t0, dur, amp, rng, **kw):
    for m in notes:
        p = float(np.clip(0.45 - (m - 36) / 45.0, -0.6, 0.6))
        place(bus, string_note(midi_hz(m), dur, amp, rng, pan=p, **kw), t0)


def tubular_bell(strike_hz, amp, rng, dur=10.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    ratios = [0.222, 0.617, 1.21, 2.0, 2.99, 4.17, 5.56, 7.2]
    amps = [0.10, 0.22, 0.50, 1.0, 0.85, 0.55, 0.30, 0.12]
    t60s = [7.0, 9.0, 8.5, 8.0, 6.0, 4.0, 2.6, 1.5]
    y = np.zeros(n)
    for r, a, T in zip(ratios, amps, t60s):
        f = strike_hz * r
        for det in (-0.4, 0.4):
            y += 0.5 * a * np.exp(-6.91 * t / T) * np.sin(2 * np.pi * (f + det * r) * t + rng.uniform(0, 6.3))
    tr = filt(sos_bp(1800, 7000), rng.standard_normal(n)) * np.exp(-t / 0.004)
    y += 0.6 * tr
    y *= np.minimum(t / 0.0008, 1.0)
    return amp * y / np.max(np.abs(y))


def timpani(f0, amp, rng, dur=3.5, soft=False):
    n = int(dur * SR)
    t = np.arange(n) / SR
    glide = 1 + 0.018 * np.exp(-t / 0.05)
    ratios = [1.0, 1.504, 1.742, 2.0, 2.245, 2.494, 0.62]
    amps = [1.0, 0.5, 0.22, 0.32, 0.14, 0.10, 0.45]
    t60s = [2.4, 1.7, 1.2, 1.1, 0.8, 0.7, 0.22]
    y = np.zeros(n)
    for r, a, T in zip(ratios, amps, t60s):
        ph = 2 * np.pi * np.cumsum(f0 * r * glide) / SR + rng.uniform(0, 6.3)
        y += a * np.exp(-6.91 * t / T) * np.sin(ph)
    thump = filt(sos_lp(160, 2), rng.standard_normal(n)) * np.exp(-t / 0.035)
    y += 3.0 * thump
    mallet = filt(sos_bp(300, 2500), rng.standard_normal(n)) * np.exp(-t / (0.010 if soft else 0.005))
    y += (0.10 if soft else 0.25) * mallet
    y *= np.minimum(t / 0.0015, 1.0)
    return amp * y / np.max(np.abs(y))


def timpani_roll(bus, f0, t0, t1, a0, a1, rng, rate=15.0, pan=-0.25):
    t = t0
    k = 0
    while t < t1:
        x = (t - t0) / max(t1 - t0, 1e-6)
        a = (a0 + (a1 - a0) * x ** 1.6) * (0.8 + 0.2 * (k % 2)) * rng.uniform(0.85, 1.1)
        place(bus, to_stereo(timpani(f0, a, rng, dur=2.5, soft=True), pan), t)
        t += (1.0 / rate) * rng.uniform(0.9, 1.1)
        k += 1


def ks_pluck(f0, dur, rng, t60=3.0, bright=0.9, pick=0.15, decay_tail=0.4):
    """Karplus-Strong with fractional delay, block-vectorised"""
    n = int(dur * SR)
    D = SR / f0 - 0.5
    Nd = int(D)
    fr = D - Nd
    g = 10 ** (-3.0 / (t60 * f0))
    exc = rng.uniform(-1, 1, Nd)
    if bright < 1.0:  # soften excitation (one-pole lowpass)
        exc = signal.lfilter([1 - bright], [1, -bright], exc) if bright > 0 else exc
        exc = signal.lfilter([bright], [1, -(1 - bright)], exc)
    sh = max(int(pick * Nd), 1)
    exc = exc - np.roll(exc, sh)
    exc -= exc.mean()
    y = np.zeros(n + 2)
    y[2:2 + min(Nd, n)] = exc[: min(Nd, n)]
    for s in range(Nd, n, Nd):
        e = min(s + Nd, n)
        i = np.arange(s, e) + 2
        a = y[i - Nd]
        b = y[i - Nd - 1]
        c = y[i - Nd - 2]
        y[i] += g * ((1 - fr) * 0.5 * (a + b) + fr * 0.5 * (b + c))
    y = y[2:]
    # damp at the end (finger release)
    nt = int(decay_tail * SR)
    if nt < n:
        y[-nt:] *= np.linspace(1, 0, nt) ** 2
    pk = np.max(np.abs(y))
    return y / (pk + 1e-12)


def twang(f0, dur, amp, rng, t60=2.5, drive=2.6):
    """baritone 'twang' guitar: bright KS + pickup EQ + tube-like tanh saturation"""
    y = ks_pluck(f0, dur, rng, t60=t60, bright=1.0, pick=0.11, decay_tail=0.25)
    y = peq(y, 1900, 6.0, 1.1)
    y = peq(y, 120, 2.5, 0.8)
    y = np.tanh(drive * y) / np.tanh(drive)
    y = peq(y, 4500, -4.0, 0.7)
    y = filt(sos_lp(6500, 2), y)
    return amp * y


def nylon(f0, dur, amp, rng, t60=2.2):
    y = ks_pluck(f0, dur, rng, t60=t60, bright=0.55, pick=0.28, decay_tail=0.3)
    y = peq(y, 210, 3.0, 1.4)
    y = peq(y, 420, 1.5, 1.5)
    y = filt(sos_lp(4200, 2), y)
    return amp * y


def legato_curves(notes, glide_s, tail_s):
    """notes: [(midi|None, dur)] -> pitch(semitones), gate, starts list, total samples"""
    total = sum(d for _, d in notes) + tail_s
    n = int(total * SR)
    pitch = np.zeros(n)
    gate = np.zeros(n)
    starts = []
    i0 = 0
    last = next(m for m, _ in notes if m is not None)
    for m, d in notes:
        i1 = i0 + int(d * SR)
        if m is None:
            pitch[i0:i1] = last
        else:
            pitch[i0:i1] = m
            gate[i0:i1] = 1.0
            starts.append((i0 / SR, d))
            last = m
        i0 = i1
    pitch[i0:] = last
    k = max(int(glide_s * SR), 1)
    win = np.hanning(2 * k + 1)
    win /= win.sum()
    pitch_s = signal.oaconvolve(np.pad(pitch, k, mode="edge"), win, mode="valid")[:n]
    return pitch_s, gate, starts, n


def vibrato_depth(starts, n, delay, ramp, min_dur):
    d = np.zeros(n)
    t = np.arange(n) / SR
    for st, du in starts:
        if du < min_dur:
            continue
        a, b = int((st + delay) * SR), int((st + du) * SR)
        if b > a:
            d[a:b] = np.clip((t[a:b] - st - delay) / ramp, 0, 1)
    return gaussian_filter1d(d, 0.03 * SR)


def articulation(starts, n, dip, att, gate):
    a = np.ones(n)
    t = np.arange(n) / SR
    for st, du in starts:
        i0 = int(st * SR)
        i1 = min(i0 + int(att * SR), n)
        a[i0:i1] = dip + (1 - dip) * np.linspace(0, 1, i1 - i0) ** 0.7
        # gentle swell/decay on long notes
        if du > 0.6:
            j = min(int((st + du) * SR), n)
            x = (t[i1:j] - st) / du
            a[i1:j] *= 1.0 + 0.10 * np.sin(np.pi * x) - 0.06 * x
    g = gaussian_filter1d(gate, 0.012 * SR)
    return gaussian_filter1d(a, 0.004 * SR) * g


def whistle(notes, amp, rng, transpose=12):
    """solo whistle: sine + small 2nd harmonic, portamento, delayed vibrato, breath"""
    notes = [(None if m is None else m + transpose, d) for m, d in notes]
    pitch, gate, starts, n = legato_curves(notes, glide_s=0.045, tail_s=0.5)
    t = np.arange(n) / SR
    vd = vibrato_depth(starts, n, delay=0.30, ramp=0.35, min_dur=0.5)
    lfo = np.sin(2 * np.pi * 5.5 * t + 0.4 * np.sin(2 * np.pi * 0.7 * t))
    jitter = 0.04 * smooth_noise(n, 6.0, rng)
    f = midi_hz(pitch + 0.32 * vd * lfo + jitter)
    ph = 2 * np.pi * np.cumsum(f) / SR
    a = articulation(starts, n, dip=0.35, att=0.05, gate=gate)
    a *= 1.0 + 0.10 * vd * lfo
    y = np.sin(ph) + 0.07 * np.sin(2 * ph + 0.3) + 0.012 * np.sin(3 * ph)
    breath = filt(sos_bp(1800, 7500), rng.standard_normal(n))
    onset = np.zeros(n)
    for st, _ in starts:
        i0 = int(st * SR)
        m = min(int(0.12 * SR), n - i0)
        onset[i0:i0 + m] += np.exp(-np.arange(m) / (0.03 * SR))
    y = y * a + breath * (0.018 * a + 0.05 * onset * gaussian_filter1d(gate, 0.01 * SR))
    return amp * y


def trumpet(notes, amp, rng, transpose=0):
    """additive brass: harmonic rolloff driven by a brightness envelope that opens on attack"""
    notes = [(None if m is None else m + transpose, d) for m, d in notes]
    pitch, gate, starts, n = legato_curves(notes, glide_s=0.03, tail_s=0.6)
    t = np.arange(n) / SR
    vd = vibrato_depth(starts, n, delay=0.35, ramp=0.5, min_dur=0.55)
    scoop = np.zeros(n)
    flare = np.zeros(n)
    for st, _ in starts:
        i0 = int(st * SR)
        m = min(int(0.25 * SR), n - i0)
        k = np.arange(m) / SR
        scoop[i0:i0 + m] += -0.35 * np.exp(-k / 0.035)
        flare[i0:i0 + m] += np.exp(-k / 0.09)
    f = midi_hz(pitch + scoop + 0.20 * vd * np.sin(2 * np.pi * 5.2 * t) + 0.03 * smooth_noise(n, 4.0, rng))
    ph = 2 * np.pi * np.cumsum(f) / SR
    a = articulation(starts, n, dip=0.2, att=0.07, gate=gate)
    a *= 1.0 + 0.06 * vd * np.sin(2 * np.pi * 5.2 * t)
    b = np.clip(0.18 + 0.55 * a + 0.35 * flare * gaussian_filter1d(gate, 0.01 * SR), 0, 1.2)
    y = np.zeros(n)
    norm = np.zeros(n)
    for k in range(1, 22):
        ak = k ** 0.3 * np.exp(-(k - 1) / (1.0 + 6.0 * b))
        ak = np.where(f * k < 15000, ak, 0.0)
        y += ak * np.sin(k * ph)
        norm += ak ** 2
    y /= np.sqrt(norm + 1e-9)
    y = peq(y, 1250, 3.0, 1.2)
    y = peq(y, 3200, -3.0, 1.0)
    breath = filt(sos_bp(900, 4500), rng.standard_normal(n)) * (0.015 * a + 0.04 * flare)
    return amp * (y * a + breath)


# ============================================================================= VOICE-OVER

def split_sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?…])\s+", text.strip()) if s.strip()]


def piper_tts(text, out_wav, length_scale):
    cmd = [sys.executable, "-m", "piper", "-m", VOICE, "--length-scale", f"{length_scale:.4f}", "-f", out_wav]
    r = subprocess.run(cmd, input=text.encode("utf-8"), capture_output=True)
    if r.returncode != 0 or not os.path.exists(out_wav):
        raise RuntimeError("piper failed: " + r.stderr.decode(errors="replace")[-800:])


def sox_pitch_resample(inp, out):
    cmd = ["sox", inp, "-b", "32", "-e", "floating-point", out, "pitch", str(PITCH_CENTS), "rate", "-v", str(SR)]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError("sox failed: " + r.stderr.decode(errors="replace"))


def trim_silence(x, rel_db=-45.0, pad_s=0.015):
    e = control_env(x, int(0.005 * SR), "peak")
    thr = np.max(e) * undb(rel_db)
    idx = np.where(e > thr)[0]
    a = max(idx[0] * int(0.005 * SR) - int(pad_s * SR), 0)
    b = min((idx[-1] + 1) * int(0.005 * SR) + int(pad_s * SR), len(x))
    return x[a:b]


def speech_bounds(x, rel_db=-38.0, hop_s=0.005):
    hop = int(hop_s * SR)
    e = control_env(x, hop, "rms")
    thr = np.max(e) * undb(rel_db)
    idx = np.where(e > thr)[0]
    return idx[0] * hop / SR, (idx[-1] + 1) * hop / SR


def find_pauses(x, min_gap_s=0.07, rel_db=-32.0, hop_s=0.005):
    hop = int(hop_s * SR)
    e = control_env(x, hop, "rms")
    thr = np.max(e) * undb(rel_db)
    quiet = e < thr
    gaps = []
    i = 0
    while i < len(quiet):
        if quiet[i]:
            j = i
            while j < len(quiet) and quiet[j]:
                j += 1
            if (j - i) * hop_s >= min_gap_s and i > 0 and j < len(quiet):
                gaps.append(((i * hop) / SR, (j * hop) / SR))
            i = j
        else:
            i += 1
    return gaps


def process_vo(x, rng):
    """mono 48k speech -> (dry_mono_processed). EQ, gate, de-ess, compression."""
    x = x / (np.max(np.abs(x)) + 1e-12) * undb(-3)
    # EQ: highpass, warmth, a touch of low-mid body, tame the x-low model's nasal/metallic zone
    x = filt(sos_hp(PROC["highpass_hz"], 4), x)
    x = peq(x, 200.0, PROC["warmth_db_at_200hz"], 0.9)
    x = peq(x, 380.0, 1.0, 1.2)
    x = peq(x, 2900.0, -1.5, 1.4)
    x = peq(x, 5200.0, 1.0, 1.0)          # a little presence
    x = filt(sos_lp(7600.0, 4), x)        # remove 16 kHz-model hash at the band edge
    hop = int(0.001 * SR)
    ctrl = SR / hop
    # --- noise gate between words (mild, -14 dB floor) ---
    e = control_env(x, hop, "peak")
    e = gaussian_filter1d(e, 3)
    thr = np.max(e) * undb(-40.0)
    tgt = np.where(e > thr, 1.0, undb(-14.0))
    g = _gate(tgt, ctrl)
    x = x * ctrl_to_samples(g, hop, len(x))
    # --- de-esser (6-9 kHz region; source band-limited at 8 kHz) ---
    if PROC.get("deesser", True):
        band = filt(sos_bp(5200.0, 7900.0, 3), x)
        eb = gaussian_filter1d(control_env(band, hop, "rms"), 2)
        ef = gaussian_filter1d(control_env(x, hop, "rms"), 2)
        ratio = eb / (ef + 1e-9)
        lim = 0.22
        gr = np.where(ratio > lim, (lim / ratio) ** 0.8, 1.0)
        gr = np.maximum(gr, undb(-8.0))
        gr = ballistics(gr, ctrl, att_s=0.001, rel_s=0.05)
        x = x + band * (ctrl_to_samples(gr, hop, len(x)) - 1.0)
    # --- soft compression 2.5:1 above -20 dBFS (rms 10 ms), soft knee ---
    er = np.sqrt(gaussian_filter1d(control_env(x, hop, "rms") ** 2, 5))
    lvl = db(er)
    over = lvl - (-20.0)
    knee = 6.0
    red = np.where(over <= -knee / 2, 0.0,
                   np.where(over >= knee / 2, over * (1 - 1 / 2.5),
                            (1 - 1 / 2.5) * (over + knee / 2) ** 2 / (2 * knee)))
    gc = ballistics(undb(-red), ctrl, att_s=0.008, rel_s=0.15)
    x = x * ctrl_to_samples(gc, hop, len(x))
    return x


def _gate(tgt, ctrl):
    """fast open (2 ms), hold 80 ms, slow close (100 ms)"""
    co = np.exp(-1 / (0.002 * ctrl))
    cc = np.exp(-1 / (0.100 * ctrl))
    hold_n = int(0.08 * ctrl)
    g = tgt[0]
    out = np.empty_like(tgt)
    h = 0
    for i, v in enumerate(tgt):
        if v >= g:
            g = co * g + (1 - co) * v
            h = hold_n
        elif h > 0:
            h -= 1
        else:
            g = cc * g + (1 - cc) * v
        out[i] = g
    return out


def render_line(cue, scale, tmp):
    """synthesise one cue sentence by sentence; returns mono 48k raw speech + sentence offsets"""
    parts = []
    offs = []
    pos = 0.0
    for j, sent in enumerate(split_sentences(cue["text"])):
        w16 = os.path.join(tmp, f"c{cue['id']}_{j}_{scale:.4f}.wav")
        w48 = w16.replace(".wav", "_48k.wav")
        piper_tts(sent, w16, scale)
        sox_pitch_resample(w16, w48)
        y, sr = sf.read(w48, dtype="float64")
        assert sr == SR
        if y.ndim > 1:
            y = y.mean(axis=1)
        y = trim_silence(y)
        if parts:
            parts.append(np.zeros(int(SENTENCE_GAP_S * SR)))
            pos += SENTENCE_GAP_S
        offs.append((sent, pos, pos + len(y) / SR, y))
        parts.append(y)
        pos += len(y) / SR
    return np.concatenate(parts), offs


def build_voiceover():
    log("VO: sintesi Piper + trattamento")
    cues = VO_CFG["cues"]
    rng = rng_for(9001)
    vo_dry = np.zeros((2, N))
    vo_send = np.zeros((2, N))
    ir = make_ir(rt60=1.1, length=1.6, predelay=0.018, rng=rng_for(9002), hf_ratio=0.5)
    lines = []
    with tempfile.TemporaryDirectory(prefix="agente3_vo_") as tmp:
        for k, cue in enumerate(cues):
            t_cue = float(cue["time_s"])
            limit = float(cues[k + 1]["time_s"]) - 0.25 if k + 1 < len(cues) else MUST_END
            scale = PIPER_LENGTH_SCALE
            while True:
                raw, offs = render_line(cue, scale, tmp)
                proc = process_vo(raw, rng)
                s0, s1 = speech_bounds(proc)
                if t_cue + (s1 - s0) <= limit or scale <= PIPER_MIN_SCALE + 1e-6:
                    break
                scale = max(scale - 0.02, PIPER_MIN_SCALE)
                log(f"  VO{cue['id']} troppo lunga, length-scale -> {scale:.3f}")
            proc = proc[int(s0 * SR):]  # speech onset exactly on the cue time
            # loudness of speech: active-block RMS -> -20 dBFS
            e = control_env(proc, int(0.02 * SR), "rms")
            act = e[e > np.max(e) * undb(-30)]
            proc *= undb(-20.0) / np.sqrt(np.mean(act ** 2))
            dry = np.vstack([proc, proc])  # dead centre, same signal on both channels
            wet = convolve_stereo(np.pad(dry, ((0, 0), (0, int(1.6 * SR)))), ir)
            wetmix = PROC["reverb_wet"]
            line = np.pad(dry, ((0, 0), (0, int(1.6 * SR)))) * (1 - wetmix) + wet * wetmix * 1.6
            place(vo_dry, line, t_cue)
            sb0, sb1 = speech_bounds(proc)
            # sentence timings (relative to placement), shifted by the trimmed onset
            sents = []
            for sent, a, b, y in offs:
                sents.append({"text": sent, "t0": t_cue + a - s0, "t1": t_cue + b - s0, "audio": y})
            lines.append({"id": cue["id"], "cue": t_cue, "start": t_cue + sb0, "end": t_cue + sb1,
                          "scale": scale, "sentences": sents, "limit": limit, "line": line})
            log(f"  VO{cue['id']}: {t_cue + sb0:.3f} -> {t_cue + sb1:.3f} s (dur {sb1 - sb0:.2f}s, "
                f"length-scale {scale:.3f}, limite {limit:.2f})")
    return vo_dry, lines


# ============================================================================= SUBTITLES

def split_rows(text, maxc=SUB_MAX_CHARS):
    if len(text) <= maxc:
        return [text]
    words = text.split()
    weak = {"il", "lo", "la", "i", "gli", "le", "un", "uno", "una", "di", "a", "da", "in", "con", "su", "per",
            "tra", "fra", "e", "o", "si", "ci", "che", "non", "del", "della", "al", "alla", "sul", "sulla"}
    best = None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        score = max(len(a), len(b)) + (100 if max(len(a), len(b)) > maxc else 0)
        score += 8 if words[i - 1].lower().strip(",.;:") in weak else 0
        score -= 6 if words[i - 1][-1] in ",;:" else 0
        if best is None or score < best[0]:
            best = (score, a, b)
    return [best[1], best[2]]


def fits(text):
    return all(len(r) <= SUB_MAX_CHARS for r in split_rows(text))


def chunk_sentence(sent):
    """split a sentence into subtitle chunks that fit in 2 rows of <= 42 chars"""
    if fits(sent):
        return [sent]
    clauses = [c.strip() for c in re.split(r"(?<=[,;:])\s+", sent)]
    chunks, cur = [], ""
    for c in clauses:
        cand = (cur + " " + c).strip()
        if cur and not fits(cand):
            chunks.append(cur)
            cur = c
        else:
            cur = cand
    if cur:
        chunks.append(cur)
    out = []
    for c in chunks:
        while not fits(c):
            w = c.split()
            out.append(" ".join(w[: len(w) // 2]))
            c = " ".join(w[len(w) // 2:])
        out.append(c)
    return out


def srt_time(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_srt(lines):
    events = []
    for L in lines:
        for s in L["sentences"]:
            chunks = chunk_sentence(s["text"])
            y = s["audio"]
            a0, a1 = speech_bounds(y, rel_db=-40)
            st, en = max(s["t0"] + a0, L["start"]), min(s["t0"] + a1, L["end"])
            if len(chunks) == 1:
                events.append((st, en, chunks[0]))
                continue
            gaps = find_pauses(y)
            total = sum(len(c) for c in chunks)
            bounds = [st]
            acc = 0
            for c in chunks[:-1]:
                acc += len(c)
                expect = a0 + (a1 - a0) * acc / total
                if not [g for g in gaps if abs(0.5 * (g[0] + g[1]) - expect) < 1.2]:
                    for rel in (-26.0, -20.0):
                        gaps = find_pauses(y, min_gap_s=0.05, rel_db=rel)
                        if [g for g in gaps if abs(0.5 * (g[0] + g[1]) - expect) < 1.2]:
                            break
                cand = [g for g in gaps if abs(0.5 * (g[0] + g[1]) - expect) < 1.2]
                if cand:  # the comma pause: longest nearby silence
                    g = max(cand, key=lambda g: (g[1] - g[0]) - 0.15 * abs(0.5 * (g[0] + g[1]) - expect))
                    bounds.append((s["t0"] + g[0], s["t0"] + g[1]))
                    continue
                bounds.append((s["t0"] + expect, s["t0"] + expect))
            bounds.append(en)
            cur = st
            for i, c in enumerate(chunks):
                if i < len(chunks) - 1:
                    gend, gnext = bounds[i + 1]
                    events.append((cur, gend, c))
                    cur = gnext
                else:
                    events.append((cur, en, c))
    os.makedirs(os.path.dirname(SUBS_PATH), exist_ok=True)
    with open(SUBS_PATH, "w", encoding="utf-8") as f:
        for i, (a, b, txt) in enumerate(events, 1):
            f.write(f"{i}\n{srt_time(a)} --> {srt_time(b)}\n" + "\n".join(split_rows(txt)) + "\n\n")
    return events


# ============================================================================= MUSIC

def build_music(vo_lines):
    log("MUSICA: composizione e sintesi")
    vo_end = {L["id"]: L["end"] for L in vo_lines}
    dry = np.zeros((2, N))
    send = np.zeros((2, N))      # hall reverb send
    gtr = np.zeros(N)            # twang guitar mono bus -> ping-pong echo
    R = rng_for

    def put(sig, t0, rev=0.35, to_dry=1.0):
        if sig.ndim == 1:
            sig = to_stereo(sig, 0.0)
        place(dry, sig * to_dry, t0)
        place(send, sig * rev, t0)

    # ---------- 1. Il Corridoio: bordone re minore (celli/bassi), swell lento
    s = S[0]
    r = R(1)
    for m, a, att, t0, dur in [(38, 0.085, 6.0, s["t0"], s["t1"] - s["t0"] + 1.0),
                               (45, 0.055, 7.0, s["t0"] + 1.5, s["t1"] - s["t0"] - 0.5),
                               (50, 0.030, 5.0, 7.0, s["t1"] - 7.0 + 0.5)]:
        put(string_note(midi_hz(m), dur, a, r, voices=5, detune=7, attack=att, release=2.5,
                        cutoff=750 if m < 48 else 1300, pan=0.25, spread=0.35, vib_depth=3.0), t0, rev=0.45)
    # breath of the room (very low filtered noise swell under the drone)
    n1 = int((s["t1"] - s["t0"]) * SR)
    br = filt(sos_bp(60, 300), r.standard_normal((2, n1))) * 0.025
    br *= env_ar(n1, 5.0, 2.0) * (0.6 + 0.4 * smooth_noise(n1, 0.2, r))
    put(br, s["t0"], rev=0.2)

    # ---------- 2. La Soglia: campana tubolare, crescendo archi, timpani
    s = S[1]
    r = R(2)
    put(to_stereo(tubular_bell(midi_hz(62), 0.42, r, dur=11.0), 0.15), BELL_1, rev=0.6)
    put(string_note(midi_hz(38), s["t1"] - s["t0"], 0.07, r, voices=5, attack=1.0, release=1.0,
                    cutoff=800, pan=0.3, spread=0.3, vib_depth=3.0), s["t0"], rev=0.4)
    span = s["t1"] - s["t0"]
    chords = [([50, 53, 57], 0.00), ([46, 50, 53, 58], 0.25), ([43, 50, 55, 58], 0.50),
              ([45, 52, 57, 61, 64], 0.75)]
    for notes, x0 in chords:
        t0 = s["t0"] + x0 * span
        d = span * 0.25
        a0 = 0.012 + 0.10 * x0 ** 1.8
        a1 = 0.012 + 0.10 * (x0 + 0.25) ** 1.8
        for m in notes:
            p = float(np.clip(0.45 - (m - 36) / 45.0, -0.6, 0.6))
            sig = string_note(midi_hz(m), d + 0.15, 1.0, r, attack=0.9, release=0.9 if x0 < 0.75 else 0.5,
                              cutoff=1800 + 2600 * x0, pan=p, spread=0.55,
                              amp_curve=([0, d + 1.5], [a0, a1]))
            put(sig, t0, rev=0.45)
    timpani_roll(dry, midi_hz(38), s["t0"] + 4.0, s["t0"] + 7.0, 0.04, 0.10, r)
    timpani_roll(dry, midi_hz(33), s["t0"] + 9.0, s["t1"] - 0.05, 0.04, 0.24, r)
    put(to_stereo(timpani(midi_hz(38), 0.45, r), -0.25), s["t1"], rev=0.35)   # downbeat of act III

    # ---------- 3. Il Duello: fischio solista, chitarra baritona twang, eco stereo, timpani
    s = S[2]
    r = R(3)
    phraseA = [(62, 0.40), (69, 1.40), (67, 0.28), (65, 0.28), (64, 0.32), (65, 0.32), (62, 1.30)]
    tA = s["t0"] + 0.6
    put(to_stereo(whistle(phraseA, 0.075, r), -0.12), tA, rev=0.55)
    phraseB = [(57, 0.32), (58, 0.32), (60, 0.32), (62, 1.10), (60, 0.28), (58, 0.28), (57, 0.28),
               (55, 0.80), (57, 0.35), (53, 0.35), (52, 0.40), (50, 1.30)]
    lenB = sum(d for _, d in phraseB)
    tB = min(max(s["t0"] + 13.5, vo_end.get(2, 0) + 0.35), s["t1"] + 0.2 - lenB)
    put(to_stereo(whistle(phraseB, 0.075, r), -0.12), tB, rev=0.55)
    gt = [(s["t0"], 38, 4.0, 0.34), (s["t0"] + 2.5, 45, 1.2, 0.16), (s["t0"] + 2.8, 48, 1.4, 0.14),
          (s["t0"] + 3.4, 50, 2.5, 0.16),
          (TIMPANI_HITS[0], 38, 4.0, 0.30), (TIMPANI_HITS[0] + 2.4, 41, 1.0, 0.10),
          (TIMPANI_HITS[0] + 2.7, 40, 1.8, 0.10),
          (TIMPANI_HITS[1], 33, 4.0, 0.30),
          (TIMPANI_HITS[2], 38, 3.0, 0.30), (TIMPANI_HITS[2] + 2.2, 45, 2.0, 0.12),
          (s["t1"] - 1.2, 33, 0.6, 0.20), (s["t1"] - 0.9, 36, 0.6, 0.20), (s["t1"] - 0.6, 37, 0.7, 0.22)]
    for t0, m, d, a in gt:
        place_mono(gtr, twang(midi_hz(m), d, a, r, t60=3.0), t0)
    for th in TIMPANI_HITS:
        put(to_stereo(timpani(midi_hz(38 if th != TIMPANI_HITS[1] else 33), 0.40, r), -0.25), th, rev=0.35)
    # very soft strings bed (kept sparse under VO2)
    for notes, t0, d in [([50, 57, 65], s["t0"], 10.0), ([43, 55, 58], s["t0"] + 10.0, 6.0),
                         ([45, 52, 61], s["t0"] + 16.0, 4.2)]:
        chord_pad(dry, notes, t0, d, 0.020, r, attack=2.0, release=2.0, cutoff=1600)
        chord_pad(send, notes, t0, d, 0.010, r, attack=2.0, release=2.0, cutoff=1600)

    # ---------- 4. L'Assedio: ostinato chitarra baritona + archi tesi in tremolo, in crescita
    s = S[3]
    r = R(4)
    e8 = 0.30                      # 100 bpm eighths
    bar = 8 * e8
    pat = {"D": [38, 38, 45, 38, 48, 38, 46, 45], "Bb": [34, 34, 41, 34, 45, 34, 43, 41],
           "A": [33, 33, 40, 33, 43, 33, 41, 40], "G": [31, 31, 38, 31, 41, 31, 40, 38]}
    chordv = {"D": [50, 53, 57], "Bb": [46, 50, 53], "A": [45, 49, 52], "G": [43, 46, 50]}
    prog = ["D", "D", "Bb", "A", "D", "D", "G", "A"]
    nb = int((s["t1"] - s["t0"]) // bar)
    for b in range(nb + 1):
        key = prog[b % len(prog)]
        tb = s["t0"] + b * bar
        grow = b / max(nb, 1)
        notes = pat[key] if b < nb else [33, 40, 45, 49]
        for i, m in enumerate(notes):
            t0 = tb + i * e8
            if t0 >= s["t1"] - 0.05:
                break
            acc = 1.0 if i in (0, 4) else 0.72
            a = (0.42 + 0.22 * grow) * acc * r.uniform(0.93, 1.05)
            place_mono(gtr, twang(midi_hz(m), 0.55, a, r, t60=0.9, drive=3.2), t0)
            if b >= 4:  # octave doubling for growth
                place_mono(gtr, twang(midi_hz(m + 12), 0.4, a * 0.35, r, t60=0.7, drive=2.0), t0 + 0.006)
        if b < nb:
            voic = chordv[key] + ([v + 12 for v in chordv[key]] if b >= 4 else [])
            for m in voic:
                p = float(np.clip(0.45 - (m - 36) / 45.0, -0.6, 0.6))
                a = 0.022 + 0.070 * grow ** 1.3
                sig = string_note(midi_hz(m), bar + 0.05, a, r, voices=5, attack=0.12, release=0.35,
                                  cutoff=2200 + 2000 * grow, pan=p, spread=0.6, tremolo=12.0, vib_depth=4.0)
                put(sig, tb, rev=0.35)
            if b >= 4:
                put(to_stereo(timpani(midi_hz(38 if key in ("D",) else 33), 0.22 + 0.06 * (b - 4), r), -0.25),
                    tb, rev=0.3)
    timpani_roll(dry, midi_hz(33), s["t1"] - 1.4, s["t1"] - 0.02, 0.08, 0.28, r)
    put(string_note(midi_hz(26), s["t1"] - s["t0"], 0.05, r, voices=4, attack=4.0, release=0.4,
                    cutoff=400, pan=0.2, spread=0.2), s["t0"], rev=0.2)

    # ---------- 5. La Giostra: campana, tromba solista, archi caldi
    s = S[4]
    r = R(5)
    put(to_stereo(tubular_bell(midi_hz(62), 0.34, r, dur=11.0), 0.15), BELL_2, rev=0.6)
    warm = [([50, 53, 57, 62], BELL_2, 4.0), ([46, 50, 53, 57], BELL_2 + 4.0, 3.5),
            ([43, 50, 55, 58], BELL_2 + 7.5, 3.5), ([45, 52, 57, 61], BELL_2 + 11.0, 2.0),
            ([50, 57, 62, 65], BELL_2 + 13.0, 2.0), ([46, 50, 55], BELL_2 + 15.0, 1.0),
            ([45, 52, 61], BELL_2 + 16.0, 1.6)]
    for notes, t0, d in warm:
        chord_pad(dry, notes, t0, d + 0.2, 0.028, r, attack=1.2, release=1.8, cutoff=2000, vib_depth=6.0)
        chord_pad(send, notes, t0, d + 0.2, 0.014, r, attack=1.2, release=1.8, cutoff=2000, vib_depth=6.0)
    put(string_note(midi_hz(38), s["t1"] - s["t0"], 0.04, r, voices=4, attack=2.0, release=2.0,
                    cutoff=600, pan=0.25, spread=0.2), s["t0"], rev=0.3)
    tp1 = [(69, 2.20), (None, 0.0), (70, 0.50), (69, 0.50), (67, 0.50), (65, 2.00), (None, 0.0),
           (64, 0.45), (65, 0.45), (67, 0.45), (69, 1.90)]
    tp1 = [x for x in tp1 if x[1] > 0]
    gaps1 = [(TRUMPET_T, tp1[:1]), (TRUMPET_T + 2.2, tp1[1:5]), (TRUMPET_T + 5.7, tp1[5:])]
    for t0, ph in gaps1:
        put(to_stereo(trumpet(ph, 0.15, r), 0.22), t0, rev=0.55)
    tp2 = [(74, 0.90), (72, 0.35), (70, 0.35), (69, 0.60), (67, 0.40), (64, 0.40), (62, 1.70)]
    t2 = min(max(TRUMPET_T + 9.4, vo_end.get(3, 0) + 0.15), s["t1"] - 3.6)
    put(to_stereo(trumpet(tp2, 0.19, r), 0.22), t2, rev=0.6)

    # ---------- 6. L'Incontro: arpeggio chitarra (nylon) + ripresa sparsa del fischio
    s = S[5]
    r = R(6)
    step = 0.28
    arps = [[38, 45, 50, 53, 57], [34, 41, 45, 50, 53], [31, 38, 43, 46, 50], [33, 40, 43, 49, 52],
            [38, 45, 50, 53, 57], [31, 38, 40, 46, 50], [33, 40, 45, 50, 52]]
    order = [0, 1, 2, 3, 4, 3, 2, 1]
    t = s["t0"]
    for ci, ch in enumerate(arps):
        for k, o in enumerate(order):
            m = ch[o]
            if ci == len(arps) - 1 and k == 3:
                ch = [33, 40, 45, 49, 52]   # sus4 -> A major
            a = (0.38 if k == 0 else 0.26) * r.uniform(0.88, 1.05)
            sig = nylon(midi_hz(m), 2.6, a, r)
            put(to_stereo(sig, -0.2 + 0.08 * (o - 2)), t + r.uniform(-0.008, 0.008), rev=0.35)
            t += step
    for i, m in enumerate([33, 40, 45, 49, 52, 57]):   # final strum
        put(to_stereo(nylon(midi_hz(m), 3.5, 0.26, r, t60=3.0), -0.2 + 0.06 * i), t + 0.03 * i, rev=0.4)
    wpre = [(57, 0.40), (62, 1.30), (60, 0.35), (57, 1.40)]
    tw1 = s["t0"] + 0.4
    put(to_stereo(whistle(wpre, 0.055, r), -0.12), tw1, rev=0.6)
    wpost = [(62, 0.45), (69, 1.20), (67, 0.30), (65, 0.30), (64, 1.60)]
    lpost = sum(d for _, d in wpost)
    tw2 = min(max(vo_end.get(4, 0) + 0.35, s["t0"] + 11.0), s["t1"] - lpost - 0.3)
    put(to_stereo(whistle(wpost, 0.055, r), -0.12), tw2, rev=0.6)
    put(string_note(midi_hz(38), s["t1"] - s["t0"], 0.022, r, voices=4, attack=3.0, release=2.0,
                    cutoff=500, pan=0.2, spread=0.2), s["t0"], rev=0.3)

    # ---------- 7. Le Ombre / Chiusa: risoluzione su Re maggiore add6, campana finale
    s = S[6]
    r = R(7)
    res = [([43, 50, 55, 58, 62], s["t0"], 3.0, 0.030), ([45, 52, 57, 62], s["t0"] + 3.0, 1.5, 0.030),
           ([45, 52, 57, 61], s["t0"] + 4.5, 1.5, 0.032)]
    for notes, t0, d, a in res:
        chord_pad(dry, notes, t0, d + 0.2, a, r, attack=1.0, release=1.5, cutoff=2200, vib_depth=6.0)
        chord_pad(send, notes, t0, d + 0.2, a * 0.5, r, attack=1.0, release=1.5, cutoff=2200, vib_depth=6.0)
    tD = s["t0"] + 6.0
    dadd6 = [38, 45, 50, 54, 57, 59, 62, 66]
    dD = 8.5
    for m in dadd6:
        p = float(np.clip(0.45 - (m - 36) / 45.0, -0.6, 0.6))
        sig = string_note(midi_hz(m), dD, 0.045, r, attack=2.0, release=3.5, cutoff=2000, pan=p,
                          spread=0.6, vib_depth=5.0)
        put(sig, tD, rev=0.5)
    for i, m in enumerate([38, 45, 50, 54, 59, 62]):
        put(to_stereo(nylon(midi_hz(m), 5.0, 0.20, r, t60=4.0), -0.25 + 0.08 * i), tD + 0.035 * i, rev=0.5)
    wfin = [(66, 2.0), (64, 0.5), (62, 2.4)]
    put(to_stereo(whistle(wfin, 0.045, r), -0.12), tD + 0.6, rev=0.7)
    put(to_stereo(tubular_bell(midi_hz(62), 0.26, r, dur=7.5), 0.15), FINAL_BELL_S, rev=0.65)

    # ---------- twang bus: tube saturation done per note; wide ping-pong echo + reverb
    log("MUSICA: eco ping-pong, riverbero")
    echo = pingpong(gtr, delay_s=0.45, fb=0.42, taps=7, lp_hz=2800)
    place(dry, to_stereo(gtr, 0.0), 0.0)
    place(dry, echo * 0.85, 0.0)
    place(send, to_stereo(gtr, 0.0) * 0.30 + echo * 0.2, 0.0)

    ir = make_ir(rt60=3.0, length=4.5, predelay=0.03, rng=rng_for(8001), hf_ratio=0.5)
    wet = convolve_stereo(send, ir)
    music = dry + 0.55 * wet
    # global envelope: fade-in from silence, everything silent before SILENCE_FROM_S
    t = np.arange(N) / SR
    g = np.clip(t / FADE_IN_S, 0, 1) ** 2
    fo0, fo1 = 116.0, SILENCE_FROM_S - 0.3
    g *= np.where(t < fo0, 1.0, np.where(t > fo1, 0.0, 0.5 + 0.5 * np.cos(np.pi * (t - fo0) / (fo1 - fo0))))
    return music * g


def place_mono(bus, sig, t0):
    i0 = int(round(t0 * SR))
    a, b = max(i0, 0), min(i0 + len(sig), len(bus))
    if b > a:
        bus[a:b] += sig[a - i0:b - i0]


# ============================================================================= SFX

def stick_slip(dur, rate, amp_env, rng, resonances, jitter=0.25):
    n = int(dur * SR)
    rate = np.asarray(rate)
    ph = np.cumsum(rate * (1 + jitter * rng.standard_normal(n) * 0.2)) / SR
    k = np.floor(ph)
    idx = np.where(np.diff(k) > 0)[0] + 1
    imp = np.zeros(n)
    imp[idx] = rng.uniform(0.4, 1.0, len(idx)) * np.sign(rng.uniform(-1, 1, len(idx)))
    imp += 0.02 * rng.standard_normal(n) * (amp_env > 0.01)
    y = np.zeros(n)
    for f0, q, g in resonances:
        y += g * resonator(imp, f0, q)
    y *= amp_env
    return y / (np.max(np.abs(y)) + 1e-12)


def build_sfx():
    log("SFX: orologio, lampadina, vento, portale, mare")
    dry = np.zeros((2, N))
    room = np.zeros((2, N))
    t = np.arange(N) / SR
    r = rng_for(20)

    # clock: dry tick-tock, 1 per second, in a small room; stops at the bell
    k = 0
    tt = 0.5
    while tt < BELL_1 - 0.05:
        n = int(0.08 * SR)
        x = np.zeros(n)
        x[0] = 1.0
        x += r.standard_normal(n) * np.exp(-np.arange(n) / (0.0012 * SR)) * 0.6
        hz = 3100.0 if k % 2 == 0 else 2550.0
        y = resonator(x, hz, 28) + 0.6 * resonator(x, hz * 1.63, 22) + 0.5 * resonator(x, 950, 6) + 0.3 * x
        y /= np.max(np.abs(y))
        a = 0.075 * r.uniform(0.92, 1.0) * min(1.0, tt / 2.0 + 0.4)
        place(dry, to_stereo(y * a, 0.35), tt)
        place(room, to_stereo(y * a * 0.8, 0.35), tt)
        tt += 1.0
        k += 1

    # bulb creak: twice per pendulum period, damped
    half = BULB_PERIOD / 2
    tt = 0.9
    while tt < S[0]["t1"] + 1.0:
        d = 0.55
        n = int(d * SR)
        x = np.linspace(0, 1, n)
        ae = np.sin(np.pi * x) ** 1.5
        rate = 28 + 35 * np.sin(np.pi * x)
        y = stick_slip(d, rate, ae, r, [(1150, 14, 1.0), (1980, 16, 0.7), (3300, 18, 0.35), (640, 10, 0.4)])
        a = 0.030 * np.exp(-BULB_DAMP * tt / BULB_PERIOD * 2 * np.pi) * r.uniform(0.7, 1.0)
        fade = np.clip((S[0]["t1"] + 1.0 - tt) / 2.0, 0, 1)
        place(dry, to_stereo(y * a * fade, -0.1), tt)
        place(room, to_stereo(y * a * fade * 0.9, -0.1), tt)
        tt += half

    # door / portal creak (ease in-out opening), frames from config
    d = DOOR_T1 - DOOR_T0
    n = int(d * SR)
    x = np.linspace(0, 1, n)
    vel = 6 * x * (1 - x) / 1.5
    wob = 0.75 + 0.25 * smooth_noise(n, 1.5, r)
    rate = 16 + 230 * vel ** 1.3 * wob
    ae = np.clip(vel, 0, 1) ** 0.6 * (0.7 + 0.3 * smooth_noise(n, 3.0, r))
    ae *= np.minimum(x / 0.03, 1) * np.minimum((1 - x) / 0.05, 1)
    y = stick_slip(d, rate, ae, r, [(190, 6, 1.0), (430, 8, 0.8), (780, 10, 0.55), (1350, 12, 0.35),
                                    (2300, 14, 0.2)])
    y = filt(sos_hp(70), y)
    place(dry, to_stereo(y * 0.30, -0.15), DOOR_T0)
    place(room, to_stereo(y * 0.30, -0.15), DOOR_T0)

    # wind: corridor (soft, narrow) then sea wind opening wide ~0:18 (when the door is open)
    def wind_layer(rng, body, hiss, whistles, gust_rate):
        m = rng.standard_normal(N)
        sd = rng.standard_normal(N)
        gust = smooth_noise(N, gust_rate, rng)
        g = 0.35 + 0.65 * np.clip((gust + 1.6) / 3.2, 0, 1) ** 1.6
        def shape(w):
            out = filt(sos_bp(*body), w) * g + 0.35 * filt(sos_bp(*hiss), w) * g ** 2
            for f0, q, a in whistles:
                xf = np.clip(0.5 + 0.4 * gust, 0, 1)   # pitch of the whistle follows the gusts
                out += a * (resonator(w, f0, q) * (1 - xf) + resonator(w, f0 * 1.07, q) * xf) * g ** 3
            return out
        return shape(m), shape(sd)

    m1, s1 = wind_layer(rng_for(21), (150, 700), (900, 3200), [(620, 30, 0.6), (980, 35, 0.35)], 0.18)
    corr_db = keyframes([(0, -40), (2, -6), (S[0]["t1"], -8), (DOOR_T0 + 3, -10), (19.5, -60), (DUR, -60)])
    w1 = undb(corr_db) * 0.20
    dry += np.vstack([m1 + 0.25 * s1, m1 - 0.25 * s1]) * w1

    m2, s2 = wind_layer(rng_for(22), (60, 500), (700, 4200), [(480, 25, 0.4), (760, 30, 0.3), (1300, 35, 0.15)],
                        0.12)
    sea_db = keyframes([(0, -80), (16.0, -45), (18.0, 0), (21.0, -2), (26.0, -6), (30.0, -9), (50.0, -9),
                        (52.0, -7), (68.0, -6), (70.0, -10), (102.0, -11), (110.0, -12), (117.0, -24),
                        (SILENCE_FROM_S - 0.4, -80), (DUR, -80)])
    width = keyframes([(0, 0.15), (16.5, 0.15), (19.5, 1.0), (DUR, 1.0)])
    w2 = undb(sea_db) * 0.24
    dry += np.vstack([m2 + width * s2, m2 - width * s2]) * w2 / np.sqrt(1 + width ** 2) * np.sqrt(2)

    # sea waves (section 7, slow swells, stereo)
    r = rng_for(23)
    tt = S[6]["t0"] - 3.0
    while tt < SILENCE_FROM_S - 4.0:
        per = r.uniform(6.5, 9.0)
        d = per + 3.0
        n = int(d * SR)
        x = np.arange(n) / SR
        rise = r.uniform(2.4, 3.4)
        envw = np.where(x < rise, np.sin(0.5 * np.pi * x / rise) ** 2, np.exp(-(x - rise) / r.uniform(2.0, 3.0)))
        crash = np.where(x < rise, (x / rise) ** 6, np.exp(-(x - rise) / 1.0))
        L = (filt(sos_bp(70, 600), r.standard_normal(n)) * envw * 1.0
             + filt(sos_bp(1200, 7000), r.standard_normal(n)) * crash * 0.45
             + filt(sos_bp(500, 1600), r.standard_normal(n)) * envw * crash * 0.4)
        Rr = (filt(sos_bp(70, 600), r.standard_normal(n)) * envw * 1.0
              + filt(sos_bp(1200, 7000), r.standard_normal(n)) * crash * 0.45
              + filt(sos_bp(500, 1600), r.standard_normal(n)) * envw * crash * 0.4)
        p = r.uniform(-0.5, 0.5)
        gl, gr = pan_gains(p)
        a = 0.10 * r.uniform(0.75, 1.0)
        place(dry, np.vstack([L * gl, Rr * gr]) * a * np.sqrt(2), tt)
        tt += per

    ir_room = make_ir(rt60=0.35, length=0.6, predelay=0.004, rng=rng_for(8002), hf_ratio=0.6, early=10)
    sfx = dry + 0.45 * convolve_stereo(room, ir_room)
    g = np.clip(t / FADE_IN_S, 0, 1) ** 2
    fo0, fo1 = 116.5, SILENCE_FROM_S - 0.3
    g *= np.where(t < fo0, 1.0, np.where(t > fo1, 0.0, 0.5 + 0.5 * np.cos(np.pi * (t - fo0) / (fo1 - fo0))))
    return sfx * g


# ============================================================================= SFX v2 «Il duello»

def build_sfx_duel():
    """Passi presi dal ciclo del passo reale degli attori (lib/motion.py), spinta al portale, raffica della
    tromba, cappello, orologio, tempo fermo (silenzio + armonico di vetro) e ripartenza.
    Ritorna (mondo, fuori_dal_tempo): il primo si zittisce nel tempo fermo, il secondo no."""
    import bpy  # noqa: F401  (rende disponibile mathutils)
    from mathutils import Vector
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    from lib import motion as MO
    log("SFX duello: passi, portale, raffica, orologio, tempo fermo")
    st = CFG["story"]
    fz0, fz1 = st["freeze"]
    F_END = CFG["format"]["frame_end"]
    tz0, tz1 = f2s(fz0), f2s(fz1 + 1)
    world, free, room = np.zeros((2, N)), np.zeros((2, N)), np.zeros((2, N))
    r = rng_for(30)

    def step_sound(heavy):
        n = int(0.18 * SR)
        k = np.arange(n)
        x = r.standard_normal(n) * np.exp(-k / (0.010 * SR))
        heel = filt(sos_bp(90, 1100), x)
        scuff = filt(sos_bp(1600, 6500), r.standard_normal(n)) * np.exp(-k / (0.035 * SR)) * 0.4
        thump = resonator(x, 65 + 35 * heavy, 5) * 0.6 * heavy
        y = heel + scuff + thump
        return y / (np.max(np.abs(y)) + 1e-9)

    act_vi0 = next(a for a in CFG["acts"] if a["id"] == "VI")["frames"][0]
    for key, heavy, base in (("uomo", 0.55, 0.10), ("trombettiere", 1.0, 0.075), ("donna", 0.15, 0.06)):
        frz = (fz0, fz1) if key != "donna" else (fz0, act_vi0 - 1)
        trk = MO.Track(CFG["actors"][key]["blocking"], Vector(st["rose_center"]), st["duel_radius_m"], FPS,
                       F_END, 0.9, freeze=frz)
        for f in range(2, F_END + 1):
            if trk.w[f] < 0.25 or f in trk.cut:
                continue
            if np.floor(trk.phase[f - 1] * 2) == np.floor(trk.phase[f] * 2):
                continue
            p, spd = trk.p[f], trk.vel[f].length
            amp = base * (0.55 + 0.6 * min(1.0, spd / 2.6)) * r.uniform(0.85, 1.1)
            sig = to_stereo(step_sound(heavy) * amp, float(np.clip(p.x / 12.0, -0.8, 0.8)))
            bus = free if (key == "donna" and fz0 <= f <= fz1) else world
            place(bus, sig, f2s(f))
            if p.y < 0.5:      # corridoio: coda riverberante
                place(room, sig * 0.9, f2s(f))

    # spallata al portale: tonfo di legno + ferramenta
    n = int(0.9 * SR)
    x = r.standard_normal(n) * np.exp(-np.arange(n) / (0.02 * SR))
    door = resonator(x, 105, 8) + 0.6 * resonator(x, 230, 10) + 0.25 * resonator(x, 1900, 30)
    door /= np.max(np.abs(door))
    t_door = f2s(CFG["set"]["portal"]["open_frames"][0] + 4)
    place(world, to_stereo(door * 0.32, 0.05), t_door)
    place(room, to_stereo(door * 0.3, 0.05), t_door)

    # raffica della tromba: ruggito che cresce, si taglia di netto nel tempo fermo, riparte e si placa
    t = np.arange(N) / SR
    b0 = f2s(CFG["actors"]["trombettiere"]["trumpet"]["blow_frames"][0])
    env = np.clip((t - b0) / 0.35, 0, 1) ** 1.5 * (t < tz0)
    env += (t >= tz1) * np.exp(-np.maximum(t - tz1, 0) / 1.6)
    gust = 0.55 + 0.45 * np.clip(0.5 + 0.5 * smooth_noise(N, 0.9, r), 0, 1)
    nz = r.standard_normal(N)
    roar = filt(sos_bp(70, 2600), nz) + 0.5 * resonator(nz, 880, 25) * gust + 0.35 * resonator(nz, 1320, 30) * gust
    flutter = filt(sos_bp(2200, 7500), r.standard_normal(N)) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 13 * t)))
    blast = (roar * 0.30 + flutter * 0.07) * env * gust
    world += np.vstack([blast * 0.9, blast * 1.0])
    # cappello strappato via
    th = f2s(CFG["actors"]["uomo"]["hat_off"]["frame"])
    n = int(0.6 * SR)
    sw = filt(sos_bp(500, 3000), r.standard_normal(n)) * np.sin(np.linspace(0, np.pi, n)) ** 2
    place(world, to_stereo(sw * 0.12, 0.4), th)

    def click(amp):
        n = int(0.05 * SR)
        y = r.standard_normal(n) * np.exp(-np.arange(n) / (0.002 * SR))
        y = resonator(y, 3600, 25) + 0.7 * resonator(y, 5400, 30)
        return y / np.max(np.abs(y)) * amp

    def chime(amp, dur=3.5):
        n = int(dur * SR)
        k = np.arange(n) / SR
        y = sum(a * np.sin(2 * np.pi * fr * k) * np.exp(-k / d)
                for fr, a, d in ((1568.0, 1.0, 1.6), (2349.3, 0.6, 1.1), (3136.0, 0.35, 0.8), (4186.0, 0.15, 0.5)))
        return y * amp * np.clip(k / 0.004, 0, 1)

    t_open = f2s(CFG["actors"]["uomo"]["watch"]["open_frame"])
    place(world, to_stereo(click(0.12), 0.3), t_open - 0.02)
    place(free, to_stereo(chime(0.06), 0.2), t_open)
    # tempo fermo: armonico di vetro sospeso (A5-A6-E7) con tremolo lento
    k = (t >= tz0) & (t < tz1)
    tone = (0.5 * np.sin(2 * np.pi * 880 * t) + 0.35 * np.sin(2 * np.pi * 1760 * t) + 0.2 * np.sin(2 * np.pi * 2637 * t))
    trem = 0.75 + 0.25 * np.sin(2 * np.pi * 0.3 * t)
    e = np.clip((t - tz0) / 1.5, 0, 1) * np.clip((tz1 - t) / 0.4, 0, 1) * k
    free += np.vstack([tone * trem * e, tone * (1.5 - trem) * e]) * 0.018
    # la Donna chiude l'orologio: scatto + risucchio al contrario fino alla ripartenza
    t_close = f2s(2420)
    place(free, to_stereo(click(0.10), -0.1), t_close)
    n = int((tz1 - t_close) * SR)
    sw = filt(sos_bp(300, 5000), r.standard_normal(n)) * np.linspace(0, 1, n) ** 3
    place(free, to_stereo(sw * 0.16, 0.0), t_close)
    ir = make_ir(rt60=1.4, length=2.0, predelay=0.01, rng=rng_for(8003), hf_ratio=0.5)
    world += 0.5 * convolve_stereo(room, ir)
    return world, free


def freeze_mask():
    """1 fuori dal tempo fermo, 0 dentro (rampe di 25 ms): il mondo si zittisce."""
    fz0, fz1 = CFG["story"]["freeze"]
    t = np.arange(N) / SR
    a, b = f2s(fz0), f2s(fz1 + 1)
    return np.clip(np.maximum((a - t) / 0.025, (t - b) / 0.025), 0, 1)


def music_freeze_env():
    """La tromba della partitura è quella del Trombettiere: si ferma col tempo e la musica riprende all'Atto VI."""
    fz0 = CFG["story"]["freeze"][0]
    a = f2s(fz0)
    vi = S[5]["t0"]
    return undb(keyframes([(0, 0), (a - 0.03, 0), (a + 0.02, -60), (vi - 0.6, -60), (vi + 0.4, -2), (DUR, -2)]))


def write_cartelli():
    """Niente voce narrante: i due cartelli della storia come sottotitoli."""
    os.makedirs(os.path.dirname(SUBS_PATH), exist_ok=True)
    events = [(f2s(k["frames"][0]), k["frames"][1] / FPS, k["text"].replace("\n", " "))
              for k in CFG["story"]["cartelli"]]
    with open(SUBS_PATH, "w", encoding="utf-8") as f:
        for i, k in enumerate(CFG["story"]["cartelli"], 1):
            a, b = events[i - 1][:2]
            f.write(f"{i}\n{srt_time(a)} --> {srt_time(b)}\n{k['text']}\n\n")
    return events


# ============================================================================= MIX / QA

def duck_curve(vo):
    hop = int(0.001 * SR)
    ctrl = SR / hop
    e = control_env(vo.mean(axis=0), hop, "rms")
    e = gaussian_filter1d(e, 5)
    tgt = np.where(db(e) > -48.0, undb(DUCK["db"]), 1.0)
    g = ballistics(tgt, ctrl, att_s=DUCK["attack_ms"] / 1000.0, rel_s=DUCK["release_ms"] / 1000.0,
                   hold_s=0.25, start=1.0)
    return ctrl_to_samples(g, hop, vo.shape[1])


def true_peak(x):
    """4x oversampled peak (abs, linear)"""
    return float(np.max(np.abs(signal.resample_poly(x, 4, 1, axis=-1))))


def tp_limiter(x, thr_db, rel_s=0.15):
    """transparent look-ahead peak limiter on true (4x) peaks, 1 ms control blocks"""
    hop = int(0.001 * SR)
    up = np.max(np.abs(signal.resample_poly(x, 4, 1, axis=-1)), axis=0)
    nb = x.shape[1] // hop + 1
    up = np.pad(up, (0, nb * hop * 4 - len(up)))
    pk = up.reshape(nb, hop * 4).max(axis=1)
    from scipy.ndimage import minimum_filter1d
    req = np.minimum(1.0, undb(thr_db) / (pk + 1e-12))
    req = minimum_filter1d(req, size=9)
    g = ballistics(req, 1000.0, att_s=0.0015, rel_s=rel_s, start=1.0)
    g = minimum_filter1d(g, size=5)
    gs = ctrl_to_samples(g, hop, x.shape[1])
    return x * gs, float(db(np.min(g)))


def write24(path, x):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sf.write(path, x.T.astype(np.float64), SR, subtype="PCM_24")


def ffmpeg_ebur128(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true:framelog=quiet",
                        "-f", "null", "-"], capture_output=True, text=True)
    txt = r.stderr
    summ = txt[txt.rfind("Summary:"):]
    I = re.search(r"I:\s+(-?[\d.]+|-inf) LUFS", summ)
    LRA = re.search(r"LRA:\s+(-?[\d.]+) LU", summ)
    TP = re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", summ)
    f = lambda m: float(m.group(1)) if m and m.group(1) != "-inf" else float("-inf")
    return {"I": f(I), "LRA": f(LRA), "TP": f(TP)}


def onset_time(x, t_exp, band, pre=0.4, post=0.3):
    sos = sos_bp(*band, order=3)
    a, b = int((t_exp - pre) * SR), int((t_exp + post) * SR)
    seg = filt(sos, x.mean(axis=0)[a - int(0.2 * SR):b])[int(0.2 * SR):]
    hop = int(0.001 * SR)
    e = control_env(seg, hop, "peak")
    npre = int((pre - 0.05) * 1000)
    base = np.median(e[:npre])
    pk = np.max(e[npre:])
    thr = base + 0.25 * (pk - base)
    i = npre + np.argmax(e[npre:] > thr)
    return t_exp - pre + i / 1000.0, db(pk / (base + 1e-12))


def spectrogram_png(mix, music, sfx, vo, lines, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    mono = mix.mean(axis=0)
    dec = 2
    x = signal.decimate(mono, dec, ftype="fir")
    fs = SR / dec
    f, tt, Sxx = signal.spectrogram(x, fs=fs, nperseg=4096, noverlap=4096 - 1200, window="hann")
    fig, ax = plt.subplots(2, 1, figsize=(22, 11), gridspec_kw={"height_ratios": [3, 1.4]}, sharex=True)
    im = ax[0].pcolormesh(tt, f, 10 * np.log10(Sxx + 1e-14), shading="auto", cmap="magma", vmin=-130, vmax=-40)
    ax[0].set_yscale("symlog", linthresh=200)
    ax[0].set_ylim(30, 12000)
    ax[0].set_ylabel("Hz")
    ax[0].set_title("La Soglia del Vento - colonna sonora (mix) - spettrogramma + livelli stem")
    fig.colorbar(im, ax=list(ax), pad=0.005, fraction=0.02, label="dB")
    hop = int(0.1 * SR)
    for nm, sg, c in [("music", music, "tab:orange"), ("sfx", sfx, "tab:green"), ("vo", vo, "tab:blue"),
                      ("mix", mix, "k")]:
        e = control_env(sg.mean(axis=0), hop, "rms")
        ax[1].plot(np.arange(len(e)) * 0.1, db(e), c, lw=0.9, label=nm)
    pk = control_env(np.max(np.abs(mix), axis=0), hop, "peak")
    ax[1].plot(np.arange(len(pk)) * 0.1, db(pk), color="r", lw=0.5, alpha=0.6, label="mix peak")
    ax[1].axhline(PEAK_CEIL_DBFS, color="r", ls=":", lw=0.8)
    ax[1].set_ylim(-80, 3)
    ax[1].set_ylabel("dBFS (rms 100ms)")
    ax[1].set_xlabel("s")
    for s in S:
        for a in ax:
            a.axvline(s["t0"], color="cyan", lw=0.8, alpha=0.8)
        ax[1].text(s["t0"] + 0.3, 0, f"S{s['idx']}", fontsize=9)
    for L in lines:
        ax[1].axvspan(L["start"], L["end"], color="tab:blue", alpha=0.12)
        ax[1].text(L["start"], -75, f"VO{L['id']}", fontsize=8, color="tab:blue")
    ax[1].legend(loc="lower left", ncol=5, fontsize=8)
    ax[1].set_xlim(0, DUR)
    ax[1].set_xticks(np.arange(0, DUR + 1, 5))
    fig.savefig(path, dpi=80, bbox_inches="tight")
    plt.close(fig)


def main():
    os.makedirs(VO_DIR, exist_ok=True)
    vo, lines = build_voiceover()
    events = write_srt(lines) if VO_CFG.get("enabled", True) else write_cartelli()
    log(f"SRT: {len(events)} sottotitoli -> {SUBS_PATH}")
    music = build_music(lines)
    sfx = build_sfx()
    if "story" in CFG:
        duel_world, duel_free = build_sfx_duel()
        sfx = (sfx + duel_world) * freeze_mask() + duel_free
        music = music * music_freeze_env()

    # section level report (pre-duck)
    log("Livelli RMS musica per sezione (pre-ducking):")
    for s in S:
        a, b = int(s["t0"] * SR), int(min(s["t1"], DUR) * SR)
        log(f"  S{s['idx']} {s['t0']:6.2f}-{s['t1']:6.2f}: music {db(np.sqrt(np.mean(music[:, a:b] ** 2))):6.1f} dBFS"
            f"  sfx {db(np.sqrt(np.mean(sfx[:, a:b] ** 2))):6.1f} dBFS")

    music, gr = tp_limiter(music, -4.0)
    log(f"Limiter musica (true peak -4 dBFS): riduzione massima {gr:.1f} dB")
    duck = duck_curve(vo)
    music_d = music * duck
    mix = music_d + sfx + vo
    # zero everything after SILENCE_FROM_S (vo tail included, with a 0.2 s fade)
    t = np.arange(N) / SR
    tail = np.clip((SILENCE_FROM_S - t) / 0.2, 0, 1)
    for x in (music_d, sfx, vo, mix):
        x *= tail
    lufs0 = lufs_integrated(mix)
    gain_db = TARGET_MIX_LUFS - lufs0
    pk = true_peak(mix)
    gain_db = min(gain_db, PEAK_CEIL_DBFS - db(pk))
    gg = undb(gain_db)
    log(f"Mix: LUFS pre {lufs0:.2f}, gain {gain_db:+.2f} dB")
    music_d, sfx, vo, mix = music_d * gg, sfx * gg, vo * gg, mix * gg
    out = {"stem_music.wav": music_d, "stem_sfx.wav": sfx, "stem_vo.wav": vo}
    for k, v in out.items():
        write24(os.path.join(AUDIO_DIR, k), v)
    write24(OUT_MIX, mix)
    vo_files = []
    for L in lines:
        p = os.path.join(VO_DIR, f"vo_{L['id']}.wav")
        line = L["line"] * gg
        write24(p, line)
        vo_files.append(p)

    # ---------------- QA
    log("QA")
    qa = {"files": {}, "vo": [], "onsets": [], "lufs": {}}
    for p in [os.path.join(AUDIO_DIR, k) for k in out] + [OUT_MIX] + vo_files:
        info = sf.info(p)
        y, _ = sf.read(p)
        qa["files"][os.path.relpath(p, ROOT)] = {"samples": info.frames, "sr": info.samplerate,
                                                 "ch": info.channels, "subtype": info.subtype,
                                                 "peak_dbfs": round(float(db(np.max(np.abs(y)))), 2)}
    for p in [OUT_MIX] + [os.path.join(AUDIO_DIR, k) for k in out]:
        qa["lufs"][os.path.relpath(p, ROOT)] = ffmpeg_ebur128(p)
    qa["lufs_python_mix"] = round(lufs_integrated(mix), 2)
    for L in lines:
        qa["vo"].append({"id": L["id"], "cue_s": L["cue"], "start_s": round(L["start"], 3),
                         "end_s": round(L["end"], 3), "dur_s": round(L["end"] - L["start"], 3),
                         "limit_s": L["limit"], "length_scale": round(L["scale"], 3),
                         "ok": bool(L["end"] < L["limit"] + 0.25)})
    checks = [("campana 15.000", BELL_1, (450, 2000)), ("campana 68.000", BELL_2, (450, 2000)),
              ("campana finale", FINAL_BELL_S, (450, 2000))]
    checks += [(f"timpano f{int(round(th * FPS + 1))}", th, (40, 220)) for th in TIMPANI_HITS]
    for name, te, band in checks:
        on, contrast = onset_time(music_d, te, band)
        qa["onsets"].append({"evento": name, "atteso_s": round(te, 4), "rilevato_s": round(on, 4),
                             "delta_ms": round((on - te) * 1000, 1), "contrasto_db": round(float(contrast), 1)})
    last_sound = np.where(np.max(np.abs(mix), axis=0) > undb(-90))[0]
    qa["ultimo_campione_udibile_s"] = round(last_sound[-1] / SR, 3) if len(last_sound) else 0.0
    spectrogram_png(mix, music_d, sfx, vo, lines, os.path.join(AUDIO_DIR, "spectrogram.png"))
    qa["srt"] = [{"start": round(a, 3), "end": round(b, 3), "rows": split_rows(t)} for a, b, t in events]
    qa["section_rms_mix_dbfs"] = []
    for s in S:
        a, b = int(s["t0"] * SR), int(min(s["t1"], DUR) * SR)
        qa["section_rms_mix_dbfs"].append(round(float(db(np.sqrt(np.mean(mix[:, a:b] ** 2)))), 1))
    print(json.dumps(qa, indent=1, ensure_ascii=False))
    write_notes(qa, lines)
    log("FATTO")


def write_notes(qa, lines):
    L = qa["lufs"]
    mixk = os.path.relpath(OUT_MIX, ROOT)
    vo_rows = "\n".join(f"| VO{v['id']} | {v['cue_s']:.3f} | {v['start_s']:.3f} | {v['end_s']:.3f} | {v['dur_s']:.2f} | "
                        f"{v['limit_s']:.2f} | {v['length_scale']:.3f} | {'ok' if v['ok'] else 'NO'} |"
                        for v in qa["vo"])
    on_rows = "\n".join(f"| {o['evento']} | {o['atteso_s']:.3f} | {o['rilevato_s']:.3f} | {o['delta_ms']:+.1f} |"
                        for o in qa["onsets"])
    txt = f"""# NOTE Agente 3 - Audio e voce narrante

Script: `03_audio_and_voiceover.py` (eseguire con `.venv/bin/python`). Tutti i tempi, testi, cue, ducking,
sezioni e seed (`seeds.music` = {SEED}) sono letti da `config/production.json`. Tutto sintetizzato
(numpy/scipy), melodie originali in re minore, nessuna citazione di temi esistenti.

## Consegne
- `audio/stem_music.wav`, `audio/stem_sfx.wav`, `audio/stem_vo.wav`, `audio/colonna_sonora.wav`
  (48 kHz, 24 bit, stereo, {N} campioni = {DUR:.3f} s). Gli stem sono gia' al guadagno del mix e
  `stem_music` e' **gia' con ducking**: music + sfx + vo = colonna_sonora (campione per campione).
- `audio/vo/vo_1..5.wav` (battute trattate, con coda di riverbero), `subs/la_soglia_del_vento.it.srt`,
  `audio/spectrogram.png` (controllo visivo).

## Sezioni (frame f -> (f-1)/24 s)
1. 0:00-0:15 bordone di re minore (celli/contrabbassi, ensemble detunato, swell lento), "respiro" di rumore
   grave; SFX: ticchettio d'orologio secco in stanza piccola (fino alla campana), vento di corridoio
   con raffiche, cigolio della lampadina a pendolo (periodo {BULB_PERIOD} s, smorzamento dal config).
2. 0:15-0:30 campana tubolare (sintesi modale) a 15.000 s; crescendo di archi Dm-Bb-Gm-A con filtro che
   si apre, rulli di timpano (re, poi la) in crescendo; SFX: cigolio portale frame 240-420 (stick-slip
   + risonanze legno), vento marino che si apre in stereo intorno a 0:18.
3. 0:30-0:50 fischio solista (sinusoide + 2a armonica, portamento, vibrato 5.5 Hz ritardato 0.3 s,
   respiro), chitarra baritona twang (Karplus-Strong + saturazione tanh + eco ping-pong 0.45 s),
   timpani sui tagli 861/981/1081; seconda frase del fischio dopo la fine di VO2.
4. 0:50-1:08 ostinato di chitarra baritona in crome a 100 bpm (Dm-Dm-Bb-A-Dm-Dm-Gm-A) con raddoppio
   all'ottava dalla 5a battuta, archi in tremolo che crescono, timpani, rullo verso la campana.
5. 1:08-1:25 campana a 68.000 s, archi caldi, tromba solista (sintesi additiva con brillantezza che si
   apre sull'attacco, vibrato, fiato) da 70.79 s; frase culminante dopo la fine di VO3.
6. 1:25-1:42 arpeggio di chitarra nylon (Karplus-Strong morbido), ripresa sparsa del fischio prima e
   dopo VO4.
7. 1:42-2:00 Gm - Asus4 - A - **Re maggiore add6** (D-F#-A-B) con archi, chitarra e fischio in maggiore;
   onde del mare (rumore filtrato con swell, stereo); campana finale a {FINAL_BELL_S:.1f} s; tutto a
   silenzio entro {SILENCE_FROM_S} s (ultimo campione > -90 dBFS: {qa['ultimo_campione_udibile_s']} s).
Fade-in globale di {FADE_IN_S:.1f} s. Riverbero a convoluzione (IR sintetica di rumore decrescente,
RT60 3.0 s per la musica, 0.35 s per la stanza dell'orologio).

## Voce narrante
Piper `it-riccardo_fasol-x-low` (edge-tts non raggiungibile), una frase alla volta (pausa
{SENTENCE_GAP_S} s), length-scale {PIPER_LENGTH_SCALE} (~ -10 %), pitch {PITCH_CENTS} cent (sox),
16 -> 48 kHz. Catena: passa-alto {PROC['highpass_hz']} Hz, +{PROC['warmth_db_at_200hz']} dB @200 Hz,
+1 dB @380 Hz (corpo), -1.5 dB @2.9 kHz, +1 dB @5.2 kHz, gate morbido (-14 dB) tra le parole,
de-esser dinamico 5.2-7.9 kHz, compressione 2.5:1, riverbero stanza grande ~1.1 s al
{int(PROC['reverb_wet'] * 100)} %, centro stereo. Ducking musica {DUCK['db']} dB, attacco
{DUCK['attack_ms']} ms, rilascio {DUCK['release_ms']} ms (inseguitore d'inviluppo sulla VO, hold 250 ms).

| VO | cue s | inizio s | fine s | durata s | limite s | length-scale | esito |
|---|---|---|---|---|---|---|---|
{vo_rows}

## Misure
- Mix integrato (ffmpeg ebur128): **{L[mixk]['I']:.1f} LUFS**, LRA {L[mixk]['LRA']:.1f} LU,
  true peak {L[mixk]['TP']:.1f} dBFS; picco campione {qa['files'][mixk]['peak_dbfs']:.2f} dBFS.
- Stem: music {L['audio/stem_music.wav']['I']:.1f} LUFS, sfx {L['audio/stem_sfx.wav']['I']:.1f} LUFS,
  vo {L['audio/stem_vo.wav']['I']:.1f} LUFS.
- Mastering a {CFG['format']['audio']['target_lufs']} LUFS / {CFG['format']['audio']['true_peak_dbtp']} dBTP
  lasciato all'agente successivo (qui headroom).

| evento | atteso s | rilevato s | delta ms |
|---|---|---|---|
{on_rows}

## Compromessi
- Voce: modello Piper x-low (16 kHz, banda <= 8 kHz): timbro un po' sintetico; migliorato con EQ,
  gate e riverbero ma resta una TTS. Il pitch "-4Hz" e' approssimato con -60 cent.
- Sottotitoli: tempi reali misurati sull'audio; frasi > 84 caratteri divise sulla pausa della virgola,
  righe <= {SUB_MAX_CHARS} caratteri.
- La campana finale ({FINAL_BELL_S} s) non e' nel config: scelta di regia di questo agente.
"""
    with open(os.path.join(ROOT, "NOTES_agente3.md"), "w", encoding="utf-8") as f:
        f.write(txt)


if __name__ == "__main__":
    main()
