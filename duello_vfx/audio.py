"""Colonna sonora di «Il duello del vento» (VFX, 90 s), sintetizzata da codice e mixata con pedalboard.

Partitura in crescendo, alla maniera dei western all'italiana, allineata ai tagli (timeline.py):
vento e campana; tema fischiato; ostinato di chitarra (Karplus-Strong) La- Fa Re- Mi con archi;
timpani a battito di cuore e corno; coro, tremolo di violini e tromba; nel montaggio l'armonia sale,
i timpani rullano, la tromba arriva al La acuto e si ferma sul Mi tenuto; taglio netto, sparo con eco
del canyon, acufene, caduta; il fischio riprende il tema e chiude in La maggiore.
Loudness -14 LUFS (pyloudnorm) e limiter a -1 dB.

Uso:  .venv/bin/python audio.py   ->  audio/duello_mix.wav (48 kHz, stereo, 24 bit)
"""
import sys
from pathlib import Path

import numpy as np
import pedalboard as pb
import pyloudnorm as pyln
from scipy import signal
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import timeline as TL  # noqa: E402

SR = 48000
DUR = TL.N_FRAMES / TL.FPS
N = int(SR * DUR)
FPS = TL.FPS
rng = np.random.default_rng(42)


def fr(frame):
    """frame (1-based) -> secondi"""
    return TL.sec(frame)


T_GUST = (fr(TL.R["S1b"][0]), fr(TL.R["S1b"][1]))
T_S1, T_S2, T_S3, T_S4, T_S5 = (fr(TL.R[k][0]) for k in ("S1", "S2", "S3", "S4", "S5"))
T_FLASH = fr(TL.F_FLASH)
T_CUT = T_FLASH - 0.04               # la musica si spezza un attimo prima del lampo
T_SHOT = fr(TL.F_SHOT)
T_THUD = fr(TL.F_B_GROUND)
T_HAT = fr(TL.T(1319))
T_BLACK = fr(TL.R["S9"][0])
BEAT = (T_S5 - T_S2) / 40.0          # 10 battute di 4/4 da S2 al montaggio: 0.9 s (66.7 bpm)
BAR = 4 * BEAT

t = np.arange(N) / SR


def env_ad(n, a, d):
    """inviluppo attacco/decadimento esponenziale (secondi)"""
    x = np.arange(n) / SR
    return np.minimum(1.0, x / max(a, 1e-4)) * np.exp(-x / max(d, 1e-4))


def place(buf, sig, start, pan=0.0, gain=1.0):
    """somma un segnale mono in un buffer stereo, con panning a potenza costante"""
    i0 = int(start * SR)
    if i0 >= len(buf):
        return
    s = sig[: len(buf) - i0] * gain
    ang = (pan + 1) * np.pi / 4
    buf[i0:i0 + len(s), 0] += s * np.cos(ang)
    buf[i0:i0 + len(s), 1] += s * np.sin(ang)


def smoothstep(a, b, x):
    u = np.clip((x - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def bandpass(x, lo, hi, order=2):
    sos = signal.butter(order, [lo, hi], btype="band", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def lowpass(x, fc, order=2):
    return signal.sosfilt(signal.butter(order, fc, btype="low", fs=SR, output="sos"), x)


def highpass(x, fc, order=2):
    return signal.sosfilt(signal.butter(order, fc, btype="high", fs=SR, output="sos"), x)


def fx(x, plugins):
    """pedalboard su un buffer stereo (N, 2)"""
    board = pb.Pedalboard(plugins)
    return board(x.T.astype(np.float32), SR).T


# --------------------------------------------------------------------------- note e dinamica
_NOTE = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5, "F#": 6, "Gb": 6, "G": 7,
         "G#": 8, "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}


def hz(name):
    """'A4' -> 440 Hz"""
    n, o = name[:-1], int(name[-1])
    return 440.0 * 2 ** ((_NOTE[n] + 12 * (o + 1) - 69) / 12)


def cresc(x):
    """il crescendo della partitura: 0.18 su S2, sale per sezioni, 1.0 sull'ultimo accordo"""
    return np.interp(x, [0, T_S2, T_S3, T_S4, T_S5, T_CUT, T_CUT + 0.01, DUR],
                     [0.15, 0.18, 0.33, 0.52, 0.72, 1.0, 0.0, 0.0])


CHORDS = {  # basso, poi voci interne (archi, coro)
    "Am": ("A2", ["A3", "C4", "E4"]), "F": ("F2", ["A3", "C4", "F4"]), "Dm": ("D2", ["A3", "D4", "F4"]),
    "E": ("E2", ["G#3", "B3", "E4"]), "G": ("G2", ["B3", "D4", "G4"]), "Em": ("E2", ["G3", "B3", "E4"]),
    "Bb": ("Bb1", ["F3", "Bb3", "D4"]), "C": ("C2", ["G3", "C4", "E4"]), "D": ("D2", ["F#3", "A3", "D4"]),
    "A": ("A2", ["A3", "C#4", "E4"]),
}


def progression():
    """(inizio, durata, accordo): 10 battute da S2, poi il montaggio con l'armonia che accelera"""
    seq = []
    for k, c in enumerate(["Am", "F", "Dm", "E", "Am", "F", "Dm", "E", "Am", "E"]):
        seq.append((T_S2 + k * BAR, BAR, c))
    t0 = T_S5
    for c, beats in (("Am", 2), ("F", 2), ("G", 2), ("Em", 2), ("F", 2), ("G", 2),
                     ("Am", 0.5), ("Bb", 0.5), ("C", 0.5), ("D", 0.5)):
        seq.append((t0, beats * BEAT, c))
        t0 += beats * BEAT
    seq.append((t0, T_CUT - t0, "E"))          # il Mi tenuto, sospeso: lo risolve lo sparo
    return seq


PROG = progression()


# --------------------------------------------------------------------------- vento
def wind():
    out = np.zeros((N, 2))
    gust = smoothstep(T_GUST[0] - 0.6, T_GUST[0] + 0.8, t) * (1 - smoothstep(T_GUST[1] - 1.2, T_GUST[1] + 0.6, t))
    calm = 1 - 0.4 * smoothstep(T_S4, T_S4 + 4, t) - 0.25 * smoothstep(T_S5, T_S5 + 6, t)  # la musica copre il vento
    cut = 1 - smoothstep(T_CUT - 0.3, T_CUT, t)                                           # silenzio prima dello sparo
    back = smoothstep(T_SHOT + 1.5, T_SHOT + 5.0, t) * (1 - 0.6 * smoothstep(T_BLACK, DUR, t))
    amp = (0.55 + 0.25 * np.sin(2 * np.pi * 0.07 * t) + 0.15 * np.sin(2 * np.pi * 0.19 * t + 1)) * \
          (1 + 1.8 * gust) * (calm * cut + back * 0.9 * (t > T_SHOT))
    for ch in range(2):
        n = rng.normal(0, 1, N)
        body = bandpass(n, 120, 900) * 0.9 + bandpass(n, 900, 3200) * 0.25 * (0.3 + gust)
        out[:, ch] = body * amp
    f_whistle = 760 + 260 * np.sin(2 * np.pi * 0.05 * t) + 380 * gust
    ph = 2 * np.pi * np.cumsum(f_whistle) / SR
    wh = np.sin(ph) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.11 * t)) ** 2
    wh *= lowpass(np.abs(rng.normal(0, 1, N)), 3) * 6
    whistle_amp = 0.07 * (0.4 + gust) * (calm * cut + back * 0.6 * (t > T_SHOT))
    out[:, 0] += wh * whistle_amp
    out[:, 1] += np.roll(wh, 900) * whistle_amp
    return out * 0.12


def tumbleweed():
    """crepitio di rametti secchi che rotolano (la raffica di S1b e il secondo, nel finale)"""
    out = np.zeros((N, 2))
    for (f0, f1), g, p0, p1 in (((TL.T(268), TL.T(356)), 0.05, -0.9, 0.9),
                                ((TL.T(1340), TL.T(1340) + 190), 0.025, 0.5, 0.2)):
        t0, t1 = fr(f0), fr(f1)
        for _ in range(int((t1 - t0) * 220)):
            tt = t0 + rng.uniform(0, t1 - t0)
            u = (tt - t0) / (t1 - t0)
            n = int(SR * rng.uniform(0.004, 0.02))
            click = highpass(rng.normal(0, 1, n), 1500) * env_ad(n, 0.0005, rng.uniform(0.002, 0.008))
            bump = 1.0 + 1.5 * (np.sin(u * np.pi * 10) > 0.85)
            place(out, click, tt, pan=p0 + (p1 - p0) * u, gain=g * bump * np.sin(np.pi * u) ** 0.5)
    return out


# --------------------------------------------------------------------------- strumenti
def ks_pluck(freq, dur, bright=0.5, decay=0.996):
    """corda pizzicata Karplus-Strong (vettoriale, un periodo alla volta)"""
    n = int(SR * dur)
    p = max(2, int(SR / freq))
    buf = lowpass(rng.uniform(-1, 1, p), 1500 + 6000 * bright, 1)
    blocks = []
    for _ in range(n // p + 1):
        blocks.append(buf)
        buf = decay * 0.5 * (buf + np.roll(buf, -1))
    return np.concatenate(blocks)[:n] * env_ad(n, 0.002, dur * 0.6)


def env_note(n, dur, a, r):
    x = np.arange(n) / SR
    return np.clip(x / max(a, 1e-4), 0, 1) * np.clip((dur + r - x) / max(r, 1e-4), 0, 1)


def supersaw(f, n, detunes=(-0.0045, -0.0016, 0.0, 0.0016, 0.0045), vib=0.0028, vrate=5.3):
    x = np.arange(n) / SR
    out = np.zeros(n)
    for d in detunes:
        fv = f * (1 + d) * (1 + vib * np.sin(2 * np.pi * (vrate + rng.uniform(-0.4, 0.4)) * x + rng.uniform(0, 6)))
        out += signal.sawtooth(2 * np.pi * np.cumsum(fv) / SR + rng.uniform(0, 6))
    return out / len(detunes)


def strings():
    """archi: basso (dalla 3a battuta), voci interne, ottava alta nel montaggio; tremolo dei violini da S4"""
    out = np.zeros((N, 2))
    trem_out = np.zeros((N, 2))
    for start, dur, c in PROG:
        if start < T_S2 + 0.5 * BAR:
            pass
        bass, inner = CHORDS[c]
        v = float(cresc(start + 0.1))
        fast = dur < BEAT
        a, r = (0.06, 0.25) if fast else (0.5 if start < T_S5 else 0.2, 0.8)
        voices = [(hz(m), 0.0, 1.0) for m in inner]
        if start >= T_S2 + 2 * BAR:
            voices.append((hz(bass), 0.0, 1.3))
        if start >= T_S5:
            voices += [(2 * hz(m), 0.0, 0.7) for m in inner]
        for i, (f, _, g) in enumerate(voices):
            n = int(SR * (dur + r))
            sig = supersaw(f, n) * env_note(n, dur, a, r)
            sig = lowpass(sig, 700 + 4200 * v, 2)
            pan = (-0.6, 0.0, 0.6, 0.0, -0.4, 0.2, 0.5)[i % 7]
            place(out, sig, start, pan=pan, gain=0.05 * g * v)
        # tremolo dei violini, acuti, che stringe con la tensione
        if start >= T_S4:
            for i, m in enumerate(inner):
                f = 2 * hz(m)
                n = int(SR * (dur + 0.3))
                x = np.arange(n) / SR + start
                rate = 9 + 6 * smoothstep(T_S4, T_CUT, x)
                tr = 0.55 + 0.45 * np.sign(np.sin(2 * np.pi * np.cumsum(rate) / SR))
                sig = lowpass(supersaw(f, n, detunes=(-0.002, 0.0, 0.002)), 5200, 2) * tr * env_note(n, dur, 0.04, 0.3)
                place(trem_out, sig, start, pan=(-0.7, 0.7, 0.0)[i], gain=0.03 * v)
    out = fx(out + trem_out, [pb.Chorus(rate_hz=0.4, depth=0.12, mix=0.2),
                              pb.Reverb(room_size=0.9, damping=0.45, wet_level=0.38, dry_level=0.75, width=1.0)])
    return out


def choir():
    """coro «ah»: seghe che passano per tre formanti, da S4 al taglio"""
    out = np.zeros((N, 2))
    for start, dur, c in PROG:
        if start < T_S4:
            continue
        v = float(cresc(start + 0.1))
        bass, inner = CHORDS[c]
        a, r = (0.08, 0.3) if dur < BEAT else (0.6, 0.9)
        for i, m in enumerate(inner + ([inner[-1][:-1] + str(int(inner[-1][-1]) + 1)] if start >= T_S5 else [])):
            f = hz(m)
            n = int(SR * (dur + r))
            src = supersaw(f, n, detunes=(-0.003, 0.0, 0.003), vib=0.004, vrate=5.0)
            sig = bandpass(src, 650, 830) + 0.5 * bandpass(src, 1000, 1200) + 0.25 * bandpass(src, 2300, 2600)
            place(out, sig * env_note(n, dur, a, r), start, pan=(-0.5, 0.5, 0.0, -0.2)[i % 4], gain=0.22 * v)
    return fx(out, [pb.Reverb(room_size=0.95, damping=0.4, wet_level=0.5, dry_level=0.6, width=1.0)])


def brass_line():
    """corno (S3), tromba (S4) e la salita del montaggio fino al La acuto e al Mi tenuto"""
    b = BEAT
    phrases = [
        (T_S3 + 4 * b, [("A3", 2), ("E4", 2), ("D4", 1), ("C4", 1), ("B3", 2), ("C4", 1), ("B3", 1), ("A3", 4)], 0.5),
        (T_S4 + 4 * b, [("A4", 1.5), ("E5", 0.5), ("E5", 2), ("F5", 1), ("E5", 1), ("D5", 2), ("C5", 1), ("B4", 1),
                        ("C5", 1), ("D5", 1), ("E5", 2)], 1.0),
        (T_S5, [("A4", 2), ("C5", 2), ("D5", 2), ("E5", 2), ("F5", 1), ("A5", 1), ("G5", 2),
                ("A5", 0.5), ("Bb5", 0.5), ("C6", 0.5), ("D6", 0.5)], 1.0),
    ]
    notes = []
    for t0, seq, oct_ in phrases:
        tt = t0
        for m, beats in seq:
            notes.append((tt, beats * b * 0.97, hz(m), oct_))
            tt += beats * b
    t_last = notes[-1][0] + notes[-1][1] / 0.97
    notes.append((t_last, T_CUT - t_last, hz("E5"), 1.0))
    notes.append((t_last, T_CUT - t_last, hz("E4"), 1.0))
    out = np.zeros((N, 2))
    for st, dur, f, _ in notes:
        v = float(cresc(st + 0.05))
        r = 0.18
        n = int(SR * (dur + r))
        x = np.arange(n) / SR
        vib = 1 + 0.006 * np.sin(2 * np.pi * 5.4 * x) * smoothstep(0.25, 0.6, x)
        bend = 1 - 0.012 * np.exp(-x / 0.04)                  # attacco che sale d'intonazione
        ph = 2 * np.pi * np.cumsum(f * vib * bend) / SR
        saw = signal.sawtooth(ph) + 0.5 * signal.sawtooth(ph * 1.003)
        e = env_note(n, dur, 0.05, r)
        blat = np.clip(np.exp(-x / 0.12) * 0.8 + 0.55 + 0.45 * v, 0, 1.6)   # più squillo all'attacco e col forte
        bright = lowpass(saw, 900 + 3600 * v, 2)
        dark = lowpass(saw, 650, 2)
        sig = (dark * (1.6 - blat) + bright * blat) / 1.6 * e
        breath = bandpass(rng.normal(0, 1, n), f, min(f * 3, 9000)) * 0.03 * e
        place(out, sig + breath, st, pan=-0.15, gain=0.16 * (0.35 + 0.65 * v))
    return fx(out, [pb.Reverb(room_size=0.88, damping=0.5, wet_level=0.4, dry_level=0.8, width=0.8),
                    pb.Delay(delay_seconds=0.33, feedback=0.15, mix=0.1)])


def timpani():
    """battito di cuore (S3), ogni tempo (S4), crome e poi rullo nel montaggio"""
    out = np.zeros((N, 2))

    def hit(f0, vel):
        n = int(SR * 1.6)
        x = np.arange(n) / SR
        glide = 1 + 0.03 * np.exp(-x / 0.08)
        s = sum(a * np.sin(2 * np.pi * f0 * r * np.cumsum(glide) / SR) * np.exp(-x / d)
                for r, a, d in ((1.0, 1.0, 1.3), (1.5, 0.45, 0.8), (1.99, 0.3, 0.6), (2.44, 0.18, 0.4)))
        s = s + lowpass(rng.normal(0, 1, n), 900) * np.exp(-x / 0.025) * 0.5
        return s * np.minimum(1, x / 0.0015) * vel

    times = []
    tt = T_S3
    while tt < T_S4:                                  # cuore: due colpi ogni battuta
        times += [(tt, 0.7, "A2"), (tt + 0.28, 0.45, "A2")]
        tt += 2 * BEAT
    tt = T_S4
    while tt < T_S5:                                  # ogni tempo
        times.append((tt, 0.8, "A2" if int(round((tt - T_S4) / BEAT)) % 2 == 0 else "E2"))
        tt += BEAT
    tt, step = T_S5, BEAT / 2
    while tt < T_CUT - 0.02:                         # crome che diventano rullo
        times.append((tt + rng.normal(0, 0.004), 0.8, "A2" if tt < T_S5 + 12 * BEAT else "E2"))
        if tt > T_S5 + 10.5 * BEAT:
            step = max(0.045, step * 0.93)
        tt += step
    for st, vel, m in times:
        place(out, hit(hz(m), vel * float(cresc(st)) * rng.uniform(0.9, 1.05)), st,
              pan=rng.uniform(-0.15, 0.15), gain=0.3)
    return fx(out, [pb.Reverb(room_size=0.8, damping=0.5, wet_level=0.3, dry_level=0.9)])


ARP = {  # ostinato di chitarra: 8 crome per battuta
    "Am": ["A2", "E3", "A3", "C4", "E4", "C4", "A3", "E3"], "F": ["F2", "C3", "F3", "A3", "C4", "A3", "F3", "C3"],
    "Dm": ["D3", "A3", "D4", "F4", "A4", "F4", "D4", "A3"], "E": ["E2", "B2", "E3", "G#3", "B3", "G#3", "E3", "B2"],
    "G": ["G2", "D3", "G3", "B3", "D4", "B3", "G3", "D3"], "Em": ["E2", "B2", "E3", "G3", "B3", "G3", "E3", "B2"],
    "A": ["A2", "E3", "A3", "C#4", "E4", "C#4", "A3", "E3"],
}


def guitar():
    out = np.zeros((N, 2))
    # presentazione su S1, sotto il fischio
    for k, c in enumerate(["Am", "Am", "Dm", "E"]):
        for j, m in enumerate(ARP[c][:5]):
            place(out, ks_pluck(hz(m), 3.0, bright=0.4), T_S1 + 0.8 + k * 2.4 + j * 0.34, pan=-0.3, gain=0.17)
    # ostinato da S2 a metà montaggio, che si fa più fitto e più forte
    for start, dur, c in PROG:
        if start >= T_S5 + 6 * BEAT or c not in ARP:
            continue
        v = float(cresc(start))
        n8 = int(round(dur / (BEAT / 2)))
        for j in range(n8):
            m = ARP[c][j % 8]
            place(out, ks_pluck(hz(m), 2.2, bright=0.35 + 0.4 * v), start + j * BEAT / 2 + rng.normal(0, 0.006),
                  pan=-0.25 + rng.uniform(-0.08, 0.08), gain=0.15 * (0.6 + 0.6 * v))
    # finale: arpeggio lento in La minore, poi La maggiore
    t_end = fr(TL.F_LOWER[1]) + 2.5
    for k, c in enumerate(["Am", "A"]):
        for j, m in enumerate(ARP[c][:6]):
            place(out, ks_pluck(hz(m), 5.0, bright=0.35, decay=0.998), t_end + k * 4.6 + j * 0.42, pan=0.0, gain=0.1)
    return fx(out, [pb.Chorus(rate_hz=0.6, depth=0.15, mix=0.25), pb.Reverb(room_size=0.7, wet_level=0.3, dry_level=0.8)])


def whistle_melody():
    """fischio: il tema da solo all'inizio, la ripresa lenta dopo lo sparo"""
    b = BEAT
    themes = [
        (T_S1 + 0.5, [("E5", 2), ("A5", 1.5), ("G5", 0.5), ("E5", 1.5), ("D5", 0.5), ("C5", 1), ("B4", 1), ("A4", 3)]),
        (fr(TL.F_LOWER[1]) + 0.3, [("E5", 2), ("D5", 1), ("C5", 1), ("B4", 2), ("A4", 4)]),
    ]
    notes = []
    for t0, seq in themes:
        tt = t0
        for m, beats in seq:
            notes.append((tt, beats * b * 0.95, hz(m)))
            tt += beats * b
    out = np.zeros(N)
    for i, (s, d, f) in enumerate(notes):
        n = int(SR * d)
        x = np.arange(n) / SR
        prev = notes[i - 1][2] if i and notes[i - 1][0] + notes[i - 1][1] > s - 0.8 else f
        glide = prev + (f - prev) * (1 - np.exp(-x / 0.06))
        vib = 1 + 0.011 * np.sin(2 * np.pi * 5.6 * x) * smoothstep(0.25, 0.7, x)
        ph = 2 * np.pi * np.cumsum(glide * vib) / SR
        tone = np.sin(ph) + 0.12 * np.sin(2 * ph) + 0.03 * np.sin(3 * ph)
        breath = bandpass(rng.normal(0, 1, n), f * 0.9, f * 1.6) * 0.08
        e = np.minimum(1, x / 0.07) * np.minimum(1, (d - x) / 0.35) ** 0.8
        i0 = int(s * SR)
        seg = ((tone + breath) * np.clip(e, 0, 1) * (0.16 if s < T_SHOT else 0.08))[: N - i0]
        out[i0:i0 + len(seg)] += seg
    st = np.stack([out, out], axis=1)
    return fx(st, [pb.Delay(delay_seconds=0.43, feedback=0.32, mix=0.24),
                   pb.Reverb(room_size=0.92, damping=0.35, wet_level=0.42, dry_level=0.75, width=1.0)])


def bell():
    """campana lontana, inarmonica: all'alba, all'arrivo della mano, al montaggio, nel finale"""
    out = np.zeros((N, 2))
    n = int(SR * 7)
    x = np.arange(n) / SR
    f0 = 110.0
    s = np.zeros(n)
    for ratio, amp, dec in ((0.5, 0.5, 4.5), (1.0, 1.0, 3.2), (1.19, 0.6, 2.5), (1.5, 0.45, 2.0),
                            (2.0, 0.4, 1.6), (2.52, 0.25, 1.1), (3.01, 0.15, 0.8)):
        s += amp * np.sin(2 * np.pi * f0 * ratio * x + rng.uniform(0, 6)) * np.exp(-x / dec)
    s *= np.minimum(1, x / 0.004)
    for tt, g in ((2.5, 0.045), (T_S4, 0.13), (T_S5, 0.16), (T_S5 + 8 * BEAT, 0.16), (DUR - 8.0, 0.12)):
        place(out, s, tt, gain=g)
    return fx(out, [pb.LowpassFilter(cutoff_frequency_hz=2400), pb.Reverb(room_size=0.95, wet_level=0.5, dry_level=0.6)])


def drone():
    out = np.zeros((N, 2))
    sw = smoothstep(1.0, 9.0, t)
    grow = 0.5 + 0.9 * smoothstep(T_S2, T_CUT, t)
    saw = signal.sawtooth(2 * np.pi * hz("A1") * t) + 0.6 * signal.sawtooth(2 * np.pi * hz("A2") * t * 1.002)
    low = lowpass(saw, 160, 2) * sw * grow * 0.1
    # salita di rumore negli ultimi secondi del montaggio
    rise_f = 300 + 3800 * smoothstep(T_CUT - 7.0, T_CUT, t) ** 2
    nz = rng.normal(0, 1, N)
    rise = np.zeros(N)
    for a in range(int((T_CUT - 7.0) * SR), int(T_CUT * SR), SR // 8):
        b = a + SR // 8
        fc = float(rise_f[a])
        rise[a:b] = bandpass(nz[a - 2000:b], fc * 0.8, fc * 1.25)[2000:]
    rise *= smoothstep(T_CUT - 7.0, T_CUT, t) * 0.16
    # bordone del finale, piano
    tail = lowpass(saw, 140, 2) * smoothstep(fr(TL.F_LOWER[1]), fr(TL.F_LOWER[1]) + 3, t) * \
        (1 - smoothstep(DUR - 4, DUR, t)) * 0.05
    out[:, 0] = low + rise + tail
    out[:, 1] = low + np.roll(rise, 500) + tail
    return fx(out, [pb.Reverb(room_size=0.6, wet_level=0.25, dry_level=0.9)])


# --------------------------------------------------------------------------- effetti
def gunshot():
    out = np.zeros((N, 2))
    n = int(SR * 1.2)
    x = np.arange(n) / SR
    crack = highpass(rng.normal(0, 1, n), 2500) * np.exp(-x / 0.006)
    body = lowpass(rng.normal(0, 1, n), 2200) * np.exp(-x / 0.09)
    boom = np.sin(2 * np.pi * np.cumsum(48 + 70 * np.exp(-x / 0.05)) / SR) * np.exp(-x / 0.35)
    shot = 0.9 * crack + 0.8 * body + 0.9 * boom
    shot *= np.minimum(1, x / 0.0004)
    place(out, shot, T_SHOT, pan=-0.05, gain=0.9)
    for d, g, fc, pan in ((0.37, 0.34, 3500, 0.6), (0.71, 0.24, 2400, -0.6), (1.18, 0.16, 1600, 0.4),
                          (1.74, 0.1, 1100, -0.3), (2.45, 0.06, 800, 0.2), (3.3, 0.035, 600, -0.1)):
        place(out, lowpass(shot, fc), T_SHOT + d, pan=pan, gain=0.9 * g)
    out = fx(out, [pb.Reverb(room_size=0.97, damping=0.6, wet_level=0.35, dry_level=0.9, width=1.0)])
    ring = np.sin(2 * np.pi * 3870 * t) * smoothstep(T_SHOT + 0.15, T_SHOT + 0.5, t) * \
        (1 - smoothstep(T_SHOT + 1.5, T_SHOT + 4.2, t)) * 0.012
    out[:, 0] += ring
    out[:, 1] += ring
    return out


def foley():
    out = np.zeros((N, 2))
    n = int(SR * 0.6)
    x = np.arange(n) / SR
    thud = np.sin(2 * np.pi * np.cumsum(55 + 40 * np.exp(-x / 0.03)) / SR) * np.exp(-x / 0.12)
    dust = lowpass(rng.normal(0, 1, n), 1200) * np.exp(-x / 0.25) * np.minimum(1, x / 0.02)
    place(out, thud * 0.8 + dust * 0.25, T_THUD, pan=0.45, gain=0.7)
    place(out, thud * 0.3, T_THUD + 0.11, pan=0.45, gain=0.3)
    m = int(SR * 0.25)
    y = np.arange(m) / SR
    hat = lowpass(rng.normal(0, 1, m), 900) * np.exp(-y / 0.05)
    place(out, hat, T_HAT, pan=0.7, gain=0.25)
    k = int(SR * 0.8)
    z = np.arange(k) / SR
    cloth = bandpass(rng.normal(0, 1, k), 400, 2500) * np.sin(np.pi * z / 0.8) ** 2
    place(out, cloth, fr(TL.F_LOWER[0]), pan=-0.5, gain=0.06)
    for i, dt in enumerate((0.0, 0.09, 0.15)):
        q = int(SR * 0.35)
        w = np.arange(q) / SR
        ping = sum(np.sin(2 * np.pi * f * w) * np.exp(-w / d) for f, d in ((3150, 0.12), (4730, 0.07), (6020, 0.05)))
        place(out, ping, fr(TL.F_LOWER[1]) + dt, pan=-0.55, gain=0.035 * (1 - 0.25 * i))
    # cuoio: le mani che sfiorano le fondine nelle inquadrature del montaggio
    for i, f0 in enumerate(TL.MONTAGE_CUTS[:10]):
        if TL.montage_shot(i).startswith("mano"):
            q = int(SR * 0.18)
            leather = bandpass(rng.normal(0, 1, q), 250, 1600) * np.sin(np.pi * np.arange(q) / q)
            place(out, leather, fr(f0) + 0.2, pan=-0.3 if TL.montage_shot(i) == "manoA" else 0.3, gain=0.05)
    return fx(out, [pb.Reverb(room_size=0.5, wet_level=0.15, dry_level=1.0)])


# --------------------------------------------------------------------------- mix
def main():
    music = {
        "archi": (strings(), 2.6),
        "coro": (choir(), 0.8),
        "ottoni": (brass_line(), 1.0),
        "timpani": (timpani(), 0.55),
        "chitarra": (guitar(), 1.6),
        "fischio": (whistle_melody(), 0.42),
        "campana": (bell(), 0.9),
        "bordone": (drone(), 0.3),
    }
    sfx = {
        "vento": (wind(), 1.25),
        "rotolacampo": (tumbleweed(), 1.0),
        "sparo": (gunshot(), 1.0),
        "foley": (foley(), 1.0),
    }
    # taglio netto della musica (code comprese) prima dello sparo; quella del finale riparte dopo
    gate = 1 - smoothstep(T_CUT - 0.03, T_CUT, t) * (t < T_SHOT + 1.0)
    mix = np.zeros((N, 2))
    for group, stems in (("musica", music), ("effetti", sfx)):
        for name, (s, g) in stems.items():
            s = s[:N]
            if len(s) < N:
                s = np.pad(s, ((0, N - len(s)), (0, 0)))
            if group == "musica":
                s = s * gate[:, None]
            mix += s * g
            print(f"{name:12s} rms {20 * np.log10(np.sqrt(np.mean(s ** 2)) + 1e-9):6.1f} dBFS", flush=True)
    mix *= (1 - smoothstep(DUR - 1.5, DUR, t))[:, None]
    mix = fx(mix, [pb.HighpassFilter(cutoff_frequency_hz=28)])
    meter = pyln.Meter(SR)
    ceiling = -1.0

    def limit(x):
        # il Limiter di JUCE alza l'uscita della soglia: la togliamo, così il tetto resta a -1 dBFS
        return fx(x, [pb.Limiter(threshold_db=ceiling, release_ms=120)]) * 10 ** (ceiling / 20)

    g = 10 ** ((-14.0 - meter.integrated_loudness(mix)) / 20)
    for _ in range(5):
        y = limit(mix * g)
        lufs2 = meter.integrated_loudness(y)
        if abs(lufs2 + 14.0) < 0.1:
            break
        g *= 10 ** ((-14.0 - lufs2) / 20)
    mix = np.clip(y, -0.999, 0.999)
    peak = 20 * np.log10(np.max(np.abs(mix)))
    for s0 in np.arange(0, DUR, 5.0):
        seg = mix[int(s0 * SR):int((s0 + 5.0) * SR)]
        rms = 20 * np.log10(np.sqrt(np.mean(seg ** 2)) + 1e-9)
        print(f"  {s0:5.1f}s  rms {rms:6.1f} dBFS  " + "#" * max(0, int(rms + 45)), flush=True)
    out = ROOT / "audio"
    out.mkdir(exist_ok=True)
    pcm = (mix * (2 ** 31 - 1)).astype(np.int32)
    wavfile.write(out / "duello_mix.wav", SR, pcm)
    print(f"mix: {lufs2:.1f} LUFS, picco {peak:.1f} dBFS -> {out / 'duello_mix.wav'}", flush=True)


if __name__ == "__main__":
    main()
