#!/usr/bin/env python3
"""Genera "Primavera di piombo" con Vortice Studio e monta le scene in un unico film.

Uso:  python genera.py [--server http://localhost:7860] [--modello wan2.1-t2v-14b] [--seed 1977] [--scene 1,4,9]
Richiede Vortice Studio avviato e ffmpeg installato.
"""
import argparse
import json
import subprocess
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent


def call(url, data=None):
    req = urllib.request.Request(url, method="POST" if data else "GET")
    if data:
        req.add_header("Content-Type", "application/json")
        data = json.dumps(data).encode()
    with urllib.request.urlopen(req, data) as r:
        return json.load(r)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--server", default="http://localhost:7860")
    ap.add_argument("--modello")
    ap.add_argument("--seed", type=int, default=1977, help="seed base: stesso seed = stesso film")
    ap.add_argument("--steps", type=int, default=30)
    ap.add_argument("--scene", help="solo alcune scene, es. 1,4,9")
    args = ap.parse_args()

    sb = json.loads((HERE / "storyboard.json").read_text())
    scene = sb["scene"]
    if args.scene:
        keep = {int(x) for x in args.scene.split(",")}
        scene = [s for s in scene if s["n"] in keep]

    out = HERE / "render"
    out.mkdir(exist_ok=True)
    jobs = []
    for s in scene:
        prompt = s["prompt"].replace("{personaggio}", sb["personaggio"]) + ", " + sb["stile_globale"]
        job = call(f"{args.server}/api/generate", {
            "prompt": prompt,
            "model": args.modello or sb["modello"],
            "camera": s["camera"],
            "style": s["stile"],
            "aspect": sb["formato"],
            "seconds": s["secondi"],
            "steps": args.steps,
            "seed": args.seed + s["n"],
            "negative": sb["negativo"],
        })
        jobs.append((s, job["id"]))
        print(f"[{s['n']:02d}] {s['titolo']} → in coda ({job['id']})")

    files = []
    for s, jid in jobs:
        while True:
            j = call(f"{args.server}/api/jobs/{jid}")
            if j["status"] == "done":
                break
            if j["status"] == "error":
                raise SystemExit(f"Scena {s['n']} fallita: {j['error']}")
            print(f"\r[{s['n']:02d}] {j['status']} {j['progress']*100:5.1f}%", end="", flush=True)
            time.sleep(3)
        dest = out / f"scena_{s['n']:02d}.mp4"
        urllib.request.urlretrieve(args.server + j["video_url"], dest)
        files.append(dest)
        print(f"\r[{s['n']:02d}] {s['titolo']} ✓ {dest.name}        ")

    lista = out / "lista.txt"
    lista.write_text("".join(f"file '{f.name}'\n" for f in files))
    film = HERE / "primavera_di_piombo.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lista),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(film)], check=True)
    print(f"\nFilm montato: {film}")


if __name__ == "__main__":
    main()
