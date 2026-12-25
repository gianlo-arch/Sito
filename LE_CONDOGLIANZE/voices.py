"""
Recorded voices. Drop any audio files into audio/voci/: one line, one character or a whole session per file, in any order and under any name.
Phrases are found between silences, recognised, matched to the screenplay, and the best reading of each line replaces the synthetic one.
Mouth timing is inherited from the synthetic take by dynamic time warping, so faces keep working with any performance.
    python voices.py            read the folder, install the lines, print the report
"""
import difflib, json, subprocess, sys
import numpy as np, soundfile as sf
from numba import njit
from scipy.fft import dct
from scipy.signal import butter, sosfilt
from config import AUDIO, SR
from screenplay import LINES
from dialogue import OUT, norm, room, transcribe
INBOX = AUDIO / "voci"; EXT = {".wav", ".mp3", ".m4a", ".flac", ".ogg", ".aac", ".mp4", ".webm", ".opus"}

def load(p):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True); return np.frombuffer(r.stdout, np.float32).copy()
def phrases(x, gap=.34, pad=.05):
    """Speech between silences; the threshold follows the noise floor of the recording."""
    n = SR // 100; e = 20 * np.log10(np.sqrt(np.mean(x[:len(x) // n * n].reshape(-1, n) ** 2, 1)) + 1e-6); e = np.convolve(e, np.ones(5) / 5, "same"); lo, hi = np.percentile(e, 8), np.percentile(e, 97); on = e > max(lo + .30 * (hi - lo), hi - 38); L, a, q = [], None, 0
    for i, v in enumerate(on):
        if v: a = i if a is None else a; q = 0
        elif a is not None:
            q += 1
            if q > gap * 100: L.append((a, i - q)); a = None
    if a is not None: L.append((a, len(on) - 1))
    return [(max(0, a / 100 - pad), min(len(x) / SR, b / 100 + pad + .06)) for a, b in L if b - a > 12]
def clean(x):
    x = sosfilt(butter(2, 75, "hp", fs=SR, output="sos"), x); f = np.ones(len(x)); f[:240] = np.linspace(0, 1, 240); f[-1200:] = np.linspace(1, 0, 1200); return (x * f / (np.max(np.abs(x)) + 1e-9) * .7).astype(np.float32)

def tighten(x, limit):
    """An actor may pause as long as they like, a cut may not: inner silences are shortened, never the words."""
    S = phrases(x, .10, 0.); G = [(a[1], b[0]) for a, b in zip(S, S[1:]) if b[0] - a[1] > .14]; over = len(x) / SR - limit
    if not G or over <= 0: return x
    tot = sum(b - a for a, b in G); k = max(.13 * len(G) / tot, 1 - over / tot); out, p = [], 0; h = SR // 200; w = np.linspace(0, 1, h, dtype=np.float32)
    for a, b in G:
        m = (a + b) / 2; q = (b - a) * k / 2; i, j = int((a + q) * SR), int((b - q) * SR); L = x[p:i].copy(); L[-h:] = L[-h:] * (1 - w) + x[j - h:j] * w; out.append(L); p = j
    return np.concatenate(out + [x[p:]])
def squeeze(x, limit, most=1.09):
    """What the pauses could not give back, the tempo does: at most nine per cent, pitch untouched."""
    k = min(most, len(x) / SR / limit)
    if k < 1.01: return x
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af", f"atempo={k:.4f}", "-f", "f32le", "-"], input=np.asarray(x, np.float32).tobytes(), capture_output=True, check=True); return np.frombuffer(r.stdout, np.float32).copy()
def feats(x, hop=SR // 100, win=SR // 40):
    f = np.lib.stride_tricks.sliding_window_view(np.pad(x, (win // 2, win)), win)[::hop] * np.hanning(win); p = np.abs(np.fft.rfft(f, 2048)) ** 2; hz = np.fft.rfftfreq(2048, 1 / SR); mel = 2595 * np.log10(1 + hz / 700); c = np.linspace(2595 * np.log10(1 + 120 / 700), 2595 * np.log10(1 + 7000 / 700), 28)
    b = np.maximum(0, 1 - np.abs(mel[None] - c[1:-1, None]) / (c[1] - c[0])); m = np.log(p @ b.T + 1e-7); k = dct(m, norm="ortho")[:, :13]; return np.c_[(k[:, 1:] - k[:, 1:].mean(0)) / (k[:, 1:].std(0) + 1e-6), 1.6 * (k[:, 0] - k[:, 0].mean()) / (k[:, 0].std() + 1e-6)]
@njit(cache=True)
def _dtw(C):
    n, m = C.shape; D = np.full((n + 1, m + 1), 1e18); D[0, 0] = 0
    for i in range(1, n + 1):
        for j in range(1, m + 1): D[i, j] = C[i - 1, j - 1] + min(D[i - 1, j - 1], D[i - 1, j] + .6, D[i, j - 1] + .6)
    P = []; i, j = n, m
    while i > 0 and j > 0:
        P.append((i - 1, j - 1)); a, b, c = D[i - 1, j - 1], D[i - 1, j], D[i, j - 1]
        if a <= b and a <= c: i -= 1; j -= 1
        elif b <= c: i -= 1
        else: j -= 1
    return P[::-1]
def retime(ph, ref, new):
    """Phoneme times of the reference reading carried over to the new one."""
    A, B = feats(ref), feats(new); P = np.array(_dtw(np.sqrt(((A[:, None] - B[None]) ** 2).sum(-1)))); u = np.unique(P[:, 0]); y = np.array([P[P[:, 0] == i, 1].mean() for i in u]); f = lambda t: float(np.interp(t * 100, u, y) / 100); return [[p, round(f(a), 4), round(max(f(b), f(a) + .012), 4)] for p, a, b in ph]

LIMIT = dict(B04=2.52, L04=1.98, B07=3.80, B06=3.45, B12=3.12, L10=4.75)                               # seconds the cut allows, where it is stricter than the next line
def main():
    js = AUDIO / "dialogue.json"; D = json.loads(js.read_text()); ref = OUT / "ref"; ref.mkdir(exist_ok=True); keep = ref / "dialogue.json"
    if not keep.exists():                                                                     # the synthetic takes stay as timing references
        keep.write_text(js.read_text())
        for l in LINES: (ref / f"{l['id']}.wav").write_bytes((OUT / f"{l['id']}.wav").read_bytes())
    R = json.loads(keep.read_text()); best = {}
    for p in sorted(q for q in INBOX.rglob("*") if q.suffix.lower() in EXT):
        x = load(p); S = phrases(x); T = [transcribe(x[int(a * SR):int(b * SR)]) for a, b in S]; print(f"{p.name}: {len(S)} phrases")
        for i in range(len(S)):
            for k in range(1, 4):                                                             # a line may hold two sentences
                if i + k > len(S) or S[i + k - 1][1] - S[i][0] > 9: break
                tx = " ".join(T[i:i + k]); a, b = S[i][0], S[i + k - 1][1]
                for l in LINES:
                    r = difflib.SequenceMatcher(None, norm(l["it"]), norm(tx)).ratio(); s = r - .25 * max(0, sum(q - p_ for p_, q in S[i:i + k]) + .13 * (k - 1) - room(LINES.index(l)))
                    if r > .72 and s > best.get(l["id"], (0,))[0]: best[l["id"]] = (s, r, p, a, b, tx)
    pick = INBOX / "scelte.json"                                                               # director's choices: {"L06": ["lidia_1.wav", 15.0, 15.4]}
    for k, (n, a, b) in (json.loads(pick.read_text()) if pick.exists() else {}).items(): best[k] = (1, 1, INBOX / n, a, b, "chosen by hand")
    for i, l in enumerate(LINES):
        if l["id"] not in best: print(f"{l['id']} {l['who']:8} --- not found, synthetic voice kept: «{l['it']}»"); continue
        s, r, p, a, b, tx = best[l["id"]]; lim = LIMIT.get(l["id"], room(i)); x = clean(squeeze(tighten(load(p)[int(a * SR):int(b * SR)], lim), lim)); y, _ = sf.read(str(ref / f"{l['id']}.wav"), dtype="float32"); sf.write(str(OUT / f"{l['id']}.wav"), x, SR, subtype="PCM_16")
        D[l["id"]] = dict(take=p.name, dur=len(x) / SR, asr=tx, ratio=r, phonemes=retime(R[l["id"]]["phonemes"], y, x)); print(f"{l['id']} {l['who']:8} {len(x) / SR:4.2f}s/room {room(i):4.2f}  asr={r:4.2f}  «{tx}»  {p.name}")
    js.write_text(json.dumps(D, ensure_ascii=False, indent=1))
if __name__ == "__main__": main()
