"""Acting, not reading: every line with its own direction. python recita.py make I N K file.json | choose file.json OUTDIR
file.json = [[who, line as in the film, line as it must be said, reference, how lively], ...]"""
import sys, json, time; A0 = sys.argv[1:]; sys.argv = ["x"]
import numpy as np, soundfile as sf
from pathlib import Path
from clona import Clona, V
P = V / "prove2"; SR = 48000
REF = {"nina_viva": [("finale", 18.49, 20.40), ("finale", 32.93, 36.20)], "nina_tenera": [("lavatrice", 53.88, 58.75)], "teo_vivo": [("finale", 3.14, 5.40), ("finale", 25.50, 28.24), ("finale", 30.45, 31.45)], "teo_timido": [("finale", 11.29, 14.66), ("finale", 16.73, 18.38)], "teo_calmo": [("lavatrice", 26.02, 31.45)]}
def refs():
    from parole import load
    for k, L in REF.items(): x = np.concatenate([np.r_[load(V / "grezze" / f"{f}.wav")[int(a * SR):int(b * SR)], np.zeros(6000, np.float32)] for f, a, b in L]); sf.write(V / "grezze" / f"campione_{k}.wav", x * .8 / abs(x).max(), SR, subtype="PCM_16"); print(k, round(len(x) / SR, 1), "s")
def name(j, who, it): from corto import chiave; return f"{j:03d}_{chiave(who, it)}"
if __name__ == "__main__" and A0[0] == "refs": refs()
if __name__ == "__main__" and A0[0] == "make":
    I, N, K = map(int, A0[1:4]); L = json.loads(Path(A0[4]).read_text()); C = Clona(1); P.mkdir(exist_ok=True)
    for k in range(K):
        for j, (who, it, say, ref, live) in enumerate(L):
            p = P / f"{name(j, who, it)}_{k}.wav"
            if (k * len(L) + j) % N != I or p.exists(): continue
            t = time.time(); x, ok = C.say(ref, say, live + (0, .25, -.15, .4)[k % 4], 1000 + 100 * k + j, (.8, .9, .85, 1.)[k % 4], (.35, .3, .5, .4)[k % 4]); sf.write(p, x, SR); print(p.name, round(len(x) / SR, 2), "s in", round(time.time() - t, 1), "" if ok else "NON FINITA", flush=True)
if __name__ == "__main__" and A0[0] == "choose":
    from difflib import SequenceMatcher; from dialogue import norm; from parole import load, words, f0; from chi import xv, N_V, T_V; from voices import phrases
    L = json.loads(Path(A0[1]).read_text()); D = Path(A0[2]); D.mkdir(exist_ok=True, parents=True)
    for j, (who, it, say, ref, live) in enumerate(L):
        B = []
        for p in sorted(P.glob(name(j, who, it) + "_?.wav")):
            x = load(p); q = phrases(x, .5, .04); x = x[int(q[0][0] * SR):int(q[-1][1] * SR)] if q else x; txt = norm(" ".join(w for w, _ in words(x))); m = SequenceMatcher(None, txt.replace(" ", ""), norm(say).replace(" ", "")).ratio(); v = xv(x); sim = float(v @ (N_V if who == "NINA" else T_V)) - .5 * float(v @ (T_V if who == "NINA" else N_V)); f = f0(x); f = f[(f > 70) & (f < 480)]; st = 12 * np.log2(f / np.median(f)) if len(f) > 5 else np.zeros(3); st = st[abs(st) < 13]; rng = float(np.percentile(st, 92) - np.percentile(st, 8)); e = np.sqrt(np.convolve(x ** 2, np.ones(1920) / 1920, "same"))[::480]; dyn = float(np.percentile(20 * np.log10(e + 1e-4), 95) - np.percentile(20 * np.log10(e + 1e-4), 50)); d = len(x) / SR
            B.append((3 * min(m, .95) + sim + .05 * min(rng, 13) + .02 * min(dyn, 12) - .4 * abs(np.log(d / (.35 + .066 * len(say)))), m, sim, rng, d, p, txt, x))
        b = max(B, key=lambda q: q[0]); print(f"{b[1]:.2f} voce {b[2]:.2f} escursione {b[3]:4.1f} {b[4]:.2f}s {b[5].name[:46]:46s} {b[6][:60]}", "<<<" if b[1] < .88 else ""); sf.write(D / f"{j:03d}.wav", b[7] * .13 / (np.percentile(np.sqrt(np.convolve(b[7] ** 2, np.ones(1200) / 1200, "same")), 90) + 1e-6), SR)
