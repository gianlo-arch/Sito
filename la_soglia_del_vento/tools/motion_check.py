"""Controllo oggettivo della fluidità: scatti (picchi di accelerazione) e piedi che scivolano.

  .venv/bin/python tools/motion_check.py [--step 1]

Valuta solo le armature (mesh nascoste nel depsgraph), frame per frame, e scrive logs/motion_check.json.
"""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("EGL_PLATFORM", "surfaceless")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import bpy  # noqa: E402
import numpy as np  # noqa: E402

CFG = json.loads((ROOT / "config" / "production.json").read_text())
FPS = CFG["format"]["fps"]
F_END = CFG["format"]["frame_end"]
FRZ = CFG["story"]["freeze"]
CUTS = {s["frames"][0] for s in CFG["shots"]}
POINTS = {"testa": ("head", 1.0), "mano.L": ("wrist.L", 1.0), "mano.R": ("wrist.R", 1.0),
          "piede.L": ("foot.L", 0.0), "piede.R": ("foot.R", 0.0), "bacino": ("spine05", 0.0)}


def main():
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / "La_Soglia_del_Vento.blend"))
    sc = bpy.context.scene
    rigs = {k: bpy.data.objects[n] for k, n in (("uomo", "uomo_rig"), ("donna", "donna_rig"),
                                                ("trombettiere", "trombettiere_rig")) if n in bpy.data.objects}
    if len(rigs) < 3:
        rigs = {o.name.split("_")[0]: o for o in bpy.data.objects if o.type == "ARMATURE"}
    for o in bpy.data.objects:
        if o.type not in ("ARMATURE", "EMPTY"):
            o.hide_viewport = True
    data = {k: {p: np.zeros((F_END + 1, 3)) for p in POINTS} for k in rigs}
    for f in range(1, F_END + 1):
        sc.frame_set(f)
        for k, rig in rigs.items():
            mw = rig.matrix_world
            for p, (bone, ht) in POINTS.items():
                pb = rig.pose.bones[bone]
                data[k][p][f] = mw @ (pb.head.lerp(pb.tail, ht))
    report = {}
    skip = set()
    for c in CUTS | {FRZ[0], FRZ[1] + 1, 2041}:
        skip |= {c - 1, c, c + 1, c + 2}
    for k, pts in data.items():
        rk = {}
        for p, arr in pts.items():
            a = arr[1:]
            acc = np.linalg.norm(a[2:] - 2 * a[1:-1] + a[:-2], axis=1) * FPS * FPS
            frames = np.arange(2, F_END)
            ok = np.array([f not in skip for f in frames])
            acc_ok = acc[ok]
            fr_ok = frames[ok]
            top = np.argsort(acc_ok)[-5:][::-1]
            rk[p] = {"acc_p99": round(float(np.percentile(acc_ok, 99)), 1),
                     "acc_max": round(float(acc_ok.max()), 1),
                     "picchi": [(int(fr_ok[i]), round(float(acc_ok[i]), 1)) for i in top]}
            if p.startswith("piede"):
                v = np.linalg.norm(np.diff(a[:, :2], axis=0), axis=1) * FPS
                z = a[:, 2]
                zmin = np.array([z[max(0, i - 12):i + 13].min() for i in range(len(z))])
                vz = np.abs(np.diff(z)) * FPS
                contact = (z[1:] < zmin[1:] + 0.012) & (vz < 0.15)
                cf = np.arange(2, F_END + 1)
                okc = contact & np.array([f not in skip for f in cf])
                rk[p]["scivolamento_medio_ms"] = round(float(v[okc].mean()), 3) if okc.any() else None
                rk[p]["scivolamento_p95_ms"] = round(float(np.percentile(v[okc], 95)), 3) if okc.any() else None
        report[k] = rk
    out = ROOT / "logs" / "motion_check.json"
    out.write_text(json.dumps(report, indent=1))
    for k, rk in report.items():
        print(k)
        for p, v in rk.items():
            print(f"  {p:8s} acc p99 {v['acc_p99']:7.1f}  max {v['acc_max']:7.1f}  picchi {v['picchi'][:3]}"
                  + (f"  scivola {v['scivolamento_medio_ms']} m/s (p95 {v['scivolamento_p95_ms']})"
                     if 'scivolamento_medio_ms' in v else ""))


if __name__ == "__main__":
    main()
