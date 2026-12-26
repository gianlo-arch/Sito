"""Original score: D minor, flatwound bass, dry kit, harpsichord, organ, vibraphone, muted trumpet, fuzz, one wordless voice. Printed to 'tape'.

Every instrument is its own MIDI part, played by FluidSynth from the FluidR3 bank and processed as a 1974 session would have been:
damped strings, gated drums, a plate, a tired two-track.
"""
import subprocess, tempfile, numpy as np, mido, soundfile as sf
from pathlib import Path
from scipy.signal import butter, sosfilt, sosfiltfilt, fftconvolve, resample_poly
from config import *

N = SR * DURATION
def filt(x, kind, f, order=2): return sosfilt(butter(order, f, kind, fs=SR, output="sos"), x, axis=0)
def play(prog, notes, chan=0, bank=0, gain=.6, bend=None):
    """notes: (time s, dur s, midi pitch, velocity) -> stereo float at SR, DURATION long."""
    mid = mido.MidiFile(ticks_per_beat=480); tr = mido.MidiTrack(); mid.tracks.append(tr); tr.append(mido.MetaMessage("set_tempo", tempo=500000)); tr.append(mido.Message("control_change", channel=chan, control=0, value=bank)); tr.append(mido.Message("program_change", channel=chan, program=prog)); ev = []
    for t, d, p, v in notes: ev += [(t, 1, p, v), (t + d, 0, p, 0)]
    for t, c, v in (bend or []): ev.append((t, 2, c, v))
    last = 0
    for t, on, p, v in sorted(ev, key=lambda e: (e[0], e[1])):
        k = int(round(t * 960)); m = mido.Message("control_change", channel=chan, control=p, value=int(v)) if on == 2 else mido.Message("note_on", channel=chan, note=p, velocity=int(np.clip(v, 0, 127))); m.time = k - last; last = k; tr.append(m)
    with tempfile.TemporaryDirectory() as td:
        a, b = Path(td) / "a.mid", Path(td) / "a.wav"; mid.save(a); subprocess.run(["fluidsynth", "-ni", "-q", "-R", "0", "-C", "0", "-g", str(gain), "-r", str(SR), "-F", str(b), str(SF2), str(a)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); x, _ = sf.read(b, always_2d=True)
    o = np.zeros((N + SR * 4, 2)); n = min(len(x), len(o)); o[:n] = x[:n, :2]; return o
def pan(x, p): m = x.mean(1); a = (p + 1) * np.pi / 4; return np.stack([m * np.cos(a), m * np.sin(a)], 1) * 1.2
def plate(x, t60=1.5, pre=.018, seed=3, lp=5200):
    r = np.random.default_rng(seed); n = int(SR * t60 * 1.2); ir = r.normal(size=(n, 2)) * np.exp(-6.9 * np.arange(n) / SR / t60)[:, None]; ir = filt(filt(ir, "low", lp), "high", 260); ir = np.vstack([np.zeros((int(pre * SR), 2)), ir]); ir /= np.sqrt((ir ** 2).sum(0)); return np.stack([fftconvolve(x[:, c], ir[:, c])[:len(x)] for c in (0, 1)], 1)
def tape(x, drive=1.6, wow=.0009, seed=5):
    """Saturation, head bump, softened top, wow and flutter."""
    m = np.max(np.abs(x)) + 1e-9; y = np.tanh(x / m * drive) / np.tanh(drive) * m; y = y + .22 * filt(y, "band", [55, 110], 1); y = filt(y, "low", 11500, 2); t = np.arange(len(y)) / SR; r = np.random.default_rng(seed); d = wow * SR * (.55 * np.sin(2 * np.pi * .62 * t) + .25 * np.sin(2 * np.pi * 1.7 * t + 1) + .05 * np.sin(2 * np.pi * 9.3 * t)); i = np.clip(np.arange(len(y)) + d, 0, len(y) - 1.001); return np.stack([np.interp(i, np.arange(len(y)), y[:, c]) for c in (0, 1)], 1)
def window(x, a, b, fi=.004, fo=.02):
    t = np.arange(len(x)) / SR; return x * (np.clip((t - a) / fi, 0, 1) * np.clip((b - t) / fo, 0, 1))[:, None]

# ---------------------------------------------------------------- the notes
D2, F2, G2, Gs2, A2, C3, D3 = 38, 41, 43, 44, 45, 48, 50; Cs2, C2, B1, Bb1, A1 = 37, 36, 35, 34, 33
K, SN, RIM, HH, HO, TL, TM, CR, SH, BO, BL, TB = 36, 38, 37, 42, 46, 45, 47, 49, 70, 60, 61, 54
def score():
    P = {k: [] for k in ("bass", "harp", "kit", "organ", "vibes", "trumpet", "voice", "fuzz")}; rng = np.random.default_rng(1974); add = lambda p, t, d, n, v: P[p].append((t + rng.normal(0, .0035), d, n, v + rng.integers(-5, 6)))
    # --- the riff: one bar, two seconds. Title at 25 s; again when the screen goes black.
    def riff(t0, end=True):
        b = .5
        for u, d, n in ((0, .30, D2), (.75, .12, D2), (1, .22, F2), (1.5, .20, G2), (2, .20, Gs2), (2.5, .20, A2), (3, .85, D2)): add("bass", t0 + u * b, d, n, 108); add("fuzz", t0 + u * b, d * .9, n + 12, 92)
        for u, n in ((0, 74), (.25, 77), (.5, 81), (.75, 74), (1, 77), (1.25, 76), (1.5, 79), (1.75, 76), (2, 80), (2.25, 79), (2.5, 81), (2.75, 85)): add("harp", t0 + u * b, .16, n, 96); add("harp", t0 + u * b, .16, n - 12, 82)
        for n in (62, 65, 69, 74, 77, 81): add("harp", t0 + 3 * b, .5, n, 104)
        for n in (57, 62, 65, 76): add("organ", t0 + 3 * b, .42, n, 84)
        add("trumpet", t0 + 2.75 * b, .13, 80, 84); add("trumpet", t0 + 3 * b, .5, 81, 104); add("vibes", t0 + 3 * b, .8, 88, 84)
        for u, n, v in ((0, K, 112), (.75, K, 92), (1, SN, 108), (2, K, 108), (2.25, SN, 56), (2.5, SN, 92), (2.625, TM, 90), (2.75, TL, 98), (3, K, 116), (3, SN, 112), (3, CR, 78)): add("kit", t0 + u * b, .1, n, v)
        for u in np.arange(0, 3, .5): add("kit", t0 + u * b, .08, HH, 76 if u % 1 else 60)
    riff(25.0)
    # --- in the handbag: one bar = 2.5 s, bass walking down by semitones, five notes of harpsichord, a lot of air
    q = .625; low = [D2, Cs2, C2, B1, Bb1, A1]
    for i, n in enumerate(low):
        t = 27.0 + 2.5 * i; add("bass", t, 1.0, n, 84); add("bass", t + 2.5 * q, .22, n + 7, 58); add("bass", t + 3 * q, .30, n, 66)
    cell = [(0, 69), (.5, 74), (1, 77), (1.5, 76), (2.5, 73)]; turn = [(0, 70), (.5, 74), (1, 79), (1.5, 77), (2.5, 76)]
    for t, c, v in ((27.0, cell, 70), (28.25 + 0, [(2, 81), (2.25, 80), (2.5, 81)], 48), (32.0, turn, 62), (34.5, [(1.5, 77), (2, 76), (2.5, 74), (3, 73)], 50), (39.5, cell, 58)):
        for u, n in c: add("harp", t + u * q, .30, n, v)
    # 42.0: the bass stops walking. She has understood.
    add("vibes", 43.98, 2.2, 81, 46); add("vibes", 43.98, 2.2, 76, 38); add("bass", 45.9, .8, D2, 70); add("harp", 45.9, .3, 74, 44)
    for u, n in ((0, 81), (.5, 80), (1, 77), (1.5, 74)): add("harp", 48.55 + u * .28, .2, n, 62)
    # --- the cortege: a funeral march that would like to be a bossa nova
    for i in range(3):
        t = 49.75 + 2.5 * i
        for u, n, v in ((0, K, 84), (1.5, K, 66), (2, K, 80), (3.5, K, 58), (1, RIM, 74), (2.5, RIM, 62), (3, RIM, 78), (.75, BL, 52), (1.75, BO, 60), (2.25, BO, 44), (3.25, BL, 56), (3.75, BO, 62)): add("kit", t + u * q, .1, n, v)
        for u in np.arange(0, 4, .25): add("kit", t + u * q, .06, SH, 50 if u % 1 == .5 else 32)
        r = [D2, Bb1, A1][i]
        for u, n, d in ((0, r, .5), (1.5, r + 7, .25), (2, r + 12, .4), (3.5, r + 7, .22)): add("bass", t + u * q, d, n, 88)
        for n in ([50, 57, 62, 65], [50, 58, 62, 65], [49, 57, 61, 67])[i]: add("organ", t, 2.42, n, 58)
    for u, d, n in ((0, 1.1, 69), (2, .55, 74), (3, .55, 73), (4, 1.6, 70), (7, .5, 69), (8, 1.8, 67)): add("voice", 49.75 + u * q, d, n, 74)
    for u, d, n in ((3.5, .28, 81), (4, .85, 82), (7.5, .28, 79), (8, 1.4, 81)): add("trumpet", 49.75 + u * q, d, n, 60)
    for u, n in ((1, 74), (1.5, 77), (5, 74), (5.5, 77), (9, 73), (9.5, 76)): add("harp", 49.75 + u * q, .18, n, 54)
    # --- black: a pick-up under the last word, then the riff, cut by the end of the film
    for u, n, v in ((0, SN, 62), (.125, SN, 78), (.25, SN, 98)): add("kit", 118.72 + u, .08, n, v)
    b0 = 119.0
    for u, d, n in ((0, .13, D2), (.1875, .07, D2), (.25, .11, F2), (.375, .11, Gs2), (.5, .5, D2)): add("bass", b0 + u, d, n, 116); add("fuzz", b0 + u, d, n + 12, 98)
    for u, n in ((0, 74), (.0625, 77), (.125, 81), (.1875, 74), (.25, 77), (.3125, 80), (.375, 81), (.4375, 85)): add("harp", b0 + u, .1, n, 104); add("harp", b0 + u, .1, n - 12, 88)
    for n in (62, 65, 69, 74, 77, 81): add("harp", b0 + .5, .45, n, 112)
    for n in (57, 62, 65, 76): add("organ", b0 + .5, .42, n, 92)
    add("trumpet", b0 + .5, .42, 81, 108); add("vibes", b0 + .5, .5, 88, 88)
    for u, n, v in ((0, K, 114), (.25, SN, 108), (.375, TM, 98), (.4375, TL, 104), (.5, K, 118), (.5, SN, 116), (.5, CR, 84)): add("kit", b0 + u, .1, n, v)
    return P

WINDOWS = [(24.98, 49.72, .004, .05), (49.72, 56.552, .02, .006), (118.70, 119.985, .004, .12)]                     # where the record plays; the needle leaves it on "Vittorio!"
PATH = [AUDIO / "score.wav", FINAL / "LE_CONDOGLIANZE_SOUNDTRACK.wav"]
def make():
    P = score(); f = lambda x, lo, hi: filt(filt(x, "high", lo), "low", hi); S = {}
    b = play(33, P["bass"], gain=.9); S["bass"] = pan(np.tanh(f(b, 38, 1500) * 2.2) * .62, 0) * 1.05                                   # flatwounds and foam
    h = play(6, P["harp"], gain=.8); h = f(h, 240, 8200); S["harp"] = pan(h, -.38) * 1.0 + .22 * pan(np.roll(h, int(.011 * SR), 0), .5)
    k = play(0, P["kit"], chan=9, gain=.8); k = np.tanh(f(k, 42, 7600) * 2.4) * .55; e = np.sqrt(filt((k ** 2).mean(1), "low", 18).clip(0)); S["kit"] = k * np.clip(e / (.05 * e.max()), 0, 1)[:, None] ** .8 * .95
    o = play(16, P["organ"], gain=.6); t = np.arange(len(o)) / SR; S["organ"] = pan(f(o, 130, 3600) * (1 + .16 * np.sin(2 * np.pi * 5.9 * t))[:, None], .32) * .55
    v = play(11, P["vibes"], gain=.7); S["vibes"] = pan(f(v, 200, 7000) * (1 + .22 * np.sin(2 * np.pi * 4.4 * t))[:, None], .42) * .70
    m = play(59, P["trumpet"], gain=.7); S["trumpet"] = pan(f(m, 420, 5200), .20) * .62
    w = play(53, P["voice"], gain=.7); vib = np.arange(len(w)) + 14 * np.sin(2 * np.pi * 5.1 * t) ; w = np.stack([np.interp(vib, np.arange(len(w)), w[:, c]) for c in (0, 1)], 1); S["voice"] = pan(f(w, 260, 4800), -.12) * .85
    g = play(27, P["fuzz"], gain=.9); g = np.tanh(filt(g, "high", 160) * 38) * .16; S["fuzz"] = pan(f(g, 180, 3300), .55) * .55
    send = S["harp"] * .30 + S["vibes"] * .40 + S["trumpet"] * .45 + S["voice"] * .60 + S["organ"] * .16 + S["kit"] * .07 + S["fuzz"] * .15; mix = sum(S.values()) + plate(send) * .55; mix = tape(mix)[:N]
    out = sum(window(mix, a, b_, fi=fi, fo=fo) for a, b_, fi, fo in WINDOWS)
    n = np.random.default_rng(2).normal(size=out.shape); hiss = filt(n, "band", [900, 9000], 1); env = np.sqrt(filt((out ** 2).mean(1), "low", 3).clip(0)); out = out + hiss * (.0009 * np.clip(env / .004, 0, 1))[:, None]
    out *= .80 / np.abs(out).max(); FINAL.mkdir(exist_ok=True); [sf.write(p, out, SR, "PCM_24") for p in PATH]; return out
if __name__ == "__main__":
    x = make(); r = lambda a, b: round(20 * np.log10(np.sqrt((x[int(a * SR):int(b * SR)] ** 2).mean()) + 1e-9), 1); print({f"{a}-{b}": r(a, b) for a, b in ((0, 24.9), (25, 27), (27, 42), (42, 49.7), (49.75, 56.5), (56.6, 118.6), (118.8, 120))})
