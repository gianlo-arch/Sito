"""Traccia per i segni d'inchiostro (v5): per ogni frame la camera attiva (matrice, lente) e i punti che gli
effetti 2D devono seguire (teste, petto e mano dell'Uomo, campana e asse della tromba).
Scrive cache/fx_track.json; lo legge lib/ink_fx.py, che disegna sopra i frame renderizzati.

    EGL_PLATFORM=surfaceless .venv/bin/python tools/export_fx_track.py
"""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("EGL_PLATFORM", "surfaceless")
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lib import common as C  # noqa: E402

CFG = C.CFG
F0, F1 = CFG["format"]["frame_start"], CFG["format"]["frame_end"]


def main():
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / CFG["paths"]["blend"]))
    sc = bpy.context.scene
    rigs = {k: bpy.data.objects[f"{k}_rig"] if f"{k}_rig" in bpy.data.objects else None
            for k in ("uomo", "donna", "trombettiere")}
    if not all(rigs.values()):
        arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
        rigs = {k: next(o for o in arms if o.name.lower().startswith(k)) for k in rigs}
    horn = bpy.data.objects["tromba_alta"]
    keep = set(rigs.values()) | {horn} | {o for o in bpy.data.objects if o.type == "CAMERA"}
    hidden = [o for o in bpy.data.objects if o.type == "MESH" and o not in keep and not o.hide_viewport]
    for o in hidden:
        o.hide_viewport = True
    out = {"res": CFG["format"]["resolution"], "frames": {}}
    for f in range(F0, F1 + 1):
        sc.frame_set(f)
        cam = sc.camera
        rec = {"cam": cam.name, "M": [list(r) for r in cam.matrix_world], "lens": cam.data.lens,
               "sw": cam.data.sensor_width}
        for k, rig in rigs.items():
            mw = rig.matrix_world
            pb = rig.pose.bones
            eyes = (mw @ pb["eye.L"].head + mw @ pb["eye.R"].head) / 2
            rec[k] = list(eyes)
            rec[k + "_petto"] = list(mw @ pb["spine02"].head)
            rec[k + "_bacino"] = list(mw @ pb["spine05"].head)
        rec["uomo_mano"] = list(rigs["uomo"].matrix_world @ rigs["uomo"].pose.bones["wrist.R"].tail)
        hm = horn.matrix_world
        rec["campana"] = list(hm @ Vector((0.0, 0.0, 0.55)))
        rec["asse"] = list((hm.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized())
        out["frames"][f] = rec
    for o in hidden:
        o.hide_viewport = False
    dst = ROOT / "cache" / "fx_track.json"
    dst.write_text(json.dumps(out))
    print("TRACCIA", dst, len(out["frames"]), "frame")


if __name__ == "__main__":
    main()
