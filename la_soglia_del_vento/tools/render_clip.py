"""Clip di prova on ones (tutti i frame, 24 fps) a risoluzione ridotta, con la sua colonna sonora.

  .venv/bin/python tools/render_clip.py --range 121,360 --pct 50 --out cache/clip_corsa

Scrive i PNG in --out e poi --out.mp4 (H.264 + AAC del tratto corrispondente della colonna sonora).
Riprendibile: i frame già presenti si saltano.
"""
import importlib.util
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location("m04", ROOT / "04_render_and_master.py")
m04 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m04)


def main():
    a, b = [int(x) for x in m04.arg("--range").split(",")]
    pct = m04.arg("--pct", 50, int)
    out = ROOT / m04.arg("--out")
    out.mkdir(parents=True, exist_ok=True)
    bpy, sc = m04.open_scene(pct)
    sc.frame_start, sc.frame_end, sc.frame_step = a, b, 1
    sc.render.filepath = str(out / "####")
    sc.render.use_overwrite = False
    sc.render.use_placeholder = True
    bpy.ops.render.render(animation=True)
    fps = m04.FPS
    audio = ROOT / m04.CFG["music"]["output"]
    src, vf = out, "format=yuv420p"
    if "--fx" in sys.argv:   # segni d'inchiostro e grana/vignetta come nel master
        from lib import ink_fx
        src = Path(str(out) + "_fx")
        ink_fx.run(m04.CFG["ink_fx"], ROOT / "cache" / "fx_track.json", out, src, range(a, b + 1))
        vf = "noise=alls=3:allf=t,vignette=angle=PI/5:mode=forward,format=yuv420p"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-start_number", str(a),
                    "-i", str(src / "%04d.png"), "-ss", f"{(a - 1) / fps:.3f}", "-t", f"{(b - a + 1) / fps:.3f}",
                    "-i", str(audio), "-map", "0:v", "-map", "1:a", "-vf", vf,
                    "-c:v", "libx264", "-crf", "20", "-preset", "medium", "-c:a", "aac", "-b:a", "160k",
                    "-shortest", str(out) + ".mp4"], check=True)
    print("CLIP", str(out) + ".mp4")


if __name__ == "__main__":
    main()
