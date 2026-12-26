"""Re-recording stage: dialogue in its rooms, foley, air and score -> one optical-minded stereo print at -16 LUFS."""
import json, numpy as np, soundfile as sf, pyloudnorm
from scipy.signal import butter, sosfilt, resample_poly, fftconvolve
from scipy.ndimage import minimum_filter1d, uniform_filter1d
from config import *
from screenplay import LINES
import sound_design as sd, soundtrack
from sound_design import filt, room, eq

N = SR * DURATION
PLACE = {"car": (-19.5, .55), "bag": (-20.0, 1.), "car_far": (-19.5, .45), "far": (-17.0, .95), "wall": (-19.0, .75), "ground": (-20.0, .5), "close": (-17.0, .14)}          # programme level of a line, wetness of the room
PAN = {"BIANCA": .12, "LIDIA": -.14, "ALBERTO": .16}; WALL = {"BIANCA": -.16, "ALBERTO": .18}
def comp(x, thr=-24., ratio=2.6, a=.006, r=.12):
    e = np.sqrt(uniform_filter1d(x ** 2, int(.010 * SR)) + 1e-12); g = np.minimum(0, (thr - 20 * np.log10(e)) * (1 - 1 / ratio)); return x * 10 ** (uniform_filter1d(g, int(.03 * SR)) / 20)
def dialogue_stem():
    o = np.zeros((N + 4 * SR, 2)); env = np.zeros(N + 4 * SR)
    for l in LINES:
        x, r = sf.read(AUDIO / "dialogue" / f"{l['id']}.wav"); x = x if x.ndim == 1 else x.mean(1); x = resample_poly(x, SR, r) if r != SR else x; x = filt(x, "high", 85); x = comp(x); sp = l["space"]; lv, wet = PLACE[sp]
        loud = np.sqrt((x[np.abs(x) > .02 * np.abs(x).max()] ** 2).mean()); x = x / loud * 10 ** (lv / 20)
        if sp in ("car", "wall", "ground", "close"): x = x + .16 * filt(x, "band", [110, 240], 1)                                   # proximity of a 1974 post-synch booth
        if sp == "far": x = filt(x, "high", 170)
        x = eq(x, sp); p = (WALL if sp == "wall" else PAN).get(l["who"], 0.) * (.4 if sp in ("car_far", "bag") else 1.); a = (p + 1) * np.pi / 4; y = np.stack([x * np.cos(a), x * np.sin(a)], 1) * 1.414
        y = room(y, {"car": "car", "bag": "car", "car_far": "square", "far": "square", "wall": "wall", "ground": "ground", "close": "ground"}[sp], wet); i = int(l["t"] * SR); n = min(len(y), len(o) - i); o[i:i + n] += y[:n]; env[i:i + len(x)] = 1.9 if sp == "car_far" else 1.8 if l["id"] == "B04" else 1.                 # the cicadas step back when the car speaks across the square
    return o[:N], uniform_filter1d(env[:N], int(.18 * SR))
def limit(x, ceil=10 ** (-1.6 / 20)):
    """Look-ahead limiter on the 4x oversampled peak."""
    up = np.abs(resample_poly(x, 4, 1, axis=0)).max(1); up = up[:len(x) * 4].reshape(-1, 4).max(1); g = np.minimum(1, ceil / np.maximum(up, 1e-9)); w = int(.004 * SR); g = uniform_filter1d(minimum_filter1d(g, 2 * w + 1), w); return x * g[:, None]
def true_peak(x): return 20 * np.log10(np.abs(resample_poly(x, 4, 1, axis=0)).max() + 1e-12)
DIR = AUDIO; CURVE = ([0, 24.9, 25, 26.98, 27.02, 49.6, 49.8, 56.5, 118, 120], [-3.5, -3.5, -3.5, -3.5, -12.5, -12.5, -9.5, -9.5, -4., -4.])                   # ride of the music fader
SPANS = ((0, 4), (9, 16), (16, 22), (22, 25), (25, 27), (27, 49), (50, 56.5), (56.6, 63), (63, 71), (73.5, 76), (85, 94), (100, 113), (119, 120))
def make():
    d, busy = dialogue_stem(); fx, _ = sf.read(DIR / "foley.wav"); air, _ = sf.read(DIR / "ambience.wav"); mu, _ = sf.read(DIR / "score.wav")
    t = np.arange(N) / SR; lev = np.interp(t, *CURVE); mu = mu * 10 ** ((lev - 5.0 * busy) / 20)[:, None]; m = d + (fx * .95 + air) * 10 ** (-4.5 * busy / 20)[:, None] + mu
    m = np.tanh(m * 1.15) / 1.15; m = filt(m, "low", 15500, 2); m = filt(m, "high", 28, 2); meter = pyloudnorm.Meter(SR)
    for _ in range(4): m = m * 10 ** ((-16.0 - meter.integrated_loudness(m)) / 20); m = limit(m)
    k = int(.006 * SR); m[:k] *= np.linspace(0, 1, k)[:, None]; m[-k:] *= np.linspace(1, 0, k)[:, None]; sf.write(DIR / "mix.wav", m, SR, "PCM_24"); sf.write(DIR / "stem_dialogue.wav", d, SR, "PCM_24")
    q = lambda a, b: round(float(20 * np.log10(np.sqrt((m[int(a * SR):int(b * SR)] ** 2).mean()) + 1e-9)), 1); rep = dict(lufs=round(float(meter.integrated_loudness(m)), 2), true_peak=round(float(true_peak(m)), 2), seconds=len(m) / SR, rms={f"{a:.4g}-{b:.4g}": q(a, b) for a, b in SPANS}); (DIR / "mix.json").write_text(json.dumps(rep, indent=1)); return rep
if __name__ == "__main__": print(json.dumps(make()))
