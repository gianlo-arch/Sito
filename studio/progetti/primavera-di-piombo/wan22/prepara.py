#!/usr/bin/env python3
"""Fotogrammi d'inizio per Wan 2.2 (1280x544) in in/<id>.png.

Sorgente: un istante del montaggio rivisto (1920x822) — con la didascalia «Firenze, 1975.» cancellata —
oppure uno still Higgsfield (img/NN.png), ritagliato al centro a 2.35:1 (i ritratti in verticale: banda alta).
Uso: python prepara.py rivisto.mp4 [piano.json|nuovo.json] [cartella_stills]"""
import json, subprocess, sys
from pathlib import Path
import cv2, numpy as np

HERE = Path(__file__).parent
src = sys.argv[1]
piano = json.loads((HERE / (sys.argv[2] if len(sys.argv) > 2 else "piano.json")).read_text())
seg = piano["segmenti"] if isinstance(piano, dict) else piano
stills = Path(sys.argv[3]) if len(sys.argv) > 3 else HERE / "img"
(HERE / "in").mkdir(exist_ok=True)
W, H = 1280, 544


def taglia(im):
    h, w = im.shape[:2]
    if w / h >= W / H:  # più largo: ritaglio al centro
        nw = int(h * W / H); x = (w - nw) // 2
        im = im[:, x:x + nw]
    else:  # verticale: banda dal 10% dell'altezza (volto e busto)
        nh = int(w * H / W); y = int(h * 0.10)
        im = im[y:y + nh]
    return cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA)


for s in seg:
    if s["orig"]:
        continue
    p = HERE / "in" / f"{s['id']}.png"
    sorgente = s.get("src", s.get("frame_at", s["start"] + 0.03))
    if isinstance(sorgente, str):
        cv2.imwrite(str(p), taglia(cv2.imread(str(stills / Path(sorgente).name))))
        continue
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(sorgente), "-i", src, "-frames:v", "1", str(p)], check=True)
    im = cv2.imread(str(p))
    if 8.0 <= sorgente <= 16.8:
        m = np.zeros(im.shape[:2], np.uint8); m[650:750, 60:560] = 255
        g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
        txt = (((g.astype(int) - cv2.medianBlur(g, 31).astype(int)) > 25) & (m > 0)).astype(np.uint8) * 255
        im = cv2.inpaint(im, cv2.dilate(txt, np.ones((7, 7), np.uint8)), 9, cv2.INPAINT_TELEA)
    cv2.imwrite(str(p), cv2.resize(im, (1280, 548), interpolation=cv2.INTER_AREA)[2:546])
print("fotogrammi pronti")
