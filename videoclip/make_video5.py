#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
My Achilles' Heel — videoclip v5: «Il palazzo della canzone», montaggio da videoclip
===================================================================================
Stesso mondo della v4 (50 archi = 50 versi, meridiana, parole che fanno quello che
dicono), ma montato come un vero videoclip:

* griglia ritmica (beat tracking, ~161 BPM): i tagli cadono sul beat — ogni 4 beat
  nelle strofe, ogni 2 nei ritornelli, raffiche da 1 beat sui riempimenti;
* ogni verso entra con un taglio, ogni parola chiave è un colpo: stacco su un
  cartello tipografico a tutto schermo o su un primissimo piano della parola;
* le parole sono agganciate alla griglia ritmica (crome) e "sbattono" in 2 fotogrammi;
* inserti di foto vere (Wikimedia Commons, licenze libere): lampi in bianco e nero
  del Palazzo della Civiltà, della statua di Achille, di navi e manichini;
* niente dissolvenze né motion blur: tagli secchi, camera a mano, zoom d'impatto,
  stutter all'attacco dei ritornelli, fotogrammi flash / negativo / rosso;
* pellicola 16 mm: grana, gate weave, flicker, polvere e graffi, alone rosso sulle luci.

Uso:
    python3 make_video5.py song.m4a
    python3 make_video5.py song.m4a --stills 21,95,160
"""
import argparse, glob, math, os, subprocess, time
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageFilter, ImageOps

import make_video as mv
import make_video4 as m4
from make_video4 import W, H, FPS, Cam, fss, clamp, lerp, hrand, section, arch_center

HERE = os.path.dirname(os.path.abspath(__file__))
BEATS = None
GRID8 = None
SHOTS = []
SHOT_T = None
PHOTOS = {}
STUTTER = []


# =============================================================================
#  ritmo
# =============================================================================
def beat_grid(audio):
    try:
        import librosa
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", audio, "-ac", "1", "-ar", "22050", "-f", "f32le", "-"],
                             capture_output=True, check=True).stdout
        y = np.frombuffer(raw, np.float32)
        oenv = librosa.onset.onset_strength(y=y, sr=22050)
        _, beats = librosa.beat.beat_track(onset_envelope=oenv, sr=22050, units="time")
        beats = np.asarray(beats, np.float64)
    except Exception as e:  # ripiego: griglia regolare
        print("beat tracking non disponibile:", e)
        beats = np.arange(0.16, 295, 0.3715)
    # completa i buchi (beat mancanti) con la mediana
    med = float(np.median(np.diff(beats)))
    full = [beats[0]]
    for b in beats[1:]:
        while b - full[-1] > med * 1.6:
            full.append(full[-1] + med)
        full.append(b)
    return np.array(full)


def snap_words():
    """aggancia l'entrata delle parole alla croma più vicina"""
    for i in range(len(m4.CUES)):
        ws = sorted([w for w in m4.WORDS if w["cue"] == i], key=lambda w: w["j"])
        a = m4.CUES[i][0]
        last = -1.0
        for w in ws:
            g = GRID8[np.argmin(np.abs(GRID8 - w["t0"]))]
            if abs(g - w["t0"]) < 0.13 and g >= a - 0.06 and g > last + 0.05:
                w["t0"] = float(g)
            w["t0"] = max(w["t0"], last + 0.05)
            last = w["t0"]
    # le lettere dell'iscrizione: una ogni 2 beat
    b0 = int(np.searchsorted(BEATS, 1.8))
    for k, w in enumerate(m4.INSC):
        w["t0"] = float(BEATS[min(b0 + 2 * k, len(BEATS) - 1)])


# =============================================================================
#  foto (Wikimedia Commons, vedi CREDITS.md)
# =============================================================================
THEME_WORDS = {
    "statue": {"achilles", "heel", "heal", "immortal", "god", "mortals", "stone", "touched", "you"},
    "mare": {"sea", "salt", "wars", "barefoot", "running", "morning", "calls", "remembers", "name", "dreams"},
    "circo": {"nights", "laugh", "sideways", "tongue", "feel", "made", "gold", "real", "soft", "yes"},
    "manichino": {"armor", "shape", "forgets", "asleep", "wound", "pain", "holy", "honest", "believe", "breaks",
                  "break", "breathes", "cracked", "mouth", "flinched", "power", "hand"},
}


def load_photos():
    out = {}
    for d in sorted(glob.glob(os.path.join(HERE, "assets", "*"))):
        if not os.path.isdir(d):
            continue
        arrs = []
        for f in sorted(glob.glob(os.path.join(d, "*.jpg"))):
            im = ImageOps.autocontrast(Image.open(f).convert("L"), cutoff=2)
            k = 900 / im.size[1]
            im = im.resize((max(W, int(im.size[0] * k)), 900), Image.LANCZOS)
            arrs.append(np.asarray(im))
        if arrs:
            out[os.path.basename(d)] = arrs
    return out


def theme_for(t):
    i = m4.current_cue(t)
    if i < 0:
        return "piazza"
    keys = {w["wkey"] for w in m4.WORDS if w["cue"] == i}
    for th, ks in THEME_WORDS.items():
        if keys & ks and th in PHOTOS:
            return th
    return "razionale" if (i % 2 and "razionale" in PHOTOS) else "piazza"


# =============================================================================
#  regia: lista di inquadrature con tagli secchi
# =============================================================================
STEP = {"intro": 4, "verse": 4, "chorus": 2, "solo": 2, "bridge": 4, "final": 2, "outro": 8}
BG_CARDS = {"auto": [(12, 10, 10), (198, 30, 24), (238, 228, 210)], "red": [(12, 10, 10), (238, 228, 210)],
            "gold": [(12, 10, 10), (20, 26, 52)], "blue": [(238, 228, 210), (12, 10, 10)],
            "green": [(12, 10, 10), (238, 228, 210)], "steel": [(12, 10, 10), (198, 30, 24)],
            "marble": [(12, 10, 10), (198, 30, 24)]}


def active_cue(t):
    """verso attivo (o -1 se siamo in uno stacco strumentale)"""
    i = m4.current_cue(t)
    if i < 0:
        return -1
    a, b = m4.CUES[i][0], m4.CUES[i][1]
    nxt = m4.CUES[i + 1][0] if i + 1 < len(m4.CUES) else 1e9
    if t > b + 0.8 and nxt - t > 1.0:
        return -1
    return i


def latest_word(i, t):
    ws = [w for w in m4.WORDS if w["cue"] == i]
    if not ws:
        return None
    ok = [w for w in ws if w["t0"] <= t + 0.05]
    if not ok:
        return min(ws, key=lambda w: w["t0"])
    # preferisci la parola più "importante" tra le ultime due
    ok.sort(key=lambda w: w["t0"])
    full = [w for w in ok if w["kind"] != "fn"]
    cand = (full or ok)[-2:]
    emph = [w for w in cand if w["kind"] == "emph"]
    return (emph or cand)[-1]


def phase4():
    k = m4.AUD.kick
    best, bp = -1, 0
    for p in range(4):
        idx = (BEATS[p::4] * FPS).astype(int)
        idx = idx[idx < len(k)]
        v = float(np.mean(k[idx]))
        if v > best:
            best, bp = v, p
    return bp


def plan_shots(dur):
    ph = phase4()
    cuts = {}
    # tagli sulla griglia ritmica
    for bi, b in enumerate(BEATS):
        sec = section(b + 0.01)
        st = STEP[sec]
        bar = (bi - ph) // 8
        if sec in ("verse", "bridge") and hrand(bar, 3) < 0.25:
            st = 2
        if sec in ("chorus", "final", "solo") and (bi - ph) % 8 >= 6 and hrand(bar, 4) < 0.5:
            st = 1                       # raffica sul riempimento
        if (bi - ph) % st == 0:
            cuts[round(b, 3)] = ("grid", None)
    forced = []
    for i, (a, b, txt) in enumerate(m4.CUES):
        forced.append((a, "cue", i))
    for w in m4.WORDS:
        if w["kind"] == "emph":
            forced.append((w["t0"], "emph", w))
    for w in m4.INSC:
        forced.append((w["t0"], "insc", w))
    forced.sort(key=lambda x: x[0])
    keep = []
    for f in forced:
        if keep and f[0] - keep[-1][0] < 0.3:
            if f[1] == "cue" and keep[-1][1] != "cue":
                keep[-1] = f
            continue
        keep.append(f)
    times = sorted(cuts)
    for f in keep:
        times = [x for x in times if abs(x - f[0]) >= 0.24]
    allc = [(x, "grid", None) for x in times] + keep
    allc = [c for c in allc if c[0] < 281.0]
    allc.append((281.0, "outro", None))
    allc.sort(key=lambda c: c[0])
    if allc[0][0] > 0.01:
        allc.insert(0, (0.0, "grid", None))
    shots = []
    for k, (t0, kind, ref) in enumerate(allc):
        t1 = allc[k + 1][0] if k + 1 < len(allc) else dur + 1
        if t1 - t0 < 0.12:
            continue
        shots.append(dict(t0=t0, t1=t1, force=kind, ref=ref, k=k))
    assign_kinds(shots)
    return shots


def pick(weights, seed, avoid):
    items = [(k, w) for k, w in weights.items() if k not in avoid]
    tot = sum(w for _, w in items)
    r = seed * tot
    for k, w in items:
        r -= w
        if r <= 0:
            return k
    return items[-1][0]


def assign_kinds(shots):
    prev, last_photo = None, -9
    for n, sh in enumerate(shots):
        t0 = sh["t0"]
        sec = section(t0 + 0.01)
        r = [hrand(n, j, 17) for j in range(6)]
        sh["r"] = r
        i = active_cue(t0 + 0.02)
        sh["cue"] = i
        sh["word"] = None
        f = sh["force"]
        if f == "outro":
            kind = "outro"
        elif f == "insc":
            kind = "insc"
            sh["word"] = sh["ref"]
        elif f == "cue":
            i = sh["ref"]
            sh["cue"] = i
            ws = [w for w in m4.WORDS if w["cue"] == i]
            if len(ws) == 1 and ws[0]["wkey"] == "name":
                kind, sh["word"] = "card", ws[0]
            else:
                kind = "arch" if r[0] < 0.62 else "dutch"
        elif f == "emph":
            sh["word"] = sh["ref"]
            sh["cue"] = sh["ref"]["cue"]
            pc = 0.6 if sec in ("chorus", "final") else 0.45
            kind = "card" if r[0] < pc else "word"
        else:
            if sec == "solo":
                kind = pick({"eqwide": 2, "eqrow": 2, "eqclose": 2.5, "eqdiag": 1.5, "eqlow": 1.5,
                             "photo": 1.2 if n - last_photo > 3 else 0, "past": 1.2}, r[0], {prev})
            elif sec == "intro":
                kind = pick({"wide": 2, "photo": 2 if n - last_photo > 2 else 0, "insc": 2.5}, r[0], {prev})
            elif sec == "outro":
                kind = pick({"wide": 2, "past": 2, "photo": 1.5 if n - last_photo > 2 else 0}, r[0], {prev})
            elif i < 0:
                kind = pick({"wide": 2, "past": 2.5, "photo": 2 if n - last_photo > 2 else 0, "row": 1.5,
                             "card": 1.0}, r[0], {prev})
            elif sec in ("chorus", "final"):
                kind = pick({"word": 3, "card": 2.5, "arch": 2, "dutch": 1.5, "past": 1.5,
                             "photo": 1.5 if n - last_photo > 3 else 0, "wide": 0.8}, r[0], {prev})
            else:
                kind = pick({"arch": 3, "word": 3, "wide": 1.2, "past": 1, "dutch": 1.5,
                             "photo": 1.2 if n - last_photo > 3 else 0}, r[0], {prev})
        if kind in ("word", "card") and sh["word"] is None:
            ci = sh["cue"] if sh["cue"] >= 0 else m4.current_cue(t0)
            sh["word"] = latest_word(ci, t0) if ci >= 0 else None
            if sh["word"] is None:
                kind = "wide"
        if kind == "insc" and sh["word"] is None:
            done = [w for w in m4.INSC if w["t0"] <= t0 + 0.05]
            sh["word"] = done[-1] if done else m4.INSC[0]
        if kind == "past":
            sh["arch"] = past_arch(sh["cue"] if sh["cue"] >= 0 else m4.current_cue(t0), t0, r[1])
        if kind == "photo":
            last_photo = n
            sh["theme"] = theme_for(t0)
            if sh["theme"] not in PHOTOS:
                kind = "wide"
        if kind == "card":
            wd = sh["word"]
            pal = BG_CARDS.get(wd["style"], BG_CARDS["auto"])
            sh["bg"] = pal[int(r[2] * len(pal)) % len(pal)]
            sh["bleed"] = r[3] < 0.45
        # lampi: primo fotogramma del taglio
        kick = float(m4.AUD.kick[min(int(t0 * FPS), m4.AUD.n - 1)])
        sh["flash"] = None
        if sec in ("chorus", "final", "solo") and kick > 0.55 and r[4] < 0.33:
            sh["flash"] = ["white", "inv", "red", "black"][int(r[5] * 4) % 4]
        elif sec in ("verse", "bridge") and r[4] < 0.07:
            sh["flash"] = "leak"
        sh["kind"] = kind
        prev = kind


def past_arch(i, t, r):
    carved = [j for j in range(len(m4.CUES)) if m4.CUES[j][0] < t - 0.5 and j != i]
    if not carved:
        return max(i, 0)
    if i >= 0:
        same = [j for j in carved if m4.CUES[j][2].strip(" ,.") == m4.CUES[i][2].strip(" ,.")]
        if same and r < 0.6:
            return same[int(r * 10) % len(same)]
    return carved[int(r * len(carved)) % len(carved)]


# =============================================================================
#  camera per inquadratura (a mano, zoom d'impatto)
# =============================================================================
def hand(t, seed, amp):
    nx = math.sin(t * 1.9 + seed) + 0.6 * math.sin(t * 4.3 + seed * 2.1) + 0.3 * math.sin(t * 9.7 + seed * 3.3)
    ny = math.sin(t * 1.6 + seed * 1.7) + 0.6 * math.sin(t * 3.7 + seed * 0.4) + 0.3 * math.sin(t * 8.9 + seed * 5.1)
    return nx * amp, ny * amp, (math.sin(t * 1.3 + seed * 0.7) + 0.5 * math.sin(t * 3.1 + seed)) * 0.004


def word_scale(wd, frac_w, frac_h):
    x0, y0, x1, y1 = wd["box"]
    return min(frac_w * W / max(x1 - x0, 1), frac_h * H / max(y1 - y0, 1))


def shot_cam(sh, t, kick):
    r = sh["r"]
    t0 = sh["t0"]
    p = t - t0
    kind = sh["kind"]
    sec = section(t)
    i = sh["cue"] if sh["cue"] >= 0 else max(m4.current_cue(t0), 0)
    push, roll = 0.05, 0.0
    if kind in ("arch", "dutch", "past"):
        a = sh.get("arch", i) if kind == "past" else i
        ax, ay = arch_center(a)
        if kind == "dutch":
            s = 1.55 + 0.4 * r[1]
            roll = (1 if r[2] < .5 else -1) * (0.09 + 0.08 * r[3])
            cx, cy = ax + (r[3] - .5) * 60, ay
        else:
            s = 1.22 + 0.4 * r[1]
            cx, cy = ax + (r[2] - .5) * 140, ay + (r[3] - .5) * 50
            roll = (r[4] - .5) * 0.05
        push = 0.04 + 0.06 * r[5]
    elif kind == "word":
        wd = sh["word"]
        s = min(word_scale(wd, 0.62 + 0.25 * r[1], 0.62), 7.0)
        cx, cy = wd["cx"] + (r[2] - .5) * 0.25 * (wd["box"][2] - wd["box"][0]), wd["cy"]
        roll = (r[3] - .5) * 0.14
        push = 0.03
    elif kind == "card":
        wd = sh["word"]
        s = word_scale(wd, 1.28, 1.15) if sh["bleed"] else word_scale(wd, 0.86, 0.78)
        cx, cy = wd["cx"], wd["cy"]
        if sh["bleed"]:
            cx += (r[2] - .5) * 0.3 * (wd["box"][2] - wd["box"][0])
        roll = (r[3] - .5) * 0.08
        push = 0.06
    elif kind == "insc":
        wd = sh["word"]
        s = 2.0 + 0.6 * r[1]
        cx, cy = wd["cx"] + (r[2] - .5) * 80, wd["cy"] + 10
        roll = (r[3] - .5) * 0.06
    elif kind == "wide":
        s = 0.2 + 0.13 * r[1]
        cx = 2000 + (r[2] - .5) * 1400 * (s - 0.2) / 0.13
        cy = 1360 + (r[3] - .5) * 500 * (s - 0.2) / 0.13
        roll = (r[4] - .5) * 0.04
        push = 0.03
    elif kind == "row":
        s = 0.5
        row = int(r[1] * m4.ROWS)
        cy = m4.ROW0 + row * m4.CHC + 245
        cx = (700 + 700 * p) if r[2] < .5 else (3300 - 700 * p)
        roll = (r[3] - .5) * 0.08
    elif kind.startswith("eq"):
        mp = {"eqwide": "wide", "eqrow": "row", "eqclose": "close", "eqdiag": "diag", "eqlow": "low"}
        fn = m4.make_solo_fn(mp[kind], sh["k"], t0, sh["t1"])
        cx, cy, s, roll = fn(t)
        push = 0.0
    elif kind == "outro":
        cx, cy, s, roll = m4.outro_fn(t)
        push = 0.0
    else:
        cx, cy, s = 2000, 1360, 0.21
    s *= math.exp(push * p)
    imp = 0.11 if r[5] < 0.7 else -0.07
    s *= 1 + imp * math.exp(-p * 16)
    s *= 1 + m4.KP[sec] * 1.3 * kick
    amp = 9 if sec in ("chorus", "final", "solo") else 5
    if kind == "outro":
        amp = 2.5
    hx, hy, hr = hand(t, sh["k"] * 1.7, amp)
    return Cam(cx + hx / s, cy + hy / s, s, roll + hr)


# =============================================================================
#  rendering
# =============================================================================
def render_world(cam, vt, st, fi):
    lit, litc = m4.arch_lights(vt, st, fi)
    bg, void_h, sunlit_h = m4.render_bg(cam, vt, st, lit, litc, fi)
    Ly = m4.Layers()
    m4.draw_cracks(Ly, cam, vt)
    m4.draw_girl(Ly, cam, vt, 11.0, 19.0, 300.0, 3900.0)
    m4.draw_girl(Ly, cam, vt, 118.0, 128.5, 3800.0, 200.0)
    m4.draw_words(Ly, cam, vt, st, fi)
    m4.draw_overlays(Ly, vt, fi)
    return m4.composite(bg, Ly, void_h, sunlit_h, cam, st)


def photo_bg(sh, t):
    arrs = PHOTOS[sh["theme"]]
    r = sh["r"]
    arr = arrs[int(r[1] * len(arrs)) % len(arrs)]
    h, w = arr.shape
    base = max(W / w, H / h) * (1.12 + 0.35 * r[2])
    z = base * (1 + 0.07 * (t - sh["t0"]))
    cx = w / 2 + (r[3] - .5) * max(w - W / z, 0) * 0.9
    cy = h / 2 + (r[4] - .5) * max(h - H / z, 0) * 0.9
    img = Image.fromarray(arr).transform((W, H), Image.AFFINE, (1 / z, 0, cx - W / 2 / z, 0, 1 / z, cy - H / 2 / z),
                                         resample=Image.BILINEAR)
    g = np.asarray(img, np.float32) / 255
    g = np.clip((g - 0.1) / 0.8, 0, 1) ** 1.15
    tone = "red" if sh["theme"] == "statue" and r[5] < 0.5 else ("night" if m4.light_at(t)["night"] > 0.6 else "bw")
    lo = np.array({"bw": (12, 9, 8), "red": (24, 4, 4), "night": (6, 8, 20)}[tone], np.float32)
    hi = np.array({"bw": (242, 232, 212), "red": (240, 80, 58), "night": (200, 214, 236)}[tone], np.float32)
    if sh["cue"] >= 0:                 # sotto le parole la foto resta scura e leggibile
        g = g * 0.62
    return lo + (hi - lo) * g[..., None]


def render_card(sh, cam, vt, st, fi, bg):
    Ly = m4.Layers()
    wd = sh["word"]
    if wd is not None:
        m4.draw_word(Ly, wd, vt, cam, st, fi)
    m4.draw_overlays(Ly, vt, fi)
    return m4.composite(bg, Ly, None, None, cam, st)


def visual_time(t):
    for a, rep, n in STUTTER:
        if a <= t < a + rep * n:
            return a + ((t - a) % rep)
    return t


def shot_at(t):
    k = int(np.searchsorted(SHOT_T, t, side="right")) - 1
    return SHOTS[max(k, 0)]


# =============================================================================
#  pellicola 16 mm
# =============================================================================
POST = None


def _assets():
    rng = np.random.default_rng(9)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx, ny = (xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2)
    r = np.sqrt(nx ** 2 + ny ** 2)
    vig = 1 - 0.42 * np.clip(r / 1.4, 0, 1) ** 2.4
    # angoli arrotondati del quadruccio della pellicola
    q = (np.abs(nx) ** 8 + np.abs(ny) ** 8) ** (1 / 8)
    gate = np.clip((1.04 - q) * 40, 0, 1) * 0.85 + 0.15
    lo = np.asarray(Image.fromarray((rng.random((18, 32)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC),
                    np.float32) / 255
    vigp = (vig * gate * (1 + 0.03 * (lo - 0.5)))[..., None]
    grains = []
    for k in range(12):
        g = rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32)
        gi = Image.fromarray(np.clip(128 + g * 30, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
        grains.append(((np.asarray(gi, np.float32) - 128) / 30 * 6.5)[..., None])
    return vigp, grains


def post16(frame, t, fi, E, st, sh):
    global POST
    if POST is None:
        POST = _assets()
    vigp, grains = POST
    # alone (halation): luci che sbavano in rosso
    img = Image.fromarray(np.clip(frame, 0, 255).astype(np.uint8))
    sm = np.asarray(img.resize((320, 180), Image.BILINEAR), np.float32)
    br = np.clip(sm - 196, 0, None) * 1.6
    es = np.asarray(Image.fromarray(E.astype(np.uint8)).resize((320, 180), Image.BILINEAR),
                    np.float32)[..., None] / 255 * m4.GLOWC
    si = Image.fromarray(np.clip(br + es * 0.8, 0, 255).astype(np.uint8))
    b = (np.asarray(si.filter(ImageFilter.GaussianBlur(2.5)), np.float32) * 0.7 +
         np.asarray(si.filter(ImageFilter.GaussianBlur(9)), np.float32) * 0.6)
    bl = np.asarray(Image.fromarray(np.clip(b, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32)
    frame = frame + bl * np.array([1.0, 0.52, 0.4], np.float32) * (0.55 + 0.25 * float(st["night"]))
    # curva a S (contrasto da stampa)
    x = np.clip(frame / 255, 0, 1)
    x = x + 0.35 * (x * x * (3 - 2 * x) - x)
    frame = x * 255
    fl = m4.flash_at(t)
    if fl > 0.01:
        frame = frame + (255 - frame) * fl * 0.6
    if m4.NAME_T is not None and m4.NAME_T <= t < m4.NAME_T + 0.4:
        k = 0.38 * math.exp(-(t - m4.NAME_T) * 7)
        frame = frame + (np.array([214, 26, 20], np.float32) - frame) * k
    # lampi sul taglio
    f0 = int(round(sh["t0"] * FPS))
    if sh["flash"] and fi - f0 < (3 if sh["flash"] == "leak" else 1):
        fk = sh["flash"]
        if fk == "white":
            frame = frame * 0.25 + 220
        elif fk == "inv":
            frame = 255 - frame
        elif fk == "red":
            lum = frame @ np.array([0.3, 0.59, 0.11], np.float32)
            frame = np.stack([lum * 0.4 + 150, lum * 0.12, lum * 0.1], -1)
        elif fk == "black":
            frame = frame * 0.08
        elif fk == "leak":
            gx = np.linspace(1, 0, W, dtype=np.float32)[None, :, None] ** 1.6
            frame = frame + np.array([255, 120, 40], np.float32) * gx * (0.75 - 0.25 * (fi - f0))
    # stutter all'attacco dei ritornelli: negativo alternato
    for a, rep, n in STUTTER:
        if a <= t < a + rep * n and int((t - a) / rep) % 2 == 1:
            frame = 255 - frame * 0.9
    # registro sfalsato sulla cassa
    kick = float(m4.AUD.kick[min(fi, m4.AUD.n - 1)])
    shf = int(round(kick * 3.0))
    if shf >= 1:
        frame[..., 0] = np.roll(frame[..., 0], shf, axis=1)
        frame[..., 2] = np.roll(frame[..., 2], -shf, axis=1)
    # flicker
    frame = frame * (1 + 0.035 * (hrand(fi, 61) - .5) + 0.012 * math.sin(t * 17))
    # polvere e graffi
    for j in range(int(hrand(fi, 62) * 7)):
        x = int(hrand(fi, j, 63) * (W - 8))
        y = int(hrand(fi, j, 64) * (H - 8))
        rr = 1 + int(hrand(fi, j, 65) * 4)
        frame[y:y + rr, x:x + rr + int(hrand(fi, j, 66) * 3)] *= 0.25 if hrand(fi, j, 67) < 0.7 else 2.5
    if hrand(int(t * 2), 68) < 0.3:
        sx = int((hrand(int(t * 2), 69) * 0.8 + 0.1) * W + math.sin(t * 7) * 6)
        frame[:, sx:sx + 1] = frame[:, sx:sx + 1] * 0.6 + 70
    frame = frame * vigp + grains[fi % 12]
    fade = fss(0.0, 1.0, t) * (1 - fss(292.4, 294.6, t))
    frame = frame * fade
    out = np.clip(frame, 0, 255).astype(np.uint8)
    # gate weave
    wx = int(round((hrand(fi, 71) - .5) * 2.4))
    wy = int(round((hrand(fi, 72) - .5) * 2.4 + math.sin(t * 2.1) * 0.8))
    if wx or wy:
        out = np.roll(out, (wy, wx), axis=(0, 1))
    return out


def render_frame(fi):
    t = fi / FPS
    vt = visual_time(t)
    sh = shot_at(t)
    kick = float(m4.AUD.kick[min(fi, m4.AUD.n - 1)])
    st = m4.light_at(vt)
    cam = shot_cam(sh, vt if sh["t0"] <= vt else t, kick)
    if sh["kind"] == "card":
        bg = np.empty((H, W, 3), np.float32)
        bg[:] = sh["bg"]
        frame, E = render_card(sh, cam, vt, st, fi, bg)
    elif sh["kind"] == "photo":
        bg = photo_bg(sh, vt)
        sh2 = dict(sh)
        if sh["cue"] >= 0:
            sh2["word"] = latest_word(sh["cue"], sh["t0"])
        if sh2.get("word") is not None:
            cam = Cam(sh2["word"]["cx"], sh2["word"]["cy"], word_scale(sh2["word"], 0.7, 0.6) *
                      (1 + 0.05 * (vt - sh["t0"])), (sh["r"][3] - .5) * 0.06)
        frame, E = render_card(sh2, cam, vt, st, fi, bg)
    else:
        frame, E = render_world(cam, vt, st, fi)
    return post16(frame, t, fi, E, st, sh).tobytes()


# =============================================================================
def setup(audio, srt=None):
    global BEATS, GRID8, SHOTS, SHOT_T, PHOTOS, STUTTER
    m4.APPEAR, m4.SLAM = 0.085, 0.5
    m4.PUFF_MAX, m4.SHADOW_MAX = 3.5, 6.0
    dur = m4.setup(audio, srt)
    BEATS = beat_grid(audio)
    mids = (BEATS[:-1] + BEATS[1:]) / 2
    GRID8 = np.sort(np.concatenate([BEATS, mids]))
    snap_words()
    seeds = [(w["cx"], w["cy"], w["t0"]) for w in m4.WORDS if "kintsugi" in w["fx"]]
    m4.CRACKS = sorted(m4.gen_cracks(seeds), key=lambda c: c[0])
    m4.FLASHES = [(w["t0"], 0.5) for w in m4.WORDS if "flash" in w["fx"]]
    nm = [w for w in m4.WORDS if w["wkey"] == "name"]
    m4.NAME_T = nm[0]["t0"] if nm else None
    if m4.NAME_T is not None:
        m4.FLASHES.append((m4.NAME_T, 0.7))
    PHOTOS = load_photos()
    beat = float(np.median(np.diff(BEATS)))
    STUTTER = []
    for i, (a, b, txt) in enumerate(m4.CUES):
        prev = m4.CUES[i - 1][2] if i else ""
        if txt.startswith("My Achilles") and not prev.startswith("My Achilles") and "feel" not in prev:
            STUTTER.append((a, beat / 3, 3))
    SHOTS = plan_shots(dur)
    SHOT_T = np.array([s["t0"] for s in SHOTS])
    return dur


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("audio")
    ap.add_argument("-o", "--out", default=os.path.join(HERE, "my_achilles_heel_v5.mp4"))
    ap.add_argument("--srt", default=None)
    ap.add_argument("--stills", default=None)
    ap.add_argument("--start", type=float, default=0)
    ap.add_argument("--end", type=float, default=None)
    ap.add_argument("--workers", type=int, default=os.cpu_count())
    ap.add_argument("--crf", default="26")
    args = ap.parse_args()
    dur = setup(args.audio, args.srt)
    n = int(dur * FPS)
    lens = np.diff([s["t0"] for s in SHOTS])
    print(f"{len(SHOTS)} inquadrature, durata media {np.mean(lens):.2f}s, mediana {np.median(lens):.2f}s; "
          f"beat {np.median(np.diff(BEATS)):.3f}s; stutter {len(STUTTER)}")
    srt_out = os.path.splitext(args.out)[0] + ".srt"
    mv.write_srt(m4.CUES, srt_out)
    if args.stills:
        os.makedirs(os.path.join(HERE, "stills5"), exist_ok=True)
        for s in args.stills.split(","):
            t0 = time.time()
            fi = int(round(float(s) * FPS))
            buf = render_frame(fi)
            Image.frombytes("RGB", (W, H), buf).save(os.path.join(HERE, "stills5", f"s_{float(s):06.2f}.png"))
            print(s, shot_at(fi / FPS)["kind"], f"{time.time() - t0:.2f}s", flush=True)
        return
    f0 = int(args.start * FPS)
    f1 = min(n, int((args.end or dur) * FPS))
    tmp = os.path.splitext(args.out)[0] + "_tmp.mp4"
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", args.crf,
                            "-pix_fmt", "yuv420p", "-tune", "grain", tmp], stdin=subprocess.PIPE)
    t_start = time.time()
    with Pool(args.workers) as pool:
        for i, buf in enumerate(pool.imap(render_frame, range(f0, f1), chunksize=4)):
            enc.stdin.write(buf)
            if i % 240 == 0:
                el = time.time() - t_start
                print(f"  {(f0 + i) / FPS:6.1f}s  ETA {el / (i + 1) * (f1 - f0 - i) / 60:5.1f} min", flush=True)
    enc.stdin.close()
    enc.wait()
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-ss", str(args.start), "-t", str((f1 - f0) / FPS),
                    "-i", args.audio, "-i", srt_out, "-map", "0:v", "-map", "1:a:0", "-map", "2:s", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "256k", "-c:s", "mov_text", "-movflags", "+faststart", args.out],
                   check=True)
    os.remove(tmp)
    print("fatto:", args.out)


if __name__ == "__main__":
    main()
