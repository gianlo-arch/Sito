"""The third cut. The trap works on the wrong person, and the widow gives up her place.

    python recut3.py sound | picture [IDS] | join OUT | list | frames [IDS]      same machine as recut.py, new order, new score (score3.py)
"""
import sys, json, os, subprocess, numpy as np, soundfile as sf
import recut as rc, screenplay
from recut import F, W, H
from config import *
from timeline import BY_ID, SHOTS
OUT = AUDIO / "cut3"; REEL = FRAMES / "cut3"
CUT = [("S01", 0, 120), ("S02", 150, 114), ("S03", 264, 94), ("S04", 396, 86), ("S05", 528, 71), ("S06", 600, 66),                                          # (scene, first frame, how many)
       ("S07", 684, 90), ("F8", 774, 36), ("F7", 836, 70), ("N14", 1161, 188), ("S09", 972, 129), ("S10", 1104, 76),
       ("N3", 1292, 106), ("N2", 1398, 36), ("S12B", 1437, 63), ("S13E", 1668, 24), ("S13B", 1563, 21), ("S13C", 1590, 26), ("S13D", 1635, 27), ("S14", 1710, 54), ("N13", 1750, 36),
       ("S15C", 1942, 54), ("S16", 2037, 67), ("S17", 2165, 58), ("F9", 2268, 55), ("S19A", 2397, 53), ("N4", 5408, 162), ("N5", 5645, 148), ("N6", 5882, 80), ("N7", 6002, 108),
       ("N8", 6274, 86), ("N9", 6487, 70), ("N10", 6602, 82), ("N11", 6847, 78), ("N12", 7082, 190), ("S23", 2856, 0)]
CLIPS = []; _n = 0
for sid, a, k in CUT: k = k or TOTAL_FRAMES - _n; CLIPS.append(dict(id=sid, src=a, n=k, at=_n)); _n += k
assert _n == TOTAL_FRAMES and CLIPS[-1]["n"] > 48, (_n, CLIPS[-1]); BLACK = CLIPS[-1]["at"] / FPS
rc.CLIPS = CLIPS; rc.REEL = REEL; rc.OUT = OUT; rc.BLACK = BLACK
clip = lambda sid: next(c for c in CLIPS if c["id"] == sid); at = lambda sid: clip(sid)["at"] / FPS
def rec(sid, t): c = clip(sid); return (c["at"] - c["src"]) / FPS + t
_L = {l["id"]: l for l in screenplay.LINES + screenplay.LINES3}
SYNC = dict(L01="S02", B02="S03", L02="S03", B04="S05", B05="S07", L04="S07", M01="F7", M02="F7", L05="S09", B08="S09", L06="S09", L07="S09", B09="S10", L08="N3", L09="N3", L10="S12B", B10="S19A", A11="N4", B21="N4", M03="N4", M04="N5", M05="N5", B22="N7", M06="N10", M07="N10", M08="N10", M09="N11", M10="N12", M11="N12", M12="N12")
FREE = dict(B01=4.10, B03=rec("S04", 16.85), L03=rec("S04", 18.52), B06=rec("F7", 37.75) + .42, B07=rec("F7", 37.75) + 4.02, L11=rec("N9", 271.75))
def lines():
    o = [dict(l, t=round(FREE[k] if k in FREE else rec(SYNC[k], l["t"]), 3)) for k, l in _L.items() if k in FREE or k in SYNC]; miss = set(_L) - {x["id"] for x in o}; assert miss == {"A01", "B11", "B12"}, miss; return sorted(o, key=lambda l: l["t"])
def owner(t): return next((s.id for s in SHOTS if s.start <= round(t * FPS) + 1 < s.end), "S01")
GUEST = {"N14": (), "N3": ("S11", "S12A"), "N2": ("S12A", "S12B"), "N13": ("S14",), "F7": (), "F8": ("S08",)}                                # new angles on scenes that already had their noises
def events():
    import sound_design as sd; import orchestra; E = []; e = lambda t, x, db, pan=0., space="car", wet=1.: E.append((t, x, db, pan, space, wet)); R = np.random.default_rng(3)
    for t, *x in sd.events():
        o = owner(t)
        if o == "S11" and t in (51.2, 53.0, 55.0): continue
        for c in CLIPS:
            a = c["src"] / FPS
            if c["id"] not in BY_ID or not (o in GUEST[c["id"]] if c["id"] in GUEST else o == c["id"] or (c["id"][0] == "S" and abs(t - a) < .4)): continue
            if a - .06 <= t < a + c["n"] / FPS: E.append((c["at"] / FPS + t - a, *x)); break
    ck, cl, le, pa, br, st = sd.click, sd.cloth, sd.leather, sd.paper, sd.breath_, sd.step; r = rec; bd = orchestra.Drums(); 
    e(r("S07", 28.55), sd.clasp(True), -10, 0, "bag"); e(r("F8", 32.4), pa(.35, .7, 12), -25); e(r("F7", 34.95), le(.4, 480), -25, .1); e(r("F7", 36.0), sd.thud(430, .06, 1.2), -21, .02)
    for clp, lv, wait in (("N14", -25, 0), ("N3", -29, 0)):                                                                              # for once the whole town keeps time: the bass drum decides
        c = clip(clp); a, b = c["src"] / FPS, min((c["src"] + c["n"]) / FPS, 57.95); k = int(np.ceil((a - 49.75) / (1.024 / 1.5)))
        while 49.75 + k * 1.024 / 1.5 < b:
            for j in range(9): e(r(clp, 49.75 + k * 1.024 / 1.5 + R.normal(.02, .028)), st("heel" if j % 3 == 0 else "flat", R.uniform(.7, 1)), lv + R.uniform(-6, 0), R.uniform(-.6, .6), "square")
            k += 1
    PASS = ((.92, -.35), (1.25, .35), (2.45, .4), (3.15, -.4), (4.10, .4)); S0 = 48.375; h = 1.024 / 1.5                                  # shoes at the height of the ear: each pair arrives, passes and is gone
    for tp, pn in PASS:
        for k in range(-3, 13):
            t = 49.75 + k * h; d = abs(tp - (t - S0)) * .75 + .35
            if S0 - .02 <= t < 56.2 and d < 3: e(r("N14", t + R.normal(.012, .01)), st("heel", R.uniform(.8, 1)), -13 - 4 * (t > 48.9) - 17 * np.log10(d / .35), pn, "ground", .6); e(r("N14", t + .07), st("flat", .8), -19 - 4 * (t > 48.9) - 17 * np.log10(d / .35), pn, "ground", .6)
    for k in range(4, 13):
        t = 49.75 + (k + .42) * h - 1.36
        if 51.2 < t < 56.1: e(r("N14", t), st("heel", .95), -21 + 1.1 * (t - 51.2), -.55, "ground", .8); e(r("N14", t + .08), st("flat", .7), -26 + 1.1 * (t - 51.2), -.55, "ground", .8)     # one pair of shoes that does not hear the drum
    e(r("N14", 52.1), cl(.9, 900), -17, .3, "ground"); e(r("N14", 54.6), cl(1.6, 520), -21, 0, "ground"); e(r("N14", 55.35), cl(.9, 380), -13, 0, "ground")
    for i, t in enumerate(np.arange(52.2, 56.1, .47)): e(r("N14", t), ck(620 + 60 * (i % 3), .02, 300, .12), -34 + 2.2 * (t - 52.2), .05, "ground")                                          # a wheel that nobody has oiled
    e(r("N2", 58.5), le(.5, 300), -30, -.1, "square", .6); e(r("N2", 59.3), ck(1500, .004, 500, .05), -30, -.1, "square", .6)
    boom = np.zeros((int(2.6 * SR), 2), np.float32); bd.hit(boom, 0, "bd", .99, pick=4, gain=2.); boom = boom.mean(1); boom /= np.abs(boom).max(); e(r("N13", 73.60), boom, 1.5, -.05, "square", .8); e(r("N13", 73.86), boom[:int(.5 * SR)] * np.linspace(1, 0, int(.5 * SR)) ** 2, -22, -.05, "square", .8); e(r("N13", 73.25), le(.3, 420), -30, 0, "square", .5)
    for i, lv in enumerate((-3, -17, -11, -16, -19, -21)): e(r("N14", 49.75 + (i - 1) * 2 * h) + .005, boom[:int(1.1 * SR)] * np.linspace(1, 0, int(1.1 * SR)) ** 1.5, lv, .1 + .06 * i, "square", .5)          # the drum goes by over our heads
    T = 235.; e(r("N5", T + .60), ck(2300, .003, 1150, .05), -26, .1, "wall"); e(r("N5", T + .9), cl(.9, 2600), -29, 0, "wall"); e(r("N5", T + 2.55), ck(2500, .003, 1350), -22, .1, "wall"); e(r("N5", T + 2.66), ck(2100, .003, 1100), -25, .05, "wall"); e(r("N5", T + 3.6), br(.7, True, .95), -31, 0, "wall")
    e(r("N4", 229.5), cl(.7, 1700), -28, .2, "wall"); e(r("N4", 226.0), br(.5, False, .75), -30, .1, "wall")
    T = 245.
    import voices3; x = voices3.laugh(); x = x / np.abs(x).max(); x = np.sign(x) * np.abs(x) ** .72; n = int(1.66 * SR); q = x[n:].copy(); q *= .30 / (np.sqrt(np.convolve(q ** 2, np.ones(4800) / 4800, "same")) * 3 + .06); e(r("N6", T + .40), x[:n] * np.minimum(1, (n - np.arange(n)) / 2400), -1, .02, "wall", .8); e(r("N6", T + .40) + n / SR, q, -4, .02, "wall", .8)     # he has a voice, after all
    e(r("N7", 250.35), br(.5, True, .8), -24, .15, "wall"); e(r("N7", 253.95), cl(.6, 1900), -25, 0, "wall"); e(r("N7", 254.1), le(.4, 420), -25, 0, "wall")
    c = clip("N8"); k = 0
    while (t := 260.0 + .1 + k * .683) < 264.4:
        for d_, kd, g in ((0, "heel", -17), (.03, "flat", -19)): (e(r("N8", t + d_), st(kd, .9), g + min(0, (t - 263.2)) * 1.2, .02, "square") if t >= c["src"] / FPS else None)
        k += 1
    e(r("N8", 264.9), st("heel", .8), -20, .15, "square"); e(r("N8", 265.35), st("heel", .8), -21, .25, "square"); e(r("N8", 263.2), cl(.7, 1800), -30, -.4, "square")
    for i in range(26): e(r("N9", R.uniform(270.4, 272.4)), st("heel" if i % 3 == 0 else "flat", R.uniform(.5, 1)), -33 + R.uniform(-5, 0), R.uniform(-.2, .7), "square")
    for t in (270.95, 275.32, 276.66, 277.9): e(r("N9" if t < 274 else "N10", t), cl(.35, 2100), -25, 0, "ground"); e(r("N9" if t < 274 else "N10", t + .06), sd.thud(210, .12, 1.4), -24, 0, "ground")
    for t in (276.3, 277.5): e(r("N10", t), st("flat", .8), -24, .3, "ground")
    e(r("N11", 285.75), st("heel", .9), -19, .3, "ground"); e(r("N11", 286.1), le(.5, 460), -24, .05, "ground"); e(r("N11", 288.2), cl(.6, 1700), -24, -.1, "ground"); e(r("N11", 287.95), br(.6, True, .8), -20, -.15, "ground"); e(r("N11", 288.45), br(.22, False, .75), -22, -.15, "ground")
    T = 295.
    for u in np.arange(.12, .95, 1 / 4.6): e(r("N12", T + u), cl(.13, 4300), -21, -.15, "ground", .6)
    e(r("N12", T + 1.0), sd.thud(330, .08, 1.3), -24, -.2, "ground", .5); e(r("N12", T + 2.85), br(.6, False, .9), -33, .12, "ground")
    return E
AIR = {"F7": 33., "F8": 33., "F9": 95., "N14": 50., "N2": 60., "N3": 57., "N13": 73., "N4": 105., "N5": 109., "N6": 109., "N7": 105., "N8": 74., "N9": 64., "N10": 64., "N11": 64., "N12": 96.}
QUIET = {"N4": 3, "N5": 3, "N6": 2, "N7": 3, "N12": 5}
def scene_air():
    import sound_design as sd; old = list(sd.SCENE); o = []
    for c in CLIPS:
        a, b = c["at"] / FPS, (c["at"] + c["n"]) / FPS; t = AIR.get(c["id"], c["src"] / FPS + .01); lv = (-90, -90, -90) if c["id"] == "S23" else next(s[2:] for s in old if s[0] <= t < s[1]); lv = [v - QUIET.get(c["id"], 0) for v in lv]
        if c["id"] != "N12": o.append((a, b, *lv)); continue
        h = rec("N12", 298.85); o.append((a, h, *lv)); o += [(h + .05 * k, h + .05 * k + .05 if k < 23 else b, *[v - 13 * (k + 1) / 24 for v in lv]) for k in range(24)]   # the wind, too, wants to hear this
    return o
def marks():
    return dict(off=3.62, much=rec("S04", 16.85) + 1.32, notes=[rec("S05", t) for t in (22.62, 22.95, 23.28)], title=at("S06"), bag=at("S07"), march=at("N14"), hold=rec("S09", 44.55), never=rec("S10", 47.02), arrive=at("N3"), scream=rec("N3", 56.577), man=at("S15C") + .55, wall=rec("S19A", 100.1), laugh=rec("N6", 245.42), cry=rec("N6", 247.1), place=rec("N7", 253.95), job=at("N12"), black=BLACK)
def score():
    import score3; OUT.mkdir(exist_ok=True); return score3.make(marks(), OUT / "score.wav", DURATION)
def sound(music=True):
    import sound_design as sd, mixing as mx; OUT.mkdir(exist_ok=True); L = lines(); ev, sc = events(), scene_air(); sd.events = lambda: ev; sd.SCENE = sc
    if music or not (OUT / "score.wav").exists(): score()
    sd.BLACK = BLACK; sd.DIR = OUT; sd.make(); M = marks(); mx.LINES = L; mx.DIR = OUT; mx.PAN.update(ANZIANA=.18, M1=.16, CIGLIO=.16)
    p = [(0, -6.), (3.6, -6.), (4., -7.), (M["title"] - .6, -7.), (M["title"], .5), (M["bag"] - .02, .5), (M["bag"] + .02, -8.), (M["march"] - .05, -8.), (M["march"], 6.), (M["march"] + .40, 6.), (M["march"] + .55, -1.5), (M["march"] + 1.80, -1.5), (M["march"] + 1.90, -8.), (M["march"] + 2.18, -8.), (M["march"] + 2.32, -1.5), (M["march"] + 6.4, -1.), (at("S09") - .25, 5.), (at("S09") - .02, 5.), (at("S09"), -8.5), (M["arrive"] - .6, -8.), (M["arrive"], 1.5), (M["man"] - 1, 1.5), (M["man"], -5.), (M["wall"] + .5, -5.), (M["laugh"] - .1, -7.), (M["place"] - .2, -7.), (M["place"], -3.), (at("N10"), -2.), (M["job"] - .1, -2.), (M["job"] + .3, -4.), (BLACK - .03, -4.), (BLACK, .5), (DURATION, .5)]
    mx.CURVE = tuple(map(list, zip(*p))); mx.SPANS = [(c["at"] / FPS, (c["at"] + c["n"]) / FPS) for c in CLIPS]; print(json.dumps(mx.make())); rc.srt(L)
def drawings(sid):
    """The drawings the cut really needs, coarse to fine."""
    import staging, body_animation as ba; ba.STEP[0] = staging.ONES.get(sid, lambda t: 2); o = set()
    for c in CLIPS:
        if c["id"] == sid: o |= {max(ba.beat(f), BY_ID[sid].start) for f in range(c["src"], c["src"] + c["n"])}
    o = sorted(o); return o[0::4] + o[2::4] + o[1::4] + o[3::4], len(o[0::4])
def reel(i):
    c = CLIPS[i]
    if c["id"] == "S06":                                                    # the title holds a little longer than it was filmed: its grain goes back and forth
        import editing as ed; REEL.mkdir(parents=True, exist_ok=True); p = rc.piece(c)
        if p.exists(): return i, "S06", "kept"
        q = p.with_suffix(".part.mp4"); o = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "fast", "-crf", "12", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-threads", "1", str(q)], stdin=subprocess.PIPE); cache = {}
        src = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(FRAMES / "print/S06.mov"), "-vf", f"scale={W}:{H}:flags=area:in_color_matrix=bt709", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, check=True).stdout; B = W * H * 3; n = len(src) // B; assert n >= 40, n
        for k in range(c["n"]): j = k if k < n else 2 * n - 2 - k; o.stdin.write(src[j * B:(j + 1) * B])
        o.stdin.close(); assert o.wait() == 0; os.replace(q, p); return i, "S06", "title"
    return rc.reel(i)
MASTER = FRAMES / "cut3_master"; COLOR = ["-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709"]
def roll(i):
    """One piece of the master, 2048 x 858, ProRes HQ: trimmed from a roll already printed, or painted from the drawings."""
    import editing as ed; c = CLIPS[i]; sid = c["id"]; w, h = 2048, 858; MASTER.mkdir(parents=True, exist_ok=True); p = MASTER / f"{sid}_{c['src']}_{c['n']}.mov"; src = FRAMES / "print" / f"{sid}.mov"; src = src if src.exists() and sid != "S23" else None
    new = max((q.stat().st_mtime for q in ([src] if src else (FRAMES / sid).glob("0*.exr"))), default=0)
    if p.exists() and p.stat().st_mtime > new: return i, sid, "kept"
    q = p.with_suffix(".part.mov"); B = w * h * 6; o = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb48le", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "prores_ks", "-profile:v", "3", "-pix_fmt", "yuv422p10le", *COLOR, "-threads", "1", str(q)], stdin=subprocess.PIPE)
    if src:
        a = 0 if sid == "S06" else c["src"] - BY_ID[sid].start; r = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{max(0, a / FPS - .002):.4f}", "-i", str(src), "-frames:v", str(c["n"]), "-vf", "scale=in_color_matrix=bt709", "-f", "rawvideo", "-pix_fmt", "rgb48le", "-"], capture_output=True, check=True).stdout; n = len(r) // B; assert n == c["n"] or sid == "S06", (sid, n)
        for k in range(c["n"]): j = k if k < n else 2 * n - 2 - k; o.stdin.write(r[j * B:(j + 1) * B])
    else:
        cache = {}
        for k in range(c["n"]): f = BY_ID["S23"].start + k % 24 if sid == "S23" else c["src"] + k; o.stdin.write((np.clip(ed.picture(sid, f, (w, h), cache), 0, 1) * 65535 + .5).astype("<u2").tobytes())
    o.stdin.close(); assert o.wait() == 0; os.replace(q, p); return i, sid, "roll" if src else "painted"
def master(only=()):
    from concurrent.futures import ProcessPoolExecutor; J = [i for i, c in enumerate(CLIPS) if not only or c["id"] in only]
    with ProcessPoolExecutor(int(os.environ.get("JOBS", 3))) as ex: [print(*x, flush=True) for x in ex.map(roll, J)]
def picture(only=()):
    from concurrent.futures import ProcessPoolExecutor; J = [i for i, c in enumerate(CLIPS) if not only or c["id"] in only]
    with ProcessPoolExecutor(int(os.environ.get("JOBS", 3))) as ex: [print(*x, flush=True) for x in ex.map(reel, J)]
if __name__ == "__main__":
    a = sys.argv[1]
    if a == "sound": sound("nomusic" not in sys.argv)
    elif a == "score": score()
    elif a == "srt": rc.srt(lines())
    elif a == "picture": picture(sys.argv[2:])
    elif a == "master": master(sys.argv[2:])
    elif a == "join": rc.join(sys.argv[2])
    elif a == "frames": [print(s, k, ",".join(map(str, d))) for s in sys.argv[2:] for d, k in [drawings(s)]]
    else:
        for c in CLIPS: print(f"{c['at'] / FPS:7.3f}  {c['id']:5} {c['src'] / FPS:8.3f} +{c['n'] / FPS:6.3f}  {BY_ID[c['id']].title}")
        d = json.loads((AUDIO / "dialogue.json").read_text()); L = lines()
        for i, l in enumerate(L): e = l["t"] + d[l["id"]]["dur"]; g = (L[i + 1]["t"] if i + 1 < len(L) else BLACK) - e; print(f"{l['t']:7.2f} -{e:7.2f} {l['id']} gap {g:5.2f} {'!!' if g < .06 else '  '} {l['it']}")
