"""Guide readings of the new lines, made on this computer: they hold the timing until the actors record them."""
import sys, json, difflib, soundfile as sf
import dialogue as d
from config import AUDIO, SR
from screenplay import LINES2, LINES3
if __name__ == "__main__":
    js = AUDIO / "dialogue.json"; D = json.loads(js.read_text()); V = {}
    for l in LINES2 + LINES3:
        if l["id"] in D and "--all" not in sys.argv: continue
        if "same" in l: D[l["id"]] = dict(D[l["same"]]); (d.OUT / f"{l['id']}.wav").write_bytes((d.OUT / f"{l['same']}.wav").read_bytes()); continue
        v = V.setdefault(l["who"], None) or V.__setitem__(l["who"], d.load_voice(l["who"])) or V[l["who"]]; C = []
        for k in range(8): x, ph = d.record(v, l, k); tx = d.transcribe(x); C.append((difflib.SequenceMatcher(None, d.norm(l["it"]), d.norm(tx)).ratio(), -k, x, ph, tx))
        r, k, x, ph, tx = max(C, key=lambda c: c[:2]); sf.write(str(d.OUT / f"{l['id']}.wav"), x, SR, subtype="PCM_16"); D[l["id"]] = dict(take="guida", dur=len(x) / SR, asr=tx, ratio=r, phonemes=ph); print(l["id"], round(len(x) / SR, 2), round(r, 2), tx)
    js.write_text(json.dumps(D, ensure_ascii=False, indent=1))
