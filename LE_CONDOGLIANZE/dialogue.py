"""
Dialogue recording stage.

Piper (VITS) neural voices run locally. Every line is recorded in several takes,
re-voiced with the WORLD vocoder (register, vocal-tract length, breath), then
transcribed by an independent Italian recogniser; the most intelligible take
whose length best fits the picture is kept. Phoneme alignments are saved for
facial_animation.py.
"""
import json, sys, difflib, re, unicodedata, warnings
import numpy as np, soundfile as sf
from scipy.signal import resample_poly, butter, sosfilt
from concurrent.futures import ProcessPoolExecutor
from config import AUDIO, VOICES, ASR, SR
from screenplay import LINES
warnings.filterwarnings("ignore")
OUT = AUDIO / "dialogue"; OUT.mkdir(exist_ok=True, parents=True)

# register: f0 factor | range: f0 excursion about the median | tract: formant scale
VOICE = {
 "BIANCA":  dict(model="dii-high",     f0=0.84, rng=0.72, tract=0.955, breath=0.10, base=1.00, noise=0.55),
 "LIDIA":   dict(model="paola-medium", f0=0.98, rng=1.12, tract=0.985, breath=0.22, base=1.16, noise=0.75),
 "ALBERTO": dict(model="miro-high",    f0=0.95, rng=0.70, tract=0.975, breath=0.30, base=1.06, noise=0.50),
 "ANZIANA": dict(model="paola-medium", f0=0.86, rng=0.80, tract=0.930, breath=0.45, base=1.22, noise=0.70),
 "M1":      dict(model="miro-high",    f0=0.80, rng=0.75, tract=0.940, breath=0.20, base=1.05, noise=0.60),
 "CIGLIO":  dict(model="paola-medium", f0=1.08, rng=0.90, tract=1.030, breath=0.25, base=1.02, noise=0.70),
}
import os
TAKES = int(os.environ.get("LC_TAKES", 6))
# light Tuscan colouring for Bianca: intervocalic soft c -> sh ("riscevono")
TUSCAN = [("itʃˈe", "iʃˈe"), ("ɪtʃˈe", "ɪʃˈe"), ("atʃˈe", "aʃˈe"), ("itʃˈɛ", "iʃˈɛ")]

def load_voice(who):
    from piper_tts import voice
    n = VOICE[who]["model"]
    return voice.PiperVoice.load(VOICES / f"x_vits-piper-it_IT-{n}/vits-piper-it_IT-{n}/it_IT-{n}.onnx",
                                 include_alignments=True)

def world(x, sr, f0k=1., rng=1., tract=1., breath=0., shout=False, seed=0):
    import pyworld as pw
    x = x.astype(np.float64)
    f0, t = pw.harvest(x, sr, f0_floor=65, f0_ceil=420)
    f0 = pw.stonemask(x, f0, t, sr)
    sp, ap = pw.cheaptrick(x, f0, t, sr), pw.d4c(x, f0, t, sr)
    v = f0 > 0
    if v.any():
        med = np.median(f0[v]); f0[v] = med * f0k * (f0[v] / med) ** rng
    n = sp.shape[1]; ax = np.arange(n)
    sp = np.array([np.interp(ax / tract, ax, r) for r in sp])
    hz = ax / (n - 1) * sr / 2
    ap = np.clip(ap + breath * (hz / (sr / 2)) ** 0.6 * (1 - ap), 0, 1)
    r = np.random.default_rng(seed)
    if v.any():                                            # natural cycle-to-cycle drift
        w = np.convolve(r.standard_normal(len(f0)), np.hanning(9) / 4, "same")
        f0[v] *= 1 + 0.006 * w[v]
    if shout:                                              # pushed voice: flatter spectral tilt
        sp *= (1 + (hz / 1500) ** 1.4)[None, :] ** 0.9
        w = np.sin(2 * np.pi * 5.6 * t + r.uniform(0, 6)) * np.clip(t / t[-1] * 1.6 - .2, 0, 1)
        f0[v] *= 1 + 0.035 * w[v]
    return pw.synthesize(f0, sp, ap, sr)

def record(v, line, seed):
    from piper_tts.config import SynthesisConfig
    c = VOICE[line["who"]]
    scale = c["base"] * line["pace"] * (1.10 if line.get("shout") else 1)
    chunks, ph, cur = [], [], 0.0
    sents = v.phonemize(line["it"])
    for si, sent in enumerate(sents):
        txt = "".join(sent)
        if line["who"] == "BIANCA":
            for a, b in TUSCAN: txt = txt.replace(a, b)
        sent = list(txt)
        ids = v.phonemes_to_ids(sent)
        a, al = v.phoneme_ids_to_audio(ids, SynthesisConfig(length_scale=scale, noise_scale=c["noise"],
                                       noise_w_scale=0.75), include_alignments=True)
        sr = v.config.sample_rate
        # ids are  ^ _ p _ p _ ... $ ; fold pads into the preceding phoneme
        seq = ["^"] + sent + ["$"]; per = []
        idmap = v.config.phoneme_id_map; k = 0
        for p in seq:
            if p not in idmap: continue
            n = len(idmap[p]) + (0 if p == "$" else 1)
            per.append((p, int(np.sum(al[k:k + n])))); k += n
        t = cur
        for p, n in per:
            ph.append([p, t, t + n / sr]); t += n / sr
        if si < len(sents) - 1:
            gap = 0.16 + 0.12 * ((seed * 7 + si * 3) % 5) / 5
            a = np.concatenate([a, np.zeros(int(gap * sr))])
        chunks.append(a); cur += len(a) / sr
    x = np.concatenate(chunks)
    x = world(x, sr, c["f0"] * (1.33 if line.get("shout") else 1), c["rng"] * (1.25 if line.get("shout") else 1),
              c["tract"], c["breath"], line.get("shout", False), seed)
    x = resample_poly(x, SR // 50, sr // 50) if sr % 50 == 0 else x
    # trim leading/trailing silence, keep phoneme times aligned
    env = np.convolve(np.abs(x), np.ones(480) / 480, "same"); thr = 0.018 * env.max()
    idx = np.where(env > thr)[0]; i0, i1 = max(0, idx[0] - 960), min(len(x), idx[-1] + 2400)
    x = x[i0:i1]; ph = [[p, max(0, a - i0 / SR), max(0, b - i0 / SR)] for p, a, b in ph]
    x = sosfilt(butter(2, 75, "hp", fs=SR, output="sos"), x)
    f = np.ones(len(x)); f[:240] = np.linspace(0, 1, 240); f[-1200:] = np.linspace(1, 0, 1200)
    return (x * f / np.max(np.abs(x)) * 0.7).astype(np.float32), ph

_rec = None
def transcribe(x):
    global _rec
    import sherpa_onnx
    if _rec is None:
        _rec = sherpa_onnx.OfflineRecognizer.from_transducer(
            encoder=str(ASR / "encoder.int8.onnx"), decoder=str(ASR / "decoder.int8.onnx"),
            joiner=str(ASR / "joiner.int8.onnx"), tokens=str(ASR / "tokens.txt"),
            num_threads=4, model_type="nemo_transducer")
    s = _rec.create_stream(); y = resample_poly(np.pad(x, (9600, 9600)), 1, 3).astype(np.float32)
    s.accept_waveform(16000, y); _rec.decode_stream(s); return s.result.text

NUM = {"30.000": "trentamila", "50": "cinquanta", "23": "ventitre", "10.000": "diecimila", "20.000": "ventimila", "15.000": "quindicimila", "15": "quindici", "26": "ventisei"}
def norm(s):
    for a, b in NUM.items(): s = s.replace(a, b)
    s = unicodedata.normalize("NFD", s.lower()); s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", s).strip()

def takes_for(job):
    who, ids = job
    if not ids: return []
    v = load_voice(who); res = []
    for l in [x for x in LINES if x["id"] in ids]:
        for k in range(TAKES * (3 if len(l["it"]) < 18 else 1)):   # short lines need more takes
            x, ph = record(v, l, k)
            sf.write(str(OUT / f"{l['id']}_t{k}.wav"), x, SR, subtype="PCM_16")
            res.append((l["id"], k, len(x) / SR, ph))
    return res

def room(i):
    """Seconds available before the next line or the end of the scene."""
    l = LINES[i]
    nxt = LINES[i + 1]["t"] if i + 1 < len(LINES) else l["t"] + 1.2
    return min(nxt - l["t"] - 0.08, 6)

def main(only=()):
    js = AUDIO / "dialogue.json"
    best = json.loads(js.read_text()) if only and js.exists() else {}
    want = [l for l in LINES if not only or l["id"] in only]; jobs = []
    for who in VOICE:                                   # two workers per voice, 4 cores
        ids = [l["id"] for l in want if l["who"] == who]; jobs += [(who, ids[::2]), (who, ids[1::2])]
    with ProcessPoolExecutor(4) as ex:
        allt = [r for g in ex.map(takes_for, jobs) for r in g]
    report = []
    for i, l in enumerate(LINES):
        if l not in want: continue
        cand = []
        for lid, k, d, ph in allt:
            if lid != l["id"]: continue
            x, _ = sf.read(str(OUT / f"{lid}_t{k}.wav"), dtype="float32")
            tx = transcribe(x); r = difflib.SequenceMatcher(None, norm(l["it"]), norm(tx)).ratio()
            over = max(0, d - room(i))
            cand.append((r - 0.6 * over, r, k, d, tx, ph))
        cand.sort(key=lambda c: -c[0]); _, r, k, d, tx, ph = cand[0]
        best[l["id"]] = dict(take=k, dur=d, asr=tx, ratio=r, phonemes=ph)
        report.append(f"{l['id']} {l['who']:8} take{k} {d:4.2f}s/room {room(i):4.2f}  asr={r:4.2f}  «{tx}»")
        x, _ = sf.read(str(OUT / f"{l['id']}_t{k}.wav")); sf.write(str(OUT / f"{l['id']}.wav"), x, SR, subtype="PCM_16")
    for f in OUT.glob("*_t*.wav"): f.unlink()
    (AUDIO / "dialogue.json").write_text(json.dumps(best, ensure_ascii=False, indent=1))
    print("\n".join(report))

if __name__ == "__main__":
    main(sys.argv[1:])
