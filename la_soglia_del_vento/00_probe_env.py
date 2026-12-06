#!/usr/bin/env python3
"""Fase 0: ispeziona l'ambiente e scrive logs/env_report.json con le scelte di render/TTS."""
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV_PY = ROOT / ".venv" / "bin" / "python"
CFG = json.loads((ROOT / "config" / "production.json").read_text())


def run(cmd, timeout=60):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout + r.stderr).strip()
    except Exception as e:  # noqa: BLE001
        return -1, str(e)


def http_ok(url, timeout=2):
    try:
        urllib.request.urlopen(url, timeout=timeout)
        return True
    except Exception:  # noqa: BLE001
        return False


BENCH = r"""
import bpy, time, sys, json
eng = sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=False)
s = bpy.context.scene
s.render.engine = eng
s.render.resolution_x, s.render.resolution_y = 1920, 816
s.render.filepath = "/tmp/_bench_" + eng + ".png"
if eng == "CYCLES":
    s.cycles.samples = 16; s.cycles.device = "CPU"
else:
    s.eevee.taa_render_samples = 16
t = time.time(); bpy.ops.render.render(write_still=True)
print("BENCH", json.dumps({"engine": eng, "seconds": round(time.time() - t, 2)}))
"""


def bench(engine):
    script = ROOT / "logs" / "_bench.py"
    script.write_text(BENCH)
    env = dict(os.environ, EGL_PLATFORM="surfaceless")
    try:
        r = subprocess.run([str(VENV_PY), str(script), engine], capture_output=True, text=True, timeout=600, env=env)
        out = r.stdout + r.stderr
    except Exception as e:  # noqa: BLE001
        return {"engine": engine, "ok": False, "error": str(e)}
    for line in out.splitlines():
        if line.startswith("BENCH "):
            d = json.loads(line[6:])
            d["ok"] = True
            return d
    return {"engine": engine, "ok": False, "error": out[-400:]}


def main():
    rep = {"timestamp": time.strftime("%Y-%m-%d %H:%M:%S"), "python_system": sys.version.split()[0]}

    code, out = run([str(VENV_PY), "-c", "import bpy;print(bpy.app.version_string)"])
    rep["blender"] = {"mode": "bpy module (pip)", "version": out.splitlines()[-1] if code == 0 else None,
                      "binary": shutil.which("blender")}
    ver = rep["blender"]["version"] or "0"
    major = int(ver.split(".")[0])
    rep["blender"]["eevee_id"] = "BLENDER_EEVEE" if major >= 5 else "BLENDER_EEVEE_NEXT"
    rep["blender"]["grease_pencil"] = "GPv3" if major >= 5 or ver >= "4.3" else "GPv2"

    code, out = run(["ffmpeg", "-hide_banner", "-encoders"])
    code2, out2 = run(["ffmpeg", "-hide_banner", "-filters"])
    rep["ffmpeg"] = {"path": shutil.which("ffmpeg"), "libx264": "libx264" in out, "aac": " aac " in out,
                     "loudnorm": "loudnorm" in out2, "sidechaincompress": "sidechaincompress" in out2}

    rep["gpu"] = {"nvidia_smi": shutil.which("nvidia-smi") is not None,
                  "egl": Path("/usr/lib/x86_64-linux-gnu/libEGL.so.1").exists(), "cpu_count": os.cpu_count()}

    mpfb = ROOT / "assets" / "mpfb2"
    rep["characters"] = {
        "local_assets": [str(p.relative_to(ROOT)) for ext in ("vrm", "glb", "gltf", "fbx")
                         for p in ROOT.glob(f"**/*.{ext}") if ".venv" not in p.parts and "mpfb2" not in p.parts],
        "mpfb2_data": (mpfb / "src/mpfb/data/3dobjs/base.obj").exists(),
        "rigify": True,
    }

    voice = ROOT / "assets" / "voices" / "it-riccardo_fasol-x-low.onnx"
    code, _ = run([str(VENV_PY), "-c", "import piper"])
    rep["tts"] = {"edge_tts_reachable": http_ok("https://speech.platform.bing.com", 4),
                  "piper": code == 0 and voice.exists(), "piper_voice": voice.name if voice.exists() else None,
                  "espeak_ng": shutil.which("espeak-ng") is not None}
    rep["tts"]["chosen"] = ("edge-tts" if rep["tts"]["edge_tts_reachable"] else
                            "piper" if rep["tts"]["piper"] else
                            "espeak-ng" if rep["tts"]["espeak_ng"] else None)

    ai = CFG["ai_optional"]["endpoints"]
    rep["ai_local"] = {k: http_ok(v, CFG["ai_optional"]["probe_timeout_s"]) for k, v in ai.items()}

    rep["benchmark_default_scene_16spp"] = [bench(e) for e in (rep["blender"]["eevee_id"], "CYCLES")]
    eevee = rep["benchmark_default_scene_16spp"][0]
    rep["render_decision"] = {
        "engine": rep["blender"]["eevee_id"] if eevee.get("ok") else "CYCLES",
        "note": "EEVEE via Mesa llvmpipe (EGL surfaceless, CPU): stima definitiva dal benchmark sulla scena reale",
    }

    out = ROOT / "logs" / "env_report.json"
    out.write_text(json.dumps(rep, indent=2, ensure_ascii=False))
    print(json.dumps(rep, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
