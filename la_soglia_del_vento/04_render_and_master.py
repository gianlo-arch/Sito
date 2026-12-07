"""AGENTE 4 — QA visivo, render riprendibile, master FFmpeg.

  .venv/bin/python 04_render_and_master.py --qa [--pct 50]           10 still QA + contact sheet
  .venv/bin/python 04_render_and_master.py --bench                    stima tempi a piena risoluzione
  .venv/bin/python 04_render_and_master.py --render [--twos] [--from N --to M]
  .venv/bin/python 04_render_and_master.py --master                   MP4 finale + REPORT
"""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
CFG = json.loads((ROOT / "config" / "production.json").read_text())
FPS = CFG["format"]["fps"]
F0, F1 = CFG["format"]["frame_start"], CFG["format"]["frame_end"]
FRAMES_DIR = ROOT / CFG["render"]["frames_dir"]
BLEND = ROOT / CFG["paths"]["blend"]


def arg(name, default=None, cast=str):
    if name in sys.argv:
        i = sys.argv.index(name)
        return cast(sys.argv[i + 1])
    return default


def frame_plan(twos):
    """Frame da renderizzare. On twos: un frame ogni due, tranne gli shot sempre on ones."""
    ones = set(CFG["render"]["always_on_ones_shots"])
    out = []
    for s in CFG["shots"]:
        a, b = s["frames"]
        for f in range(a, b + 1):
            if not twos or s["id"] in ones or (f - a) % 2 == 0:
                out.append(f)
    return out


RENDER_SPP = 3
RENDER_SUBDIV = 1


def open_scene(pct=100, samples=None):
    os.environ.setdefault("EGL_PLATFORM", "surfaceless")
    import bpy
    from lib import common as C
    bpy.ops.wm.open_mainfile(filepath=str(BLEND))
    C.enable_addons()
    sc = bpy.context.scene
    sc.render.resolution_percentage = pct
    sc.eevee.taa_render_samples = samples or RENDER_SPP
    # v5: suddivisione dei corpi a 1 livello al render (la china ricalcola su ogni triangolo: ~2x più veloce)
    sub = arg("--subdiv", RENDER_SUBDIV, int)
    if sub is not None and sub >= 0:
        sc.render.use_simplify = True
        sc.render.simplify_subdivision_render = sub
    # ottimizzazione per EEVEE su CPU (llvmpipe): ombre solo da sole e lampadina
    for o in bpy.data.objects:
        if o.type == "LIGHT" and o.data.type in ("POINT", "SPOT", "AREA") and o.name != "luce_lampadina":
            o.data.use_shadow = False
    try:
        sc.eevee.shadow_resolution_scale = 0.5
    except Exception:  # noqa: BLE001
        pass
    return bpy, sc


def render_frames(frames, outdir, pct=100, samples=None, name_fmt="{:04d}.png", log=None):
    bpy, sc = open_scene(pct, samples)
    outdir.mkdir(parents=True, exist_ok=True)
    times = []
    for f in frames:
        p = outdir / name_fmt.format(f)
        if p.exists() and p.stat().st_size > 1000:
            continue
        t = time.time()
        sc.frame_set(f)
        sc.render.filepath = str(p)
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t
        times.append(dt)
        msg = f"frame {f} {dt:.1f}s"
        print(msg, flush=True)
        if log:
            with open(log, "a") as fh:
                fh.write(msg + "\n")
    return times


def contact_sheet(paths, out, cols=2, w=960):
    h = int(w * 816 / 1920)
    inputs, filt = [], []
    for i, p in enumerate(paths):
        inputs += ["-i", str(p)]
        label = Path(p).stem.split("_")[-1]
        filt.append(f"[{i}]scale={w}:{h},drawtext=text='{label}':x=12:y=10:fontsize=26:fontcolor=white:"
                    f"box=1:boxcolor=black@0.5[v{i}]")
    rows = (len(paths) + cols - 1) // cols
    layout = "|".join(f"{(i % cols) * w}_{(i // cols) * h}" for i in range(len(paths)))
    filt.append("".join(f"[v{i}]" for i in range(len(paths))) + f"xstack=inputs={len(paths)}:layout={layout}[o]")
    cmd = ["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(filt), "-map", "[o]", str(out)]
    if subprocess.run(cmd).returncode != 0:  # senza drawtext
        filt = [f"[{i}]scale={w}:{h}[v{i}]" for i in range(len(paths))] + [filt[-1]]
        cmd[cmd.index("-filter_complex") + 1] = ";".join(filt)
        subprocess.run(cmd, check=True)
    return out


def qa(pct):
    stills = [s["frame"] for s in CFG["qa"]["stills"]]
    only = arg("--only", None)
    if only:
        stills = [int(x) for x in only.split(",")]
    qd = ROOT / CFG["paths"]["qa_dir"]
    for f in stills:
        p = qd / f"still_{f:04d}.png"
        if p.exists():
            p.unlink()
        t = time.time()
        subprocess.run([sys.executable, __file__, "--one", str(f), "--pct", str(pct)], capture_output=True)
        print(f"still {f}: {time.time() - t:.0f}s", "OK" if p.exists() else "MANCANTE", flush=True)
    stills = [s["frame"] for s in CFG["qa"]["stills"]]
    sheet = contact_sheet([qd / f"still_{f:04d}.png" for f in stills], qd / "contact_sheet.png")
    print("CONTACT", sheet)


def fill_sequence():
    """Sequenza continua 1..2880: i frame non renderizzati (on twos) ripetono il precedente."""
    seq = ROOT / "render" / "seq"
    if seq.exists():
        shutil.rmtree(seq)
    seq.mkdir(parents=True)
    last = None
    missing = []
    for f in range(F0, F1 + 1):
        src = FRAMES_DIR / f"{f:04d}.png"
        if src.exists() and src.stat().st_size > 1000:  # ignora i segnaposto vuoti
            last = src
        elif last is None:
            missing.append(f)
            continue
        os.symlink(last, seq / f"{f:04d}.png")
    return seq, missing


def ink_pass(seq):
    """Segni d'inchiostro (v5) sopra la sequenza: serve cache/fx_track.json (tools/export_fx_track.py)."""
    track = ROOT / "cache" / "fx_track.json"
    if "ink_fx" not in CFG or not track.exists():
        print("segni d'inchiostro: traccia assente, salto")
        return seq
    sys.path.insert(0, str(ROOT))
    from lib import ink_fx
    out = ROOT / "render" / "seq_fx"
    if out.exists():
        shutil.rmtree(out)
    ink_fx.run(CFG["ink_fx"], track, seq, out, range(F0, F1 + 1))
    return out


def master():
    seq, missing = fill_sequence()
    if missing:
        raise SystemExit(f"frame mancanti all'inizio: {missing[:5]}")
    seq = ink_pass(seq)
    audio = ROOT / CFG["music"]["output"]
    srt = ROOT / CFG["format"]["subtitles"]["file"]
    tp = CFG["format"]["audio"]
    # loudnorm a due passaggi; 0,5 dB di margine sul true peak per l'overshoot dell'encoder AAC
    tpk = tp['true_peak_dbtp'] - 0.5
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(audio), "-af",
                        f"loudnorm=I={tp['target_lufs']}:TP={tpk}:LRA=11:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True)
    js = r.stderr[r.stderr.rfind("{"):r.stderr.rfind("}") + 1]
    m = json.loads(js)
    ln = (f"loudnorm=I={tp['target_lufs']}:TP={tpk}:LRA=11:measured_I={m['input_i']}:"
          f"measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:"
          f"offset={m['target_offset']}:linear=true")
    fo0 = (CFG["format"]["fade_out"][0] - 1) / FPS
    fo_d = (CFG["format"]["fade_out"][1] - CFG["format"]["fade_out"][0] + 1) / FPS
    fi_d = (CFG["format"]["fade_in"][1] - CFG["format"]["fade_in"][0] + 1) / FPS
    cards = ""
    font = "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf"
    for k in CFG.get("story", {}).get("cartelli", []):
        a, b = (k["frames"][0] - 1) / FPS, k["frames"][1] / FPS
        al = f"if(lt(t,{a + 0.7:.3f}),(t-{a:.3f})/0.7,if(gt(t,{b - 0.7:.3f}),({b:.3f}-t)/0.7,1))"
        lines = k["text"].split("\n")
        for i, line in enumerate(lines):
            y = f"h*0.78+{i}*th*1.35-{len(lines) - 1}*th*0.675"
            cards += (f"drawtext=fontfile={font}:text='{line}':fontsize=46:fontcolor=0xf3e6cc:"
                      f"shadowcolor=0x16121c@0.8:shadowx=2:shadowy=2:x=(w-tw)/2:y={y}:"
                      f"enable='between(t,{a:.3f},{b:.3f})':alpha='{al}',")
    vf = (f"noise=alls=3:allf=t,vignette=angle=PI/5:mode=forward,{cards}"
          f"fade=t=in:st=0:d={fi_d:.4f}:color=0x16121c,fade=t=out:st={fo0:.4f}:d={fo_d:.4f}:color=0x16121c,"
          f"format=yuv420p")
    out = (ROOT / CFG["paths"]["final"]).resolve()
    v = CFG["format"]["video"]
    cmd = ["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", str(seq / "%04d.png"),
           "-i", str(audio), "-i", str(srt),
           "-map", "0:v", "-map", "1:a", "-map", "2:s",
           "-vf", vf, "-c:v", v["codec"], "-profile:v", v["profile"], "-crf", str(v["crf"]), "-preset", "slow",
           "-af", f"{ln},aresample={tp['sample_rate']}", "-c:a", tp["codec"], "-b:a", f"{tp['bitrate_kbps']}k",
           "-ac", str(tp["channels"]), "-c:s", "mov_text", "-metadata:s:s:0", "language=ita",
           "-frames:v", str(F1 - F0 + 1), "-t", f"{CFG['format']['duration_s']:.3f}", "-movflags", "+faststart",
           str(out)]
    subprocess.run(cmd, check=True)
    verify(out)
    web_copy(out)


def web_copy(out, total_mb=92):
    """Copia per il repository (limite GitHub 100 MB): H.264 a due passaggi, audio e sottotitoli copiati."""
    dst = ROOT / "La_Soglia_del_Vento_web.mp4"
    dur = CFG["format"]["duration_s"]
    vk = int(total_mb * 8192 / dur - CFG["format"]["audio"]["bitrate_kbps"] - 40)
    base = ["ffmpeg", "-v", "error", "-y", "-i", str(out), "-map", "0", "-c:v", "libx264", "-preset", "slow",
            "-b:v", f"{vk}k", "-pix_fmt", "yuv420p", "-passlogfile", str(ROOT / "cache" / "x264web")]
    subprocess.run(base + ["-pass", "1", "-an", "-sn", "-f", "null", "/dev/null"], check=True)
    subprocess.run(base + ["-pass", "2", "-c:a", "copy", "-c:s", "copy", "-movflags", "+faststart", str(dst)],
                   check=True)
    print("WEB", dst, f"{dst.stat().st_size / 1e6:.1f} MB")


def verify(out):
    pr = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                         "stream=codec_type,codec_name,width,height,r_frame_rate,nb_frames,sample_rate,channels:"
                         "format=duration,size", "-of", "json", str(out)], capture_output=True, text=True)
    info = json.loads(pr.stdout)
    lr = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(out), "-map", "0:a", "-af", "ebur128=peak=true",
                         "-f", "null", "-"], capture_output=True, text=True).stderr
    summ = lr[lr.rfind("Summary:"):]
    (ROOT / "logs" / "ffprobe_final.json").write_text(json.dumps(info, indent=2))
    (ROOT / "logs" / "loudness_final.txt").write_text(summ)
    print(json.dumps(info, indent=2))
    print(summ)


def anim_pass(start, end, step, pct):
    """Render in blocco (un solo job: shader compilati una volta, niente perdita di memoria). Riprendibile."""
    bpy, sc = open_scene(pct)
    FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    sc.frame_start, sc.frame_end, sc.frame_step = start, end, step
    sc.render.filepath = str(FRAMES_DIR / "####")
    sc.render.use_overwrite = False
    sc.render.use_placeholder = True
    t = time.time()
    bpy.ops.render.render(animation=True)
    n = len(range(start, end + 1, step))
    with open(ROOT / "logs" / "render.log", "a") as fh:
        fh.write(f"pass {start}-{end} step {step}: {n} frame in {time.time() - t:.0f}s\n")


def main():
    if "--one" in sys.argv:
        f = arg("--one", None, int)
        render_frames([f], ROOT / CFG["paths"]["qa_dir"], arg("--pct", 50, int), name_fmt="still_{:04d}.png")
        return
    if "--pass" in sys.argv:
        a, b, st = [int(x) for x in arg("--pass").split(",")]
        anim_pass(a, b, st, arg("--pct", 100, int))
        return
    if "--qa" in sys.argv:
        qa(arg("--pct", 50, int))
    if "--bench" in sys.argv:
        fr = [int(x) for x in arg("--frames", "900,1400,2260").split(",")]
        bd = ROOT / "cache" / "bench"
        if bd.exists():
            shutil.rmtree(bd)
        t = render_frames(fr, bd, 100, arg("--samples", None, int))
        avg = sum(t) / len(t)
        n1 = len(frame_plan(False))
        n2 = len(frame_plan(True))
        print(f"BENCH media {avg:.1f}s/frame -> on ones {n1 * avg / 3600:.1f} h, on twos {n2 * avg / 3600:.1f} h")
    if "--render" in sys.argv:
        frames = frame_plan("--twos" in sys.argv)
        a, b = arg("--from", F0, int), arg("--to", F1, int)
        frames = [f for f in frames if a <= f <= b]
        render_frames(frames, FRAMES_DIR, arg("--pct", 100, int), arg("--samples", None, int),
                      log=ROOT / "logs" / "render.log")
        print("RENDER COMPLETATO", len(frames))
    if "--master" in sys.argv:
        master()


if __name__ == "__main__":
    main()
