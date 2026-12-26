"""Who is speaking, and what: python chi.py FILE gap [a b ...]"""
import sys; F_ = sys.argv[1:] if __name__ == '__main__' else []; from parole import *; import onnxruntime as ort, soundfile as sf
o = ort.SessionOptions(); o.intra_op_num_threads = 2; o.log_severity_level = 3; E = ort.InferenceSession("/opt/film/dl/chatterbox/onnx/speech_encoder.onnx", o)
def xv(x): y = resample_poly(x, 1, 2).astype(np.float32); y = np.tile(y, max(1, int(np.ceil(48000 / len(y))))); v = E.run(["ref_x_vector" if "ref_x_vector" in [q.name for q in E.get_outputs()] else E.get_outputs()[2].name], {"audio_values": y[None]})[0].ravel(); return v / np.linalg.norm(v)
G = "/home/user/Sito/E_FINITA/voci/grezze/"; N_V, T_V = (xv(load(G + f"campione_{k}.wav")) for k in ("nina", "teo"))
if __name__ == "__main__":
    x = load(F_[0]); L = phrases(x, float(F_[1])) if len(F_) < 4 else [tuple(map(float, F_[i:i + 2])) for i in range(2, len(F_), 2)]
    for a, b in L: p = x[int(a * 48000):int(b * 48000)]; v = xv(p); f = f0(p); print(f"{a:6.2f} {b:6.2f} N {v @ N_V:.2f} T {v @ T_V:.2f} {'N' if v @ N_V > v @ T_V else 'T'} f0 {np.median(f):4.0f}", " ".join(f"{w}@{t:.2f}" for w, t in words(p, a)), flush=True)
