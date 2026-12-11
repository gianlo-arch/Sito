"""Colonna sonora di «Il duello del vento» (VFX), sintetizzata da codice e mixata con pedalboard.

Vento con fischio e raffica, rotolacampo, chitarra pizzicata (Karplus-Strong), fischio alla maniera
dei western all'italiana con portamento, riverbero e eco di canyon, campana lontana sul «DOOM», bordone,
battito che accelera, silenzio, sparo con eco, acufene, tonfo del corpo, cappello, speroni, finale.
Loudness -14 LUFS (pyloudnorm) e limiter a -1 dB.

Uso:  .venv/bin/python audio.py   ->  audio/duello_mix.wav (48 kHz, stereo, 24 bit)
"""
from pathlib import Path

import numpy as np
import pedalboard as pb
import pyloudnorm as pyln
from scipy import signal
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parent
SR = 48000
DUR = 60.0
N = int(SR * DUR)
FPS = 24
rng = np.random.default_rng(42)


def fr(frame):
    """frame (1-based) -> secondi"""
    return (frame - 1) / FPS


T_GUST = (fr(265), fr(360))
T_DOOM = fr(390)
T_HEART = (35.0, 49.5)
T_SILENCE = (49.55, 50.0)
T_SHOT = fr(1201)
T_THUD = fr(1306)
T_HAT = fr(1319)
T_END = fr(1381)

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


# --------------------------------------------------------------------------- vento
def wind():
    out = np.zeros((N, 2))
    gust = smoothstep(T_GUST[0] - 0.6, T_GUST[0] + 0.8, t) * (1 - smoothstep(T_GUST[1] - 1.2, T_GUST[1] + 0.6, t))
    calm = 1 - 0.55 * smoothstep(T_HEART[0], T_HEART[0] + 4, t)              # il vento cala con il battito
    cut = 1 - smoothstep(T_SILENCE[0] - 0.25, T_SILENCE[0], t)               # silenzio prima dello sparo
    back = smoothstep(T_SHOT + 1.5, T_SHOT + 5.0, t)                          # e torna dopo
    amp = (0.55 + 0.25 * np.sin(2 * np.pi * 0.07 * t) + 0.15 * np.sin(2 * np.pi * 0.19 * t + 1)) * \
          (1 + 1.8 * gust) * (calm * cut + back * 0.8 * (t > T_SHOT))
    for ch in range(2):
        n = rng.normal(0, 1, N)
        body = bandpass(n, 120, 900) * 0.9 + bandpass(n, 900, 3200) * 0.25 * (0.3 + gust)
        out[:, ch] = body * amp
    # fischio del vento: risonanza stretta che scivola
    f_whistle = 760 + 260 * np.sin(2 * np.pi * 0.05 * t) + 380 * gust
    ph = 2 * np.pi * np.cumsum(f_whistle) / SR
    wh = np.sin(ph) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.11 * t)) ** 2
    wh *= lowpass(np.abs(rng.normal(0, 1, N)), 3) * 6
    whistle_amp = 0.07 * (0.4 + gust) * (calm * cut + back * 0.6 * (t > T_SHOT))
    out[:, 0] += wh * whistle_amp
    out[:, 1] += np.roll(wh, 900) * whistle_amp
    return out * 0.12


def tumbleweed():
    """crepitio di rametti secchi che rotola da sinistra a destra (come in quadro)"""
    out = np.zeros((N, 2))
    t0, t1 = fr(268), fr(356)
    for i in range(int((t1 - t0) * 220)):
        tt = t0 + rng.uniform(0, t1 - t0)
        u = (tt - t0) / (t1 - t0)
        n = int(SR * rng.uniform(0.004, 0.02))
        click = highpass(rng.normal(0, 1, n), 1500) * env_ad(n, 0.0005, rng.uniform(0.002, 0.008))
        bump = 1.0 + 1.5 * (np.sin(u * np.pi * 10) > 0.85)
        place(out, click, tt, pan=-0.9 + 1.8 * u, gain=0.05 * bump * np.sin(np.pi * u) ** 0.5)
    return out


# --------------------------------------------------------------------------- musica
def ks_pluck(freq, dur, bright=0.5, decay=0.996):
    """corda pizzicata Karplus-Strong"""
    n = int(SR * dur)
    p = int(SR / freq)
    buf = rng.uniform(-1, 1, p)
    buf = lowpass(buf, 1500 + 6000 * bright, 1)
    out = np.zeros(n)
    for i in range(n):
        out[i] = buf[i % p]
        j = (i + 1) % p
        buf[i % p] = decay * 0.5 * (buf[i % p] + buf[j])
    return out * env_ad(n, 0.002, dur * 0.6)


def guitar():
    out = np.zeros((N, 2))
    D2, A2, D3, F3, A3, D4, E3, C4 = 73.42, 110.0, 146.83, 174.61, 220.0, 293.66, 164.81, 261.63
    phrases = [
        (fr(8), [(0, D2), (0.42, A2), (0.84, D3), (1.26, F3), (1.68, A3), (2.3, D4)], -0.25),
        (15.0, [(0, D2), (0.5, A2), (1.0, D3), (1.6, F3)], -0.2),
        (25.0, [(0, D2), (0.45, A2), (0.9, E3), (1.35, C4)], 0.2),
        (T_END + 0.1, [(0, D2), (0.06, A2), (0.12, D3), (0.18, F3), (0.24, A3), (0.3, D4)], 0.0),
    ]
    for start, notes, pan in phrases:
        for dt, f in notes:
            place(out, ks_pluck(f, 3.5, bright=0.45), start + dt, pan=pan + rng.uniform(-0.1, 0.1), gain=0.22)
    return fx(out, [pb.Chorus(rate_hz=0.6, depth=0.15, mix=0.25), pb.Reverb(room_size=0.7, wet_level=0.3, dry_level=0.8)])


def whistle_melody():
    """fischio: sinusoide con armonica, vibrato ritardato, portamento tra le note, soffio"""
    notes = [  # (inizio, durata, Hz)
        (6.0, 2.0, 587.33), (8.5, 1.5, 698.46), (10.5, 2.5, 523.25),
        (16.0, 2.0, 587.33), (18.5, 1.5, 659.25), (20.5, 3.0, 440.00),
        (27.0, 2.5, 587.33), (30.0, 3.0, 440.00),
        (fr(1330), 1.2, 440.00), (fr(1330) + 1.35, 0.9, 523.25), (fr(1330) + 2.35, 2.2, 587.33),
    ]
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
        seg = ((tone + breath) * np.clip(e, 0, 1) * 0.16)[: N - i0]
        out[i0:i0 + len(seg)] += seg
    st = np.stack([out, out], axis=1)
    return fx(st, [pb.Delay(delay_seconds=0.43, feedback=0.32, mix=0.24),
                   pb.Reverb(room_size=0.92, damping=0.35, wet_level=0.42, dry_level=0.75, width=1.0)])


def bell():
    """campana lontana, inarmonica, sul DOOM"""
    out = np.zeros((N, 2))
    n = int(SR * 7)
    x = np.arange(n) / SR
    f0 = 98.0
    s = np.zeros(n)
    for ratio, amp, dec in ((0.5, 0.5, 4.5), (1.0, 1.0, 3.2), (1.19, 0.6, 2.5), (1.5, 0.45, 2.0),
                            (2.0, 0.4, 1.6), (2.52, 0.25, 1.1), (3.01, 0.15, 0.8)):
        s += amp * np.sin(2 * np.pi * f0 * ratio * x + rng.uniform(0, 6)) * np.exp(-x / dec)
    s *= np.minimum(1, x / 0.004)
    place(out, s, T_DOOM, gain=0.15)
    return fx(out, [pb.LowpassFilter(cutoff_frequency_hz=2400), pb.Reverb(room_size=0.95, wet_level=0.5, dry_level=0.6)])


def drone():
    out = np.zeros((N, 2))
    sw = smoothstep(15, 22, t) * (1 - smoothstep(T_SILENCE[0] - 0.3, T_SILENCE[0], t))
    grow = 0.6 + 0.8 * smoothstep(35, 49.5, t)
    saw = signal.sawtooth(2 * np.pi * 36.71 * t) + 0.6 * signal.sawtooth(2 * np.pi * 73.42 * t * 1.002)
    low = lowpass(saw, 180, 2) * sw * grow * 0.12
    # tremolo d'archi acuto che cresce nel finale della tensione
    trem = (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * (6 + 6 * smoothstep(35, 49.5, t)) * t))) * 0.8 + 0.2
    hi = (np.sin(2 * np.pi * 440 * t) + 0.5 * np.sin(2 * np.pi * 466.16 * t)) * trem
    hi = lowpass(hi, 3000) * smoothstep(33, 49.4, t) * (1 - smoothstep(T_SILENCE[0] - 0.2, T_SILENCE[0], t)) * 0.035
    # salita di rumore nel montaggio
    rise_f = 300 + 3500 * smoothstep(43, 49.5, t) ** 2
    nz = rng.normal(0, 1, N)
    rise = np.zeros(N)
    for a in range(int(43 * SR), int(49.55 * SR), SR // 8):
        b = a + SR // 8
        fc = float(rise_f[a])
        rise[a:b] = bandpass(nz[a - 2000:b], fc * 0.8, fc * 1.25)[2000:]
    rise *= smoothstep(43, 49.4, t) * (1 - smoothstep(T_SILENCE[0] - 0.05, T_SILENCE[0], t)) * 0.18
    out[:, 0] = low + hi + rise
    out[:, 1] = low + np.roll(hi, 300) + np.roll(rise, 500)
    return fx(out, [pb.Reverb(room_size=0.6, wet_level=0.25, dry_level=0.9)])


def heartbeat():
    out = np.zeros(N)
    bt, interval = T_HEART[0], 0.85
    while bt < T_HEART[1]:
        for off, amp in ((0.0, 0.55), (0.16, 0.35)):
            n = int(0.16 * SR)
            x = np.arange(n) / SR
            fsw = 75 * np.exp(-15 * x) + 35
            s = amp * np.exp(-25 * x) * np.sin(2 * np.pi * np.cumsum(fsw) / SR)
            i0 = int((bt + off) * SR)
            out[i0:i0 + n] += s[: N - i0]
        bt += interval
        interval = max(0.24, interval * 0.9)
    out = lowpass(out, 160) * 0.9
    return np.stack([out, out], axis=1)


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
    # eco del canyon: ritorni sempre più scuri, da lati diversi
    for d, g, fc, pan in ((0.37, 0.34, 3500, 0.6), (0.71, 0.24, 2400, -0.6), (1.18, 0.16, 1600, 0.4),
                          (1.74, 0.1, 1100, -0.3), (2.45, 0.06, 800, 0.2)):
        place(out, lowpass(shot, fc), T_SHOT + d, pan=pan, gain=0.9 * g)
    out = fx(out, [pb.Reverb(room_size=0.97, damping=0.6, wet_level=0.35, dry_level=0.9, width=1.0)])
    # acufene
    ring = np.sin(2 * np.pi * 3870 * t) * smoothstep(T_SHOT + 0.15, T_SHOT + 0.5, t) * \
        (1 - smoothstep(T_SHOT + 1.5, T_SHOT + 4.2, t)) * 0.012
    out[:, 0] += ring
    out[:, 1] += ring
    return out


def foley():
    out = np.zeros((N, 2))
    # tonfo del corpo + polvere
    n = int(SR * 0.6)
    x = np.arange(n) / SR
    thud = np.sin(2 * np.pi * np.cumsum(55 + 40 * np.exp(-x / 0.03)) / SR) * np.exp(-x / 0.12)
    dust = lowpass(rng.normal(0, 1, n), 1200) * np.exp(-x / 0.25) * np.minimum(1, x / 0.02)
    place(out, thud * 0.8 + dust * 0.25, T_THUD, pan=0.45, gain=0.7)
    place(out, thud * 0.3, T_THUD + 0.11, pan=0.45, gain=0.3)      # rimbalzo
    # cappello che atterra
    m = int(SR * 0.25)
    y = np.arange(m) / SR
    hat = lowpass(rng.normal(0, 1, m), 900) * np.exp(-y / 0.05)
    place(out, hat, T_HAT, pan=0.7, gain=0.25)
    # pistola che si abbassa: fruscio di stoffa e speroni
    k = int(SR * 0.8)
    z = np.arange(k) / SR
    cloth = bandpass(rng.normal(0, 1, k), 400, 2500) * np.sin(np.pi * z / 0.8) ** 2
    place(out, cloth, fr(1300), pan=-0.5, gain=0.06)
    for i, dt in enumerate((0.0, 0.09, 0.15)):
        q = int(SR * 0.35)
        w = np.arange(q) / SR
        ping = sum(np.sin(2 * np.pi * f * w) * np.exp(-w / d) for f, d in ((3150, 0.12), (4730, 0.07), (6020, 0.05)))
        place(out, ping, fr(1345) + dt, pan=-0.55, gain=0.035 * (1 - 0.25 * i))
    # cuoio: la mano che sfiora la fondina nel montaggio
    for f0 in (1100, 1176):
        q = int(SR * 0.18)
        leather = bandpass(rng.normal(0, 1, q), 250, 1600) * np.sin(np.pi * np.arange(q) / q)
        place(out, leather, fr(f0), pan=-0.3, gain=0.05)
    return fx(out, [pb.Reverb(room_size=0.5, wet_level=0.15, dry_level=1.0)])


# --------------------------------------------------------------------------- mix
def main():
    stems = {
        "vento": (wind(), 1.8),
        "rotolacampo": (tumbleweed(), 1.0),
        "chitarra": (guitar(), 1.5),
        "fischio": (whistle_melody(), 1.0),
        "campana": (bell(), 0.9),
        "bordone": (drone(), 0.5),
        "battito": (heartbeat(), 1.0),
        "sparo": (gunshot(), 1.0),
        "foley": (foley(), 1.0),
    }
    mix = np.zeros((N, 2))
    for name, (s, g) in stems.items():
        s = s[:N]
        if len(s) < N:
            s = np.pad(s, ((0, N - len(s)), (0, 0)))
        mix += s * g
        print(f"{name:12s} rms {20 * np.log10(np.sqrt(np.mean(s ** 2)) + 1e-9):6.1f} dBFS", flush=True)
    # silenzio vero prima dello sparo (tutto tranne le code già partite) e dissolvenza finale
    gate = 1 - 0.97 * (smoothstep(T_SILENCE[0] - 0.08, T_SILENCE[0], t) * (t < T_SHOT))
    mix *= gate[:, None]
    mix *= (1 - smoothstep(58.6, 60.0, t))[:, None]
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
    for s0 in np.arange(0, 60, 2.5):
        seg = mix[int(s0 * SR):int((s0 + 2.5) * SR)]
        rms = 20 * np.log10(np.sqrt(np.mean(seg ** 2)) + 1e-9)
        print(f"  {s0:5.1f}s  rms {rms:6.1f} dBFS", flush=True)
    out = ROOT / "audio"
    out.mkdir(exist_ok=True)
    pcm = (mix * (2 ** 31 - 1)).astype(np.int32)
    wavfile.write(out / "duello_mix.wav", SR, pcm)
    print(f"mix: {lufs2:.1f} LUFS, picco {peak:.1f} dBFS -> {out / 'duello_mix.wav'}", flush=True)


if __name__ == "__main__":
    main()
