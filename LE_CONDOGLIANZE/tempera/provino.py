"""A director's screen test of ONE shot, at .4 size, never more than four at a time on this machine.
python provino.py stills SHOT OUT.jpg T1 T2 ...     labelled stills (seconds inside the shot)
python provino.py motion SHOT OUT.jpg               12 stills evenly spread, plus the biggest frame-to-frame jumps of the whole shot
python provino.py big SHOT T OUT.jpg                one still, full size
Only regia/SHOT.py is loaded, so nobody else's unfinished file can break yours."""
import os, sys, time, fcntl, tempfile
os.environ.update(NUMBA_NUM_THREADS="1", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1"); c, sid = sys.argv[1:3]; os.environ["REGIA"] = sid
SLOT = os.path.join(os.environ.get("PROVINO_SLOTS", tempfile.gettempdir()), "provino_slot%d")
def wait():
    fs = [open(SLOT % i, "w") for i in range(4)]
    while True:
        for f in fs:
            try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); return f
            except BlockingIOError: pass
        time.sleep(.3)
if __name__ == "__main__":
    lock = wait()
    import cv2, numpy as np, film; cv2.setNumThreads(1); n = film.AT[sid][1]
    def pic(t, z): return (np.clip(film.draw(sid, t, z)[..., ::-1], 0, 1) * 255 + .5).astype(np.uint8)
    def sheet(L, out, cols):
        while len(L) % cols: L.append(np.zeros_like(L[0]))
        cv2.imwrite(out, np.vstack([np.hstack(L[i:i + cols]) for i in range(0, len(L), cols)]), [cv2.IMWRITE_JPEG_QUALITY, 90])
    def label(im, s): im = im.copy(); cv2.putText(im, s, (8, 22), 0, .6, (0, 255, 255), 1, 16); return im
    if c == "big": cv2.imwrite(sys.argv[4], pic(float(sys.argv[3]), 1.), [cv2.IMWRITE_JPEG_QUALITY, 92])
    elif c == "stills":
        L = []
        for t in map(float, sys.argv[4:]): t0 = time.time(); L.append(label(pic(t, .4), f"{sid} {t:.2f}s")); print(f"{t:.2f}s drawn in {time.time() - t0:.1f}s")
        sheet(L, sys.argv[3], 2)
    elif c == "motion":
        I = [cv2.resize(pic(k / 24, .2), (410, 172), interpolation=cv2.INTER_AREA) for k in range(n)]; d = [float(np.abs(a.astype(int) - b).mean()) for a, b in zip(I, I[1:])]
        print(f"{sid}: {n} frames; median change {np.median(d):.2f}; biggest", ", ".join(f"frame {k + 1} ({(k + 1) / 24:.2f}s): {d[k]:.1f}" for k in sorted(range(len(d)), key=lambda k: -d[k])[:5])); sheet([label(I[k], f"{k / 24:.2f}s") for k in np.linspace(0, n - 1, 12).round().astype(int)], sys.argv[3], 4)
