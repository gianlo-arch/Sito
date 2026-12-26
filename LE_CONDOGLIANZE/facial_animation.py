"""Faces: phoneme-driven visemes, blinks, gaze-coupled lids and written expressions."""
import json, numpy as np, bpy
from config import AUDIO, FPS
from screenplay import LINES, LINES2, LINES3
from body_animation import set_curves, Curve, ease, beat
from surfaces import BONES

B, C, O, R, PR, PU = "mouth-compression", "mouth-corner-puller", "mouth-open", "mouth-retraction", "mouth-protusion", "mouth-pursing"
LL, EV, PL = "mouth-depression", "mouth-eversion", "mouth-part-later"
VIS = {
 "a": {O: .62, LL: .10}, "e": {O: .36, R: .28}, "ɛ": {O: .44, R: .26}, "i": {O: .16, R: .48}, "ɪ": {O: .18, R: .40}, "j": {O: .14, R: .38},
 "o": {O: .38, PU: .42}, "ɔ": {O: .48, PU: .34}, "u": {O: .16, PU: .72}, "ʊ": {O: .18, PU: .62}, "w": {O: .12, PU: .70},
 "m": {O: 0, B: .40}, "b": {O: 0, B: .45}, "p": {O: 0, B: .50}, "f": {O: .06, R: .12, B: .18}, "v": {O: .08, R: .10, B: .12},
 "t": {O: .15, R: .12}, "d": {O: .16, R: .10}, "n": {O: .17, R: .10}, "l": {O: .22, R: .08}, "ɾ": {O: .22, R: .06}, "r": {O: .22, R: .06},
 "s": {O: .08, R: .28}, "z": {O: .08, R: .26}, "ʃ": {O: .12, PR: .50, EV: .15}, "ʒ": {O: .12, PR: .48}, "k": {O: .22}, "ɡ": {O: .22}, "g": {O: .22}, "ɲ": {O: .15, R: .18}, "ʎ": {O: .18, R: .16}, "ŋ": {O: .18},
}
AMP = {"BIANCA": .50, "LIDIA": 1.0, "ALBERTO": .62}
_dlg = None
def dialogue():
    global _dlg
    if _dlg is None: _dlg = json.loads((AUDIO / "dialogue.json").read_text())
    return _dlg

def visemes(who, frames, only=None):
    """{expression: array over frames} from every line `who` speaks in the range (coarticulated)."""
    t = np.asarray(frames) / FPS; out = {}; num = {k: np.zeros(len(t)) for k in (B, C, O, R, PR, PU, LL, EV)}; den = np.full(len(t), 1e-3); lips = np.zeros(len(t))
    for l in LINES + LINES2 + LINES3:
        if l["who"] != who or (only is not None and l["id"] not in only): continue
        d = dialogue()[l["id"]]
        if l["t"] - .4 > t[-1] or l["t"] + d["dur"] + .4 < t[0]: continue
        boost = 1.5 if l.get("shout") else 1.
        for p, a, b in d["phonemes"]:
            a, b = a + l["t"] - .035, b + l["t"] - .035                                  # lips lead the sound slightly
            v = VIS.get(p); c = (a + b) / 2; sg = max(.030, (b - a) * .55)
            if v is None:
                if p in " ,.?!^$": w = np.exp(-((t - c) / max(.05, sg)) ** 2) * .8; den += w
                continue
            w = np.exp(-((t - c) / sg) ** 2)
            for k, x in v.items(): num[k] += w * x * boost
            den += w
            if p in "mbp": lips = np.maximum(lips, np.exp(-((t - c) / max(.028, (b - a) * .45)) ** 4))
    for k in num:
        x = num[k] / np.maximum(den, .35) * AMP.get(who, .8)
        if k == O: x = x * (1 - lips)
        if x.any(): out[k] = x
    return out

def blinks(frames, times, close=.075, hold=.03, open_=.16):
    t = np.asarray(frames) / FPS; y = np.zeros(len(t))
    for k in times: y = np.maximum(y, np.where(t < k, 0, np.where(t < k + close, ease_v((t - k) / close), np.where(t < k + close + hold, 1., 1 - ease_v((t - k - close - hold) / open_)))))
    return y
def ease_v(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)

MIRROR = lambda n: (n.replace("*", "left"), n.replace("*", "right"))
def bake_face(human, rig, frames, expr=None, blink=(), speech=True, lid=.10, lines=None):
    """expr: {name or 'eyebrows-*-down': number | Curve | f(t)} written on top of speech and blinks."""
    key_at = np.asarray(frames, float); fr = np.array([beat(f) for f in frames], float); tot = visemes(human.name, fr, lines) if speech else {}
    def add(n, v): tot[n] = tot.get(n, 0) + v
    for n, c in (expr or {}).items():
        v = np.array([c(f / FPS) for f in fr]) if callable(c) else np.full(len(fr), float(c))
        for m in (MIRROR(n) if "*" in n else (n,)): add(m, v)
    bl = blinks(fr, blink); ey = np.array(getattr(rig, "eyes_log", [(0, 0)] * len(fr)))[:len(fr)]; down = np.clip(ey[:, 1], -20, 30) / 30
    for s_ in ("left", "right"):
        n = f"eye-{s_}-closure"; base = lid + .42 * np.maximum(down, 0) - .25 * np.maximum(-down, 0) + tot.get(n, 0); tot[n] = base + (1.0 - base) * bl
    cu = [(f'key_blocks["{k}"].value', 0, np.clip(v, -1, 2)) for k, v in tot.items()]
    for o in human.ob.values():
        if o.type != "MESH" or not o.data.shape_keys: continue
        kb = o.data.shape_keys.key_blocks; set_curves(o.data.shape_keys, "KEY", human.name + ".face", key_at, [c for c in cu if c[0][12:-8] in kb], "HOLD")
