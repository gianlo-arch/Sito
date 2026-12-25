"""LE CONDOGLIANZE - master script. Rebuilds the whole film from source; every stage resumes where it stopped.

    python main.py                 everything
    python main.py photo | dialogue | sound | render | print | join | poster | sheets | blend | qc
    python main.py render S19B S20      only these shots          (LC_JOBS = parallel processes, LC_PCT = exposure size, LC_SPP = samples)
"""
import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from config import *
from timeline import SHOTS
JOBS = int(os.environ.get("LC_JOBS", os.cpu_count() or 4)); PCT = os.environ.get("LC_PCT", "50"); SPP = os.environ.get("LC_SPP", "8"); WIDE = {"S04", "S11", "S12A", "S14", "S19A", "S21B"}                        # tiny figures: exposed larger
def py(*a, env=None): subprocess.run([sys.executable, "-W", "ignore", *map(str, a)], check=True, cwd=ROOT)
def pool(cmds):
    with ThreadPoolExecutor(JOBS) as p: list(p.map(lambda c: py(*c), cmds))
S3D = [s.id for s in SHOTS if s.kind == "3d"]
def photo(*_): py("photoset.py", ".62", "24")
def dialogue(*_): py("dialogue.py")
def sound(*_): pool([("soundtrack.py",), ("sound_design.py",)]); py("mixing.py")
def render(*ids):
    for s in ids or S3D: pool([("rendering.py", s, "--pct", str(int(PCT) * 3 // 2 if s in WIDE else PCT), "--spp", SPP, "--threads", max(1, (os.cpu_count() or 4) // JOBS), "--part", f"{i}/{JOBS}") for i in range(JOBS)])
def print_(*ids): pool([("editing.py", "print", s) for s in (ids or [x.id for x in SHOTS])])
def join(*_): py("editing.py", "join")
def poster(*_): pool([("poster.py", w) for w in ("bianca", "lidia", "alberto")]); py("poster.py", "compose")
def sheets(*_): pool([("character_sheets.py", w) for w in ("bianca", "lidia", "alberto", "vittorio")]); py("character_sheets.py", "assemble")
def blend(*ids): (ROOT / "project").mkdir(exist_ok=True); pool([("rendering.py", s, "--frames", str((BY.start + BY.end) // 4 * 2), "--pct", "10", "--spp", "4", "--out", FRAMES / "blend", "--blend", ROOT / "project" / f"{s}.blend") for s in (ids or ("S19B",)) for BY in [next(x for x in SHOTS if x.id == s)]])
def qc(*_): py("quality_control.py")
STAGES = dict(photo=photo, dialogue=dialogue, sound=sound, render=render, print=print_, join=join, poster=poster, sheets=sheets, blend=blend, qc=qc)
if __name__ == "__main__":
    a = sys.argv[1:]
    if a: STAGES[a[0]](*a[1:])
    else:
        if not (TEXTURES / "fotografia.png").exists(): photo()
        if not (AUDIO / "dialogue.json").exists(): dialogue()
        for k in ("sound", "render", "print", "join", "poster", "blend", "qc"): print("==", k, flush=True); STAGES[k]()
