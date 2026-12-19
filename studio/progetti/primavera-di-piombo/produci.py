#!/usr/bin/env python3
"""Produce «Primavera di piombo» con Vortice Studio (Wan 2.1 VACE 14B, open source).

1. Ritratti di riferimento dei 4 personaggi (un fotogramma ciascuno).
2. Ogni inquadratura: prompt + riferimenti personaggio + (se previsto) profondità dalla scena Blender.
I risultati vanno in clips/<id>.mp4. Rilanciabile: salta ciò che esiste già.

Uso:  python produci.py [--server http://localhost:7860] [--solo s03,s13] [--passi 8]
"""
import argparse
import json
import subprocess
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
SB = json.loads((HERE / "shots.json").read_text())
MODEL = "wan2.1-vace-14b"
SEED = 1975


def api(server, path, data=None):
    req = urllib.request.Request(server + path, method="POST" if data is not None else "GET")
    if data is not None:
        req.add_header("Content-Type", "application/json")
        data = json.dumps(data).encode()
    with urllib.request.urlopen(req, data, timeout=120) as r:
        return json.load(r)


def upload(server, path):
    out = subprocess.run(["curl", "-sf", "-F", f"file=@{path}", server + "/api/upload"],
                         check=True, capture_output=True, text=True).stdout
    return json.loads(out)["image"]


def wait(server, job_id, label):
    while True:
        j = api(server, f"/api/jobs/{job_id}")
        if j["status"] == "done":
            return j
        if j["status"] == "error":
            raise RuntimeError(f"{label}: {j['error']}")
        print(f"\r  {label}: {j['status']} {j['progress'] * 100:5.1f}%", end="", flush=True)
        time.sleep(5)


def control_video(shot_id):
    """Sequenza di profondità Blender -> mp4 di controllo."""
    src = HERE / "previs" / shot_id
    dst = HERE / "controlli" / f"{shot_id}.mp4"
    if not dst.exists():
        dst.parent.mkdir(exist_ok=True)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", "16", "-i", str(src / "d_%04d.png"),
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "12", str(dst)], check=True)
    return dst


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--server", default="http://localhost:7860")
    ap.add_argument("--solo", default="")
    ap.add_argument("--passi", type=int, default=8)
    ap.add_argument("--lento", action="store_true", help="senza LoRA lightx2v: 30 passi, qualità piena, ~4x più lento")
    a = ap.parse_args()
    only = set(filter(None, a.solo.split(",")))
    fast = not a.lento
    steps = a.passi if fast else 30
    guidance = 1.0 if fast else 5.0

    # 1. ritratti di riferimento
    refs_dir = HERE / "riferimenti"
    refs_dir.mkdir(exist_ok=True)
    ref_ids = {}
    for name, desc in SB["refs"].items():
        png = refs_dir / f"{name}.png"
        if not png.exists():
            j = api(a.server, "/api/generate", dict(
                prompt=f"full-body character reference photo of {desc}, standing, plain warm cream studio "
                       f"background, centered, facing the viewer, {SB['style']}",
                negative=SB["negative"], model="qwen-image", seed=SEED, steps=40,
                guidance=4.0, fast=False, aspect="9:16"))
            j = wait(a.server, j["id"], f"ritratto {name}")
            urllib.request.urlretrieve(a.server + j["video_url"], png)
            print(f"\r  ritratto {name} ✓            ")
        ref_ids[name] = upload(a.server, png)

    # 2. inquadrature
    clips = HERE / "clips"
    clips.mkdir(exist_ok=True)
    for shot in SB["shots"]:
        if shot["kind"] != "gen" or (only and shot["id"] not in only):
            continue
        out = clips / f"{shot['id']}.mp4"
        if out.exists():
            continue
        n = max(17, round((shot["t1"] - shot["t0"]) * SB["fps"]) + 1)
        n = min(81, ((n - 1 + 3) // 4) * 4 + 1)
        where = ", seated inside the café" if shot.get("cscale", 0.85) < 0.85 and shot["id"] != "s45" else ""
        req = dict(prompt=f"{shot['prompt']}{where}, {SB['style']}", negative=SB["negative"], model=MODEL,
                   num_frames=n, seed=SEED + int(''.join(c for c in shot["id"] if c.isdigit()) or 0),
                   steps=steps, guidance=guidance, fast=fast, aspect="16:9",
                   refs=[ref_ids[r] for r in shot["refs"]][:4])
        if shot["control"]:
            req["control"] = upload(a.server, control_video(shot["id"]))
            req["conditioning_scale"] = shot.get("cscale", 0.85)
        t = time.time()
        j = api(a.server, "/api/generate", req)
        j = wait(a.server, j["id"], shot["id"])
        urllib.request.urlretrieve(a.server + j["video_url"], out)
        print(f"\r  {shot['id']} ✓ {n} frame in {time.time() - t:.0f}s            ", flush=True)


if __name__ == "__main__":
    main()
