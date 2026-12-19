#!/usr/bin/env python3
"""Monta «Primavera di piombo» con la Regia di Vortice (POST /api/montage).

Carica sul server le clip Wan 2.2 (clips/), il montaggio rivisto (per titoli e neri) e l'audio
con le voci, poi chiede a Vortice il film a 1920x822, 24 fps, con la didascalia «Firenze, 1975.».
Uso: python monta.py rivisto.mp4 audio_con_voci.mp4 uscita.mp4 [--server http://localhost:7860]
"""
import argparse, json, shutil, sys, time, urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from produci import api, upload  # noqa: E402

HERE = Path(__file__).parent

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rivisto"); ap.add_argument("audio"); ap.add_argument("uscita")
    ap.add_argument("--server", default="http://localhost:7860")
    ap.add_argument("--piano", default="piano.json")
    a = ap.parse_args()
    piano = json.loads((HERE / a.piano).read_text())
    seg = piano["segmenti"] if isinstance(piano, dict) else piano
    cartelli = piano.get("cartelli") if isinstance(piano, dict) else None
    riv, aud = upload(a.server, a.rivisto), upload(a.server, a.audio)
    segs = []
    for s in seg:
        if s["orig"]:
            segs.append(dict(upload=riv, start=s["start"], dur=s["dur"]))
        else:
            segs.append(dict(upload=upload(a.server, HERE / "clips" / f"{s['id']}.mp4"), dur=s["dur"], interp=True))
    m = api(a.server, "/api/montage", dict(
        segments=segs, audio=aud, width=1920, height=822, fps=24,
        captions=cartelli or [dict(text="Firenze, 1975.", start=9.0, end=13.2, x=108, y=688, size=44)]))
    while m["status"] in ("queued", "running"):
        print(f"\r  montaggio {m['progress'] * 100:5.1f}%", end="", flush=True)
        time.sleep(3)
        m = api(a.server, f"/api/montage/{m['id']}")
    if m["status"] != "done":
        sys.exit(f"errore: {m['error']}")
    with urllib.request.urlopen(a.server + m["video_url"]) as r, open(a.uscita, "wb") as f:
        shutil.copyfileobj(r, f)
    print("\nfilm:", a.uscita)

if __name__ == "__main__":
    main()
