"""The second cut: the same funeral, told as a trap, with an ending.

    python recut.py sound      foley, air, score and mix for the new order of the scenes (audio/cut2)
    python recut.py picture    picture reel (printed rolls and, where a scene is new, its own drawings)
    python recut.py join OUT   picture + mix + Italian and English subtitles
    python recut.py list       the edit decision list

A clip is (scene, in, out) in the scene's own time: nothing that was filmed for the first cut is touched.
"""
import sys, json, subprocess, os, numpy as np, soundfile as sf
from concurrent.futures import ProcessPoolExecutor
from config import *
from timeline import BY_ID
import screenplay

OUT = AUDIO / "cut2"; REEL = FRAMES / "cut2"
CUT = [("S01", 0, 6), ("S02", 6, 11), ("S03", 11, 15.25), ("S04", 16.5, 20.75), ("S05", 22, 25), ("S06", 25, 27),
       ("S07", 28, 32.25), ("E8", 32.25, 34.875), ("E7", 34.875, 37.75), ("S09", 37.5, 40), ("S11", 49.75, 54.5), ("S09", 40.5, 45.85), ("S10", 46, 49.25), ("S11", 54.75, 56.25),
       ("S12A", 56.25, 59.5), ("S12B", 59.5, 62.5), ("S13E", 69.5, 70.5), ("E5", 160.25, 161.125), ("S13B", 65.125, 66), ("E6", 162.25, 163.125), ("S13C", 66.25, 67.375), ("S13D", 68.125, 69.25), ("S14", 71.25, 75.125),
       ("S15C", 80.75, 83.5), ("S16", 84.875, 88.25), ("E4", 85.5, 86.75), ("S17", 89.5, 92.5), ("E9", 94.5, 97.875), ("S19A", 99.625, 102.1), ("S19B", 102.1, 106.375), ("S20", 107, 112.5), ("S21A", 112.875, 114.75), ("S21B", 115.25, 117), ("S22", 117, 119),
       ("E1", 131.125, 135.25), ("E2", 140.375, 147.25), ("E3", 150.875, 158.125), ("S23", 0, 0)]
F = lambda t: int(round(t * FPS)); CLIPS = []; _n = 0
for sid, a, b in CUT:
    k = F(b) - F(a) if sid != "S23" else TOTAL_FRAMES - _n; CLIPS.append(dict(id=sid, src=F(a), n=k, at=_n)); _n += k
assert _n == TOTAL_FRAMES and CLIPS[-1]["n"] > 24, (_n, CLIPS[-1]); BLACK = CLIPS[-1]["at"] / FPS
clip = lambda sid, i=0: [c for c in CLIPS if c["id"] == sid][i]
def rec(sid, t, i=0): c = clip(sid, i); return (c["at"] - c["src"]) / FPS + t                                        # scene time -> time in the film

# --- words: where each line falls in the film. Lines whose lips are in the picture keep their scene time; the others go where the story wants them.
_L = {l["id"]: l for l in screenplay.LINES + screenplay.LINES2}
SYNC = dict(B01="S02", L01="S02", B02="S03", L02="S03", B04="S05", B05="S07", L04="S07", N01="E8", N02="E7", N03="E7", L05=("S09", 1), B08=("S09", 1), L06=("S09", 1), L07=("S09", 1), B09="S10", L08="S12A", L09="S12A", L10="S12B", B10="S19A", A01="S19B", B11="S19B", B12="S20", L11="S22", N04="E1", N05="E2", N06="E2", N07="E2", N08="E3")
FREE = dict(B03=rec("S04", 16.95), L03=rec("S04", 18.95), B06=rec("S09", 37.62), B07=rec("S11", 50.86))
def lines():
    o = []
    for k, l in _L.items():
        if k in FREE: t = FREE[k]
        elif k in SYNC: s = SYNC[k]; t = rec(*((s, l["t"]) if isinstance(s, str) else (s[0], l["t"], s[1])))
        else: continue
        o.append(dict(l, t=round(t, 3)))
    assert len(o) == len(_L), set(_L) - {x["id"] for x in o}; return sorted(o, key=lambda l: l["t"])

# --- noises: every event of the first cut follows its scene; the new scenes bring their own
def events():
    import sound_design as sd; E = []; e = lambda t, x, db, pan=0., space="car", wet=1.: E.append((t, x, db, pan, space, wet)); LEAD = {"S12A": .3, "S16": 0.}
    for t, *x in sd.events():
        if 32.25 <= t < 37.5 and t > 33: continue                                                                     # the photograph has its own hands now
        for i, c in enumerate(CLIPS):
            a = c["src"] / FPS; sh = BY_ID[c["id"]]
            if c["id"] in ("E4", "S23") or not (a - LEAD.get(c["id"], .06) <= t < a + c["n"] / FPS): continue
            if c["id"][0] == "E" and not (c["id"] in ("E7", "E8", "E9")): continue
            E.append((c["at"] / FPS + t - a, *x)); break
    ck, cl, le, pa, br = sd.click, sd.cloth, sd.leather, sd.paper, sd.breath_
    r = lambda s, t: rec(s, t); e(r("S07", 28.0), sd.clasp(True), -10, 0, "bag"); e(r("E8", 34.6), pa(.35, .7, 12), -25); e(r("E7", 35.4), le(.45, 480), -24, .1); e(r("E7", 35.80), sd.thud(420, .06, 1.2), -21, .02); e(r("E7", 36.58), sd.thud(440, .06, 1.2), -20, .02)
    for s in ("E5", "E6"): e(clip(s)["at"] / FPS + .08, cl(.6, 2600 if s == "E5" else 3600), -24, 0, "ground")
    e(clip("E4")["at"] / FPS + .28, sd.filt(sd.ns(.5) * sd.env(.5, .08, .3), "band", [900, 4200]) * .5, -22, 0, "wall"); e(clip("E4")["at"] / FPS + .62, ck(2600, .003, 1900, .05), -17, .02, "wall")                                   # the ring touches the stone
    e(r("E1", 131.3), cl(.6, 1900), -27, 0, "ground"); e(r("E1", 134.25), cl(.5, 2400), -28, 0, "ground"); e(r("E1", 134.05), br(.4, False, 1.15), -27, 0, "ground")
    e(r("E2", 140.45), sd.thud(120, .30, 1.), -17, -.2); e(r("E2", 140.5), le(.6, 260), -26, -.3); e(r("E2", 142.95), br(.7, False, .95), -31, .15); e(r("E2", 144.7), br(.8, True, .95), -26, .15); e(r("E2", 146.4), le(.4, 240), -32, -.3)
    e(r("E3", 152.3), br(.5, True, 1.), -27, .05); e(r("E3", 153.6), br(.35, True, 1.05), -29, .05); e(r("E3", 154.9), br(.9, False, .95), -25, .05)
    return E
AIR = {"S01": (0, 6), "E8": (32.25, 37.75), "E7": (32.25, 37.75), "E9": (94, 99), "E4": (84, 89), "E5": (63, 71), "E6": (63, 71), "E1": (117, 119)}
def scene_air():
    import sound_design as sd; old = list(sd.SCENE); o = []
    for c in CLIPS:
        a, b = c["at"] / FPS, (c["at"] + c["n"]) / FPS; t = AIR.get(c["id"], (c["src"] / FPS + .01,))[0] + .01; lv = (-90, -90, -90) if c["id"] == "S23" else (-43, -50, -46) if c["id"] == "E2" else (-52, -70, -58) if c["id"] == "E3" else next(s[2:] for s in old if s[0] <= t < s[1])
        o.append((a, b, *lv))
    return o

# --- score. One theme for the plan, the same theme with a walking coffin on top, silence for the truth, and the title riff again on the last black
def score():
    import soundtrack as st; D2, F2, G2, Gs2, A2, Cs2, C2, B1, Bb1, A1 = 38, 41, 43, 44, 45, 37, 36, 35, 34, 33; K, SN, HH, RIM, SH, TM, TL, CR, BL, BO = st.K, st.SN, st.HH, st.RIM, st.SH, st.TM, st.TL, st.CR, st.BL, st.BO
    P = {k: [] for k in ("bass", "harp", "kit", "organ", "vibes", "trumpet", "voice", "fuzz")}; rng = np.random.default_rng(1974); add = lambda p, t, d, n, v: P[p].append((max(0, t + rng.normal(0, .0035)), d, n, int(np.clip(v + rng.integers(-5, 6), 1, 127))))
    def riff(t0, b=.5):
        for u, d, n in ((0, .30, D2), (.75, .12, D2), (1, .22, F2), (1.5, .20, G2), (2, .20, Gs2), (2.5, .20, A2), (3, .85, D2)): add("bass", t0 + u * b, d * b * 2, n, 108); add("fuzz", t0 + u * b, d * 1.8 * b, n + 12, 92)
        for u, n in ((0, 74), (.25, 77), (.5, 81), (.75, 74), (1, 77), (1.25, 76), (1.5, 79), (1.75, 76), (2, 80), (2.25, 79), (2.5, 81), (2.75, 85)): add("harp", t0 + u * b, .16, n, 96); add("harp", t0 + u * b, .16, n - 12, 82)
        for n in (62, 65, 69, 74, 77, 81): add("harp", t0 + 3 * b, .5, n, 104)
        for n in (57, 62, 65, 76): add("organ", t0 + 3 * b, .42, n, 84)
        add("trumpet", t0 + 2.75 * b, .13, 80, 84); add("trumpet", t0 + 3 * b, .5, 81, 104); add("vibes", t0 + 3 * b, .8, 88, 84)
        for u, n, v in ((0, K, 112), (.75, K, 92), (1, SN, 108), (2, K, 108), (2.25, SN, 56), (2.5, SN, 92), (2.625, TM, 90), (2.75, TL, 98), (3, K, 116), (3, SN, 112), (3, CR, 78)): add("kit", t0 + u * b, .1, n, v)
        for u in np.arange(0, 3, .5): add("kit", t0 + u * b, .08, HH, 76 if u % 1 else 60)
    T0, A0, M0, M1, HOLD, RUN, STOP = clip("S06")["at"] / FPS, clip("S07")["at"] / FPS, clip("S11")["at"] / FPS, clip("S09", 1)["at"] / FPS, rec("S09", 43.7, 1), clip("S11", 1)["at"] / FPS, rec("S12A", 56.55); riff(T0)
    q = .625; bar = 4 * q; low = [D2, Cs2, C2, B1, Bb1, A1]; nb = int(np.ceil((M0 - A0) / bar - .2)); q = (M0 - A0) / nb / 4; bar = 4 * q                    # the bars are stretched a hair so that the coffin enters on a downbeat
    cell = [(0, 69), (.5, 74), (1, 77), (1.5, 76), (2.5, 73)]; turn = [(0, 70), (.5, 74), (1, 79), (1.5, 77), (2.5, 76)]
    for i in range(nb):
        t = A0 + bar * i; n = low[i % 6]; add("bass", t, 1.0, n, 84); add("bass", t + 2.5 * q, .22, n + 7, 60); add("bass", t + 3 * q, .30, n, 68)
        for u, m in (cell if i % 2 == 0 else turn if i % 4 == 1 else [(1.5, 77), (2, 76), (2.5, 74), (3, 73)]): add("harp", t + u * q, .30, m, 70 if i == 0 else 56)
        if i >= 2:                                                                                                          # from the question about the hand on, somebody is counting
            for u, m, v in ((0, K, 58), (1, RIM, 44), (2.5, RIM, 36), (3, RIM, 52), (3.5, K, 44)): add("kit", t + u * q, .1, m, v)
            for u in np.arange(0, 4, .5): add("kit", t + u * q, .06, SH, 34 if u % 1 else 24)
    def march(t, r, i, full=True):
        for u, n, v in ((0, K, 84), (1.5, K, 66), (2, K, 80), (3.5, K, 58), (1, RIM, 74), (2.5, RIM, 62), (3, RIM, 78), (.75, BL, 52), (1.75, BO, 60), (2.25, BO, 44), (3.25, BL, 56), (3.75, BO, 62)): add("kit", t + u * q, .1, n, v if full else v * .7)
        for u in np.arange(0, 4, .25): add("kit", t + u * q, .06, SH, 50 if u % 1 == .5 else 32)
        for u, n, d in ((0, r, .5), (1.5, r + 7, .25), (2, r + 12, .4), (3.5, r + 7, .22)): add("bass", t + u * q, d, n, 88)
        if full:
            for n in ([50, 57, 62, 65], [50, 58, 62, 65], [49, 57, 61, 67])[i % 3]: add("organ", t, bar * .97, n, 58)
    m = 0
    while M0 + m * bar < HOLD - .4: march(M0 + m * bar, [D2, Bb1, A1][m % 3], m, M0 + m * bar < M1 - .1); m += 1                       # under the plan, then drier under the last questions
    for u, d, n in ((0, 1.1, 69), (2, .55, 74), (3, .55, 73), (4, 1.6, 70), (7, .5, 69)): add("voice", M0 + u * q, d, n, 74)
    for u, d, n in ((3.5, .28, 81), (4, .85, 82), (7.5, .28, 79)): add("trumpet", M0 + u * q, d, n, 60)
    add("vibes", HOLD + .28, 2.2, 81, 46); add("vibes", HOLD + .28, 2.2, 76, 38); t9 = rec("S10", 46.0); add("bass", t9 - .1, .8, D2, 70); add("harp", t9 - .1, .3, 74, 44)
    for u, n in ((0, 81), (.5, 80), (1, 77), (1.5, 74)): add("harp", t9 + 2.55 + u * .28, .2, n, 62)                                      # after «Non sarebbe mai mancata»: four notes going downstairs
    march(RUN, A1, 2)
    for u, d, n in ((0, .5, 81), (1, .5, 82), (2, .4, 85)): add("trumpet", RUN + u * q, d, n, 84)
    for i, u in enumerate((-.25, -.125, 0.)): add("kit", BLACK - .02 + u * 1.1 - .02, .08, SN, (62, 78, 98)[i])
    riff(BLACK, (DURATION - BLACK) / 4.35); return P, (T0, A0, M0, M1, HOLD, t9, RUN, STOP)

def sound():
    import sound_design as sd, soundtrack as st, mixing as mx; OUT.mkdir(exist_ok=True); L = lines()
    ev, sc = events(), scene_air(); sd.events = lambda: ev; sd.SCENE = sc; P, marks = score(); st.score = lambda: P; T0, A0, M0, M1, HOLD, t9, RUN, STOP = marks
    st.WINDOWS = [(T0 - .02, M0 - .03, .004, .05), (M0 - .03, STOP + .002, .02, .006), (BLACK - .32, DURATION - .015, .004, .12)]; st.PATH = [OUT / "score.wav"]; st.make(); sd.BLACK = BLACK; sd.DIR = OUT; sd.make()
    mx.LINES = L; mx.DIR = OUT; mx.CURVE = ([0, T0 - .1, T0, A0 - .02, A0 + .02, M0 - .15, M0 + .05, M1 - .1, M1 + .1, RUN - .1, RUN, STOP, BLACK - .5, DURATION], [-3.5, -3.5, -3.5, -3.5, -12.5, -11.5, -10.5, -10.5, -14., -12., -5.5, -5.5, -4., -4.]); mx.SPANS = [(c["at"] / FPS, (c["at"] + c["n"]) / FPS) for c in CLIPS]; print(json.dumps(mx.make())); srt(L)
def srt(L=None):
    L = L or lines(); d = json.loads((AUDIO / "dialogue.json").read_text()); T = lambda s: f"{int(s // 3600):02d}:{int(s // 60) % 60:02d}:{int(s) % 60:02d},{int(round((s % 1) * 1000)) % 1000:03d}"; OUT.mkdir(exist_ok=True)
    for j, lang in enumerate(("it", "en")):
        o = []
        for i, l in enumerate(L): a = l["t"] - .04; b = max(l["t"] + d[l["id"]]["dur"] + .40, a + 1.4); b = min(b, L[i + 1]["t"] - .08 if i + 1 < len(L) else BLACK); o.append(f"{i + 1}\n{T(a)} --> {T(b)}\n{'Ah.' if l['id'] == 'L06' else (l['it'], l['en'])[j]}\n")
        (OUT / f"{lang}.srt").write_text("\n".join(o), encoding="utf-8")

# --- picture. Printed rolls where they exist, otherwise the drawings of the scene
W, H = 1280, 536
def piece(c): return REEL / f"{c['id']}_{c['src']}_{c['n']}.mp4"                                       # named by content: moving a cut never leaves a wrong piece behind
def reel(i):
    import cv2; c = CLIPS[i]; REEL.mkdir(parents=True, exist_ok=True); p = piece(c); roll = FRAMES / "print" / f"{c['id']}.mov"; src = roll if roll.exists() else None; new = max((q.stat().st_mtime for q in ([src] if src else (FRAMES / c["id"]).glob("*.exr"))), default=0)
    if p.exists() and p.stat().st_mtime > new: return i, c["id"], "kept"
    p, done = p.with_suffix(".part.mp4"), p
    enc = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "fast", "-crf", "12", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-threads", "1", str(p)]; o = subprocess.Popen(enc, stdin=subprocess.PIPE)
    if src and c["id"] != "S23":
        a = (c["src"] - BY_ID[c["id"]].start) / FPS; r = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{max(0, a - .002):.4f}", "-i", str(src), "-frames:v", str(c["n"]), "-vf", f"scale={W}:{H}:flags=area:in_color_matrix=bt709", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, check=True).stdout; assert len(r) == c["n"] * W * H * 3, (c, len(r) / (W * H * 3)); o.stdin.write(r)
    else:
        import editing as ed; cache = {}
        for k in range(c["n"]): f = (BY_ID["S23"].start if c["id"] == "S23" else c["src"]) + (k % 24 if c["id"] == "S23" else k); im = ed.picture(c["id"], f, (W, H), cache); o.stdin.write((np.clip(im, 0, 1) * 255 + .5).astype(np.uint8)[..., ::-1].tobytes())
    o.stdin.close(); assert o.wait() == 0; os.replace(p, done); return i, c["id"], "print" if src else "drawings"
def picture(only=()):
    J = [i for i, c in enumerate(CLIPS) if not only or c["id"] in only]
    with ProcessPoolExecutor(int(os.environ.get("JOBS", 3))) as ex:
        for x in ex.map(reel, J): print(*x, flush=True)
def join(out, burn=False):
    lst = REEL / "cut.txt"; lst.write_text("".join(f"file '{piece(c).resolve()}'\n" for c in CLIPS)); st = "FontName=DejaVu Sans,FontSize=15,PrimaryColour=&H00F0F4F6,OutlineColour=&H90000000,BorderStyle=1,Outline=1,Shadow=0,MarginV=16"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", str(OUT / "mix.wav"), "-map", "0:v", "-map", "1:a", *(["-vf", f"subtitles={OUT / 'it.srt'}:force_style='{st}'"] if burn else []), "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-maxrate", "2600k", "-bufsize", "5200k", "-pix_fmt", "yuv420p", "-profile:v", "high", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "aac", "-b:a", "192k", "-metadata", f"title={TITLE}", "-movflags", "+faststart", str(out)], check=True)
if __name__ == "__main__":
    a = sys.argv[1]
    if a == "sound": sound()
    elif a == "srt": srt()
    elif a == "picture": picture(sys.argv[2:])
    elif a == "join": join(sys.argv[2])
    else:
        for c in CLIPS: print(f"{c['at'] / FPS:7.3f}  {c['id']:5} {c['src'] / FPS:8.3f} +{c['n'] / FPS:6.3f}  {BY_ID[c['id']].title}")
        d = json.loads((AUDIO / "dialogue.json").read_text()); L = lines()
        for i, l in enumerate(L): e = l["t"] + d[l["id"]]["dur"]; g = (L[i + 1]["t"] if i + 1 < len(L) else BLACK) - e; print(f"{l['t']:7.2f} -{e:7.2f} {l['id']} gap {g:5.2f} {'!!' if g < .1 else '  '} {l['it']}")
