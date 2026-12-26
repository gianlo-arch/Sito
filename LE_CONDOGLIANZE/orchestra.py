"""A small orchestra of recorded instruments. Versilian Community Sample Library and VSCO 2 Community Edition, both CC0.

    I = Instrument("violins"); I.play([(t, dur, midi, velocity 0..1), ...], seconds) -> stereo float

Notes are played by the nearest recorded pitch, resampled; velocity picks the layer, repeated notes change take, notes that are
tied together (legato) cross-fade. The pitch of every file is measured, because libraries do not agree on what an octave is called."""
import re, sys, json, numpy as np, soundfile as sf
from pathlib import Path
from functools import lru_cache
from scipy.signal import resample_poly
SR = 48000; ROOT = Path("/opt/film/samples"); V, C = ROOT / "vsco", ROOT / "vcsl"; CACHE = Path("/opt/film/samples/pitch.json")
BANK = {                                                                   # folder, release seconds, attack skipped, gain, pan
 "violins": (V / "Strings/Violin Section/susVib", .22, .0, 1.), "violins_pizz": (V / "Strings/Violin Section/Pizz", .5, 0, 1.), "violins_trem": (V / "Strings/Violin Section/Trem", .20, 0, 1.), "violins_spic": (V / "Strings/Violin Section/Spic", .3, 0, 1.),
 "violas": (V / "Strings/Viola Section/susvib", .22, 0, 1.), "violas_pizz": (V / "Strings/Viola Section/pizz", .5, 0, 1.),
 "celli": (V / "Strings/Cello Section/susvib", .24, 0, 1.), "celli_pizz": (V / "Strings/Cello Section/pizzT", .5, 0, 1.), "celli_spic": (V / "Strings/Cello Section/spic", .3, 0, 1.),
 "violin": (V / "Strings/Solo Violin/Arco Vib", .18, 0, 1.), "bass": (V / "Strings/Solo Contrabass/Pizz", .25, 0, 1.), "bass_arco": (V / "Strings/Solo Contrabass/SusVib", .24, 0, 1.),
 "tuba": (V / "Brass/Tuba/stac", .12, 0, 1.), "tuba_sus": (V / "Brass/Tuba/sus", .12, 0, 1.), "trombone": (V / "Brass/Tenor Trombone/sus", .10, 0, 1.), "trombone_stac": (V / "Brass/Tenor Trombone/stac", .10, 0, 1.), "horn": (V / "Brass/F Horn/sus", .14, 0, 1.), "horn_stac": (V / "Brass/F Horn/stac", .1, 0, 1.),
 "trumpet": (V / "Brass/Trumpet/susvib", .09, 0, 1.), "trumpet_stac": (V / "Brass/Trumpet/stac", .08, 0, 1.), "trumpet_mute": (V / "Brass/Trumpet/harmonM-sus", .10, 0, 1.),
 "clarinet": (V / "Woodwinds/Clarinet/susLong", .09, 0, 1.), "clarinet_stac": (V / "Woodwinds/Clarinet/stac", .08, 0, 1.), "bassoon": (V / "Woodwinds/Bassoon/sus", .09, 0, 1.), "bassoon_stac": (V / "Woodwinds/Bassoon/stac", .08, 0, 1.), "flute": (V / "Woodwinds/Flute/susvib", .10, 0, 1.), "piccolo": (V / "Woodwinds/Piccolo/Sus", .08, 0, 1.),
 "harpsichord": (C / "Chordophones/Zithers/Harpsichord, Italian/Sustains/stop1", .10, 0, 1.), "organ": (C / "Aerophones/Edge-blown Aerophones/Renaissance Organ/8'", .12, 0, 1.),
}
PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}; DYN = {"ppp": 0, "pp": 1, "p": 2, "mp": 3, "mf": 4, "f": 5, "ff": 6, "fff": 7}
def load(p):
    x, sr = sf.read(str(p), dtype="float32", always_2d=True); x = x[:, :2] if x.shape[1] > 1 else np.repeat(x, 2, 1); return resample_poly(x, SR // 100, sr // 100, axis=0).astype(np.float32) if sr != SR else x
def f0(x, guess):
    """Which octave is this really? Compare the harmonics of the named pitch in several octaves by autocorrelation."""
    m = x.mean(1); n0 = int(np.argmax(np.abs(m))); s = m[n0 + 2400:n0 + 2400 + 16384]; s = s if len(s) > 6000 else m[n0:n0 + 16384]; s = s - s.mean(); F = np.abs(np.fft.rfft(s * np.hanning(len(s)), 1 << 17)); fr = np.fft.rfftfreq(1 << 17, 1 / SR); best = None
    for o in range(-2, 4):
        g = guess + 12 * o; f = 440 * 2 ** ((g - 69) / 12)
        if not 24 < f < 4500: continue
        e = sum(F[(fr > f * k * .975) & (fr < f * k * 1.025)].max(initial=0) / k ** .5 for k in range(1, 9)); odd = sum(F[(fr > f * k * .975) & (fr < f * k * 1.025)].max(initial=0) for k in (1, 3, 5)); s_ = e * (odd / (F.max() + 1e-9) > .12); best = max(best or (0, 0), (s_, g))
    g = best[1] or guess; f = 440 * 2 ** ((g - 69) / 12); num = den = 0.
    for k in (1, 2, 3): w = (fr > f * k * .97) & (fr < f * k * 1.03); i = np.argmax(F * w); num += F[i] * fr[i] / k; den += F[i]
    return g, float(1200 * np.log2(num / den / f)) if den else 0.
class Instrument:
    def __init__(s, name):
        s.name = name; d, s.rel, s.skip, s.gain = BANK[name]; db = json.loads(CACHE.read_text()) if CACHE.exists() else {}; s.S = {}; raw = []
        for p in sorted(Path(d).rglob("*.wav")):
            m = re.search(r"_([A-G])(#?)(-?\d)(?:_|\.)", p.name)
            if not m: continue
            lay = re.search(r"_v(\d)", p.name); lay = int(lay[1]) if lay else {"p": 1, "f": 3}.get((re.search(r"_(p|f)(?:_|\.)", p.name) or [0, "p"])[1], 1); raw.append((p, PC[m[1]] + (m[2] == "#") + 12 * (int(m[3]) + 1), lay))
        new = [q for q in raw if str(q[0]) not in db]
        for p, g, _ in new: db[str(p)] = f0(load(p), g)
        if new: CACHE.write_text(json.dumps(db))
        off = round(float(np.median([(db[str(p)][0] - g) / 12 for p, g, _ in raw]))) * 12; s.off = off                      # the whole library names its octaves in the same way
        for p, g, l in raw: s.S.setdefault(g + off, {}).setdefault(l, []).append((p, float(np.clip(db[str(p)][1], -45, 45))))
    @lru_cache(maxsize=400)
    def _x(s, p): x = load(p); a = np.abs(x).max(1); i = int(np.argmax(a > .02 * a.max())); return x[max(0, i - 96):]
    def play(s, notes, seconds, spread=.0):
        out = np.zeros((int(seconds * SR) + SR * 4, 2), np.float32); keys = np.array(sorted(s.S)); rr = {}; ref = {}
        for t, d, n, v, *more in sorted(notes):
            k = int(keys[np.argmin(np.abs(keys - n) + .01 * (keys < n))]); L = sorted(s.S[k]); l = L[min(len(L) - 1, int(np.clip(v, 0, .999) * len(L)))]; T = s.S[k][l]; i = rr.get((k, l), 0); rr[(k, l)] = i + 1; p, cents = T[i % len(T)]; x = s._x(p); r = 2 ** ((n - k - cents / 100) / 12)
            if p not in ref: m = x[:SR * 2]; ref[p] = float(np.sqrt(np.mean(np.sort((m ** 2).mean(1))[-SR // 4:])) + 1e-6)                                    # every sample is brought to the same loudness: velocity is mine
            N = int(min((d + s.rel) * SR, (len(x) - 4) / r)); 
            if N < 64: continue
            q = np.arange(N) * r; j = q.astype(int); f = (q - j)[:, None]; y = x[j] * (1 - f) + x[j + 1] * f; y = y * (.16 / ref[p]) * (.25 + .75 * v) ** 1.6; R = min(N, int(s.rel * SR)); y[-R:] *= (np.cos(np.linspace(0, np.pi, R)) * .5 + .5)[:, None]; A = min(N, int(.003 * SR)); y[:A] *= np.linspace(0, 1, A)[:, None]
            a = int(max(0, t) * SR)
            if a < len(out): y = y[:len(out) - a]; out[a:a + len(y)] += y
        return out[:int(seconds * SR)] * s.gain
class Drums:
    """Unpitched things, chosen by dynamics."""
    def __init__(s): s.k = {}; P = V / "VSCO 1 Percussion"; s.f = dict(bd=[P / "drums/bass" / f"bdrum_{d}_1.wav" for d in ("p", "mp", "f", "ff", "fff")], bdm=[P / "drums/bass" / f"bdrum_muted_{d}_1.wav" for d in ("pp", "mp", "mf", "ff", "fff")], sn=[P / "drums/snare/drum1" / f"snare1_{d}_1.wav" for d in ("mp", "f", "ff", "fff")], cy=sorted((P / "varMetal/Cymbals/clash").glob("*.wav")), tri=sorted((P / "varMetal/triangle").rglob("*.wav")), roll=[P / "drums/bass/bdrum_roll_quieter.wav"], click=sorted((P / "drums/snare/drum1").glob("snare1_click*.wav")))
    def hit(s, out, t, what, v=.7, dur=None, pick=None, gain=1.):
        F = s.f[what]; p = F[pick if pick is not None else min(len(F) - 1, int(v * len(F)))]
        if p not in s.k: x = load(p); a = np.abs(x).max(1); i = int(np.argmax(a > .05 * a.max())); s.k[p] = x[max(0, i - 48):] / (a.max() + 1e-9)
        y = s.k[p].copy(); 
        if dur: n = min(len(y), int(dur * SR)); r = min(n, int(.35 * n)); y = y[:n]; y[-r:] *= (np.cos(np.linspace(0, np.pi, r)) * .5 + .5)[:, None]
        a = int(max(0, t) * SR); y = y[:max(0, len(out) - a)]; out[a:a + len(y)] += y * (.2 + .8 * v) ** 1.5 * .5 * gain
if __name__ == "__main__":
    for n in (sys.argv[1:] or BANK): I = Instrument(n); print(n, "octave", I.off // 12, "range", min(I.S), max(I.S), "layers", {len(v) for v in I.S.values()}, "cents", sorted({round(c) for d in I.S.values() for l in d.values() for _, c in l})[::max(1, len(I.S) // 6)][:8])
