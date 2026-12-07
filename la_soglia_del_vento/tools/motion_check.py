"""Controllo oggettivo della fluidità: scatti (picchi di accelerazione) e piedi che scivolano.

  .venv/bin/python tools/motion_check.py

Valuta solo le armature (mesh nascoste nel depsgraph), frame per frame, e scrive logs/motion_check.json.
Lo scivolamento si misura sul punto del piede davvero a terra (tallone o avampiede, il più basso),
confrontando lo stesso punto fra due frame: la caviglia avanza da sola quando il piede rulla.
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
from mathutils import Vector  # noqa: E402

CFG = json.loads((ROOT / "config" / "production.json").read_text())
FPS = CFG["format"]["fps"]
F_END = CFG["format"]["frame_end"]
FRZ = CFG["story"]["freeze"]
CUTS = {e["f"][0] for e in CFG.get("edit", [])} or {s["frames"][0] for s in CFG["shots"]}
POINTS = {"testa": ("head", 1.0), "mano.L": ("wrist.L", 1.0), "mano.R": ("wrist.R", 1.0),
          "piede.L": ("foot.L", 0.0), "piede.R": ("foot.R", 0.0), "bacino": ("spine05", 0.0)}


def main():
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / "La_Soglia_del_Vento.blend"))
    sc = bpy.context.scene
    rigs = {k: bpy.data.objects[f"{k}_rig"] for k in ("uomo", "donna", "trombettiere")}
    for o in bpy.data.objects:
        if o.type not in ("ARMATURE", "EMPTY"):
            o.hide_viewport = True
    sole = {}
    for k, rig in rigs.items():
        bl = rig.data.bones
        for s in ("L", "R"):
            fb, toe = bl[f"foot.{s}"], bl[f"toe1-1.{s}"].head_local
            inv = fb.matrix_local.inverted()
            sole[(k, s)] = (inv @ Vector((fb.head_local.x, fb.head_local.y + 0.025, 0.0)),
                            inv @ Vector((toe.x, toe.y, 0.0)))
    data = {k: {p: np.zeros((F_END + 1, 3)) for p in POINTS} for k in rigs}
    hb = {(k, s): (np.zeros((F_END + 1, 3)), np.zeros((F_END + 1, 3))) for k in rigs for s in ("L", "R")}
    for f in range(1, F_END + 1):
        sc.frame_set(f)
        for k, rig in rigs.items():
            mw = rig.matrix_world
            for p, (bone, ht) in POINTS.items():
                pb = rig.pose.bones[bone]
                data[k][p][f] = mw @ (pb.head.lerp(pb.tail, ht))
            for s in ("L", "R"):
                fm = mw @ rig.pose.bones[f"foot.{s}"].matrix
                hb[(k, s)][0][f] = fm @ sole[(k, s)][0]
                hb[(k, s)][1][f] = fm @ sole[(k, s)][1]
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
                H, Bl = hb[(k, p[-1])]
                use_h = H[:, 2] <= Bl[:, 2]
                z = np.minimum(H[:, 2], Bl[:, 2])
                zmin = np.array([z[max(1, i - 12):i + 13].min() for i in range(len(z))])
                vs, okc, fl = [], [], []
                for f in range(2, F_END + 1):
                    Q = H if use_h[f] else Bl
                    vs.append(np.linalg.norm(Q[f, :2] - Q[f - 1, :2]) * FPS)
                    okc.append(z[f] < zmin[f] + 0.012 and abs(z[f] - z[f - 1]) * FPS < 0.15 and f not in skip)
                    fl.append(f)
                vs, okc, fl = np.array(vs), np.array(okc), np.array(fl)
                if okc.any():
                    rk[p]["scivolamento_medio_ms"] = round(float(vs[okc].mean()), 3)
                    rk[p]["scivolamento_p95_ms"] = round(float(np.percentile(vs[okc], 95)), 3)
                    worst = np.argsort(np.where(okc, vs, 0))[-4:][::-1]
                    rk[p]["peggiori"] = [(int(fl[i]), round(float(vs[i]), 2)) for i in worst]
        report[k] = rk
    out = ROOT / "logs" / "motion_check.json"
    out.write_text(json.dumps(report, indent=1))
    for k, rk in report.items():
        print(k)
        for p, v in rk.items():
            print(f"  {p:8s} acc p99 {v['acc_p99']:7.1f}  max {v['acc_max']:7.1f}  picchi {v['picchi'][:3]}"
                  + (f"  scivola {v['scivolamento_medio_ms']} m/s (p95 {v['scivolamento_p95_ms']}) "
                     f"peggiori {v['peggiori']}" if 'scivolamento_medio_ms' in v else ""))


if __name__ == "__main__":
    main()
