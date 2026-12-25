"""Cutting room and printer: title card, negative -> painted print, assembly, subtitles, masters.

    python editing.py print S03 S04 ...   develop + paint every frame of these shots into prores rolls (frames/print/)
    python editing.py join                 cut the rolls together, marry the mix, write masters and subtitles
Frames not exposed yet are held from the previous drawing, so the same command makes previews at any stage.
"""
import sys, json, subprocess, numpy as np, cv2, os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from config import *
from timeline import SHOTS, BY_ID
from screenplay import LINES
import compositing as cp, painting

PRINT = FRAMES / "print"; BUTTER, VERM, INK = np.array([242, 214, 132]) / 255., np.array([214, 52, 28]) / 255., np.array([34, 26, 22]) / 255.
ONES = {"S12A": lambda f: True, "S14": lambda f: f / FPS < 73.4}
def beat(sid, f): return f if ONES.get(sid, lambda f: False)(f) else f // 2 * 2

# ------------------------------------------------------------------ title
def _text(img, xy, s, size, col, font="GFSDidotBold.otf", anchor="mm", spacing=0):
    F = ImageFont.truetype(f"/usr/share/fonts/opentype/didot/{font}", size); d = ImageDraw.Draw(img); c = tuple(int(v * 255) for v in col)
    if not spacing: d.text(xy, s, font=F, fill=c, anchor=anchor); return
    w = sum(F.getlength(a) + spacing for a in s) - spacing; x = xy[0] - w / 2
    for a in s: d.text((x, xy[1]), a, font=F, fill=c, anchor="lm"); x += F.getlength(a) + spacing
def cypress(d, x, y, h, col): c = tuple(int(v * 255) for v in col); P = [(x + s * h * .115 * np.sin(np.pi * min(1, (t * .94 + .04)) ** .62) ** .8, y - t * h) for s, T in ((-1, np.linspace(0, 1, 40)), (1, np.linspace(1, 0, 40))) for t in T]; d.polygon(P, fill=c)
def title(f, w=MASTER_W, h=MASTER_H):
    """Four cards on four hits of the riff. No movement: the cut is the animation."""
    k = (f - BY_ID["S06"].start) / FPS; q = 2; W, H = w * q, h * q; im = Image.new("RGB", (W, H), tuple(int(v * 255) for v in BUTTER)); d = ImageDraw.Draw(im)
    if k < .5: _text(im, (W * .50, H * .50), "LE", int(H * 1.18), VERM)
    elif k < 1.0: _text(im, (W * .50, H * .22), "CONDO", int(H * .70), VERM); _text(im, (W * .50, H * .80), "GLIANZE", int(H * .585), VERM)
    elif k < 1.5: d.rectangle([0, 0, W, H], fill=tuple(int(v * 255) for v in VERM)); d.rectangle([0, int(H * .80), W, H], fill=tuple(int(v * 255) for v in BUTTER)); cypress(d, W * .69, H * .80, H * .66, INK); d.rectangle([int(W * .10), int(H * .52), int(W * .50), int(H * .80)], fill=tuple(int(v * 255) for v in BUTTER)); [d.rectangle([int(W * (.13 + .075 * i)), int(H * .60), int(W * (.17 + .075 * i)), int(H * .80)], fill=tuple(int(v * 255) for v in INK)) for i in range(5)]
    else:                                                               # the I of CONDOGLIANZE is the cypress
        _text(im, (W * .5, H * .235), "LE", int(H * .19), VERM, spacing=H * .03); sz = int(H * .244); fn = ImageFont.truetype("/usr/share/fonts/opentype/didot/GFSDidotBold.otf", sz); L, R = "CONDOGL", "ANZE"; gap = H * .138; wl, wr = fn.getlength(L), fn.getlength(R); x0 = (W - wl - gap - wr) / 2
        _text(im, (x0 + wl / 2, H * .50), L, sz, VERM); _text(im, (x0 + wl + gap + wr / 2, H * .50), R, sz, VERM); base = H * .586; cypress(d, x0 + wl + gap / 2, base, H * .34, INK)
        d.line([(W * .072, H * .74), (W * .928, H * .74)], fill=tuple(int(v * 255) for v in VERM), width=int(H * .008))
    return cv2.resize(np.asarray(im, np.float32) / 255., (w, h), interpolation=cv2.INTER_AREA), int(k // .5)
def finish_print(d, f):
    h, w = d.shape[:2]; d = cp.simulate_film_grain(d.astype(np.float32), f, .012); gx, gy = cp.gate_weave(f); return np.clip(cv2.warpAffine(d.astype(np.float32), np.float32([[1.0015, 0, gx * w - .00075 * w], [0, 1.0015, gy * w - .00075 * h]]), (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT), 0, 1)

# ------------------------------------------------------------------ the printer
def negative(sid, f):
    d = FRAMES / sid; b = beat(sid, f)
    while b >= BY_ID[sid].start - 2:
        p = d / f"{b:05d}.exr"
        if p.exists() and p.stat().st_size > 2000: return b, p
        b -= 1
    L = sorted(d.glob("[0-9]*.exr")); return (int(L[0].stem), L[0]) if L else (None, None)
def picture(sid, f, size, cache):
    """One finished frame, display-referred. The painting is kept for as long as the drawing is held; grain and gate move at 24."""
    sh = BY_ID[sid]
    if sh.kind == "black": return finish_print(np.full((size[1], size[0], 3), .018, np.float32) * np.array([1.05, 1., .88], np.float32), f)
    if sh.kind == "title":
        im, card = title(f, *size); key = ("t", card)
        if key not in cache: cache.clear(); cache[key] = painting.paint(im, 60 + card, relief=1.2)
        return finish_print(cache[key], f)
    b, p = negative(sid, f)
    if p is None: return np.full((size[1], size[0], 3), .1, np.float32)
    key = (sid, b)
    if key not in cache:
        from rendering import smoke_for
        meta = json.loads((SCENES / f"{sid}.json").read_text()); ly = cp.read_layers(p, meta["cam"]); cache.clear(); cache[key] = cp.develop(ly["rgb"], b, layers=ly, size=size, seed=meta["seed"], boil=b, finish=False, smoke=smoke_for(meta, b, (size[1], size[0]), sh.start), **meta["look"])
    return finish_print(cache[key], f)
def roll(sid, size=(MASTER_W, MASTER_H), out=PRINT, part=None):
    out = Path(out); out.mkdir(parents=True, exist_ok=True); sh = BY_ID[sid]; p = out / f"{sid}.mov"; cache = {}; w, h = size
    c = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb48le", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "prores_ks", "-profile:v", "3", "-pix_fmt", "yuv422p10le", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-threads", "1", str(p) + ".tmp.mov"], stdin=subprocess.PIPE)
    for f in range(sh.start, sh.end): c.stdin.write((np.clip(picture(sid, f, size, cache), 0, 1) * 65535 + .5).astype("<u2").tobytes())
    c.stdin.close(); assert c.wait() == 0; os.replace(str(p) + ".tmp.mov", p); print(sid, "printed", flush=True)

# ------------------------------------------------------------------ subtitles and masters
TEXT = {"L06": ("Ah.", "Ah.")}
def srt():
    d = json.loads((AUDIO / "dialogue.json").read_text()); T = lambda s: f"{int(s // 3600):02d}:{int(s // 60) % 60:02d}:{int(s) % 60:02d},{int(round((s % 1) * 1000)) % 1000:03d}"; FINAL.mkdir(exist_ok=True)
    for j, lang in enumerate(("it", "en")):
        o = []; n = len(LINES)
        for i, l in enumerate(LINES):
            a = l["t"] - .04; b = max(l["t"] + d[l["id"]]["dur"] + .40, a + 1.5); b = min(b, LINES[i + 1]["t"] - .08 if i + 1 < n else 119.0); s = TEXT.get(l["id"], (l["it"], l["en"]))[j]; o.append(f"{i + 1}\n{T(a)} --> {T(b)}\n{s}\n")
        (FINAL / f"LE_CONDOGLIANZE_{lang.upper()}.srt").write_text("\n".join(o), encoding="utf-8")
def join(rolls=PRINT, mov=FINAL / "LE_CONDOGLIANZE_MASTER.mov", mp4=FINAL / "LE_CONDOGLIANZE.mp4", crf=15):
    lst = Path(rolls) / "cut.txt"; lst.write_text("".join(f"file '{(Path(rolls) / (s.id + '.mov')).resolve()}'\n" for s in SHOTS)); mix = AUDIO / "mix.wav"; run = lambda *a: subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True); srt(); tags = ["-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709"]
    if mov: run("-f", "concat", "-safe", 0, "-i", lst, "-i", mix, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "pcm_s24le", "-ar", SR, "-metadata", f"title={TITLE}", "-metadata:s:a:0", "language=ita", mov)
    if mp4: run("-f", "concat", "-safe", 0, "-i", lst, "-i", mix, "-i", FINAL / "LE_CONDOGLIANZE_IT.srt", "-i", FINAL / "LE_CONDOGLIANZE_EN.srt", "-map", "0:v", "-map", "1:a", "-map", "2", "-map", "3", "-c:v", "libx264", "-preset", "slow", "-crf", crf, "-pix_fmt", "yuv420p", "-profile:v", "high", *tags, "-c:a", "aac", "-b:a", "320k", "-ar", SR, "-c:s", "mov_text", "-metadata:s:s:0", "language=ita", "-metadata:s:s:1", "language=eng", "-metadata:s:a:0", "language=ita", "-disposition:s:0", "0", "-metadata", f"title={TITLE}", "-movflags", "+faststart", mp4)
def web(out=FINAL / "LE_CONDOGLIANZE_WEB.mp4", rate="6200k"):
    """The viewing copy: two passes from the master, small enough to send."""
    import tempfile; t = tempfile.mkdtemp(); V = ["-c:v", "libx264", "-preset", "medium", "-b:v", rate, "-maxrate", "14000k", "-bufsize", "24000k", "-pix_fmt", "yuv420p", "-profile:v", "high", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-passlogfile", f"{t}/x"]; run = lambda *a: subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True); m = FINAL / "LE_CONDOGLIANZE_MASTER.mov"
    run("-i", m, "-map", "0:v", *V, "-pass", 1, "-an", "-f", "null", "-"); run("-i", m, "-i", FINAL / "LE_CONDOGLIANZE_IT.srt", "-i", FINAL / "LE_CONDOGLIANZE_EN.srt", "-map", "0:v", "-map", "0:a", "-map", 1, "-map", 2, *V, "-pass", 2, "-c:a", "aac", "-b:a", "256k", "-c:s", "mov_text", "-metadata:s:a:0", "language=ita", "-metadata:s:s:0", "language=ita", "-metadata:s:s:1", "language=eng", "-disposition:s:0", 0, "-metadata", f"title={TITLE}", "-movflags", "+faststart", out)
def reel(first, last, out, tail=0., crf=21):
    """A stretch of the film, picture and mix, from the first frame of one shot to the last frame of another; `tail` seconds of black let a line finish."""
    L = list(SHOTS); i, j = (next(k for k, s in enumerate(L) if s.id == x) for x in (first, last)); a, b = L[i].start / FPS, L[j].end / FPS + float(tail); lst = PRINT / "reel.txt"; lst.write_text("".join(f"file '{(PRINT / (s.id + '.mov')).resolve()}'\n" for s in L[i:j + 1]))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-ss", f"{a}", "-t", f"{b - a}", "-i", str(AUDIO / "mix.wav"), "-map", "0:v", "-map", "1:a", "-vf", f"tpad=stop_mode=add:stop_duration={float(tail)}:color=black", "-af", f"afade=t=out:st={b - a - .08}:d=0.08", "-c:v", "libx264", "-preset", "fast", "-tune", "grain", "-crf", str(crf), "-pix_fmt", "yuv420p", "-profile:v", "high", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", str(out)], check=True)
if __name__ == "__main__":
    if sys.argv[1] == "print": [roll(s) for s in (sys.argv[2:] or [x.id for x in SHOTS])]
    elif sys.argv[1] == "join": join()
    elif sys.argv[1] == "srt": srt()
    elif sys.argv[1] == "web": web()
    elif sys.argv[1] == "reel": reel(*sys.argv[2:6])
