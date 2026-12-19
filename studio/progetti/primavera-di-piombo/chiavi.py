"""Fase 1 del rifacimento: un fotogramma chiave fotorealistico per ogni inquadratura.

Parte dal primo fotogramma pulito del previs Blender (chiavi/<id>.png, che fissa inquadratura,
scenografia e posizioni) e dai ritratti dei personaggi, e chiede a Qwen-Image-Edit 2509 di
ridipingerlo come fotogramma di film. I risultati vanno in fotogrammi/<id>.png, da approvare
prima di animarli.

Uso:  python chiavi.py [--server http://localhost:7860] [--solo s03,s13] [--rifai]
"""
from __future__ import annotations

import argparse
import json
import urllib.request
from pathlib import Path

from PIL import Image

from produci import SEED, api, upload, wait

HERE = Path(__file__).parent
SB = json.loads((HERE / "shots.json").read_text())
NOMI = {"zeffiro": "Zeffiro", "mercurio": "Mercurio", "sandro": "Sandro", "flora": "Flora"}


def ritratti(server: str) -> dict[str, str]:
    refs_dir = HERE / "riferimenti"
    refs_dir.mkdir(exist_ok=True)
    ids = {}
    for name, desc in SB["refs"].items():
        png = refs_dir / f"{name}.png"
        if not png.exists():
            j = api(server, "/api/generate", dict(
                prompt=f"full-body character reference photo of {desc}, standing, plain warm cream studio "
                       f"background, centered, facing the viewer, {SB['style']}",
                negative=SB["negative"], model="qwen-image", seed=SEED, steps=40,
                guidance=4.0, fast=False, aspect="9:16"))
            j = wait(server, j["id"], f"ritratto {name}")
            urllib.request.urlretrieve(server + j["video_url"], png)
            print(f"\r  ritratto {name} ✓            ")
        ids[name] = upload(server, png)
    return ids


def prompt_chiave(shot: dict) -> str:
    refs = shot["refs"][:2]
    chi = "; ".join(f"the person in image {i + 2} is {NOMI[r]} and must look exactly like that photo"
                    for i, r in enumerate(refs))
    return (
        "Image 1 is a rough 3D layout of a film shot. Re-render it as a real photograph, a frame from a "
        "1970s Italian film: keep exactly the same camera angle, lens, framing, perspective, room layout, "
        "furniture, colours of walls and floor, and the exact position and pose of every figure. "
        "The grey mannequins become real people with natural skin, hair and clothes"
        + (f"; {chi}" if chi else "")
        + ". Do not add people that are not in image 1. "
        + f"Shot: {shot['prompt']}. {SB['style']}"
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--server", default="http://localhost:7860")
    ap.add_argument("--solo", default="")
    ap.add_argument("--rifai", action="store_true", help="rigenera anche i fotogrammi già fatti")
    a = ap.parse_args()
    only = set(filter(None, a.solo.split(",")))

    ref_ids = ritratti(a.server)
    out_dir = HERE / "fotogrammi"
    out_dir.mkdir(exist_ok=True)
    for shot in SB["shots"]:
        if shot["kind"] != "gen" or (only and shot["id"] not in only):
            continue
        out = out_dir / f"{shot['id']}.png"
        if out.exists() and not a.rifai:
            continue
        base = HERE / "chiavi" / f"{shot['id']}.png"
        j = api(a.server, "/api/generate", dict(
            prompt=prompt_chiave(shot), negative=SB["negative"], model="qwen-image-edit",
            image=upload(a.server, base), refs=[ref_ids[r] for r in shot["refs"][:2]],
            seed=SEED + int("".join(c for c in shot["id"] if c.isdigit())),
            steps=40, guidance=4.0, fast=False, aspect="16:9"))
        j = wait(a.server, j["id"], shot["id"])
        urllib.request.urlretrieve(a.server + j["video_url"], out)
        print(f"\r  {shot['id']} ✓            ")

    # anteprime leggere per la pagina di approvazione
    prev = HERE / "fotogrammi_web"
    prev.mkdir(exist_ok=True)
    for png in sorted(out_dir.glob("*.png")):
        Image.open(png).convert("RGB").resize((960, 536)).save(prev / f"{png.stem}.jpg", quality=82)
        b = HERE / "chiavi" / png.name
        if b.exists():
            Image.open(b).convert("RGB").resize((480, 268)).save(prev / f"{png.stem}_previs.jpg", quality=75)
    print("FINE_CHIAVI")


if __name__ == "__main__":
    main()
