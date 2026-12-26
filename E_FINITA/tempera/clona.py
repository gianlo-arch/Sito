"""The two voices, cloned at home from the recorded scene (Chatterbox multilingual, ONNX, MIT licence).
python clona.py I N K file.json   -> takes in voci/prove/<id>_<k>.wav ; file.json = [[who, line, how lively 0..1], ...]"""
import sys, json, time; A_ = sys.argv[1:]; sys.argv = ["x"]
import numpy as np, onnxruntime as ort, soundfile as sf
from pathlib import Path
from scipy.signal import resample_poly
from tokenizers import Tokenizer
D = Path("/opt/film/dl/chatterbox"); V = Path(__file__).resolve().parents[1] / "voci"; START, STOP = 6561, 6562
class Clona:
    def __init__(s, threads=2, lm="language_model_q4"):
        o = ort.SessionOptions(); o.intra_op_num_threads = threads; o.log_severity_level = 3; S = lambda n: ort.InferenceSession(str(D / "onnx" / f"{n}.onnx"), o, providers=["CPUExecutionProvider"])
        s.enc, s.emb, s.lm, s.dec, s.tok, s.ref = S("speech_encoder"), S("embed_tokens"), S(lm), S("conditional_decoder"), Tokenizer.from_file(str(D / "tokenizer.json")), {}
        s.names = [i.name for i in s.lm.get_inputs() if i.name.startswith("past")]; s.dt = np.float16 if "16" in next(i.type for i in s.lm.get_inputs() if i.name.startswith("past")) else np.float32
    def voice(s, name):
        if name not in s.ref: x, sr = sf.read(V / "grezze" / f"campione_{name}.wav"); s.ref[name] = s.enc.run(None, {"audio_values": resample_poly(x, 1, 2).astype(np.float32)[None]})
        return s.ref[name]
    def say(s, name, text, live=.5, seed=0, temp=.75, cfg=.4, most=330):
        r = np.random.default_rng(seed); cond, ptok, xv, feat = s.voice(name); ids = np.array([s.tok.encode(f"[it]{text}").ids], np.int64); pos = np.where(ids >= START, 0, np.arange(ids.shape[1])[None] - 1).astype(np.int64); ex = np.array([live], np.float32); run = lambda i, p: s.emb.run(None, {"input_ids": i, "position_ids": p, "exaggeration": ex})[0]
        e = run(ids, pos); v_ = np.random.default_rng(0).integers(1, 2400, 160); L_ = ids.shape[1]; u = e.copy(); u[0, 1:L_ - 2] = np.mean([run(np.full((1, L_ - 3), k_, np.int64), pos[:, 1:L_ - 2])[0] for k_ in v_[:60]], 0); X = np.concatenate([np.concatenate([cond, e], 1), np.concatenate([cond, u], 1)], 0) if cfg else np.concatenate([cond, e], 1); b = X.shape[0]; past = {n: np.zeros((b, 16, 0, 64), s.dt) for n in s.names}; att = np.ones((b, X.shape[1]), np.int64); G = [START]
        for i in range(most):
            lo, *pr = s.lm.run(None, dict(inputs_embeds=X, attention_mask=att, **past)); l = lo[:, -1].astype(np.float64); l = l[0] + cfg * (l[0] - l[1]) if cfg else l[0]; g = np.unique(G); l[g] = np.where(l[g] < 0, l[g] * 1.2, l[g] / 1.2); p = np.exp((l - l.max()) / temp); p /= p.sum(); p[p < .05 * p.max()] = 0; q = np.argsort(-p); c = np.cumsum(p[q]); p[q[c - p[q] > .95 * c[-1]]] = 0; n = int(r.choice(len(p), p=p / p.sum())); G.append(n)
            if n == STOP: break
            x = run(np.array([[n]], np.int64), np.array([[i + 1]], np.int64)); X = np.repeat(x, b, 0); att = np.concatenate([att, np.ones((b, 1), np.int64)], 1); past = dict(zip(s.names, pr))
        t = np.array([[k for k in G[1:] if k < START]], np.int64); w = s.dec.run(None, {"speech_tokens": np.concatenate([ptok, t], 1), "speaker_embeddings": xv, "speaker_features": feat})[0].squeeze(); return resample_poly(w, 2, 1).astype(np.float32), n == STOP
if __name__ == "__main__":
    from corto import chiave; I, N, K = map(int, A_[:3]); L = json.loads(Path(A_[3]).read_text()); C = Clona(int(A_[4]) if len(A_) > 4 else 1); (V / "prove").mkdir(exist_ok=True)
    for j, (who, it, live) in enumerate(L):
        for k in range(K):
            p = V / "prove" / f"{chiave(who, it)}_{k}.wav"
            if (j * K + k) % N != I or p.exists(): continue
            t = time.time(); x, ok = C.say("nina" if who == "NINA" else "teo", it, live + .12 * (k % 3 - 1), 100 * k + j, .7 + .06 * (k % 3)); sf.write(p, x, 48000); print(p.name, round(len(x) / 48000, 2), "s in", round(time.time() - t, 1), "" if ok else "NON FINITA", flush=True)
