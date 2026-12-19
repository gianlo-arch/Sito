#!/usr/bin/env python3
"""Genera le clip Wan 2.2 A14B I2V di «Primavera di piombo» con Vortice Studio.

Ogni segmento di piano.json parte dal suo fotogramma d'inizio (in/<id>.png, 1280x544)
e diventa clips/<id>.mp4. Rilanciabile: salta le clip già fatte.
Uso: python genera.py [--server http://localhost:7860] [--passi 6] [--solo w03a,w08a]
"""
import argparse, json, os, shutil, sys, urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from produci import api, upload, wait  # noqa: E402

HERE = Path(__file__).parent
NEG = ("cartoon, anime, illustration, cgi, 3d render, painting, text, subtitles, watermark, logo, "
       "morphing face, distorted hands, extra fingers, deformed, blurry, low quality, static frame, jump cut")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--server", default="http://localhost:7860")
    ap.add_argument("--passi", type=int, default=6)
    ap.add_argument("--solo", default="")
    ap.add_argument("--piano", default="piano.json")
    ap.add_argument("--seed", type=int, default=int(os.environ.get("SEED", 1975)))
    a = ap.parse_args()
    only = set(filter(None, a.solo.split(",")))
    seg = json.loads((HERE / a.piano).read_text())
    seg = seg["segmenti"] if isinstance(seg, dict) else seg
    out = HERE / "clips"; out.mkdir(exist_ok=True)
    todo = [s for s in seg if not s["orig"] and (not only or s["id"] in only) and not (out / f"{s['id']}.mp4").exists()]
    print(len(todo), "clip da generare", flush=True)
    for n, s in enumerate(todo, 1):
        img = upload(a.server, HERE / "in" / f"{s['id']}.png")
        j = api(a.server, "/api/generate", dict(
            prompt=s["prompt"], negative=NEG, model="wan2.2-i2v-a14b", aspect="2.35:1", image=img,
            num_frames=s["frames"], steps=a.passi, fast=True, seed=a.seed, camera="static", style="none"))
        j = wait(a.server, j["id"], f"[{n}/{len(todo)}] {s['id']}")
        with urllib.request.urlopen(a.server + "/media/" + j["video"]) as r, open(out / f"{s['id']}.mp4", "wb") as f:
            shutil.copyfileobj(r, f)
        print(f"\n  ok {s['id']}", flush=True)

if __name__ == "__main__":
    main()
