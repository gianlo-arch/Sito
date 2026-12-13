#!/usr/bin/env python3
"""
MY ACHILLES' HEEL — videoclip generativo
=========================================
Un sogno metafisico: le piazze di De Chirico, le griglie del Razionalismo
italiano (Terragni, il "Colosseo quadrato" dell'EUR) e il circo/mare di Fellini.

Tutte le immagini sono generate dal codice (nessun materiale protetto);
i font sono Google Fonts con licenza SIL Open Font License.
Opzionale: foto da Wikimedia Commons (licenze libere) con fetch_commons.py.

Uso:
    python3 make_video.py song.m4a                # render completo 1280x720
    python3 make_video.py song.m4a --hd           # 1920x1080
    python3 make_video.py song.m4a --stills 5,40,100  # anteprime PNG
    python3 make_video.py song.m4a --start 90 --end 110  # solo un tratto

Dipendenze: numpy, pillow, ffmpeg nel PATH.
"""
import argparse, json, math, os, re, subprocess, sys, glob
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")
FPS = 24

# ---- geometria: "mondo" (scena) e uscita -------------------------------------
WW, WH = 1600, 680              # mondo 2.35:1 con margine per la camera
OW, OH = 1280, 720              # uscita
CH = 544                        # altezza area immagine (2.35:1)
BAR = (OH - CH) // 2            # bande nere cinematografiche
SCALE = 1.0                     # 1.5 per HD (impostato da --hd)

# ---- palette ------------------------------------------------------------------
CREAM = (238, 222, 186)
OCHRE = (201, 139, 58)
TERRA = (150, 70, 40)
REDM = (178, 46, 38)
GOLD = (232, 182, 72)
INK = (28, 20, 18)
TEAL = (18, 58, 56)

rng0 = np.random.default_rng(7)


# =============================================================================
#  utilità
# =============================================================================
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def sstep(a, b, x):
    t = clamp((x - a) / (b - a)) if b != a else float(x >= a)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def lerpc(c1, c2, t):
    return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))


def vgrad(w, h, stops):
    """gradiente verticale: stops=[(pos0..1,(r,g,b)),...] -> array h,w,3 float"""
    ys = np.linspace(0, 1, h)
    out = np.zeros((h, 3), np.float32)
    ps = [s[0] for s in stops]
    for c in range(3):
        out[:, c] = np.interp(ys, ps, [s[1][c] for s in stops])
    return np.repeat(out[:, None, :], w, axis=1)


def to_img(a):
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def homography(src, dst):
    A, b = [], []
    for (x, y), (u, v) in zip(src, dst):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); b.append(v)
    h = np.linalg.solve(np.array(A, float), np.array(b, float))
    return np.append(h, 1).reshape(3, 3)


def warp_onto(canvas, tex, quad):
    """incolla tex (RGBA) sul quadrilatero quad (TL,TR,BR,BL) del canvas RGBA.
    ritorna l'omografia tex->canvas per proiettare altri punti."""
    w, h = tex.size
    src = [(0, 0), (w, 0), (w, h), (0, h)]
    Hinv = homography(quad, src)
    warped = tex.transform(canvas.size, Image.PERSPECTIVE, tuple((Hinv / Hinv[2, 2]).flatten()[:8]),
                           Image.BICUBIC)
    canvas.alpha_composite(warped)
    return homography(src, quad)


def proj(Hm, x, y):
    p = Hm @ np.array([x, y, 1.0])
    return (p[0] / p[2], p[1] / p[2])


def chaikin(pts, n=3, closed=True):
    pts = [tuple(p) for p in pts]
    for _ in range(n):
        new = []
        m = len(pts) if closed else len(pts) - 1
        for i in range(m):
            p, q = pts[i], pts[(i + 1) % len(pts)]
            new.append((0.75 * p[0] + 0.25 * q[0], 0.75 * p[1] + 0.25 * q[1]))
            new.append((0.25 * p[0] + 0.75 * q[0], 0.25 * p[1] + 0.75 * q[1]))
        if not closed:
            new = [pts[0]] + new + [pts[-1]]
        pts = new
    return pts


def arch_poly(x0, y0, x1, y1, n=18):
    """arco a tutto sesto: rettangolo con semicerchio in alto"""
    r = (x1 - x0) / 2
    cx = x0 + r
    top = y0 + r
    pts = [(x0, y1), (x0, top)]
    for i in range(n + 1):
        a = math.pi + math.pi * i / n
        pts.append((cx + r * math.cos(a), top + r * math.sin(a)))
    pts += [(x1, top), (x1, y1)]
    return pts


def supersample(w, h, fn, k=2, mode="RGBA"):
    im = Image.new(mode, (w * k, h * k), (0, 0, 0, 0) if mode == "RGBA" else 0)
    fn(im, k)
    return im.resize((w, h), Image.LANCZOS)


def add_light(base_arr, light_img, blur=0, gain=1.0):
    """somma additiva (con bagliore opzionale calcolato a bassa risoluzione)"""
    L = light_img
    if blur:
        f = 4
        small = L.resize((L.width // f, L.height // f), Image.BILINEAR)
        small = small.filter(ImageFilter.GaussianBlur(blur / f))
        L = small.resize(light_img.size, Image.BILINEAR)
    base_arr += np.asarray(L, np.float32) * gain
    return base_arr


def font(name, size, wght=None):
    f = ImageFont.truetype(os.path.join(FONTS, name), int(size))
    if wght is not None:
        try:
            f.set_variation_by_axes([wght])
        except Exception:
            pass
    return f


def hrand(*k):
    """hash deterministico -> [0,1)"""
    x = 0
    for v in k:
        x = (x * 1000003) ^ (int(v * 1000) & 0xFFFFFFFF)
    x = (x ^ (x >> 13)) * 0x5bd1e995 & 0xFFFFFFFF
    x ^= x >> 15
    return (x & 0xFFFFFF) / float(0x1000000)


# =============================================================================
#  audio: inviluppi e colpi (onset) — tutto in numpy
# =============================================================================
class Audio:
    def __init__(self, path, n_frames):
        sr = 22050
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr),
                              "-f", "f32le", "-"], capture_output=True, check=True).stdout
        a = np.frombuffer(raw, np.float32)
        hop = sr // FPS
        n = min(n_frames, len(a) // hop)
        win = np.hanning(2048).astype(np.float32)
        pad = np.concatenate([np.zeros(1024, np.float32), a, np.zeros(2048, np.float32)])
        frames = np.lib.stride_tricks.sliding_window_view(pad, 2048)[::hop][:n] * win
        spec = np.abs(np.fft.rfft(frames, axis=1))
        freqs = np.fft.rfftfreq(2048, 1 / sr)
        def band(lo, hi):
            m = (freqs >= lo) & (freqs < hi)
            return spec[:, m].mean(1)
        rms = np.sqrt((frames ** 2).mean(1))
        bass = band(30, 160)
        high = band(2500, 9000)
        logspec = np.log1p(spec * 10)
        flux = np.maximum(0, np.diff(logspec, axis=0, prepend=logspec[:1])).sum(1)
        bflux = np.maximum(0, np.diff(np.log1p(bass * 10), prepend=0))

        def norm(x, p=98):
            x = x / (np.percentile(x, p) + 1e-9)
            return np.clip(x, 0, 1.5)

        def smooth(x, k):
            k = np.ones(k) / k
            return np.convolve(x, k, mode="same")

        self.rms = norm(smooth(rms, 5))
        self.bass = norm(smooth(bass, 3))
        self.high = norm(smooth(high, 3))
        # onset: picchi del flusso spettrale sopra soglia adattiva
        f = smooth(flux, 2)
        thr = smooth(f, 24) * 1.35 + 1e-6
        onset = np.zeros(n, bool)
        last = -99
        for i in range(1, n - 1):
            if f[i] > thr[i] and f[i] >= f[i - 1] and f[i] >= f[i + 1] and i - last > 4:
                onset[i] = True; last = i
        self.onset_frames = np.nonzero(onset)[0]
        bonset = np.zeros(n, bool); last = -99
        bf = smooth(bflux, 2); bthr = smooth(bf, 24) * 1.6 + 1e-6
        for i in range(1, n - 1):
            if bf[i] > bthr[i] and bf[i] >= bf[i - 1] and bf[i] >= bf[i + 1] and i - last > 6:
                bonset[i] = True; last = i
        self.kick_frames = np.nonzero(bonset)[0]
        self.pulse = self._decay(self.onset_frames, n, 0.80)
        self.kick = self._decay(self.kick_frames, n, 0.85)
        self.n = n
        # contatore di colpi (per sequenze ritmiche)
        self.count = np.cumsum(onset)

    @staticmethod
    def _decay(idx, n, k):
        p = np.zeros(n, np.float32)
        p[idx] = 1
        out = np.zeros(n, np.float32)
        acc = 0
        for i in range(n):
            acc = max(p[i], acc * k)
            out[i] = acc
        return out

    def at(self, arr, t):
        i = int(t * FPS)
        return float(arr[min(max(i, 0), self.n - 1)])


AUD = None  # impostato nel processo principale (ereditato dai worker via fork)


# =============================================================================
#  testi (sottotitoli) — estratti dalla traccia mov_text del file audio
# =============================================================================
def parse_srt(txt):
    out = []
    for blk in re.split(r"\n\s*\n", txt.strip()):
        lines = blk.strip().splitlines()
        if len(lines) < 3:
            continue
        m = re.match(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", lines[1])
        if not m:
            continue
        g = list(map(int, m.groups()))
        a = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        b = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        out.append([a, b, " ".join(lines[2:]).strip()])
    return out


def load_lyrics(audio_path, srt_path=None):
    if srt_path and os.path.exists(srt_path):
        txt = open(srt_path, encoding="utf-8").read()
    else:
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", audio_path, "-map", "0:s:0", "-f", "srt", "-"],
                           capture_output=True)
        txt = r.stdout.decode("utf-8", "replace")
    cues = parse_srt(txt)
    clean = []
    for a, b, s in cues:
        if b - a < 0.05:          # indicazioni di scena "(Verse 1)", "[guitar solo]" ...
            continue
        if re.fullmatch(r"[\W_]+", s):
            continue
        clean.append([a, b, s])
    # la prima riga ha un tempo "di default" (0–10 s): la spostiamo sull'entrata della voce
    if clean and clean[0][0] < 1 and len(clean) > 1 and clean[1][0] > 15:
        clean[0][0], clean[0][1] = clean[1][0] - 8.6, clean[1][0] - 0.2
    # le durate "di default" da 10 s vengono accorciate
    for i, c in enumerate(clean):
        nxt = clean[i + 1][0] if i + 1 < len(clean) else c[1]
        if c[1] - c[0] > 6.5:
            c[1] = c[0] + 6.5
        c[1] = min(c[1], nxt if nxt > c[0] else c[1])
    return clean


def write_srt(cues, path):
    def ts(x):
        ms = int(round(x * 1000))
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
    with open(path, "w", encoding="utf-8") as f:
        for i, (a, b, s) in enumerate(cues, 1):
            f.write(f"{i}\n{ts(a)} --> {ts(b)}\n{s}\n\n")


# =============================================================================
#  struttura del brano
# =============================================================================
ACTS = [  # (inizio, fine, scena, cartello)
    (0.0, 62.0, "piazza", "I · LA PIAZZA"),
    (62.0, 92.0, "palazzo", "II · IL PALAZZO"),
    (92.0, 120.0, "circo", "III · IL CIRCO"),
    (120.0, 129.2, "tunnel_soft", "III · IL CIRCO"),
    (129.2, 157.0, "mare", "IV · IL MARE"),
    (157.0, 181.0, "notte", "V · LA NOTTE"),
    (181.0, 198.0, "tunnel", "VI · L'ASSOLO"),
    (198.0, 215.0, "caleido", "VI · L'ASSOLO"),
    (215.0, 235.0, "manichini", "VII · I MANICHINI"),
    (235.0, 300.0, "finale", "VIII · FINALE"),
]
XFADE = 1.1


# =============================================================================
#  ASSET STATICI (costruiti una volta per processo)
# =============================================================================
_CACHE = {}


def cached(fn):
    def w(*a):
        k = (fn.__name__,) + a
        if k not in _CACHE:
            _CACHE[k] = fn(*a)
        return _CACHE[k]
    return w


def facade_tex(cols, rows, cw, rh, wall, shade, hole, cornice=True, k=2, deep=None):
    """facciata ad archi (texture piatta, poi deformata in prospettiva)"""
    W_, H_ = cols * cw, rows * rh + (rh // 2 if cornice else 0)
    def draw(im, k):
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, W_ * k, H_ * k], fill=wall + (255,))
        y0 = (rh // 2) * k if cornice else 0
        if cornice:
            d.rectangle([0, 0, W_ * k, int(rh * 0.18) * k], fill=shade + (255,))
            d.rectangle([0, int(rh * 0.40) * k, W_ * k, int(rh * 0.44) * k], fill=shade + (255,))
        for r in range(rows):
            for c in range(cols):
                x0 = (c * cw + cw * 0.17) * k
                x1 = (c * cw + cw * 0.83) * k
                ya = y0 + (r * rh + rh * 0.12) * k
                yb = y0 + ((r + 1) * rh) * k if r == rows - 1 else y0 + (r * rh + rh * 0.88) * k
                d.polygon(arch_poly(x0, ya, x1, yb), fill=hole + (255,))
                if deep:  # luce interna radente
                    d.polygon(arch_poly(x0 + (x1 - x0) * 0.55, ya + (x1 - x0) * 0.3, x1, yb), fill=deep + (255,))
            if r < rows - 1:
                d.rectangle([0, y0 + ((r + 1) * rh - 3) * k, W_ * k, y0 + ((r + 1) * rh + 2) * k],
                            fill=shade + (255,))
    return supersample(W_, H_, draw, k)


def arch_rects(cols, rows, cw, rh, cornice=True):
    y0 = rh // 2 if cornice else 0
    out = []
    for r in range(rows):
        for c in range(cols):
            x0 = c * cw + cw * 0.17; x1 = c * cw + cw * 0.83
            ya = y0 + r * rh + rh * 0.12
            yb = y0 + ((r + 1) * rh if r == rows - 1 else r * rh + rh * 0.88)
            out.append((r, c, arch_poly(x0, ya, x1, yb, 10)))
    return out


# ---- PIAZZA METAFISICA -------------------------------------------------------
PZ = dict(hy=400, vpx=1000)


@cached
def piazza_static(variant="dusk"):
    hy, vpx = PZ["hy"], PZ["vpx"]
    if variant == "dusk":
        sky = [(0, (12, 40, 44)), (0.35, (32, 84, 74)), (0.75, (120, 140, 96)), (1.0, (240, 176, 84))]
        ground = [(0, (196, 128, 56)), (1, (128, 70, 30))]
    elif variant == "red":
        sky = [(0, (30, 8, 18)), (0.45, (110, 24, 30)), (0.85, (220, 90, 50)), (1.0, (250, 170, 90))]
        ground = [(0, (150, 70, 40)), (1, (70, 28, 20))]
    else:  # night
        sky = [(0, (4, 6, 18)), (0.5, (14, 24, 48)), (0.9, (40, 52, 78)), (1.0, (90, 80, 90))]
        ground = [(0, (70, 52, 46)), (1, (24, 18, 18))]
    arr = np.zeros((WH, WW, 3), np.float32)
    arr[:hy] = vgrad(WW, hy, sky)
    arr[hy:] = vgrad(WW, WH - hy, ground)
    # alone del sole basso dietro l'orizzonte
    yy, xx = np.mgrid[0:WH, 0:WW]
    glow = np.exp(-(((xx - 1150) / 520.0) ** 2 + ((yy - hy) / 120.0) ** 2))
    tint = (255, 190, 110) if variant != "night" else (60, 70, 110)
    arr += glow[..., None] * np.array(tint, np.float32) * (0.35 if variant != "red" else 0.25)
    im = to_img(arr).convert("RGBA")
    d = ImageDraw.Draw(im)
    dark = 0.55 if variant != "night" else 0.25
    # linee di fuga sul selciato
    for i in range(-8, 12):
        x = vpx + i * 420
        d.line([(vpx, hy), (vpx + (x - vpx) * 4, WH + 800)], fill=(0, 0, 0, 16), width=2)
    # muro basso di fondo + ciminiera + torre
    wallc = lerpc((140, 56, 36), (20, 12, 12), 1 - dark)
    d.rectangle([560, hy - 22, WW, hy + 2], fill=wallc + (255,))
    d.rectangle([600, hy - 26, WW, hy - 21], fill=lerpc(wallc, (0, 0, 0), .3) + (255,))
    d.rectangle([1420, hy - 170, 1440, hy - 20], fill=lerpc((110, 60, 50), (10, 8, 10), 1 - dark) + (255,))
    # torre rossa a tamburi colonnati
    tx = 1250
    tiers = [(70, 70), (60, 55), (50, 48), (40, 40), (26, 30)]
    y = hy - 20
    base = lerpc((176, 62, 40), (30, 14, 16), 1 - dark)
    for i, (rw, th) in enumerate(tiers):
        d.rectangle([tx - rw, y - th, tx + rw, y], fill=base + (255,))
        d.rectangle([tx - rw, y - th, tx - rw * 0.35, y], fill=lerpc(base, (0, 0, 0), .35) + (255,))
        for c in range(-3, 4):
            cx = tx + c * rw / 3.6
            d.rectangle([cx - 3, y - th + 8, cx + 3, y - 4], fill=lerpc(base, (0, 0, 0), .55) + (255,))
        d.rectangle([tx - rw - 4, y - th - 4, tx + rw + 4, y - th], fill=lerpc(base, (255, 220, 180), .25) + (255,))
        y -= th + 4
    d.rectangle([tx - 10, y - 18, tx + 10, y], fill=base + (255,))
    PZ["flag_top"] = (tx, y - 18)

    # arcate a sinistra (facciata in prospettiva)
    wall = lerpc((236, 205, 140), (70, 60, 70), 1 - dark)
    shade = lerpc((176, 126, 70), (40, 34, 44), 1 - dark)
    tex = facade_tex(9, 2, 200, 260, wall, shade, (32, 22, 18), deep=lerpc((70, 40, 24), (20, 16, 20), 1 - dark))
    u = 0.80
    quad = [(-160, 30), (lerp(-160, vpx, u), lerp(30, hy, u)),
            (lerp(-160, vpx, u), lerp(700, hy, u)), (-160, 700)]
    warp_onto(im, tex, quad)
    # testata dell'edificio (faccia scura)
    x1 = quad[1][0]
    d.polygon([(x1, quad[1][1]), (x1 + 36, quad[1][1] + 6), (x1 + 36, quad[2][1] - 2), (x1, quad[2][1])],
              fill=lerpc(shade, (0, 0, 0), .45) + (255,))
    # ombra lunga dell'arcata sul selciato
    d.polygon([(x1, quad[2][1]), (x1 + 36, quad[2][1] - 2), (x1 + 420, quad[2][1] + 40), (-160, 1100)],
              fill=(30, 16, 10, 120))
    # edificio in ombra a destra
    bc = lerpc((58, 36, 30), (10, 8, 12), 1 - dark)
    d.polygon([(1440, 0), (1600, 0), (1600, 680), (1400, 680), (1380, 470), (1440, 455)], fill=bc + (255,))
    for i in range(3):
        y0 = 120 + i * 120
        d.polygon(arch_poly(1475, y0, 1545, y0 + 90), fill=lerpc(bc, (0, 0, 0), .5) + (255,))
    # piedistallo con statua (busto-manichino) e sua ombra
    px, pb = 540, 560
    d.polygon([(px + 60, pb), (px + 120, pb), (px + 700, pb + 70), (px + 640, pb + 80)], fill=(30, 16, 10, 140))
    d.rectangle([px - 60, pb - 150, px + 60, pb], fill=wall + (255,))
    d.rectangle([px + 20, pb - 150, px + 60, pb], fill=shade + (255,))
    d.rectangle([px - 70, pb - 162, px + 70, pb - 148], fill=lerpc(wall, (255, 255, 255), .2) + (255,))
    d.ellipse([px - 26, pb - 268, px + 26, pb - 196], fill=wall + (255,))
    d.chord([px - 26, pb - 268, px + 26, pb - 196], 270, 90, fill=shade + (255,))
    d.polygon([(px - 50, pb - 162), (px + 50, pb - 162), (px + 34, pb - 200), (px - 34, pb - 200)], fill=wall + (255,))
    d.polygon([(px + 10, pb - 162), (px + 50, pb - 162), (px + 34, pb - 200), (px + 10, pb - 200)], fill=shade + (255,))
    d.line([(px - 26, pb - 232), (px + 26, pb - 232)], fill=shade + (255,), width=2)
    d.line([(px, pb - 268), (px, pb - 196)], fill=shade + (255,), width=2)
    # due figurine lontane con ombre lunghissime
    for fx, fh in ((840, 34), (862, 30)):
        d.polygon([(fx - 2, hy + 60), (fx + 2, hy + 60), (fx + 160, hy + 70), (fx + 150, hy + 72)], fill=(30, 16, 10, 150))
        d.ellipse([fx - 4, hy + 52 - fh, fx + 4, hy + 60 - fh], fill=INK + (255,))
        d.polygon([(fx - 5, hy + 60 - fh + 8), (fx + 5, hy + 60 - fh + 8), (fx + 4, hy + 60), (fx - 4, hy + 60)], fill=INK + (255,))
    return im


def draw_train(d, t, hy, color, smoke):
    x = 1700 - ((t * 34) % 1500)
    y = hy - 22
    d.rectangle([x, y - 16, x + 34, y], fill=color)
    d.rectangle([x + 22, y - 24, x + 28, y - 16], fill=color)
    for i in range(1, 5):
        d.rectangle([x + 36 + (i - 1) * 30, y - 13, x + 62 + (i - 1) * 30, y], fill=color)
    for i in range(10):
        a = (t * 1.3 + i * 0.37) % 3.7
        r = 3 + a * 6
        sx = x + 25 + a * 28 + 6 * math.sin(i)
        sy = y - 28 - a * 22
        al = int(120 * (1 - a / 3.7) ** 1.5)
        d.ellipse([sx - r, sy - r * .7, sx + r, sy + r * .7], fill=smoke + (al,))


def draw_flag(d, base, t, col):
    x, y = base
    d.line([(x, y), (x, y - 46)], fill=(40, 20, 16, 255), width=3)
    pts = []
    for i in range(9):
        u = i / 8
        pts.append((x + u * 52, y - 46 + 6 * math.sin(t * 5 - u * 4) * u))
    for i in range(8, -1, -1):
        u = i / 8
        pts.append((x + u * 52, y - 26 + 6 * math.sin(t * 5 - u * 4) * u))
    d.polygon(pts, fill=col)


def girl_hoop(d, x, y, s, t, col, shcol):
    ph = t * 9
    d.polygon([(x, y), (x + 4, y), (x - 220 * s, y + 30 * s), (x - 230 * s, y + 26 * s)], fill=shcol)
    d.ellipse([x - 6 * s, y - 62 * s, x + 6 * s, y - 50 * s], fill=col)
    d.polygon([(x - 2 * s, y - 50 * s), (x + 3 * s, y - 50 * s), (x + 12 * s, y - 24 * s), (x - 10 * s, y - 24 * s)], fill=col)
    d.line([(x, y - 46 * s), (x + 22 * s, y - 38 * s)], fill=col, width=max(1, int(2 * s)))
    d.line([(x - 2 * s, y - 24 * s), (x - 2 * s + 9 * s * math.sin(ph), y)], fill=col, width=max(1, int(3 * s)))
    d.line([(x + 2 * s, y - 24 * s), (x + 2 * s - 9 * s * math.sin(ph), y)], fill=col, width=max(1, int(3 * s)))
    d.ellipse([x + 22 * s, y - 34 * s, x + 50 * s, y], outline=col, width=max(1, int(2 * s)))


def render_piazza(t, variant="dusk", extra=None):
    hy = PZ["hy"]
    im = piazza_static(variant).copy()
    d = ImageDraw.Draw(im)
    night = variant == "night"
    draw_train(d, t, hy, (36, 22, 18, 255) if not night else (10, 10, 14, 255),
               (240, 230, 210) if not night else (120, 120, 140))
    draw_flag(d, PZ["flag_top"], t, (190, 40, 34, 255) if not night else (80, 20, 24, 255))
    # ombra dell'edificio di destra che si allunga col tempo
    L = 180 + 8 * t if variant == "dusk" else 520
    sh = [(1400, 680), (1380, 470), (1380 - L, 470 + L * 0.12), (1380 - L * 1.25, 680 + 30)]
    d.polygon(sh, fill=(26, 14, 10, 150 if not night else 120))
    if variant == "dusk" and 34 < t < 58:  # bambina col cerchio
        u = (t - 34) / 24
        girl_hoop(d, lerp(1300, 700, u), 520 + 40 * u, 1.0 + 0.4 * u, t, (24, 14, 12, 255), (24, 14, 12, 130))
    if extra:
        extra(im, d, t)
    a = np.asarray(im.convert("RGB"), np.float32)
    return a


# ---- PALAZZO RAZIONALISTA ("Colosseo quadrato") -----------------------------
PL = {}


@cached
def palazzo_static(night=False):
    hy = 470
    if not night:
        sky = [(0, (14, 34, 82)), (0.55, (60, 96, 140)), (1, (226, 206, 160))]
        grd = [(0, (214, 196, 160)), (1, (150, 120, 84))]
    else:
        sky = [(0, (4, 4, 14)), (0.6, (16, 14, 40)), (1, (60, 30, 50))]
        grd = [(0, (60, 40, 40)), (1, (16, 10, 12))]
    arr = np.zeros((WH, WW, 3), np.float32)
    arr[:hy] = vgrad(WW, hy, sky)
    arr[hy:] = vgrad(WW, WH - hy, grd)
    im = to_img(arr).convert("RGBA")
    # pavimento a griglia razionalista in prospettiva
    k = 2
    gt = Image.new("RGBA", (1200 * k, 1200 * k), (0, 0, 0, 0))
    gd = ImageDraw.Draw(gt)
    for i in range(0, 1201, 100):
        gd.line([(i * k, 0), (i * k, 1200 * k)], fill=(60, 40, 30, 90 if not night else 60), width=3)
        gd.line([(0, i * k), (1200 * k, i * k)], fill=(60, 40, 30, 90 if not night else 60), width=3)
    gt = gt.resize((1200, 1200), Image.LANCZOS)
    warp_onto(im, gt, [(500, hy), (1100, hy), (2600, WH + 300), (-1000, WH + 300)])
    d = ImageDraw.Draw(im)
    # edificio: facciata frontale 9x6 archi + fianco in scorcio
    if not night:
        wall, shade, hole = (240, 232, 214), (186, 176, 158), (38, 34, 40)
        side_w, side_s = (176, 164, 146), (130, 120, 108)
    else:
        wall, shade, hole = (110, 100, 110), (80, 72, 86), (12, 10, 16)
        side_w, side_s = (60, 54, 66), (44, 40, 50)
    cw, rh = 120, 130
    front = facade_tex(9, 6, cw, rh, wall, shade, hole)
    side = facade_tex(4, 6, cw, rh, side_w, side_s, hole)
    fx0, fx1, ytop, ybot = 420, 1160, 70, hy - 20
    Hf = warp_onto(im, front, [(fx0, ytop), (fx1, ytop + 8), (fx1, ybot + 4), (fx0, ybot)])
    Hs = warp_onto(im, side, [(fx1, ytop + 8), (fx1 + 170, ytop + 46), (fx1 + 170, ybot - 4), (fx1, ybot + 4)])
    # coronamento
    d.polygon([(fx0 - 6, ytop - 22), (fx1 + 4, ytop - 14), (fx1 + 4, ytop + 8), (fx0 - 6, ytop)], fill=wall + (255,))
    d.polygon([(fx1 + 4, ytop - 14), (fx1 + 174, ytop + 28), (fx1 + 174, ytop + 46), (fx1 + 4, ytop + 8)], fill=side_s + (255,))
    # podio e scalinata
    for i in range(6):
        y = ybot + 4 + i * 4
        d.rectangle([fx0 - 40 - i * 14, y, fx1 + 190 + i * 10, y + 4], fill=lerpc(wall, shade, (i % 2) * 0.6) + (255,))
    # ombra portata
    d.polygon([(fx0 - 120, ybot + 28), (fx0 - 40, ybot + 4), (fx0 - 420, WH), (fx0 - 760, WH)], fill=(30, 20, 30, 90))
    # statue agli angoli
    for sx in (fx0 - 60, fx0 + 130, fx1 - 130, fx1 + 120):
        y = ybot + 26
        d.rectangle([sx - 18, y - 40, sx + 18, y], fill=wall + (255,))
        d.ellipse([sx - 7, y - 112, sx + 7, y - 96], fill=shade + (255,))
        d.polygon([(sx - 12, y - 96), (sx + 12, y - 96), (sx + 9, y - 40), (sx - 9, y - 40)], fill=shade + (255,))
        d.polygon([(sx + 4, y - 40), (sx + 70, y - 30), (sx + 60, y - 26)], fill=(30, 20, 30, 80))
    PL["Hf"] = Hf; PL["arches"] = arch_rects(9, 6, cw, rh); PL["hy"] = hy
    return im


def render_palazzo(t, night=False, lit_pattern=True, extra=None):
    im = palazzo_static(night).copy()
    hy = PL["hy"]
    Hf = PL["Hf"]
    L = Image.new("RGB", im.size, (0, 0, 0))
    ld = ImageDraw.Draw(L)
    arr = None
    if lit_pattern:
        cnt = AUD.at(AUD.count, t) if AUD else int(t * 2)
        pul = AUD.at(AUD.pulse, t) if AUD else 0.5
        for r, c, poly in PL["arches"]:
            mode = int(cnt // 16) % 4
            if mode == 0:
                on = ((c + r) % 9) == int(cnt) % 9
            elif mode == 1:
                on = c == int(cnt) % 9 or c == 8 - int(cnt) % 9
            elif mode == 2:
                on = r == 5 - int(cnt) % 6
            else:
                on = hrand(r, c, int(cnt)) < 0.22
            if on:
                pp = [proj(Hf, x, y) for x, y in poly]
                col = (255, 196, 90) if not night else (255, 170, 70)
                ld.polygon(pp, fill=tuple(int(v * (0.55 + 0.45 * pul)) for v in col))
    if extra:
        extra(im, ImageDraw.Draw(im), t)
    arr = np.asarray(im.convert("RGB"), np.float32)
    add_light(arr, L, 0, 1.0)
    add_light(arr, L, 30, 0.9)
    return arr


# ---- CIRCO / PARATA FELLINIANA ----------------------------------------------
def foot_points():
    p = [(0.30, 0.00), (0.31, 0.30), (0.27, 0.55), (0.22, 0.70), (0.19, 0.80), (0.22, 0.89), (0.32, 0.92),
         (0.50, 0.87), (0.68, 0.92), (0.85, 0.93), (0.97, 0.92), (0.99, 0.86), (0.90, 0.82), (0.72, 0.75),
         (0.56, 0.63), (0.49, 0.50), (0.48, 0.25), (0.51, 0.00)]
    return chaikin(p, 3)


@cached
def foot_sprite(kind="gold"):
    w, h = 380, 380
    k = 2
    pts = [(x * w * k, y * h * k) for x, y in foot_points()]
    mask = Image.new("L", (w * k, h * k), 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    xs = np.linspace(0, 1, w * k)[None, :]
    ys = np.linspace(0, 1, h * k)[:, None]
    shade = 0.45 + 0.55 * np.cos((xs - 0.40) * 5.0 + ys * 2.0) ** 2 * (1 - 0.3 * ys)
    if kind == "gold":
        c1, c2 = np.array([110, 66, 16]), np.array([255, 222, 140])
    else:  # carne/marmo: "soft and real"
        c1, c2 = np.array([120, 70, 64]), np.array([250, 210, 190])
    col = c1[None, None, :] + (c2 - c1)[None, None, :] * np.clip(shade, 0, 1)[..., None]
    rgba = np.dstack([col, np.asarray(mask)]).astype(np.uint8)
    im = Image.fromarray(rgba, "RGBA")
    d = ImageDraw.Draw(im)
    # freccia di Paride nel tallone
    a, b = (0.0 * w * k, 0.62 * h * k), (0.30 * w * k, 0.80 * h * k)
    d.line([a, b], fill=(60, 30, 20, 255), width=5 * k)
    for s in (-1, 1):
        d.polygon([a, (a[0] - 30 * k, a[1] - 8 * k + s * 14 * k), (a[0] + 22 * k, a[1] + 16 * k + s * 6 * k)],
                  fill=(200, 40, 34, 255))
    # goccia rossa
    d.ellipse([0.26 * w * k, 0.84 * h * k, 0.26 * w * k + 10 * k, 0.84 * h * k + 16 * k], fill=(190, 20, 24, 255))
    return im.resize((w, h), Image.LANCZOS)


def paste_statue(im, t, cx, base_y, height, soft=0.0, spin=0.6):
    g = foot_sprite("gold")
    if soft > 0.01:
        f = foot_sprite("flesh")
        g = Image.blend(g, f, clamp(soft))
    sc = height / g.height
    ang = 0.6 * math.sin(t * spin * 0.6)
    cs = math.cos(ang)
    wx = max(0.12, abs(cs)) * g.width * sc
    spr = g.resize((max(2, int(wx)), int(g.height * sc)), Image.BILINEAR)
    if cs < 0:
        spr = ImageOps.mirror(spr)
    # piedistallo
    d = ImageDraw.Draw(im)
    pw = height * 0.42
    d.rectangle([cx - pw, base_y, cx + pw, base_y + height * 0.32], fill=(232, 220, 196, 255))
    d.rectangle([cx + pw * 0.35, base_y, cx + pw, base_y + height * 0.32], fill=(170, 156, 136, 255))
    d.rectangle([cx - pw - 8, base_y - 8, cx + pw + 8, base_y + 4], fill=(250, 240, 220, 255))
    im.alpha_composite(spr, (int(cx - spr.width / 2), int(base_y - spr.height + 4)))
    # riflesso speculare che scorre
    return (cx + math.sin(ang) * height * 0.25, base_y - height * 0.5)


def figure(d, x, y, h, kind, ph, col, rim=None):
    """silhouette della parata (clown, cilindro, dama, trampoli, tuba, bambino)"""
    sw = math.sin(ph)
    lw = max(2, int(h * 0.05))
    if kind == "stilt":
        hip = y - h * 0.62
        d.line([(x, hip), (x + h * 0.08 * sw, y)], fill=col, width=lw)
        d.line([(x, hip), (x - h * 0.08 * sw, y)], fill=col, width=lw)
        body_top = hip - h * 0.25
        d.polygon([(x - h * 0.07, body_top), (x + h * 0.07, body_top), (x + h * 0.09, hip), (x - h * 0.09, hip)], fill=col)
        d.ellipse([x - h * 0.045, body_top - h * 0.09, x + h * 0.045, body_top], fill=col)
        d.rectangle([x - h * 0.035, body_top - h * 0.17, x + h * 0.035, body_top - h * 0.08], fill=col)
        d.line([(x - h * 0.07, body_top + 4), (x - h * 0.2, body_top - h * 0.1 + 6 * sw)], fill=col, width=lw)
        d.line([(x + h * 0.07, body_top + 4), (x + h * 0.2, body_top - h * 0.1 - 6 * sw)], fill=col, width=lw)
        return
    s = 0.62 if kind == "child" else 1.0
    hh = h * s
    hip = y - hh * 0.45
    sh = y - hh * 0.80
    bob = abs(sw) * hh * 0.02
    hip -= bob; sh -= bob
    d.line([(x, hip), (x + hh * 0.12 * sw, y)], fill=col, width=lw)
    d.line([(x, hip), (x - hh * 0.12 * sw, y)], fill=col, width=lw)
    if kind == "lady":
        d.polygon([(x - hh * 0.06, sh), (x + hh * 0.06, sh), (x + hh * 0.2, y - hh * 0.06), (x - hh * 0.2, y - hh * 0.06)], fill=col)
        d.line([(x + hh * 0.05, sh + 6), (x + hh * 0.16, sh - hh * 0.25)], fill=col, width=max(1, lw // 2))
        d.pieslice([x - hh * 0.06, sh - hh * 0.42, x + hh * 0.38, sh - hh * 0.12], 180, 360, fill=col)
    elif kind == "clown":
        d.ellipse([x - hh * 0.14, sh - 4, x + hh * 0.14, hip + hh * 0.06], fill=col)
        d.polygon([(x - hh * 0.05, sh - hh * 0.14), (x + hh * 0.05, sh - hh * 0.14), (x + hh * 0.01, sh - hh * 0.36)], fill=col)
        d.ellipse([x - hh * 0.09, y - hh * 0.04, x + hh * 0.02, y + hh * 0.01], fill=col)
        d.ellipse([x - hh * 0.02, y - hh * 0.04, x + hh * 0.11, y + hh * 0.01], fill=col)
    else:
        d.polygon([(x - hh * 0.08, sh), (x + hh * 0.08, sh), (x + hh * 0.06, hip), (x - hh * 0.06, hip)], fill=col)
    d.ellipse([x - hh * 0.055, sh - hh * 0.14, x + hh * 0.055, sh - hh * 0.02], fill=col)
    if kind == "tophat":
        d.rectangle([x - hh * 0.045, sh - hh * 0.26, x + hh * 0.045, sh - hh * 0.12], fill=col)
        d.rectangle([x - hh * 0.08, sh - hh * 0.13, x + hh * 0.08, sh - hh * 0.11], fill=col)
    if kind == "tuba":
        d.ellipse([x + hh * 0.02, sh - hh * 0.05, x + hh * 0.26, sh + hh * 0.19], outline=col, width=lw)
        d.ellipse([x + hh * 0.08, sh + hh * 0.01, x + hh * 0.2, sh + hh * 0.13], fill=col)
    if kind == "child":
        d.ellipse([x + hh * 0.1, y - hh * 0.4, x + hh * 0.5, y], outline=col, width=max(1, lw // 2))
    if kind in ("tophat", "clown", "acrobat"):
        up = kind == "acrobat"
        d.line([(x - hh * 0.07, sh + 4), (x - hh * 0.17, sh - (hh * 0.2 if up else -hh * 0.2) + 5 * sw)], fill=col, width=lw)
        d.line([(x + hh * 0.07, sh + 4), (x + hh * 0.17, sh - (hh * 0.2 if up else -hh * 0.2) - 5 * sw)], fill=col, width=lw)
    if rim:
        d.line([(x + hh * 0.05, sh - hh * 0.1), (x + hh * 0.07, hip)], fill=rim, width=max(1, lw // 2))


KINDS = ["clown", "tophat", "lady", "stilt", "tuba", "child", "acrobat", "clown", "lady", "tophat", "tuba",
         "stilt", "acrobat", "child", "tophat", "clown"]


def draw_parade(im, t, cx, cy, rx, ry, base_h, front, col=(16, 10, 14, 255), rim=(255, 190, 120, 200), n=16):
    d = ImageDraw.Draw(im)
    items = []
    for i in range(n):
        a = t * 0.16 + i * 2 * math.pi / n
        sa = math.sin(a)
        if (sa > 0) != front:
            continue
        x = cx + rx * math.cos(a)
        y = cy + ry * sa
        depth = 0.72 + 0.28 * (sa + 1) / 2
        items.append((y, x, depth, KINDS[i % len(KINDS)], i))
    for y, x, depth, kind, i in sorted(items):
        c = col if front else tuple(int(v * 0.9) for v in col[:3]) + (255,)
        figure(d, x, y, base_h * depth, kind, t * 7 + i, c, rim if front else None)


def string_lights(L, d_base, t, garlands, pulse, seed=0, base=(255, 196, 110)):
    """ghirlande di lampadine (catenarie). L = layer luce additivo"""
    ld = ImageDraw.Draw(L)
    for gi, (x0, y0, x1, y1, sag, n) in enumerate(garlands):
        pts = []
        for i in range(n + 1):
            u = i / n
            x = lerp(x0, x1, u)
            y = lerp(y0, y1, u) + sag * 4 * u * (1 - u)
            pts.append((x, y))
        d_base.line(pts, fill=(20, 14, 12, 255), width=2)
        for i, (x, y) in enumerate(pts[1:-1]):
            tw = 0.55 + 0.45 * math.sin(t * 3 + i * 1.7 + gi)
            if hrand(seed, gi, i, int(t * 6)) < 0.15 * pulse:
                tw = 1.4
            hue = (i + gi) % 4
            c = [(255, 200, 120), (255, 120, 90), (255, 230, 170), (140, 200, 255)][hue] if seed else base
            r = 3
            d_base.ellipse([x - r, y - r, x + r, y + r], fill=c + (255,))
            ld.ellipse([x - 7, y - 7, x + 7, y + 7], fill=tuple(int(v * tw * 0.6) for v in c))


def spotlights(L, t, srcs, pulse, color=(255, 230, 180)):
    ld = ImageDraw.Draw(L)
    for i, (sx, sy, ln, wid, sp, ph) in enumerate(srcs):
        a = math.pi / 2 + 0.6 * math.sin(t * sp + ph)
        if sy < 0:
            dx, dy = math.cos(a), math.sin(a)
        else:
            dx, dy = math.cos(a), -math.sin(a)
        ex, ey = sx + dx * ln, sy + dy * ln
        nx, ny = -dy, dx
        inten = 0.20 + 0.25 * pulse
        c = tuple(int(v * inten) for v in color)
        ld.polygon([(sx, sy), (ex + nx * wid, ey + ny * wid), (ex - nx * wid, ey - ny * wid)], fill=c)
        c2 = tuple(int(v * inten * 0.8) for v in color)
        ld.polygon([(sx, sy), (ex + nx * wid * 0.4, ey + ny * wid * 0.4), (ex - nx * wid * 0.4, ey - ny * wid * 0.4)], fill=c2)


def confetti(d, t, n, amount, seed=1, area=(0, 0, WW, WH)):
    if amount <= 0.01:
        return
    cols = [(232, 182, 72), (200, 50, 40), (240, 230, 210), (60, 120, 160), (230, 120, 150)]
    for i in range(int(n * amount)):
        r1, r2, r3 = hrand(seed, i, 1), hrand(seed, i, 2), hrand(seed, i, 3)
        sp = 40 + 60 * r2
        y = area[1] - 40 + ((t * sp + r1 * 2000) % (area[3] - area[1] + 80))
        x = area[0] + r3 * (area[2] - area[0]) + 30 * math.sin(t * (1 + r2) + i)
        ang = t * (3 + 5 * r1) + i
        w_ = 6 * abs(math.cos(ang)) + 1
        c = cols[i % len(cols)]
        d.rectangle([x - w_, y - 3, x + w_, y + 3], fill=c + (255,))


@cached
def circo_static():
    sky = [(0, (6, 4, 14)), (0.6, (26, 10, 30)), (1, (90, 28, 36))]
    arr = np.zeros((WH, WW, 3), np.float32)
    hy = 430
    arr[:hy] = vgrad(WW, hy, sky)
    arr[hy:] = vgrad(WW, WH - hy, [(0, (70, 26, 24)), (1, (22, 8, 10))])
    im = to_img(arr).convert("RGBA")
    d = ImageDraw.Draw(im)
    # stelle
    for i in range(220):
        x, y = hrand(9, i) * WW, hrand(8, i) * hy * 0.8
        b = int(80 + 170 * hrand(7, i))
        d.point((x, y), fill=(b, b, int(b * 0.9), 255))
    # tendone a strisce sull'orizzonte
    cx, base = 800, hy + 10
    top = (cx, 150)
    n = 14
    for i in range(n):
        x0 = cx - 380 + 760 * i / n
        x1 = cx - 380 + 760 * (i + 1) / n
        c = (176, 34, 36) if i % 2 == 0 else (236, 222, 196)
        d.polygon([top, (x0, base - 120), (x1, base - 120)], fill=c + (255,))
        d.polygon([(x0, base - 120), (x1, base - 120), (x1, base), (x0, base)], fill=lerpc(c, (0, 0, 0), .35) + (255,))
        d.pieslice([x0, base - 140, x1, base - 100], 0, 180, fill=c + (255,))
    d.rectangle([cx - 60, base - 100, cx + 60, base], fill=(20, 8, 8, 255))
    d.line([top, (cx, 100)], fill=(30, 20, 20, 255), width=4)
    # pista
    d.ellipse([200, 520, 1400, 700], fill=(120, 40, 30, 255))
    d.ellipse([220, 530, 1380, 690], fill=(170, 90, 50, 255))
    d.ellipse([230, 536, 1370, 684], outline=(240, 226, 200, 255), width=6)
    return im


def render_circo(t, soft=0.0):
    im = circo_static().copy()
    pul = AUD.at(AUD.pulse, t) if AUD else 0.5
    kick = AUD.at(AUD.kick, t) if AUD else 0.5
    L = Image.new("RGB", im.size, (0, 0, 0))
    d = ImageDraw.Draw(im)
    string_lights(L, d, t, [(-40, 40, 820, 120, 120, 26), (780, 120, 1640, 30, 130, 26),
                            (-40, 200, 1640, 210, 90, 44)], pul, seed=3)
    draw_parade(im, t, 800, 610, 520, 70, 150, front=False)
    paste_statue(im, t, 800, 560, 300 + 10 * kick, soft=soft)
    draw_parade(im, t, 800, 610, 520, 70, 150, front=True)
    spotlights(L, t, [(200, -40, 900, 160, 0.5, 0), (1400, -40, 900, 160, 0.42, 2), (800, -60, 800, 120, 0.3, 1)], pul)
    confetti(ImageDraw.Draw(im), t, 160, 0.3 + 0.7 * pul)
    arr = np.asarray(im.convert("RGB"), np.float32)
    add_light(arr, L, 22, 1.0)
    add_light(arr, L, 0, 0.5)
    return arr


# ---- IL MARE (nave nella notte) ---------------------------------------------
@cached
def ship_sprite():
    w, h = 1300, 520
    def draw(im, k):
        d = ImageDraw.Draw(im)
        S = lambda pts: [(x * k, y * k) for x, y in pts]
        # fumaioli
        for fx in (560, 820):
            d.polygon(S([(fx, 60), (fx + 110, 60), (fx + 100, 250), (fx + 10, 250)]), fill=(236, 226, 206, 255))
            d.polygon(S([(fx, 60), (fx + 110, 60), (fx + 108, 100), (fx + 2, 100)]), fill=(180, 40, 36, 255))
            d.polygon(S([(fx + 2, 100), (fx + 108, 100), (fx + 106, 122), (fx + 4, 122)]), fill=(30, 110, 70, 255))
        # alberi
        d.line(S([(260, 40), (260, 250)]), fill=(30, 30, 40, 255), width=5 * k)
        d.line(S([(1120, 70), (1120, 250)]), fill=(30, 30, 40, 255), width=5 * k)
        # sovrastrutture a gradoni
        tiers = [(300, 1150, 250, 300), (340, 1100, 210, 250), (420, 1010, 175, 210)]
        for x0, x1, y0, y1 in tiers:
            d.rectangle([x0 * k, y0 * k, x1 * k, y1 * k], fill=(232, 226, 214, 255))
            d.rectangle([x0 * k, (y1 - 6) * k, x1 * k, y1 * k], fill=(160, 156, 150, 255))
            for x in range(x0 + 14, x1 - 10, 22):
                d.rectangle([x * k, (y0 + 12) * k, (x + 12) * k, (y0 + 24) * k], fill=(255, 210, 120, 255))
        # scafo (prua a sinistra)
        hull = [(20, 300), (1270, 300), (1230, 470), (140, 470), (60, 380)]
        d.polygon(S(hull), fill=(22, 22, 30, 255))
        d.polygon(S([(140, 460), (1232, 460), (1228, 476), (146, 476)]), fill=(150, 30, 30, 255))
        for row, y in enumerate((330, 365, 400)):
            for x in range(110 + row * 20, 1220, 26):
                d.ellipse([x * k, y * k, (x + 8) * k, (y + 8) * k], fill=(255, 214, 130, 255))
    im = supersample(w, h, draw, 2)
    # festone di luci tra gli alberi
    d = ImageDraw.Draw(im)
    for seg in ((260, 40, 20, 300), (260, 40, 680, 60), (680, 60, 1120, 70), (1120, 70, 1270, 300)):
        x0, y0, x1, y1 = seg
        for i in range(24):
            u = i / 23
            x = lerp(x0, x1, u); y = lerp(y0, y1, u) + 30 * 4 * u * (1 - u)
            d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(255, 230, 170, 255))
    return im


@cached
def mare_sky():
    hy = 360
    arr = vgrad(WW, WH, [(0, (2, 4, 16)), (0.45, (10, 22, 52)), (0.53, (40, 56, 90)), (1, (2, 6, 18))])
    im = to_img(arr).convert("RGBA")
    d = ImageDraw.Draw(im)
    for i in range(320):
        x, y = hrand(5, i) * WW, hrand(6, i) * hy * 0.95
        b = int(70 + 185 * hrand(4, i) ** 2)
        d.point((x, y), fill=(b, b, b, 255))
    # luna con alone
    L = Image.new("RGB", im.size, 0)
    ImageDraw.Draw(L).ellipse([1180, 40, 1300, 160], fill=(255, 240, 210))
    a = np.asarray(im.convert("RGB"), np.float32)
    add_light(a, L, 60, 0.6)
    add_light(a, L, 0, 1.0)
    return to_img(a).convert("RGBA")


def render_mare(t, t0=129.2, t1=157.0):
    hy = 360
    im = mare_sky().copy()
    d = ImageDraw.Draw(im)
    pul = AUD.at(AUD.pulse, t) if AUD else 0.5
    L = Image.new("RGB", im.size, 0)
    ld = ImageDraw.Draw(L)
    # nave che scorre
    u = clamp((t - t0) / (t1 - t0 + 6))
    sp = ship_sprite()
    sx = int(lerp(WW + 80, -1100, u))
    sy = hy - 330
    im.alpha_composite(sp, (sx, sy))
    # bagliore delle luci della nave
    G = Image.new("RGB", im.size, 0)
    gd = ImageDraw.Draw(G)
    gd.rectangle([sx + 300, sy + 175, sx + 1150, sy + 300], fill=(90, 60, 20))
    gd.rectangle([sx + 110, sy + 330, sx + 1220, sy + 410], fill=(70, 46, 14))
    # rocchi di colonna ("salt and stone")
    for i, (cx, top, w_) in enumerate(((160, 260, 46), (300, 300, 40), (1480, 280, 50))):
        d.rectangle([cx - w_, top, cx + w_, hy + 40], fill=(196, 182, 160, 255))
        d.rectangle([cx + w_ * 0.2, top, cx + w_, hy + 40], fill=(120, 110, 104, 255))
        for k_ in range(-3, 4):
            d.line([(cx + k_ * w_ / 4, top), (cx + k_ * w_ / 4, hy + 40)], fill=(150, 138, 124, 255), width=2)
        d.polygon([(cx - w_ - 6, top), (cx + w_ + 6, top), (cx + w_ + 6, top - 10 - 8 * (i % 2)), (cx - w_ - 6, top - 4)], fill=(220, 206, 186, 255))
    # mare di plastica: fasce ondulate
    bands = 9
    for b in range(bands):
        v = b / (bands - 1)
        y0 = hy + 4 + (WH - hy) * (v ** 1.5)
        amp = 3 + 22 * v
        freq = 0.012 - 0.008 * v
        ph = t * (0.8 + 0.5 * v) + b * 1.3
        pts = [(x, y0 + amp * math.sin(x * freq + ph) + amp * 0.4 * math.sin(x * freq * 2.3 - ph * 1.3))
               for x in range(-20, WW + 41, 20)]
        base = lerpc((8, 22, 60), (4, 10, 34), v)
        d.polygon(pts + [(WW + 40, WH), (-20, WH)], fill=base + (255,))
        d.line(pts, fill=lerpc((90, 130, 200), (40, 70, 130), v) + (255,), width=2 + int(2 * v))
        # riflesso della luna e della nave
        for x, y in pts[::2]:
            if abs(x - 1240) < 60 + 40 * v:
                ld.line([(x - 12, y), (x + 12, y)], fill=(160, 150, 120), width=2)
            if sx + 150 < x < sx + 1200 and b < 6:
                ld.line([(x - 10, y + 2), (x + 10, y + 2)], fill=(150, 100, 40), width=2)
    # barchette con spettatori (omaggio)
    for i, bx in enumerate((260, 520, 980, 1300)):
        by = 600 + 10 * math.sin(t * 1.3 + i)
        d.polygon([(bx - 70, by - 18), (bx + 70, by - 18), (bx + 50, by + 6), (bx - 50, by + 6)], fill=(12, 10, 14, 255))
        for j in range(3):
            px = bx - 40 + j * 36
            hh = 46 + 8 * ((i + j) % 2)
            d.ellipse([px - 7, by - 18 - hh, px + 7, by - 18 - hh + 14], fill=(12, 10, 14, 255))
            d.polygon([(px - 10, by - 18 - hh + 12), (px + 10, by - 18 - hh + 12), (px + 12, by - 18), (px - 12, by - 18)], fill=(12, 10, 14, 255))
    # nebbia di Amarcord all'orizzonte
    arr = np.asarray(im.convert("RGB"), np.float32)
    fog = np.exp(-((np.arange(WH) - hy - 10) / 40.0) ** 2)[:, None, None]
    arr = arr * (1 - 0.35 * fog) + np.array([70, 80, 110], np.float32) * 0.35 * fog
    add_light(arr, L, 0, 1.0)
    add_light(arr, L, 26, 1.2 + 0.6 * pul)
    add_light(arr, G, 50, 0.8 + 0.5 * pul)
    return arr


# ---- TUNNEL DI ARCHI (assolo) -----------------------------------------------
def render_tunnel(t, energy=1.0):
    pul = AUD.at(AUD.pulse, t) if AUD else 0.5
    kick = AUD.at(AUD.kick, t) if AUD else 0.5
    rms = AUD.at(AUD.rms, t) if AUD else 0.6
    cnt = int(AUD.at(AUD.count, t)) if AUD else int(t * 2)
    im = Image.new("RGB", (WW, WH), (10, 6, 8))
    d = ImageDraw.Draw(im)
    cx = WW / 2 + 80 * math.sin(t * 0.37)
    cy = WH / 2 + 40 * math.sin(t * 0.23)
    speed = 0.35 + 0.9 * energy * rms
    z = t * speed
    pal = [CREAM, OCHRE, (40, 26, 22), REDM, (60, 96, 86), GOLD]
    if (cnt // 8) % 2:
        pal = [(20, 30, 40), CREAM, REDM, (30, 20, 18), GOLD, (230, 230, 220)]
    n = 30
    for i in range(0, n + 1):
        depth = i - (z % 1.0)
        s = 1.32 ** (-depth) * 1500
        if s < 3:
            continue
        hw = s * 0.5
        hh = s * 0.62
        rot = 0.08 * math.sin(t * 0.5 + i * 0.05)
        poly = arch_poly(-hw, -hh, hw, hh, 24)
        cr, sr = math.cos(rot), math.sin(rot)
        poly = [(cx + x * cr - y * sr, cy + 60 * (1 - min(1, s / 1500)) + x * sr + y * cr) for x, y in poly]
        idx = (i + int(z)) % len(pal)
        c = pal[idx]
        fade = clamp(1.6 - depth / n * 1.4)
        c = tuple(int(v * fade) for v in c)
        d.polygon(poly, fill=c)
    arr = np.asarray(im, np.float32)
    # bagliore centrale a tempo
    L = Image.new("RGB", im.size, 0)
    ImageDraw.Draw(L).ellipse([cx - 60, cy - 30, cx + 60, cy + 90], fill=(255, 200, 120))
    add_light(arr, L, 120, 0.6 + 1.2 * kick)
    arr *= 0.85 + 0.3 * pul
    return arr


def render_caleido(t):
    a = render_palazzo(t, night=True)
    pul = AUD.at(AUD.pulse, t) if AUD else 0.5
    cnt = int(AUD.at(AUD.count, t)) if AUD else int(t * 2)
    # specchio razionalista: simmetria assiale che cambia sui colpi
    mode = (cnt // 4) % 3
    c = WW // 2
    if mode == 0:
        left = a[:, c - 800:c]
        a = np.concatenate([left, left[:, ::-1]], axis=1)
    elif mode == 1:
        right = a[:, c:c + 800]
        a = np.concatenate([right[:, ::-1], right], axis=1)
    else:
        a = a.copy()
        a[WH // 2:] = a[:WH // 2][::-1] * 0.55
    # griglia di Terragni
    im = to_img(a)
    d = ImageDraw.Draw(im)
    gcol = (200, 46, 38)
    phi = 0.618
    xs = [WW * phi, WW * (1 - phi), WW * phi * phi, WW * (1 - phi * phi)]
    for i, x in enumerate(xs):
        if (cnt + i) % 3 == 0:
            d.line([(x, 0), (x, WH)], fill=gcol, width=3)
    for i, y in enumerate([WH * phi, WH * (1 - phi)]):
        if (cnt + i) % 2 == 0:
            d.line([(0, y), (WW, y)], fill=gcol, width=3)
    arr = np.asarray(im, np.float32) * (0.8 + 0.4 * pul)
    return arr


# ---- MANICHINI (ponte) ------------------------------------------------------
def crack_paths(seed, n=7):
    r = np.random.default_rng(seed)
    paths = []
    for i in range(n):
        a = r.uniform(0, 2 * math.pi)
        x, y = 0.5 + 0.45 * math.cos(a), 0.5 + 0.48 * math.sin(a)
        ang = a + math.pi + r.uniform(-0.6, 0.6)
        pts = [(x, y)]
        for _ in range(26):
            ang += r.uniform(-0.7, 0.7)
            x += 0.035 * math.cos(ang); y += 0.035 * math.sin(ang)
            if (x - 0.5) ** 2 / 0.22 + (y - 0.5) ** 2 / 0.24 > 1:
                break
            pts.append((x, y))
        paths.append(pts)
    return paths


@cached
def mannequin_sprite(variant=0):
    w, h = 300, 620
    def draw(im, k):
        d = ImageDraw.Draw(im)
        S = lambda x, y: (x * k, y * k)
        body = (226, 206, 170) if variant == 0 else (196, 92, 70)
        dark = lerpc(body, (40, 20, 20), 0.55)
        # testa a uovo
        d.ellipse([S(95, 20), S(205, 165)], fill=body + (255,))
        d.chord([S(95, 20), S(205, 165)], 280, 80, fill=dark + (255,))
        d.arc([S(120, 20), S(180, 165)], 90, 270, fill=dark + (255,), width=2 * k)
        d.line([S(105, 92), S(198, 92)], fill=dark + (255,), width=2 * k)
        # collo e busto
        d.rectangle([S(135, 160), S(165, 195)], fill=dark + (255,))
        d.polygon([S(70, 195), S(230, 195), S(205, 340), S(95, 340)], fill=body + (255,))
        d.polygon([S(150, 195), S(230, 195), S(205, 340), S(150, 340)], fill=dark + (255,))
        d.arc([S(90, 205), S(150, 265)], 0, 180, fill=dark + (255,), width=2 * k)
        # colonna scanalata (gonna-colonna delle "Muse")
        d.polygon([S(95, 340), S(205, 340), S(225, 590), S(75, 590)], fill=body + (255,))
        for i in range(1, 8):
            x0 = lerp(95, 205, i / 8); x1 = lerp(75, 225, i / 8)
            d.line([S(x0, 345), S(x1, 588)], fill=dark + (255,), width=2 * k)
        d.polygon([S(160, 340), S(205, 340), S(225, 590), S(165, 590)], fill=dark + (130,))
        d.rectangle([S(60, 590), S(240, 620)], fill=dark + (255,))
    return supersample(w, h, draw, 2)


def render_manichini(t, t0=215.0, t1=235.0):
    arr = render_piazza(t, "red")
    im = to_img(arr).convert("RGBA")
    d = ImageDraw.Draw(im)
    pul = AUD.at(AUD.pulse, t) if AUD else 0.5
    rms = AUD.at(AUD.rms, t) if AUD else 0.5
    prog = clamp((t - t0) / (t1 - t0 - 3))
    L = Image.new("RGB", im.size, 0)
    ld = ImageDraw.Draw(L)
    for j, (mx, my, sc, var) in enumerate(((560, 650, 0.95, 0), (1010, 640, 0.80, 1))):
        spr = mannequin_sprite(var)
        sw_, sh_ = int(spr.width * sc), int(spr.height * sc)
        spr = spr.resize((sw_, sh_), Image.BILINEAR)
        # ombra lunghissima obliqua
        sh = [(mx - sw_ * 0.3, my), (mx + sw_ * 0.3, my), (mx + sw_ * 0.3 + 420, my + 40), (mx + 380, my + 60)]
        d.polygon(sh, fill=(30, 6, 8, 150))
        x0, y0 = int(mx - sw_ / 2), int(my - sh_)
        im.alpha_composite(spr, (x0, y0))
        # crepe d'oro (kintsugi) che crescono sulla testa
        hx0, hy0 = x0 + 95 * sc, y0 + 20 * sc
        hw, hh = 110 * sc, 145 * sc
        for pi, path in enumerate(crack_paths(11 + j)):
            m = int(len(path) * clamp(prog * 1.3 - pi * 0.07))
            if m < 2:
                continue
            pts = [(hx0 + x * hw, hy0 + y * hh) for x, y in path[:m]]
            d.line(pts, fill=(255, 210, 110, 255), width=2)
            ld.line(pts, fill=(255, 180, 70), width=4)
    arr = np.asarray(im.convert("RGB"), np.float32)
    add_light(arr, L, 16, 1.2 + 1.5 * rms + pul)
    return arr


# ---- FINALE ----------------------------------------------------------------
def fireworks(L, d, t, kicks_t, area=(100, 20, 1500, 300)):
    ld = ImageDraw.Draw(L)
    for k_, t0 in enumerate(kicks_t):
        age = t - t0
        if age < 0 or age > 2.2:
            continue
        cx = area[0] + hrand(k_, 1) * (area[2] - area[0])
        cy = area[1] + hrand(k_, 2) * (area[3] - area[1])
        col = [(255, 200, 110), (255, 120, 100), (180, 220, 255), (255, 240, 200)][k_ % 4]
        n = 36
        R = 40 + 130 * (1 - math.exp(-age * 2.4))
        fade = clamp(1 - age / 2.2)
        for i in range(n):
            a = 2 * math.pi * i / n + hrand(k_, 3)
            x = cx + R * math.cos(a)
            y = cy + R * math.sin(a) + 30 * age * age
            c = tuple(int(v * fade) for v in col)
            ld.ellipse([x - 3, y - 3, x + 3, y + 3], fill=c)
            d.ellipse([x - 1.5, y - 1.5, x + 1.5, y + 1.5], fill=c + (255,))


def render_finale(t):
    pul = AUD.at(AUD.pulse, t) if AUD else 0.5
    kick = AUD.at(AUD.kick, t) if AUD else 0.5
    big = sstep(244, 248, t) * (1 - sstep(268.5, 270, t)) + sstep(272.5, 273.5, t)
    def extra(im, d, tt):
        L = extra.L
        string_lights(L, d, tt, [(-40, 60, 1640, 80, 150, 40), (-40, 160, 1100, 300, 90, 30)],
                      pul * big, seed=5)
        sp = clamp(big)
        if sp > 0.01:
            spotlights(L, tt, [(300, 700, 900, 140, 0.5, 0), (1300, 700, 900, 140, 0.45, 2)], pul * sp, (255, 210, 160))
        paste_statue(im, tt, 760, 520, 230 + 10 * kick, soft=sstep(250, 262, tt), spin=0.4)
        if big > 0.2:
            draw_parade(im, tt, 760, 600, 520, 50, 110, front=True, rim=(255, 200, 140, 200), n=12)
        if AUD is not None:
            ks = AUD.kick_frames / FPS
            ks = ks[(ks > tt - 2.3) & (ks <= tt) & (ks > 246)]
            fireworks(L, d, tt, list(ks))
        confetti(d, tt, 180, big * (0.3 + 0.7 * pul), seed=9)
    extra.L = Image.new("RGB", (WW, WH), 0)
    arr = render_piazza(t, "night", extra)
    add_light(arr, extra.L, 20, 1.2)
    add_light(arr, extra.L, 0, 0.6)
    return arr


# =============================================================================
#  telecamera, scene e transizioni
# =============================================================================
def camera(scene, t, t0, t1):
    u = clamp((t - t0) / max(1e-3, t1 - t0))
    e = u * u * (3 - 2 * u)
    kick = AUD.at(AUD.kick, t) if AUD else 0
    if scene == "piazza":
        if t < 18:
            return 1.25, WW / 2, WH / 2
        return lerp(1.25, 1.06, sstep(18, 62, t)), lerp(800, 720, e), lerp(340, 360, e)
    if scene == "palazzo":
        return lerp(1.02, 1.22, e), lerp(760, 800, e), lerp(260, 330, e)
    if scene in ("circo", "notte"):
        s = lerp(1.18, 1.05, e) - 0.02 * kick
        return s, 800 + 60 * math.sin(t * 0.2), 380
    if scene == "mare":
        return lerp(1.25, 1.12, e), 800, lerp(330, 360, e)
    if scene in ("tunnel", "tunnel_soft", "caleido"):
        return 1.18 - 0.05 * kick, WW / 2, WH / 2
    if scene == "manichini":
        return lerp(1.22, 1.0, e), lerp(820, 780, e), lerp(360, 400, e)
    if scene == "finale":
        return lerp(1.25, 1.05, sstep(235, 285, t)) - 0.02 * kick, 790, 370
    return 1.25, WW / 2, WH / 2


def render_scene(scene, t, act):
    t0, t1 = act[0], act[1]
    if scene == "piazza":
        a = render_piazza(t, "dusk")
    elif scene == "palazzo":
        def ex(im, d, tt):
            grass_and_bend(im, d, tt)
        a = render_palazzo(t, extra=ex)
        if 80.9 < t < 86.8:  # "Even the sky bends"
            a = bend(a, sstep(80.9, 82.5, t) * (1 - sstep(85.5, 86.8, t)), t)
    elif scene == "circo":
        a = render_circo(t, soft=soft_gold(t))
    elif scene == "tunnel_soft":
        a = render_tunnel(t, 0.6)
    elif scene == "mare":
        a = render_mare(t)
    elif scene == "notte":
        a = render_notte(t)
    elif scene == "tunnel":
        a = render_tunnel(t, 1.2)
    elif scene == "caleido":
        a = render_caleido(t)
    elif scene == "manichini":
        a = render_manichini(t)
    else:
        a = render_finale(t)
    s, cx, cy = camera(scene, t, t0, t1)
    return a, (s, cx, cy)


def soft_gold(t):
    """'All my gold turned soft and real' -> l'oro diventa carne"""
    v = 0.0
    for a in (99.97, 164.76, 242.55, 258.03):
        v = max(v, sstep(a, a + 4, t) * (1 - sstep(a + 9, a + 12, t)))
    return v


def grass_and_bend(im, d, t):
    g = sstep(75.6, 81, t) * (1 - sstep(90, 92, t))
    if g <= 0:
        return
    for i in range(420):
        x = hrand(21, i) * WW
        y = 480 + hrand(22, i) * 200
        ln = (10 + 40 * hrand(23, i)) * g * (0.5 + (y - 480) / 200)
        sway = 6 * math.sin(t * 2 + x * 0.02) * g
        c = lerpc((50, 110, 50), (120, 170, 70), hrand(24, i))
        d.line([(x, y), (x + sway, y - ln)], fill=c + (255,), width=2)


def bend(a, amt, t):
    if amt <= 0:
        return a
    h, w = a.shape[:2]
    ys = np.arange(h)
    shift = (amt * 34 * np.sin(ys / 70.0 + t * 2) * np.clip(1 - ys / 470.0, 0, 1)).astype(int)
    idx = (np.arange(w)[None, :] - shift[:, None]) % w
    return a[ys[:, None], idx]


def render_notte(t):
    # palazzo di notte + circo: luci, parata, statua
    pul = AUD.at(AUD.pulse, t) if AUD else 0.5
    kick = AUD.at(AUD.kick, t) if AUD else 0.5
    def ex(im, d, tt):
        L = ex.L
        string_lights(L, d, tt, [(-40, 30, 1640, 40, 140, 44)], pul, seed=4)
        draw_parade(im, tt, 790, 590, 560, 60, 120, front=False, rim=(255, 180, 120, 200))
        paste_statue(im, tt, 790, 540, 240 + 8 * kick, soft=soft_gold(tt))
        draw_parade(im, tt, 790, 590, 560, 60, 120, front=True, rim=(255, 180, 120, 200))
        spotlights(L, tt, [(300, 700, 900, 150, 0.5, 0), (1300, 700, 900, 150, 0.42, 2)], pul, (200, 210, 255))
        confetti(d, tt, 140, 0.2 + 0.8 * pul, seed=2)
    ex.L = Image.new("RGB", (WW, WH), 0)
    a = render_palazzo(t, night=True, extra=ex)
    add_light(a, ex.L, 22, 1.1)
    add_light(a, ex.L, 0, 0.5)
    return a


def apply_camera(a, cam):
    s, cx, cy = cam
    # dimensioni viste (in pixel-mondo) della finestra d'uscita
    vw = 1280 * s
    vh = 544 * s
    cx = clamp(cx, vw / 2, WW - vw / 2)
    cy = clamp(cy, vh / 2, WH - vh / 2)
    x0, y0 = cx - vw / 2, cy - vh / 2
    k = vw / OWc
    im = to_img(a)
    return np.asarray(im.transform((OWc, CHc), Image.AFFINE, (k, 0, x0, 0, k, y0), Image.BILINEAR), np.float32)


def act_at(t):
    for a in ACTS:
        if a[0] <= t < a[1]:
            return a
    return ACTS[-1]


# =============================================================================
#  post-produzione: grading, grana, vignetta, testi
# =============================================================================
_POST = {}


def post_assets():
    if "vig" in _POST:
        return _POST
    yy, xx = np.mgrid[0:CHc, 0:OWc]
    r = np.sqrt(((xx - OWc / 2) / (OWc / 2)) ** 2 + ((yy - CHc / 2) / (CHc / 2)) ** 2)
    _POST["vig"] = (1 - 0.42 * np.clip(r - 0.35, 0, 1) ** 1.6)[..., None].astype(np.float32)
    g = np.random.default_rng(3)
    _POST["grain"] = [np.asarray(Image.fromarray((128 + g.normal(0, 4.0, (CHc // 2, OWc // 2)) * 4.0).clip(0, 255).astype(np.uint8)).resize((OWc, CHc), Image.BILINEAR), np.float32)[..., None] / 4 - 32 for _ in range(8)]
    x = np.arange(256) / 255.0
    s = x + 0.10 * np.sin((x - 0.5) * 2 * np.pi) * -1 * 0.5  # morbida S-curve
    s = np.clip(0.5 + (x - 0.5) * 1.08, 0, 1) * 0.6 + s * 0.4
    _POST["lut"] = np.stack([np.clip(s ** 0.97, 0, 1), s, np.clip(s ** 1.05, 0, 1)], -1) * 255
    return _POST


def grade(a, fi):
    P = post_assets()
    a = np.clip(a, 0, 255)
    idx = a.astype(np.uint8)
    out = np.empty_like(a)
    for c in range(3):
        out[..., c] = P["lut"][idx[..., c], c]
    out *= P["vig"]
    out += P["grain"][(fi // 4) % 8]
    # leggero sfarfallio da pellicola
    out *= 1.0 + 0.012 * math.sin(fi * 2.1) + 0.008 * hrand(fi, 77)
    return out


def draw_text_center(d, txt, f, cx, y, fill, spacing=0, shadow=True, anchor_mid=True):
    if spacing:
        widths = [d.textlength(ch, font=f) for ch in txt]
        total = sum(widths) + spacing * (len(txt) - 1)
        x = cx - total / 2
        for ch, w_ in zip(txt, widths):
            if shadow:
                d.text((x + 2, y + 2), ch, font=f, fill=(0, 0, 0, fill[3] // 2 if len(fill) > 3 else 128), anchor="lm")
            d.text((x, y), ch, font=f, fill=fill, anchor="lm")
            x += w_ + spacing
    else:
        if shadow:
            d.text((cx + 2, y + 2), txt, font=f, fill=(0, 0, 0, fill[3] // 2 if len(fill) > 3 else 128), anchor="mm")
        d.text((cx, y), txt, font=f, fill=fill, anchor="mm")


def overlay_title(frame, t):
    """sequenza dei titoli iniziali + 'FINE'"""
    S = SCALE
    d = ImageDraw.Draw(frame)
    cx = OW / 2
    cyc = BAR + CH / 2
    if t < 17.5:
        # griglia razionalista che si disegna
        g = sstep(0.4, 4.5, t) * (1 - sstep(13.5, 16.5, t))
        if g > 0:
            col = (232, 210, 170, int(150 * g))
            phi = 0.618
            for i, x in enumerate((OW * (1 - phi), OW * phi, OW * (1 - phi) * phi + 0, OW * (phi + (1 - phi) * (1 - phi)))):
                u = sstep(0.4 + i * 0.5, 3.5 + i * 0.5, t)
                d.line([(x, BAR), (x, BAR + CH * u)], fill=col, width=max(1, int(S)))
            for i, y in enumerate((BAR + CH * (1 - phi), BAR + CH * phi)):
                u = sstep(1 + i * 0.6, 4 + i * 0.6, t)
                d.line([(0, y), (OW * u, y)], fill=col, width=max(1, int(S)))
        a = sstep(4.0, 6.5, t) * (1 - sstep(13.0, 16.0, t))
        if a > 0:
            al = int(255 * a)
            sc = Image.new("L", (OW, OH), 0)
            ImageDraw.Draw(sc).rectangle([OW * 0.12, cyc - 90 * S, OW * 0.88, cyc + 140 * S], fill=int(150 * a))
            sc = sc.filter(ImageFilter.GaussianBlur(50 * S))
            frame.paste(Image.new("RGBA", (OW, OH), (8, 6, 6, 255)), (0, 0), sc)
            d = ImageDraw.Draw(frame)
            f1 = font("Italiana-Regular.ttf", 78 * S)
            sp = (14 + 10 * (1 - a)) * S
            draw_text_center(d, "MY ACHILLES' HEEL", f1, cx, cyc - 10 * S, (246, 234, 206, al), spacing=sp)
            w_ = 300 * S * sstep(5, 8, t)
            d.line([(cx - w_, cyc + 46 * S), (cx + w_, cyc + 46 * S)], fill=(200, 46, 38, al), width=max(1, int(2 * S)))
            b = sstep(6.5, 8.5, t) * (1 - sstep(13.0, 16.0, t))
            f2 = font("CormorantGaramond-Italic.ttf", 30 * S, 400)
            draw_text_center(d, "un sogno metafisico in otto quadri", f2, cx, cyc + 78 * S,
                             (230, 210, 170, int(255 * b)))
            f3 = font("Italiana-Regular.ttf", 18 * S)
            draw_text_center(d, "PIAZZA  ·  PALAZZO  ·  CIRCO  ·  MARE", f3, cx, cyc + 116 * S,
                             (200, 170, 120, int(220 * b)), spacing=4 * S)
    end0 = DURATION - 4.2
    if t > end0:
        a = sstep(end0, end0 + 1.4, t)
        f = font("CormorantGaramond-Italic.ttf", 120 * S, 500)
        draw_text_center(d, "Fine", f, cx, cyc, (246, 234, 206, int(255 * a)))


def overlay_bars(frame, t, cues):
    S = SCALE
    d = ImageDraw.Draw(frame)
    # cartello dell'atto nella banda alta
    act = act_at(t)
    fa = font("Italiana-Regular.ttf", 17 * S)
    a_in = sstep(act[0] + 0.3, act[0] + 1.5, t) * (1 - sstep(act[1] - 0.8, act[1], t))
    if t > 17:
        x = 42 * S
        txt = act[3]
        for ch in txt:
            d.text((x, BAR / 2), ch, font=fa, fill=(220, 196, 150, int(220 * a_in)), anchor="lm")
            x += d.textlength(ch, font=fa) + 3 * S
        rt = "MY ACHILLES' HEEL"
        x = OW - 42 * S - sum(d.textlength(c, font=fa) + 3 * S for c in rt)
        for ch in rt:
            d.text((x, BAR / 2), ch, font=fa, fill=(220, 196, 150, int(120 * sstep(17, 19, t))), anchor="lm")
            x += d.textlength(ch, font=fa) + 3 * S
        # piccolo segnatempo rosso (avanzamento del brano)
        u = t / DURATION
        d.line([(42 * S, BAR - 14 * S), (OW - 42 * S, BAR - 14 * S)], fill=(80, 60, 50, 90), width=1)
        d.line([(42 * S, BAR - 14 * S), (42 * S + (OW - 84 * S) * u, BAR - 14 * S)], fill=(200, 46, 38, 200), width=max(1, int(2 * S)))
    # sottotitoli nella banda bassa
    for ci, (a, b, s) in enumerate(cues):
        nxt = cues[ci + 1][0] if ci + 1 < len(cues) else 1e9
        end = min(b + 0.35, nxt)
        if a - 0.25 <= t <= end:
            fin = sstep(a - 0.25, a + 0.1, t)
            fout = 1 - sstep(end - 0.3, end, t) if end < b + 0.35 else 1 - sstep(b, end, t)
            al = fin * fout
            if al <= 0:
                continue
            y = OH - BAR / 2 + (1 - fin) * 10 * S
            chorus = "Achilles" in s
            if s.strip().upper() == "NAME":
                f = font("Italiana-Regular.ttf", 64 * S)
                draw_text_center(frame_d := d, "N A M E", f, OW / 2, BAR + CH / 2, (255, 230, 180, int(255 * al)))
                continue
            f = font("CormorantGaramond-Italic.ttf", (36 if not chorus else 38) * S, 500 if not chorus else 600)
            col = (246, 236, 214) if not chorus else (240, 196, 96)
            # ridimensiona se troppo lunga
            while d.textlength(s, font=f) > OW - 120 * S and f.size > 18:
                f = font("CormorantGaramond-Italic.ttf", f.size - 2, 500)
            draw_text_center(d, s, f, OW / 2, y, col + (int(255 * al),))


# =============================================================================
#  render di un frame
# =============================================================================
CUES = []
DURATION = 294.76
OWc, CHc = 1280, 544


def render_frame(fi):
    t = fi / FPS
    act = act_at(t)
    a, cam = render_scene(act[2], t, act)
    img = apply_camera(a, cam)
    # dissolvenza incrociata col quadro precedente
    for i, ac in enumerate(ACTS):
        if i > 0 and ac[0] <= t < ac[0] + XFADE and ac[2] != ACTS[i - 1][2]:
            prev = ACTS[i - 1]
            b, cam2 = render_scene(prev[2], t, prev)
            u = sstep(ac[0], ac[0] + XFADE, t)
            img = img * u + apply_camera(b, cam2) * (1 - u)
            # lampo bianco sui cambi forti
            if ac[2] in ("tunnel", "circo", "mare"):
                img += 160 * math.exp(-((t - ac[0]) * 6) ** 2)
    # apertura dal nero (iride ad arco) e chiusura
    if t < 9:
        u = sstep(2.0, 8.5, t)
        mask = Image.new("L", (OWc, CHc), 0)
        hw = OWc * 0.06 + u * OWc * 0.6
        hh = CHc * 0.15 + u * CHc * 1.1
        mx, my = OWc / 2, CHc * 0.95
        ImageDraw.Draw(mask).polygon(arch_poly(mx - hw, my - hh, mx + hw, CHc + 40, 40), fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(6))
        img = img * (np.asarray(mask, np.float32)[..., None] / 255.0) * sstep(1.5, 4, t)
    if t > DURATION - 5:
        img *= 1 - sstep(DURATION - 5, DURATION - 3.2, t)
    # flash per "NAME"
    for a_, b_, s_ in CUES:
        if s_.strip().upper() == "NAME" and a_ <= t <= b_ + 0.5:
            img = img * 0.35 + np.array([70, 8, 10], np.float32)
    img = grade(img, fi)
    if SCALE != 1.0:
        content = to_img(img).resize((OW, CH), Image.BICUBIC)
    else:
        content = to_img(img)
    frame = Image.new("RGBA", (OW, OH), (0, 0, 0, 255))
    frame.paste(content.convert("RGBA"), (0, BAR))
    overlay_title(frame, t)
    overlay_bars(frame, t, CUES)
    return np.asarray(frame.convert("RGB")).tobytes()


# =============================================================================
#  main
# =============================================================================
def main():
    global AUD, CUES, DURATION, OW, OH, CH, BAR, SCALE
    ap = argparse.ArgumentParser()
    ap.add_argument("audio")
    ap.add_argument("-o", "--out", default=os.path.join(HERE, "my_achilles_heel.mp4"))
    ap.add_argument("--srt", default=None, help="file .srt alternativo per i testi")
    ap.add_argument("--hd", action="store_true", help="1920x1080")
    ap.add_argument("--stills", default=None, help="secondi separati da virgola -> PNG")
    ap.add_argument("--start", type=float, default=0)
    ap.add_argument("--end", type=float, default=None)
    ap.add_argument("--workers", type=int, default=os.cpu_count())
    args = ap.parse_args()

    if args.hd:
        SCALE = 1.5
        OW, OH, CH = 1920, 1080, 816
        BAR = (OH - CH) // 2
    DURATION = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                     "csv=p=0", args.audio], capture_output=True, text=True).stdout.strip())
    n = int(DURATION * FPS)
    print(f"durata {DURATION:.2f}s, {n} frame — analisi audio...")
    AUD = Audio(args.audio, n)
    CUES = load_lyrics(args.audio, args.srt)
    srt_out = os.path.splitext(args.out)[0] + ".srt"
    write_srt(CUES, srt_out)
    print(f"{len(CUES)} righe di testo, {len(AUD.onset_frames)} colpi rilevati")

    if args.stills:
        os.makedirs(os.path.join(HERE, "stills"), exist_ok=True)
        for s in args.stills.split(","):
            fi = int(float(s) * FPS)
            buf = render_frame(fi)
            p = os.path.join(HERE, "stills", f"still_{float(s):06.1f}.png")
            Image.frombytes("RGB", (OW, OH), buf).save(p)
            print("salvato", p)
        return

    f0 = int(args.start * FPS)
    f1 = int((args.end or DURATION) * FPS)
    f1 = min(f1, n)
    tmp = os.path.splitext(args.out)[0] + "_video_tmp.mp4"
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{OW}x{OH}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "medium", "-crf", "25", "-pix_fmt", "yuv420p",
                            "-tune", "film", tmp], stdin=subprocess.PIPE)
    import time
    t_start = time.time()
    with Pool(args.workers) as pool:
        for i, buf in enumerate(pool.imap(render_frame, range(f0, f1), chunksize=4)):
            enc.stdin.write(buf)
            if i % 240 == 0:
                el = time.time() - t_start
                done = i + 1
                eta = el / done * ((f1 - f0) - done)
                print(f"  frame {f0 + i}/{f1}  ({(f0 + i) / FPS:6.1f}s)  ETA {eta / 60:4.1f} min", flush=True)
    enc.stdin.close(); enc.wait()
    # mux con audio + sottotitoli "soft" (attivabili nel player)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-ss", str(args.start), "-t", str((f1 - f0) / FPS), "-i", args.audio,
                    "-i", srt_out, "-map", "0:v", "-map", "1:a:0", "-map", "2:s",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-c:s", "mov_text",
                    "-metadata:s:s:0", "language=eng", "-movflags", "+faststart", args.out],
                   check=True)
    os.remove(tmp)
    print("fatto:", args.out)


if __name__ == "__main__":
    main()
