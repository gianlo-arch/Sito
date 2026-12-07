"""Anteprima veloce del film intero: Workbench (colori dei materiali, contorni, niente china 3D) con
la semplificazione delle suddivisioni, poi i segni d'inchiostro, i cartelli e la colonna sonora.
Circa 1,6 s a frame al 50%: serve per giudicare montaggio, recitazione e tempi, non la resa finale.

    EGL_PLATFORM=surfaceless .venv/bin/python tools/preview_workbench.py --pct 50 [--from 1 --to 2880]
"""
import json
import os
import subprocess
import sys
from pathlib import Path

os.environ.setdefault("EGL_PLATFORM", "surfaceless")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
CFG = json.loads((ROOT / "config" / "production.json").read_text(encoding="utf-8"))
FPS = CFG["format"]["fps"]


def arg(name, default, cast=int):
    return cast(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


def render(a, b, pct, out):
    import bpy
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / CFG["paths"]["blend"]))
    sc = bpy.context.scene
    for o in bpy.data.objects:
        if o.type in ("GREASEPENCIL", "GPENCIL"):
            o.hide_render = True
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.render.use_simplify = True
    sc.render.simplify_subdivision_render = 0
    sh = sc.display.shading
    sh.light = "STUDIO"
    sh.color_type = "MATERIAL"
    sh.show_object_outline = True
    sh.show_cavity = True
    sh.show_shadows = True
    sc.render.resolution_percentage = pct
    sc.frame_start, sc.frame_end, sc.frame_step = a, b, 1
    sc.render.filepath = str(out / "####")
    sc.render.image_settings.file_format = "PNG"
    sc.render.use_overwrite = False
    sc.render.use_placeholder = True
    bpy.ops.render.render(animation=True)


def main():
    a, b, pct = arg("--from", 1), arg("--to", CFG["format"]["frame_end"]), arg("--pct", 50)
    raw = ROOT / "cache" / f"anteprima_wb{pct}"
    raw.mkdir(parents=True, exist_ok=True)
    if "--no-render" not in sys.argv:
        render(a, b, pct, raw)
    from lib import ink_fx
    fx = ROOT / "cache" / f"anteprima_wb{pct}_fx"
    ink_fx.run(CFG["ink_fx"], ROOT / "cache" / "fx_track.json", raw, fx, range(a, b + 1))
    font = "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf"
    fs = int(46 * pct / 100)
    cards = ""
    for k in CFG["story"].get("cartelli", []):
        t0, t1 = (k["frames"][0] - a) / FPS, (k["frames"][1] - a + 1) / FPS
        lines = k["text"].split("\n")
        for i, line in enumerate(lines):
            y = f"h*0.78+{i}*th*1.35-{len(lines) - 1}*th*0.675"
            cards += (f"drawtext=fontfile={font}:text='{line}':fontsize={fs}:fontcolor=0xf3e6cc:"
                      f"shadowcolor=0x16121c@0.8:shadowx=2:shadowy=2:x=(w-tw)/2:y={y}:"
                      f"enable='between(t,{t0:.3f},{t1:.3f})',")
    out = ROOT / "cache" / f"anteprima_v5_{a}_{b}.mp4"
    audio = ROOT / CFG["music"]["output"]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-start_number", str(a),
                    "-i", str(fx / "%04d.png"), "-ss", f"{(a - 1) / FPS:.3f}", "-t", f"{(b - a + 1) / FPS:.3f}",
                    "-i", str(audio), "-map", "0:v", "-map", "1:a", "-vf", f"{cards}format=yuv420p",
                    "-c:v", "libx264", "-crf", "22", "-preset", "medium", "-c:a", "aac", "-b:a", "160k",
                    "-shortest", str(out)], check=True)
    print("ANTEPRIMA", out)


if __name__ == "__main__":
    main()
