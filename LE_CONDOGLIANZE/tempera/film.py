"""python film.py still SHOT T OUT.png [zoom] | sheet OUT.png SHOT:t ... | frames FIRST STEP [SHOTS] | join OUT.mp4"""
import sys, os, subprocess
from pathlib import Path
from attrezzi import *
for m in ("scene1", "scene2"):
    if (Path(__file__).parent / (m + ".py")).exists(): __import__(m)
HERE = Path(__file__).resolve().parent; REEL = HERE.parent / "frames" / "tempera_film"; FPS = 24
for _p in sorted((Path(__file__).resolve().parent / "regia").glob("*.py")):                   # later thoughts of the directors: one file per shot, it replaces the first idea
    if os.environ.get("REGIA", _p.stem) == _p.stem and not os.environ.get("REGIA_OFF"): exec(compile(_p.read_text(), str(_p), "exec"), {"__name__": "regia_" + _p.stem})
CUT = [("S01", 120), ("S02", 114), ("S03", 94), ("S04", 86), ("S05", 71), ("S06", 66), ("S07", 90), ("F8", 36), ("F7", 70), ("N14", 188), ("S09", 129), ("S10", 76), ("N3", 106), ("N2", 36), ("S12B", 63), ("S13E", 24), ("S13B", 21), ("S13C", 26), ("S13D", 27), ("S14", 54), ("N13", 36), ("S15C", 54), ("S16", 67), ("S17", 58), ("F9", 55), ("S19A", 53), ("N4", 162), ("N5", 148), ("N6", 80), ("N7", 108), ("N8", 86), ("N9", 70), ("N10", 82), ("N11", 78), ("N12", 190), ("S23", 56)]
AT = {}; _n = 0
for _s, _k in CUT: AT[_s] = (_n, _k); _n += _k
assert _n == 2880, _n
def draw(sid, t, z=1.):
    T = Tela(z)
    if sid not in SHOTS: return T.im
    fn, flip, vig = SHOTS[sid]; fn(T, t, AT[sid][0] / FPS + t); T.view = (1., 0., 0.); T.x0 = T.y0 = 0; o = varnish(T, vig); return o[:, ::-1] if flip else o
def png(p, im): cv2.imwrite(str(p), (im[..., ::-1] * 255 + .5).astype(np.uint8))
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "still": png(sys.argv[4], draw(sys.argv[2], float(sys.argv[3]), float(sys.argv[5]) if len(sys.argv) > 5 else 1.))
    if c == "frames":                                                              # frames WORKER OF [SHOTS]: several painters at work side by side; what is dry is not repainted
        REEL.mkdir(parents=True, exist_ok=True); cv2.setNumThreads(1); a, b = int(sys.argv[2]), int(sys.argv[3]); only = sys.argv[4].split(",") if len(sys.argv) > 4 else [s for s, _ in CUT]; J = [(s, i) for s, n in CUT if s in only for i in range(0, n, 10) if not all((REEL / f"{AT[s][0] + k:04d}.jpg").exists() for k in range(i, min(i + 10, n)))]      # share out only what is missing
        import attrezzi, mano, pittore; last = None
        for s, i in J[a::b]:
            if s != last: attrezzi._STILL.clear(); mano._MEMO.clear(); pittore._N.clear(); last = s      # leave the old places behind, memory is short
            for k in range(i, min(i + 10, AT[s][1])):
                p = REEL / f"{AT[s][0] + k:04d}.jpg"
                if int(open("/proc/self/statm").read().split()[1]) * 4096 > 1.5e9: print(s, k, {m.__name__ + n: sum(getattr(v, "nbytes", 0) if not isinstance(v, tuple) else sum(getattr(u, "nbytes", 0) for u in v) for v in getattr(m, n).values()) >> 20 for m, n in ((attrezzi, "_STILL"), (mano, "_MEMO"), (pittore, "_N"), (pittore, "_L"))}, flush=True); [getattr(m, n).clear() for m, n in ((attrezzi, "_STILL"), (mano, "_MEMO"), (pittore, "_N"), (pittore, "_L"))]; __import__("gc").collect()
                if not p.exists(): cv2.imwrite(str(p) + ".tmp.jpg", (draw(s, k / FPS)[..., ::-1] * 255 + .5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 97, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, 0x111111]); os.replace(str(p) + ".tmp.jpg", p)
    if c == "join":                                                                # the film's own sound, untouched
        miss = [i for i in range(2880) if not (REEL / f"{i:04d}.jpg").exists()]; assert not miss, (len(miss), miss[:5])
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "24", "-i", str(REEL / "%04d.jpg"), "-i", str(HERE.parent / "audio" / "cut3" / "mix.wav"), "-i", str(HERE.parent / "final" / "LE_CONDOGLIANZE_IT.srt"), "-i", str(HERE.parent / "final" / "LE_CONDOGLIANZE_EN.srt"), "-map", "0:v", "-map", "1:a", "-map", "2", "-map", "3", "-c:s", "mov_text", "-metadata:s:s:0", "language=ita", "-metadata:s:s:1", "language=eng", "-vf", "scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p", "-frames:v", "2880", "-t", "120", "-c:v", "libx264", "-preset", "medium", "-crf", sys.argv[3] if len(sys.argv) > 3 else "18", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", sys.argv[2]], check=True)
    if c == "sheet":
        from concurrent.futures import ProcessPoolExecutor
        q = [a.split(":") for a in sys.argv[3:]]
        with ProcessPoolExecutor(4) as ex: I = list(ex.map(draw, [a for a, b in q], [float(b) for a, b in q], [.45] * len(q)))
        while len(I) % 2: I.append(np.zeros_like(I[0]))
        png(sys.argv[2], np.vstack([np.hstack(I[i:i + 2]) for i in range(0, len(I), 2)]))
