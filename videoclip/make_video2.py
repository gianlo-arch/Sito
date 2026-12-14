#!/usr/bin/env python3
"""
MY ACHILLES' HEEL — versione 2: montaggio fotografico dinamico
==============================================================
Foto a licenza libera da Wikimedia Commons (vedi assets/credits.json, scaricate con
fetch_commons.py) montate a tempo di musica:
  * tagli agganciati ai colpi di cassa, più serrati nei ritornelli e nell'assolo
  * camera viva: push-in, carrellate, crash-zoom, rollio, camera a mano, "pugni" di zoom sui colpi
  * fusioni poetiche: doppie esposizioni in "screen" mascherate sulla luce,
    dissolvenze che seguono la luminosità dell'immagine, bagliori di pellicola
  * colore: viraggi alla De Chirico (verde-petrolio/ocra), rosso circo, blu notte felliniano
Titoli, sottotitoli e grana riusano make_video.py.

    python3 make_video2.py song.m4a [--hd] [--stills 10,100] [--start a --end b]
"""
import argparse, glob, json, math, os, subprocess, sys, time
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

import make_video as mv
from make_video import sstep, clamp, lerp, hrand, FPS

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
OWc, CHc = 1280, 544

# sezioni: (inizio, fine, temi, durata media inquadratura, viraggio, energia camera)
SECTIONS = [
    (0.0, 18.5, ["piazza", "statue"], 6.0, "dechirico", 0.4),
    (18.5, 62.0, ["piazza", "statue", "razionale"], 3.6, "dechirico", 0.7),
    (62.0, 92.0, ["razionale", "piazza", "statue"], 3.0, "travertino", 0.8),
    (92.0, 120.0, ["circo", "statue"], 1.8, "circo", 1.2),
    (120.0, 129.2, ["circo", "razionale"], 1.2, "circo", 1.4),
    (129.2, 157.0, ["mare", "manichino"], 3.2, "notte", 0.8),
    (157.0, 181.0, ["circo", "mare", "statue"], 1.6, "circo", 1.3),
    (181.0, 215.0, ["razionale", "circo", "statue", "piazza", "mare"], 0.9, "assolo", 1.8),
    (215.0, 235.0, ["manichino", "statue"], 3.0, "sangue", 0.7),
    (235.0, 246.0, ["statue", "mare"], 4.0, "notte", 0.5),
    (246.0, 270.0, ["circo", "statue", "piazza", "razionale"], 1.5, "oro", 1.3),
    (270.0, 273.0, ["statue"], 3.0, "notte", 0.3),
    (273.0, 300.0, ["circo", "statue", "mare", "razionale", "piazza", "manichino"], 1.1, "oro", 1.7),
]

TONES = {  # (ombre, luci, quanto viraggio)
    "dechirico": ((14, 46, 48), (250, 196, 120), 0.62),
    "travertino": ((24, 34, 60), (246, 230, 200), 0.55),
    "circo": ((40, 6, 14), (255, 200, 120), 0.55),
    "notte": ((4, 10, 30), (170, 200, 240), 0.65),
    "assolo": ((30, 4, 8), (255, 220, 160), 0.5),
    "sangue": ((26, 2, 6), (250, 150, 110), 0.65),
    "oro": ((20, 10, 6), (255, 214, 140), 0.55),
}

AUD = None
POOLS = {}
SHOTS = []


# ---------------------------------------------------------------- immagini
def load_pools():
    pools = {}
    for d in sorted(glob.glob(os.path.join(ASSETS, "*"))):
        if os.path.isdir(d):
            fs = sorted(glob.glob(os.path.join(d, "*.jpg")))
            if fs:
                pools[os.path.basename(d)] = fs
    allf = [f for v in pools.values() for f in v]
    return pools, allf


_IMG = {}


def img(path, mir=False):
    if mir:
        key = path + "#m"
        if key not in _IMG:
            _IMG[key] = ImageOps.mirror(img(path))
        return _IMG[key]
    if path not in _IMG:
        im = Image.open(path).convert("RGB")
        im.thumbnail((2000, 2000), Image.LANCZOS)
        # ritaglio minimo: deve coprire 2.35:1 anche zoomato
        if im.width / im.height < 1.0:  # verticale -> tieni la parte centrale-alta
            h = int(im.width / 1.3)
            y0 = int((im.height - h) * 0.35)
            im = im.crop((0, y0, im.width, y0 + h))
        _IMG[path] = im
        if len(_IMG) > 40:
            _IMG.pop(next(iter(_IMG)))
    return _IMG[path]


# ---------------------------------------------------------------- piano delle inquadrature
MOVES = ["push", "pull", "pan_l", "pan_r", "tilt", "roll", "crash", "orbit", "drift"]


def plan_shots(duration):
    pools, allf = POOLS["pools"], POOLS["all"]
    kicks = AUD.kick_frames / FPS
    onsets = AUD.onset_frames / FPS
    shots = []
    used = {}
    recent = []
    k = 0
    for si, (a, b, themes, L, tone, en) in enumerate(SECTIONS):
        if a >= duration:
            break
        b = min(b, duration)
        t = a
        while t < b - 0.3:
            target = t + L * (0.7 + 0.6 * hrand(si, k, 5))
            # aggancia il taglio al colpo più vicino
            cand = kicks[(kicks > target - 0.45) & (kicks < target + 0.45)]
            if len(cand) == 0:
                cand = onsets[(onsets > target - 0.3) & (onsets < target + 0.3)]
            nt = float(cand[np.argmin(abs(cand - target))]) if len(cand) else target
            if nt > b - 0.6:
                nt = b
            th = themes[k % len(themes)]
            pool = pools.get(th) or allf
            i = used.get(th, int(hrand(len(th), 1) * len(pool)))
            for _ in range(len(pool)):
                if pool[i % len(pool)] not in recent:
                    break
                i += 1
            used[th] = i + 1
            A = pool[i % len(pool)]
            recent.append(A); del recent[:-4]
            th2 = themes[(k + 1) % len(themes)]
            pool2 = pools.get(th2) or allf
            B = pool2[int(hrand(si, k, 9) * len(pool2))]
            for j in range(10):
                if B != A:
                    break
                B = allf[int(hrand(si, k, 10 + j) * len(allf))]
            mv_ = MOVES[int(hrand(si, k, 3) * len(MOVES))]
            if en > 1.5 and hrand(si, k, 4) < 0.5:
                mv_ = "crash"
            shots.append(dict(t0=t, t1=nt, A=A, B=B, move=mv_, tone=tone, en=en, seed=k,
                              fx=hrand(si, k, 6), fy=hrand(si, k, 7), dbl=0.18 + 0.32 * hrand(si, k, 8),
                              # varietà: dettagli ravvicinati alternati ai campi larghi, specchiature
                              dz=(1.55 + 0.6 * hrand(si, k, 11)) if (k % 2 and si > 0) else 1.0,
                              mir=False, mirB=False))
            t = nt
            k += 1
    return shots


def shot_at(t):
    lo, hi = 0, len(SHOTS) - 1
    while lo < hi:
        m = (lo + hi + 1) // 2
        if SHOTS[m]["t0"] <= t:
            lo = m
        else:
            hi = m - 1
    return lo


# ---------------------------------------------------------------- camera
def ease(u):
    return u * u * (3 - 2 * u)


def cam_params(sh, t):
    d = max(0.2, sh["t1"] - sh["t0"])
    u = clamp((t - sh["t0"]) / d)
    en = sh["en"]
    fx, fy = sh["fx"], sh["fy"]
    z, rot, cx, cy = 1.1, 0.0, 0.5, 0.5
    m = sh["move"]
    if m == "push":
        z = lerp(1.05, 1.05 + 0.35 * en, ease(u)); cx = lerp(0.5, 0.3 + 0.4 * fx, u); cy = lerp(0.5, 0.35 + 0.3 * fy, u)
    elif m == "pull":
        z = lerp(1.15 + 0.4 * en, 1.05, ease(u)); cx = lerp(0.3 + 0.4 * fx, 0.5, u)
    elif m == "pan_l":
        z = 1.25 + 0.1 * en; cx = lerp(0.85, 0.15, u); cy = 0.4 + 0.2 * fy
    elif m == "pan_r":
        z = 1.25 + 0.1 * en; cx = lerp(0.15, 0.85, u); cy = 0.4 + 0.2 * fy
    elif m == "tilt":
        z = 1.3; cy = lerp(0.85, 0.15, ease(u)) if fy > 0.5 else lerp(0.15, 0.85, ease(u)); cx = 0.3 + 0.4 * fx
    elif m == "roll":
        z = lerp(1.15, 1.35, u); rot = lerp(-1, 1, u) * (3 + 3 * en) * (1 if fx > 0.5 else -1)
    elif m == "crash":
        k = 1 - math.exp(-u * d * 7)
        z = lerp(1.9, 1.12, k) + 0.08 * u; cx = 0.35 + 0.3 * fx; cy = 0.4 + 0.2 * fy; rot = (fx - 0.5) * 6 * (1 - k)
    elif m == "orbit":
        z = 1.25 + 0.1 * math.sin(u * 3); rot = 6 * math.sin(u * 2.5 + fx * 6) * en; cx = 0.5 + 0.2 * math.cos(u * 2.5); cy = 0.5 + 0.15 * math.sin(u * 2.5)
    else:  # drift
        z = 1.2 + 0.1 * u; cx = lerp(0.4, 0.6, u) if fx > 0.5 else lerp(0.6, 0.4, u); cy = lerp(0.45, 0.55, u)
    # pugno di zoom sui colpi + camera a mano
    kick = AUD.at(AUD.kick, t)
    rms = AUD.at(AUD.rms, t)
    z *= 1 + 0.045 * kick * en
    sh_amp = (0.004 + 0.010 * rms) * en
    cx += sh_amp * (math.sin(t * 7.3) + 0.6 * math.sin(t * 13.1 + 1))
    cy += sh_amp * (math.sin(t * 6.1 + 2) + 0.6 * math.sin(t * 11.7))
    rot += 0.8 * en * rms * math.sin(t * 3.1)
    return z, rot, cx, cy


def render_layer(path, z, rot, cx, cy, mir=False):
    im = img(path, mir)
    iw, ih = im.size
    base = max(OWc / iw, CHc / ih)
    th = math.radians(rot)
    z = z * (1 + abs(math.sin(th)) * 2.6)
    S = base * z
    hw, hh = OWc / 2 / S, CHc / 2 / S
    x = clamp(cx * iw, hw, iw - hw) if iw > 2 * hw else iw / 2
    y = clamp(cy * ih, hh, ih - hh) if ih > 2 * hh else ih / 2
    c, s = math.cos(th), math.sin(th)
    a_, b_ = c / S, s / S
    d_, e_ = -s / S, c / S
    ox, oy = OWc / 2, CHc / 2
    coeffs = (a_, b_, x - a_ * ox - b_ * oy, d_, e_, y - d_ * ox - e_ * oy)
    out = im.transform((OWc, CHc), Image.AFFINE, coeffs, Image.BILINEAR)
    return np.asarray(out, np.float32)


def tone(a, name, t):
    sh, hi, mix = TONES[name]
    lum = (a[..., 0] * 0.3 + a[..., 1] * 0.59 + a[..., 2] * 0.11)[..., None] / 255.0
    lum = np.clip((lum - 0.04) * 1.12, 0, 1)
    lum = lum * lum * (3 - 2 * lum)  # contrasto morbido
    duo = np.array(sh, np.float32) + (np.array(hi, np.float32) - np.array(sh, np.float32)) * lum
    return a * (1 - mix) + duo * mix


def render_shot(sh, t):
    z, rot, cx, cy = cam_params(sh, t)
    A = render_layer(sh["A"], z * sh["dz"], rot, cx, cy, sh["mir"])
    # doppia esposizione: la seconda immagine respira lentamente e controcorrente,
    # appare solo dove c'è luce (screen mascherato)
    u = (t - sh["t0"])
    B = render_layer(sh["B"], 1.35 + 0.05 * math.sin(u * 0.7), -rot * 0.5 + 3 * math.sin(u * 0.3),
                     1 - cx + 0.05 * math.sin(u * 0.4), 0.5 + 0.1 * math.cos(u * 0.33), sh["mirB"])
    lumB = (B.mean(-1, keepdims=True) / 255.0) ** 1.6
    alpha = sh["dbl"] * (0.6 + 0.4 * AUD.at(AUD.rms, t))
    scr = 255 - (255 - A) * (255 - B) / 255
    a = A + (scr - A) * (alpha * lumB)
    return tone(a, sh["tone"], t)


def luma_dissolve(prev, nxt, u):
    """la nuova immagine affiora dalle sue luci verso le ombre"""
    lum = nxt.mean(-1, keepdims=True) / 255.0
    th = 1.25 - u * 1.6
    m = np.clip((lum - th) / 0.25, 0, 1)
    m = np.maximum(m, u ** 3)
    return prev * (1 - m) + nxt * m


@mv.cached
def leak_field(seed):
    g = np.random.default_rng(seed)
    small = g.random((6, 12)).astype(np.float32)
    im = Image.fromarray((small * 255).astype(np.uint8)).resize((OWc, CHc), Image.BICUBIC)
    return np.asarray(im.filter(ImageFilter.GaussianBlur(40)), np.float32) / 255.0


def light_leak(a, t, strength):
    if strength <= 0.01:
        return a
    f1 = leak_field(1); f2 = leak_field(2)
    sh = int(t * 40) % OWc
    f = np.roll(f1, sh, axis=1) * 0.6 + np.roll(f2, -sh // 2, axis=1) * 0.4
    f = np.clip((f - 0.45) * 2.2, 0, 1)[..., None] ** 2
    col = np.array([255, 150, 70], np.float32)
    return a + (255 - a) * f * col / 255 * strength


def render_frame(fi):
    t = fi / FPS
    i = shot_at(t)
    sh = SHOTS[i]
    a = render_shot(sh, t)
    # dissolvenza poetica (più lunga nei tempi lenti, quasi un taglio nell'assolo)
    if i > 0:
        prev = SHOTS[i - 1]
        dur = 0.25 if sh["en"] > 1.5 else (0.5 if sh["en"] > 1.1 else 1.1)
        if t - sh["t0"] < dur:
            u = ease((t - sh["t0"]) / dur)
            p = render_shot(prev, t)
            a = luma_dissolve(p, a, u)
    pul = AUD.at(AUD.pulse, t)
    kick = AUD.at(AUD.kick, t)
    a = light_leak(a, t, 0.10 + 0.35 * sh["en"] * pul * 0.6)
    # lampo sul taglio forte
    if sh["en"] > 1.1 and t - sh["t0"] < 0.12:
        a = a + 60 * (1 - (t - sh["t0"]) / 0.12)
    a *= 0.92 + 0.12 * kick * min(1, sh["en"])
    # aperture e chiusure
    if t < 3:
        a *= sstep(0.3, 3, t)
    if t > mv.DURATION - 5:
        a *= 1 - sstep(mv.DURATION - 5, mv.DURATION - 3.2, t)
    for a_, b_, s_ in mv.CUES:
        if s_.strip().upper() == "NAME" and a_ <= t <= b_ + 0.5:
            a = a * 0.35 + np.array([70, 8, 10], np.float32)
    a = mv.grade(a, fi)
    content = mv.to_img(a)
    if mv.SCALE != 1.0:
        content = content.resize((mv.OW, mv.CH), Image.BICUBIC)
    frame = Image.new("RGBA", (mv.OW, mv.OH), (0, 0, 0, 255))
    frame.paste(content.convert("RGBA"), (0, mv.BAR))
    mv.overlay_title(frame, t)
    mv.overlay_bars(frame, t, mv.CUES)
    return np.asarray(frame.convert("RGB")).tobytes()


def main():
    global AUD, SHOTS
    ap = argparse.ArgumentParser()
    ap.add_argument("audio")
    ap.add_argument("-o", "--out", default=os.path.join(HERE, "my_achilles_heel_v2.mp4"))
    ap.add_argument("--srt", default=None)
    ap.add_argument("--hd", action="store_true")
    ap.add_argument("--stills", default=None)
    ap.add_argument("--start", type=float, default=0)
    ap.add_argument("--end", type=float, default=None)
    ap.add_argument("--workers", type=int, default=os.cpu_count())
    args = ap.parse_args()
    if args.hd:
        mv.SCALE = 1.5; mv.OW, mv.OH, mv.CH = 1920, 1080, 816; mv.BAR = (mv.OH - mv.CH) // 2
    mv.DURATION = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                        "csv=p=0", args.audio], capture_output=True, text=True).stdout.strip())
    n = int(mv.DURATION * FPS)
    AUD = mv.AUD = mv.Audio(args.audio, n)
    mv.CUES = mv.load_lyrics(args.audio, args.srt)
    # cartelli: stesse sezioni, nomi poetici
    POOLS["pools"], POOLS["all"] = load_pools()
    if not POOLS["all"]:
        sys.exit("nessuna immagine in assets/: esegui prima fetch_commons.py")
    print({k: len(v) for k, v in POOLS["pools"].items()})
    SHOTS = plan_shots(mv.DURATION)
    print(len(SHOTS), "inquadrature")
    srt_out = os.path.splitext(args.out)[0] + ".srt"
    mv.write_srt(mv.CUES, srt_out)
    if args.stills:
        os.makedirs(os.path.join(HERE, "stills2"), exist_ok=True)
        for s in args.stills.split(","):
            buf = render_frame(int(float(s) * FPS))
            Image.frombytes("RGB", (mv.OW, mv.OH), buf).save(os.path.join(HERE, "stills2", f"s_{float(s):06.1f}.png"))
        return
    f0 = int(args.start * FPS); f1 = min(n, int((args.end or mv.DURATION) * FPS))
    tmp = os.path.splitext(args.out)[0] + "_tmp.mp4"
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s",
                            f"{mv.OW}x{mv.OH}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
                            "-crf", "26", "-pix_fmt", "yuv420p", "-tune", "film", tmp], stdin=subprocess.PIPE)
    t_start = time.time()
    with Pool(args.workers) as pool:
        for i, buf in enumerate(pool.imap(render_frame, range(f0, f1), chunksize=4)):
            enc.stdin.write(buf)
            if i % 480 == 0:
                el = time.time() - t_start
                print(f"  {(f0 + i) / FPS:6.1f}s  ETA {el / (i + 1) * (f1 - f0 - i) / 60:4.1f} min", flush=True)
    enc.stdin.close(); enc.wait()
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-ss", str(args.start), "-t", str((f1 - f0) / FPS),
                    "-i", args.audio, "-i", srt_out, "-map", "0:v", "-map", "1:a:0", "-map", "2:s", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "256k", "-c:s", "mov_text", "-movflags", "+faststart", args.out], check=True)
    os.remove(tmp)
    print("fatto:", args.out)


if __name__ == "__main__":
    main()
