"""python render.py file.blend out_dir --frames 1-240 [--pct 100] [--samples 96] [--step 1] [--size LxA]"""
import argparse, os, time
import bpy, addon_utils
ap = argparse.ArgumentParser()
ap.add_argument("blend"); ap.add_argument("out")
ap.add_argument("--frames", default="1-240"); ap.add_argument("--step", type=int, default=1)
ap.add_argument("--pct", type=int, default=100); ap.add_argument("--samples", type=int)
ap.add_argument("--size", help="es. 720x900: sostituisce la risoluzione della scena")
ap.add_argument("--threads", type=int, help="per dividere il lavoro tra piu' processi")
a = ap.parse_args()
addon_utils.enable("cycles", default_set=True)
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a.blend))
s = bpy.context.scene
s.render.resolution_percentage = a.pct
if a.size:
    s.render.resolution_x, s.render.resolution_y = map(int, a.size.split("x"))
if a.samples:
    s.cycles.samples = a.samples
if a.threads:
    s.render.threads_mode, s.render.threads = 'FIXED', a.threads
lo, _, hi = a.frames.partition("-")
for f in range(int(lo), int(hi or lo) + 1, a.step):
    path = os.path.join(os.path.abspath(a.out), f"f_{f:04d}.png")
    if os.path.exists(path):                      # riprende da dove era rimasto
        continue
    t = time.time()
    s.frame_set(f)
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print(f"FRAME {f} {time.time() - t:.1f}s", flush=True)
