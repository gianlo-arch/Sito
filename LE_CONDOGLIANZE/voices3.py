"""The third cut's own recordings, chosen by hand and laid under the new pictures. The computer's guide readings stay as timing references for the mouths."""
import json, numpy as np, soundfile as sf
from config import AUDIO, SR
from dialogue import OUT, norm, transcribe
from screenplay import LINES3
from voices import INBOX, clean, load, retime, squeeze, tighten
TAKE = dict(M01=("auto", 1.00, 3.38, 1.52), M02=("auto", 5.54, 7.24, 1.62), M03=("muro", 1.88, 2.99, 1.2), M04=("muro", 5.87, 7.46, 1.62), M05=("muro", 9.54, 11.40, 1.80), M06=("fila", 1.14, 2.33, 1.2), M07=("fila", 4.06, 5.18, 1.2),
            M08=("fila", 6.94, 8.16, 1.14), M09=("fila", 10.75, 12.06, 1.35), M10=("finale", 1.04, 4.04, 2.28), M11=("finale", 5.77, 6.58, .9), M12=("finale", 8.23, 10.58, 2.30))
LAUGH = ("muro", 12.22, 15.20)                                                              # he laughs, and then he does not
def laugh(): n, a, b = LAUGH; return load(INBOX / "terzo" / f"{n}.wav")[int(a * SR):int(b * SR)]
RIDE = dict(B06=(1.49, 1.66, 9.))                                                           # the fader follows a word that dies too soon: "bara"
def ride():
    for k, (a, b, db) in RIDE.items():
        o = OUT / "ref" / f"{k}_acted.wav"; w = OUT / f"{k}.wav"
        if not o.exists(): o.write_bytes(w.read_bytes())
        x, sr = sf.read(str(o)); t = np.arange(len(x)) / sr; sf.write(str(w), np.clip(x * 10 ** (np.interp(t, [a - .05, a, b, b + .05], [0, db, db, 0]) / 20), -.98, .98), sr, subtype="PCM_16")
if __name__ == "__main__":
    js = AUDIO / "dialogue.json"; D = json.loads(js.read_text()); ref = OUT / "ref"; keep = ref / "dialogue3.json"
    if not keep.exists():
        keep.write_text(json.dumps({l["id"]: D[l["id"]] for l in LINES3 if l["id"] in TAKE}, ensure_ascii=False)); [(ref / f"{k}.wav").write_bytes((OUT / f"{k}.wav").read_bytes()) for k in TAKE]
    R = json.loads(keep.read_text())
    for l in LINES3:
        if l["id"] not in TAKE: continue
        k = l["id"]; n, a, b, lim = TAKE[k]; x = clean(squeeze(tighten(load(INBOX / "terzo" / f"{n}.wav")[int(a * SR):int(b * SR)], lim), lim, 1.06)); y, _ = sf.read(str(ref / f"{k}.wav"), dtype="float32"); sf.write(str(OUT / f"{k}.wav"), x, SR, subtype="PCM_16")
        tx = transcribe(np.r_[np.zeros(SR // 4, np.float32), x, np.zeros(SR // 4, np.float32)]); D[k] = dict(take=f"terzo/{n}.wav", dur=len(x) / SR, asr=tx, ratio=1., phonemes=retime(R[k]["phonemes"], y, x)); print(k, l["who"], round(len(x) / SR, 2), "limit", lim, "|", l["it"], "|", tx, flush=True)
    js.write_text(json.dumps(D, ensure_ascii=False, indent=1))
    ride()
