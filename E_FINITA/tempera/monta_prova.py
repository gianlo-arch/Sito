"""The same scene, as it was and as it could be: python monta_prova.py regia.json DIR OUT.mp3"""
import sys; A0 = sys.argv[1:]; sys.argv = ["x"]
import json, numpy as np, soundfile as sf, subprocess
from pathlib import Path
from corto import chiave, VOCI
from scipy.signal import fftconvolve, butter, sosfilt
SR = 48000; L = json.loads(Path(A0[0]).read_text()); r = np.random.default_rng(2)
def scena(F, G):
    t = .3; X = np.zeros((int(120 * SR), 2)); ends = 0
    for (who, *_), f, g in zip(L, F, G): x = sf.read(f)[0]; t = max(.1, t + g); i = int(t * SR); p = (-.25 if who == "TEO" else .25); X[i:i + len(x)] += x[:, None] * [np.cos((p + 1) * np.pi / 4) * 1.41, np.sin((p + 1) * np.pi / 4) * 1.41]; t += len(x) / SR
    X = X[:int((t + 1) * SR)]; ir = r.normal(0, 1, (int(.7 * SR), 2)) * np.exp(-np.arange(int(.7 * SR)) / SR * 9)[:, None]; ir /= np.sqrt((ir ** 2).sum(0)); hp = butter(2, [250, 5000], "band", fs=SR, output="sos"); return X + .12 * np.stack([fftconvolve(sosfilt(hp, X[:, c]), ir[:, c])[:len(X)] for c in (0, 1)], 1)
def bip(f): t = np.arange(int(.35 * SR)) / SR; return np.repeat((np.sin(2 * np.pi * f * t) * np.exp(-t * 9) * .15)[:, None], 2, 1)
old = scena([VOCI / f"{chiave(w, it)}.wav" for w, it, *_ in L], [.35] * len(L)); G = json.loads(Path(A0[3]).read_text()) if len(A0) > 3 else [.22] * len(L); new = scena([Path(A0[1]) / f"{j:03d}.wav" for j in range(len(L))], G); z = np.zeros((int(.7 * SR), 2))
Y = np.concatenate([bip(660), z, old, z, bip(660), np.zeros((int(.15 * SR), 2)), bip(880), z, new]); Y = np.tanh(Y * 1.6) * .8; print("prima", round(len(old) / SR, 1), "dopo", round(len(new) / SR, 1), "la seconda comincia a", round((len(bip(660)) * 3 + len(z) * 3 + len(old)) / SR, 1)); sf.write("/tmp/claude-0/s/996673211796/scratchpad/pv.wav", Y, SR); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "/tmp/claude-0/s/996673211796/scratchpad/pv.wav", "-b:a", "256k", A0[2]], check=True)
