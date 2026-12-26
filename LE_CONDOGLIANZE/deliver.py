"""The finished film (third cut) from the master pieces of recut3.py.
    python deliver.py mov | mp4 | web | music | all
"""
import subprocess, sys, shutil, numpy as np, soundfile as sf
from config import *
import recut3 as r
MOV, MP4, WEB = (FINAL / f"LE_CONDOGLIANZE{x}" for x in ("_MASTER.mov", ".mp4", "_WEB.mp4")); MIX = r.OUT / "mix.wav"; TITLE = "LE CONDOGLIANZE"; TAGS = ["-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709"]
def run(*a): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)
def pieces():
    P = [r.MASTER / f"{c['id']}_{c['src']}_{c['n']}.mov" for c in r.CLIPS]; miss = [p.name for p in P if not p.exists()]; assert not miss, miss; return P
def subs():
    import recut as rc; rc.srt(r.lines())
    for a in ("it", "en"): shutil.copy(r.OUT / f"{a}.srt", FINAL / f"LE_CONDOGLIANZE_{a.upper()}.srt")
    return [x for a in ("IT", "EN") for x in ("-i", FINAL / f"LE_CONDOGLIANZE_{a}.srt")]
def mov():
    l = r.MASTER / "cut.txt"; l.write_text("".join(f"file '{p.resolve()}'\n" for p in pieces())); run("-f", "concat", "-safe", 0, "-i", l, "-i", MIX, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "pcm_s24le", "-ar", SR, "-metadata", f"title={TITLE}", "-metadata:s:a:0", "language=ita", MOV)
def h264(out, *v, audio="320k"):
    run("-i", MOV, *subs(), "-map", "0:v", "-map", "0:a", "-map", 1, "-map", 2, "-c:v", "libx264", *v, "-pix_fmt", "yuv420p", "-profile:v", "high", *TAGS, "-c:a", "aac", "-b:a", audio, "-c:s", "mov_text", "-metadata:s:a:0", "language=ita", "-metadata:s:s:0", "language=ita", "-metadata:s:s:1", "language=eng", "-disposition:s:0", 0, "-metadata", f"title={TITLE}", "-movflags", "+faststart", out)
def mp4(): h264(MP4, "-preset", "medium", "-crf", 15)
def web():
    import tempfile; t = tempfile.mkdtemp(); V = ["-preset", "medium", "-b:v", "5900k", "-maxrate", "14000k", "-bufsize", "24000k", "-passlogfile", f"{t}/x"]
    run("-i", MOV, "-map", "0:v", "-c:v", "libx264", *V, "-pix_fmt", "yuv420p", "-profile:v", "high", "-pass", 1, "-an", "-f", "null", "-"); h264(WEB, *V, "-pass", 2, audio="256k")
def music(): x, sr = sf.read(r.OUT / "score.wav"); sf.write(FINAL / "LE_CONDOGLIANZE_SOUNDTRACK.wav", x * min(1, .87 / np.abs(x).max()), sr, subtype="PCM_24")
if __name__ == "__main__":
    for k in (("mov", "mp4", "web", "music") if sys.argv[1] == "all" else sys.argv[1:]): globals()[k](); print(k, flush=True)
