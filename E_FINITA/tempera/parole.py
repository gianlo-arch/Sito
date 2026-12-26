"""Word times of a recording: python parole.py FILE.wav"""
import sys; sys.path.insert(0, "/home/user/Sito/LE_CONDOGLIANZE"); import numpy as np, sherpa_onnx, re
from scipy.signal import resample_poly
from config import ASR
from voices import load, phrases
def words(x, t0=0.):
    """[(word, start)] for a piece shorter than ~25 s"""
    global _R
    if "_R" not in globals(): _R = sherpa_onnx.OfflineRecognizer.from_transducer(encoder=str(ASR / "encoder.int8.onnx"), decoder=str(ASR / "decoder.int8.onnx"), joiner=str(ASR / "joiner.int8.onnx"), tokens=str(ASR / "tokens.txt"), num_threads=4, model_type="nemo_transducer")
    s = _R.create_stream(); y = resample_poly(np.pad(x, (9600, 9600)), 1, 3).astype(np.float32); s.accept_waveform(16000, y); _R.decode_stream(s); W = []
    for k, t in zip(s.result.tokens, s.result.timestamps):
        if k.startswith((" ", "▁")) or not W: W.append([k.strip(" ▁"), t - .2 + t0])
        else: W[-1][0] += k
    return W
def f0(x, sr=48000):
    y = resample_poly(x, 1, 4); n = 480; F = []
    for i in range(0, len(y) - n, 240):
        w = y[i:i + n] * np.hanning(n); a = np.fft.irfft(np.abs(np.fft.rfft(w, 2048)) ** 2); k = np.argmax(a[30:170]) + 30
        if a[k] > .45 * a[0] and np.sqrt((w ** 2).mean()) > .01: F.append(12000 / k)
    return np.array(F) if F else np.array([0.])
if __name__ == "__main__":
    x = load(sys.argv[1]); g = float(sys.argv[2]) if len(sys.argv) > 2 else .30
    for a, b in phrases(x, g):
        p = x[int(a * 48000):int(b * 48000)]; F = f0(p); print(f"{a:6.2f} {b:6.2f}  f0 {np.median(F):4.0f} ±{F.std():3.0f}  rms {np.sqrt((p**2).mean()):.3f} ", " ".join(w for w, _ in words(p)))
