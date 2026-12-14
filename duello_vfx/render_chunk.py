"""Renderizza un blocco di fotogrammi di duello.blend (un processo Blender per blocco: la memoria della
china GPv3 cresce a ogni fotogramma, così resta limitata). Salta i fotogrammi già fatti; scrive su file
temporaneo e rinomina, così un processo interrotto non lascia PNG a metà.

Uso: python render_chunk.py <blend> <primo> <ultimo> [percentuale] [campioni]
"""
import os
import sys
from pathlib import Path

os.environ.setdefault("EGL_PLATFORM", "surfaceless")
import bpy  # noqa: E402

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "render"
sys.path.insert(0, str(ROOT))
import timeline as TL  # noqa: E402

# lampo bianco e nero finale: solo post
SKIP = set(range(TL.R["S6"][0], TL.R["S6"][1] + 1)) | set(range(TL.R["S9"][0], TL.N_FRAMES + 1))


def main():
    blend, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    pct = int(sys.argv[4]) if len(sys.argv) > 4 else 75
    spp = int(sys.argv[5]) if len(sys.argv) > 5 else 4
    todo = [f for f in range(a, b + 1) if f not in SKIP and not
            ((OUT / f"{f:04d}.png").exists() and (OUT / f"{f:04d}.png").stat().st_size > 0)]
    if not todo:
        return
    bpy.ops.wm.open_mainfile(filepath=blend)
    sc = bpy.context.scene
    sc.render.resolution_percentage = pct
    sc.eevee.taa_render_samples = spp
    OUT.mkdir(exist_ok=True)
    for f in todo:
        sc.frame_set(f)
        tmp = OUT / f"_tmp_{f:04d}.png"
        sc.render.filepath = str(tmp)
        bpy.ops.render.render(write_still=True)
        tmp.rename(OUT / f"{f:04d}.png")
        print("FATTO", f, flush=True)


main()
