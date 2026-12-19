#!/usr/bin/env python3
"""Fotogrammi d'inizio per Wan 2.2: dal montaggio rivisto (1920x822) a in/<id>.png 1280x544.
Toglie la didascalia «Firenze, 1975.» dagli shot che la contengono. Uso: python prepara.py rivisto.mp4"""
import json, subprocess, sys
from pathlib import Path
import cv2, numpy as np

HERE = Path(__file__).parent
src = sys.argv[1]
(HERE / "in").mkdir(exist_ok=True)
for s in json.loads((HERE / "piano.json").read_text()):
    if s["orig"]:
        continue
    p = HERE / "in" / f"{s['id']}.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(s["start"] + 0.03), "-i", src, "-frames:v", "1", str(p)], check=True)
    im = cv2.imread(str(p))
    if 8.0 <= s["start"] <= 16.8:
        m = np.zeros(im.shape[:2], np.uint8); m[560:665, 100:520] = 255
        txt = ((cv2.cvtColor(im, cv2.COLOR_BGR2GRAY) > 150) & (m > 0)).astype(np.uint8) * 255
        im = cv2.inpaint(im, cv2.dilate(txt, np.ones((9, 9), np.uint8)), 7, cv2.INPAINT_TELEA)
    cv2.imwrite(str(p), cv2.resize(im, (1280, 548), interpolation=cv2.INTER_AREA)[2:546])
print("fotogrammi pronti")
