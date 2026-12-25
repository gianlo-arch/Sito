"""LE CONDOGLIANZE - master script. Rebuilds the whole film from source; every stage resumes where it stopped.

    python main.py                 everything
    python main.py photo | dialogue | sound | render | print | join | poster | sheets | blend | qc
    python main.py render S19B S20      only these shots          (LC_JOBS = parallel processes, LC_PCT = exposure size, LC_SPP = samples)
"""
import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from config import *
from timeline import SHOTS
JOBS = int(os.environ.get("LC_JOBS", os.cpu_count() or 4)); PCT = os.environ.get("LC_PCT", "44"); SPP = os.environ.get("LC_SPP", "4"); WIDE = {"S04", "S11", "S12A", "S14", "S19A", "S21B"}                        # tiny figures: exposed larger
def py(*a, env=None): subprocess.run([sys.executable, "-W", "ignore", *map(str, a)], check=True, cwd=ROOT)
def pool(cmds):
    with ThreadPoolExecutor(JOBS) as p: list(p.map(lambda c: py(*c), cmds))
S3D = [s.id for s in SHOTS if s.kind == "3d"]
def photo(*_): py("photoset.py", ".62", "24")
def dialogue(*_): py("dialogue.py")
def sound(*_): pool([("soundtrack.py",), ("sound_design.py",)]); py("mixing.py")
CLOSE = {"S20", "S22", "S02", "S13E", "S10", "S08"}                                                        # eyes, lips, a small print: exposed larger too
MEM = {"S12A": 4.6, "S12B": 4.6, "S14": 4.2, "S11": 3.8}                                                              # gigabytes a set needs; the others take 3.4
def render(*ids):
    """Small render farm: coarse pass over the whole film, then the in-betweens. Interrupt and restart at will: finished frames are never redone."""
    import re, time; from rendering import schedule
    budget = float(os.environ.get("LC_MEM", 12.2)); pas = [int(x[4:]) for x in ids if x.startswith("pass")] or [0, 1]; ids = [x for x in ids if not x.startswith("pass")] or S3D; J = []
    for p in pas:
        for s in ids:
            todo = [f for f in schedule(s, p) if not (FRAMES / s / f"{f:05d}.exr").exists()]
            if todo: J += [(s, c) for c in (todo[i:i + 24] for i in range(0, len(todo), 24))]
    print(sum(len(c) for _, c in J), "drawings,", len(J), "jobs", flush=True); live, tries = [], {}; LOG = FRAMES / "log"; LOG.mkdir(parents=True, exist_ok=True)
    while J or live:
        for x in live[:]:
            if x[0].poll() is None: continue
            live.remove(x); left = [f for f in x[2] if not (FRAMES / x[1] / f"{f:05d}.exr").exists()]; k = (x[1], x[2][0]); tries[k] = tries.get(k, 0) + 1; print(time.strftime("%H:%M:%S"), x[1], f"{len(x[2]) - len(left)}/{len(x[2])}", flush=True)
            if left and tries[k] < 3: J.insert(0, (x[1], left)); tries[(x[1], left[0])] = tries[k]
        used = sum(MEM.get(x[1], 3.4) for x in live)
        for j in J[:6]:
            if len(live) < JOBS and used + MEM.get(j[0], 3.4) <= budget:
                J.remove(j); s, c = j; pct = int(PCT) * 13 // 10 if s in WIDE | CLOSE else int(PCT); f = open(LOG / f"{s}.txt", "a"); live.append((subprocess.Popen([sys.executable, "-W", "ignore", "rendering.py", s, "--frames", ",".join(map(str, c)), "--full", "--pct", str(pct), "--spp", SPP, "--threads", str(max(1, round((os.cpu_count() or 4) * 1.4 / max(1, min(JOBS, budget // 3.4))))) ], cwd=ROOT, stdout=f, stderr=f), s, c)); break
        time.sleep(1.5)
def print_(*ids): pool([("editing.py", "print", s) for s in (ids or [x.id for x in SHOTS])])
def join(*_): py("editing.py", "join")
def web(*_): py("editing.py", "web")
def poster(*_): pool([("poster.py", w) for w in ("bianca", "lidia", "alberto")]); pool([("poster.py", w) for w in ("occhiali", "fotografia", "manifesto")]); py("poster.py", "choose", "manifesto")
def sheets(*_): pool([("character_sheets.py", w) for w in ("bianca", "lidia", "alberto", "vittorio")]); py("character_sheets.py", "assemble")
def blend(*ids): (ROOT / "project").mkdir(exist_ok=True); pool([("rendering.py", s, "--frames", str((BY.start + BY.end) // 4 * 2), "--pct", "10", "--spp", "4", "--out", FRAMES / "blend", "--blend", ROOT / "project" / f"{s}.blend") for s in (ids or ("S19B",)) for BY in [next(x for x in SHOTS if x.id == s)]])
def qc(*_): py("quality_control.py")
STAGES = dict(photo=photo, dialogue=dialogue, sound=sound, render=render, print=print_, join=join, web=web, poster=poster, sheets=sheets, blend=blend, qc=qc)
if __name__ == "__main__":
    a = sys.argv[1:]
    if a: STAGES[a[0]](*a[1:])
    else:
        if not (TEXTURES / "fotografia.png").exists(): photo()
        if not (AUDIO / "dialogue.json").exists(): dialogue()
        for k in ("sound", "render", "print", "join", "web", "poster", "blend", "qc"): print("==", k, flush=True); STAGES[k]()
