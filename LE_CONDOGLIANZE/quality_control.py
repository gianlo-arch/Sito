"""Objective checks on the finished film. Exits non-zero if anything is out of specification."""
import json, subprocess, sys, re, numpy as np, cv2, soundfile as sf, pyloudnorm
from config import *
import recut3
SHOTS = [__import__("types").SimpleNamespace(id=c["id"], start=c["at"], end=c["at"] + c["n"], kind="black" if c["id"] == "S23" else "live") for c in recut3.CLIPS]          # the film as it is cut
def probe(p): return json.loads(subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-show_format", "-of", "json", str(p)], capture_output=True, text=True, check=True).stdout)
def check(name, ok, got): print(("OK   " if ok else "FAIL ") + f"{name}: {got}"); return bool(ok)
def container(p, codec, w=MASTER_W, h=MASTER_H):
    j = probe(p); v = next(s for s in j["streams"] if s["codec_type"] == "video"); a = next(s for s in j["streams"] if s["codec_type"] == "audio"); R = []
    R += [check(f"{p.name} codec", v["codec_name"] == codec, v["codec_name"]), check("size", (v["width"], v["height"]) == (w, h), f"{v['width']}x{v['height']} = {v['width'] / v['height']:.3f}:1"), check("frame rate", v["r_frame_rate"] == "24/1" and v["avg_frame_rate"] == "24/1", v["avg_frame_rate"]), check("frames", int(v["nb_read_frames"]) == TOTAL_FRAMES, v["nb_read_frames"]), check("duration", abs(float(j["format"]["duration"]) - DURATION) < .03, j["format"]["duration"]), check("colour", v.get("color_space") == "bt709" and v.get("color_transfer") == "bt709" and v.get("color_primaries") == "bt709", (v.get("color_space"), v.get("color_transfer"), v.get("color_primaries"))), check("audio", int(a["sample_rate"]) == SR and a["channels"] == 2, f"{a['codec_name']} {a['sample_rate']} Hz {a['channels']} ch")]; return all(R)
def loudness(p):
    t = AUDIO / "_qc.wav"; subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(p), "-vn", "-ar", str(SR), "-c:a", "pcm_f32le", str(t)], check=True); x, _ = sf.read(t); from mixing import true_peak; l, tp = pyloudnorm.Meter(SR).integrated_loudness(x[:SR * DURATION]), true_peak(x); t.unlink(); return all([check("loudness", abs(l + 16) < .6, f"{l:.2f} LUFS"), check("true peak", tp < -1, f"{tp:.2f} dBTP")])
def picture(p):
    """Every frame decoded once: no unexpected black, no accidental freeze longer than a held drawing, cuts where the cutting list says."""
    w, h = 256, 107; b = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(p), "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout; F = np.frombuffer(b, np.uint8).reshape(-1, h, w).astype(np.float32); m = F.mean((1, 2)); d = np.r_[0, np.abs(np.diff(F, axis=0)).mean((1, 2))]; black = [s for s in SHOTS if s.kind == "black"]; isb = np.zeros(len(F), bool); [isb.__setitem__(slice(s.start, s.end), True) for s in black]
    night = np.zeros(len(F), bool); s2 = next(s for s in SHOTS if s.id == "S02"); night[s2.start:s2.end] = True; wrong = np.where((m < 9) & ~isb & ~night)[0]; cuts = {s.start for s in SHOTS[1:]}; low = [c for c in cuts if d[c] < 3]; frozen = max((len(q) for q in "".join("1" if x < .02 else "0" for x in d[~isb]).split("0")), default=0)
    return all([check("decoded frames", len(F) == TOTAL_FRAMES, len(F)), check("no stray black", len(wrong) == 0, wrong[:10].tolist()), check("all cuts present", not low, low), check("longest identical run", frozen < 6, frozen)])
def subtitles():
    LINES = recut3.lines(); R = []
    for l in ("IT", "EN"): s = (FINAL / f"LE_CONDOGLIANZE_{l}.srt").read_text(); t = [sum(float(x.replace(",", ".")) * k for x, k in zip(q.split(":"), (3600, 60, 1))) for q in re.findall(r"\d\d:\d\d:\d\d,\d\d\d", s)]; R.append(check(f"subtitles {l}", len(t) == 2 * len(LINES) and all(b >= a for a, b in zip(t, t[1:])) and t[-1] < DURATION, f"{len(t) // 2} lines"))
    return all(R)
if __name__ == "__main__":
    ok = [container(FINAL / "LE_CONDOGLIANZE_MASTER.mov", "prores"), container(FINAL / "LE_CONDOGLIANZE.mp4", "h264"), loudness(FINAL / "LE_CONDOGLIANZE.mp4"), picture(FINAL / "LE_CONDOGLIANZE.mp4"), subtitles()] + [check(n, (FINAL / n).exists(), "present") for n in ("LE_CONDOGLIANZE_POSTER.png", "LE_CONDOGLIANZE_SOUNDTRACK.wav")]; print("PASSED" if all(ok) else "NOT PASSED"); sys.exit(0 if all(ok) else 1)
