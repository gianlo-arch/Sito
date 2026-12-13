"""Post-produzione di «Il duello del vento» (VFX): dai render Blender al master.

Per ogni fotogramma: luminanza -> curva da tavola manga -> retino AM a 45° (punti antialias) con neri
pieni e bianchi carta -> segni d'inchiostro (linee di velocità, raffiche, polvere, miraggio) ->
onomatopee e cartelli -> pellicola 35 mm (grana, flicker, vignettatura, graffi, polvere) ->
bande 2.35:1 su 1920x1080. I fotogrammi escono in un tubo verso ffmpeg insieme alla colonna sonora.

Uso:  .venv/bin/python post.py [--frames 1,200,1210] [--out duello_vfx.mp4]
"""
import argparse
import math
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
RENDER = ROOT / "render"
W, H = 1920, 1080
AW, AH = 1920, 816
BAR = (H - AH) // 2
FPS, N = 24, 1440

# eventi (frame, coerenti con build_scene.py)
TITLE = (1, 120)
GUST = (265, 360)
EYES_A = (361, 600)
EYES_B = (601, 840)
HAND = (841, 1032)
MONTAGE = (1033, 1200)
FLASH = (1201, 1206)
BANG = (1207, 1272)
FALL = (1273, 1380)
END = (1381, 1440)
MONTAGE_CUTS = [1033, 1050, 1067, 1083, 1100, 1117, 1125, 1134, 1142, 1151, 1159, 1167, 1176, 1184, 1193]

FONTS = ROOT / "fonts"                                          # caratteri inclusi nel repository (licenze accanto)
FONT_SFX = str(FONTS / "Inter-BlackItalic.otf")
FONT_SFX_UP = str(FONTS / "Inter-Black.otf")
FONT_TITLE = str(FONTS / "c0632bt_.pfb")                        # Bitstream Charter Bold (stirato: legno da tipografia)
FONT_TITLE_FB = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"


def font(path, size):
    for p in (path, FONT_TITLE_FB):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            continue
    return ImageFont.load_default()


def sm(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))) if b != a else float(x >= b)
    return t * t * (3 - 2 * t)


def inside(f, r):
    return r[0] <= f <= r[1]


# --------------------------------------------------------------------------- retino
class Tone:
    """Retino AM: punti tondi a 45° che crescono, si toccano a scacchiera e diventano buchi bianchi."""

    def __init__(self, w=AW, h=AH, cell=7.0, angle=45.0):
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        a = math.radians(angle)
        u = (x * math.cos(a) + y * math.sin(a)) / cell
        v = (-x * math.sin(a) + y * math.cos(a)) / cell
        spot = 0.5 + 0.25 * (np.cos(2 * np.pi * u) + np.cos(2 * np.pi * v))
        t = 1.0 - spot
        # linearizza: la copertura d'inchiostro è esattamente il valore di tono
        flat = t.ravel()
        order = np.argsort(flat, kind="stable")
        rank = np.empty_like(order)
        rank[order] = np.arange(order.size)
        self.T = (rank / (order.size - 1)).reshape(h, w).astype(np.float32)
        self.aa = 0.07

    def ink(self, D):
        return np.clip((D - self.T) / self.aa + 0.5, 0.0, 1.0)


def tone_curve(L):
    """Luminanza (0..1) -> quantità d'inchiostro della tavola."""
    D = np.clip((0.9 - L) / (0.9 - 0.13), 0.0, 1.0) ** 1.12
    D = np.where(D > 0.86, 1.0, D)                 # neri pieni
    D = np.where(D < 0.05, 0.0, D)                 # carta
    return D


def paper_texture(w=W, h=H, seed=3):
    rng = np.random.default_rng(seed)
    low = cv2.resize(rng.normal(0, 1, (h // 24, w // 24)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    fib = cv2.GaussianBlur(rng.normal(0, 1, (h, w)).astype(np.float32), (0, 0), sigmaX=6, sigmaY=0.6)
    tex = 1.0 - 0.012 * np.abs(low) - 0.02 * np.clip(fib, 0, None)
    return np.clip(tex, 0.94, 1.0).astype(np.float32)


# --------------------------------------------------------------------------- pellicola (dallo script originale, in HD)
class FilmFX:
    def __init__(self, width, height, bar_h):
        self.w, self.h, self.bar_h = width, height, bar_h
        y, x = np.ogrid[:height, :width]
        cx, cy = width / 2.0, height / 2.0
        rx, ry = width * 0.6, (height - 2 * bar_h) * 0.7
        dist = np.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)
        self.vignette = np.clip(1.0 - 0.42 * dist ** 2.4, 0.45, 1.0).astype(np.float32)
        self.scratches = []

    def _scratches(self, rng):
        keep = []
        for s in self.scratches:
            s["life"] -= 1
            if s["life"] > 0:
                s["x"] = int(np.clip(s["x"] + rng.integers(-2, 3), 0, self.w - 2))
                keep.append(s)
        self.scratches = keep
        if rng.random() < 0.12 and len(self.scratches) < 3:
            self.scratches.append({"x": int(rng.integers(60, self.w - 60)), "life": int(rng.integers(6, 30)),
                                   "width": int(rng.choice([1, 1, 2])), "bright": bool(rng.random() < 0.6),
                                   "alpha": float(rng.uniform(0.2, 0.5))})

    def apply(self, frame, f, strength=1.0):
        """frame: float32 0..255 (H, W)."""
        rng = np.random.default_rng(f * 997 + 13)
        frame = frame * (1.0 + rng.normal(0.0, 0.018) * strength)
        g = rng.normal(0.0, 1.0, (self.h // 2, self.w // 2)).astype(np.float32)
        g = cv2.resize(g, (self.w, self.h), interpolation=cv2.INTER_LINEAR)
        mid = 1.0 - np.abs(frame / 127.5 - 1.0)
        frame = frame + g * (4.0 + 9.0 * mid) * strength
        frame = frame * (1.0 - (1.0 - self.vignette) * strength)
        self._scratches(rng)
        y0, y1 = self.bar_h, self.h - self.bar_h
        for s in self.scratches:
            x0, x1 = s["x"], min(self.w, s["x"] + s["width"])
            tv = 240.0 if s["bright"] else 20.0
            a = s["alpha"] * strength
            frame[y0:y1, x0:x1] = frame[y0:y1, x0:x1] * (1 - a) + tv * a
        out = np.clip(frame, 0, 255).astype(np.uint8)
        for _ in range(int(rng.integers(1, 6))):
            sx = int(rng.integers(10, self.w - 10))
            sy = int(rng.integers(y0 + 10, y1 - 10))
            r = int(rng.choice([1, 1, 2, 3]))
            cv2.circle(out, (sx, sy), r, 250 if rng.random() < 0.4 else 12, -1, lineType=cv2.LINE_AA)
        return out


# --------------------------------------------------------------------------- segni d'inchiostro
SS = 2   # sovracampionamento per i segni


class Ink:
    """Tavola trasparente su cui disegnare segni neri/bianchi antialias (sovracampionata)."""

    def __init__(self):
        self.k = Image.new("L", (AW * SS, AH * SS), 0)      # copertura nero
        self.w = Image.new("L", (AW * SS, AH * SS), 0)      # copertura bianco
        self.dk = ImageDraw.Draw(self.k)
        self.dw = ImageDraw.Draw(self.w)

    def result(self):
        k = np.asarray(self.k.resize((AW, AH), Image.LANCZOS), dtype=np.float32) / 255.0
        w = np.asarray(self.w.resize((AW, AH), Image.LANCZOS), dtype=np.float32) / 255.0
        return k, w


def focus_lines(ink, cx, cy, n, r_in, seed, color="k", r_out=1500, width=(2, 9)):
    """Linee di concentrazione (cunei che si assottigliano verso il centro)."""
    rng = np.random.default_rng(seed)
    d = ink.dk if color == "k" else ink.dw
    for _ in range(n):
        a = rng.uniform(0, 2 * math.pi)
        ri = (r_in + rng.uniform(-0.12, 0.35) * r_in) * SS
        ro = r_out * SS
        hw = rng.uniform(*width) * SS / ro
        tip = (cx * SS + math.cos(a) * ri, cy * SS + math.sin(a) * ri)
        p1 = (cx * SS + math.cos(a - hw) * ro, cy * SS + math.sin(a - hw) * ro)
        p2 = (cx * SS + math.cos(a + hw) * ro, cy * SS + math.sin(a + hw) * ro)
        d.polygon([tip, p1, p2], fill=255)


def stroke(d, pts, w0, w1):
    """Tratto a pennino: polilinea con spessore che va da w0 a w1 (px sovracampionati)."""
    n = len(pts)
    for i in range(n - 1):
        t = i / max(1, n - 2)
        w = w0 + (w1 - w0) * t
        d.line([pts[i], pts[i + 1]], fill=255, width=max(1, int(round(w))))


def wind_streaks(ink, f, f0, strength, seed, direction=1, n=14, y_range=(0.15, 0.9), speed=70):
    """Raffiche alla maniera manga: tratti lunghi e sottili che attraversano il quadro."""
    rng = np.random.default_rng(seed)
    for i in range(n):
        y = rng.uniform(*y_range) * AH
        L = rng.uniform(180, 520)
        born = f0 + rng.uniform(-40, 80)
        spd = speed * rng.uniform(0.7, 1.4)
        x = ((f - born) * spd + rng.uniform(0, AW)) % (AW + 2 * L) - L
        if direction < 0:
            x = AW - x
        amp, ph = rng.uniform(4, 14), rng.uniform(0, 6.28)
        pts = []
        for k in range(12):
            u = k / 11
            px = x + direction * (u - 1) * L
            py = y + amp * math.sin(u * 3.0 + ph + f * 0.08)
            pts.append((px * SS, py * SS))
        w = rng.uniform(1.2, 3.2) * SS * strength
        stroke(ink.dk, pts, 0.6, w)


def dust(ink, f, f0, n, seed, drift=(9.0, -0.5), color="k", size=(1.0, 3.2), area=(0.35, 1.0)):
    rng = np.random.default_rng(seed)
    d = ink.dk if color == "k" else ink.dw
    for _ in range(n):
        x0, y0 = rng.uniform(0, AW), rng.uniform(area[0], area[1]) * AH
        vx, vy = drift[0] * rng.uniform(0.6, 1.5), drift[1] * rng.uniform(0.5, 1.5)
        x = (x0 + (f - f0) * vx) % AW
        y = y0 + (f - f0) * vy + 6 * math.sin(f * 0.1 + x0)
        r = rng.uniform(*size) * SS
        d.ellipse([x * SS - r, y * SS - r, x * SS + r, y * SS + r], fill=255)


def heat_haze(img, f, strength=1.0):
    """Miraggio: ondulazione orizzontale che cresce verso l'orizzonte (metà bassa del quadro)."""
    h, w = img.shape
    y = np.arange(h, dtype=np.float32)[:, None]
    x = np.arange(w, dtype=np.float32)[None, :]
    band = np.clip((y - 0.42 * h) / (0.25 * h), 0, 1) * np.clip((0.98 * h - y) / (0.3 * h), 0, 1)
    dx = (1.6 * np.sin(y * 0.21 + f * 0.33) + 0.9 * np.sin(y * 0.53 - f * 0.21 + x * 0.004)) * band * strength
    mx = (x + dx).astype(np.float32)
    my = np.repeat(y, w, axis=1).astype(np.float32)
    return cv2.remap(img, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


# --------------------------------------------------------------------------- lettering
def sfx(img, text, xy, size, f, f0, seed, fill=0, stroke_fill=255, stroke=None, jitter=3.0, reveal=3,
        anchor="lm", font_path=FONT_SFX, angle=0.0, pop=True):
    """Onomatopea lettera per lettera: compare con uno scatto, trema, contorno bianco spesso."""
    rng = np.random.default_rng(seed * 31 + f)
    fnt = font(font_path, size)
    stroke = stroke or max(3, size // 11)
    shown = text if reveal <= 0 else text[: max(0, int((f - f0) / reveal) + 1)]
    if not shown:
        return
    layer = Image.new("LA", (AW, AH), (0, 0))
    d = ImageDraw.Draw(layer)
    x, y = xy
    bbox_w = sum(fnt.getlength(c) for c in text) * 0.95
    if anchor[0] == "m":
        x -= bbox_w / 2
    for i, c in enumerate(shown):
        age = f - (f0 + i * reveal)
        sc = 1.0
        if pop:
            sc = 1.0 + 0.3 * math.exp(-max(0, age) / 2.0)
        cf = font(font_path, int(size * sc)) if sc > 1.02 else fnt
        jx, jy = rng.normal(0, jitter), rng.normal(0, jitter)
        dy = -0.05 * size * i * math.sin(math.radians(angle)) if angle else 0.0
        d.text((x + jx, y + jy + dy), c, font=cf, fill=(fill, 255), anchor="lm",
               stroke_width=stroke, stroke_fill=(stroke_fill, 255))
        x += fnt.getlength(c) * 0.95
    arr = np.asarray(layer, dtype=np.float32)
    a = arr[..., 1] / 255.0
    img[:] = img * (1 - a) + arr[..., 0] * a


def title_card(img, f):
    a = sm(14, 34, f) * (1 - sm(98, 116, f))
    if a <= 0:
        return
    layer = Image.new("LA", (AW, AH), (0, 0))
    big = font(FONT_TITLE, 118)
    sub = font(FONT_SFX_UP, 30)
    # lettere da manifesto: alte e strette (stiramento verticale)
    txt = "IL DUELLO DEL VENTO"
    tw = int(big.getlength(txt)) + 40
    tl = Image.new("LA", (tw, 170), (0, 0))
    ImageDraw.Draw(tl).text((20, 85), txt, font=big, fill=(255, 255), anchor="lm", stroke_width=6, stroke_fill=(0, 255))
    tl = tl.resize((int(tw * 0.92), int(170 * 1.5)), Image.LANCZOS)
    layer.paste(tl, ((AW - tl.width) // 2, int(AH * 0.30) - tl.height // 2), tl)
    d = ImageDraw.Draw(layer)
    d.text((AW // 2, int(AH * 0.30) + 128), "OMAGGIO A SERGIO LEONE  &  MANGA", font=sub, fill=(255, 255),
           anchor="mm", stroke_width=3, stroke_fill=(0, 255))
    arr = np.asarray(layer, dtype=np.float32)
    al = arr[..., 1] / 255.0 * a
    img[:] = img * (1 - al) + arr[..., 0] * al


# --------------------------------------------------------------------------- fotogramma
def source_frame(f):
    if inside(f, FLASH):
        return None
    if f >= END[0]:
        return FALL[1]
    return f


def load(f):
    p = RENDER / f"{f:04d}.png"
    im = cv2.imread(str(p), cv2.IMREAD_COLOR)
    if im is None:
        raise FileNotFoundError(p)
    if im.shape[1] != AW:
        im = cv2.resize(im, (AW, AH), interpolation=cv2.INTER_CUBIC)
    return im


def manga(bgr, tone):
    rgb = bgr[..., ::-1].astype(np.float32) / 255.0
    L = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    D = tone_curve(L)
    ink = tone.ink(D)
    out = 1.0 - ink
    soft = 1.0 - D
    return (0.88 * out + 0.12 * soft) * 255.0


def shot_center(f):
    return AW / 2, AH / 2


def compose(f, tone, paper, fx, cache):
    """Ritorna il fotogramma 1920x1080 uint8."""
    if inside(f, FLASH):
        k = 1.0 - 0.15 * (f - FLASH[0]) / 5
        return np.full((H, W), int(255 * k), np.uint8)
    if f >= END[0]:
        # cartello FINE su nero, come l'originale
        img = np.zeros((AH, AW), np.float32)
        a = sm(END[0] + 6, END[0] + 22, f)
        layer = Image.new("L", (AW, AH), 0)
        fnt = font(FONT_TITLE, 150)
        tl = Image.new("L", (520, 220), 0)
        ImageDraw.Draw(tl).text((260, 110), "FINE", font=fnt, fill=255, anchor="mm")
        tl = tl.resize((int(520 * 0.95), int(220 * 1.45)), Image.LANCZOS)
        layer.paste(tl, ((AW - tl.width) // 2, (AH - tl.height) // 2))
        img = np.asarray(layer, dtype=np.float32) * a
        full = np.zeros((H, W), np.float32)
        full[BAR:BAR + AH] = img
        return fx.apply(full, f, strength=0.6)

    src = source_frame(f)
    img = manga(load(src), tone)

    # miraggio sulle inquadrature larghe
    if inside(f, (121, 264)) or inside(f, FALL) or f <= TITLE[1]:
        img = heat_haze(img, f, 1.0 if f > TITLE[1] else 0.6)

    ink = Ink()
    seed = f * 7 + 1
    if inside(f, (121, 264)):
        dust(ink, f, 121, 40, 11, drift=(5.0, -0.2), size=(0.8, 2.0), area=(0.5, 1.0))
    if inside(f, GUST):
        g = sm(GUST[0], GUST[0] + 12, f) * (1 - sm(GUST[1] - 14, GUST[1], f))
        wind_streaks(ink, f, GUST[0], 0.6 + 0.9 * g, 5, direction=1, n=int(8 + 14 * g), speed=85)
        dust(ink, f, GUST[0], int(30 + 90 * g), 12, drift=(26.0 * (0.5 + g), -1.0), size=(0.8, 2.6), area=(0.45, 1.0))
    if inside(f, FALL):
        wind_streaks(ink, f, FALL[0], 0.5, 6, direction=1, n=5, speed=50, y_range=(0.5, 0.95))
        dust(ink, f, FALL[0], 50, 13, drift=(7.0, -0.3), size=(0.8, 2.2), area=(0.55, 1.0))
    if inside(f, HAND) and f > 960:
        k = sm(960, 1032, f)
        focus_lines(ink, *shot_center(f), int(20 + 60 * k), 560 - 120 * k, seed, width=(1, 4))
    if inside(f, MONTAGE):
        k = sm(MONTAGE[0], MONTAGE[1], f)
        focus_lines(ink, *shot_center(f), int(60 + 120 * k), 470 - 170 * k, seed, width=(1.5, 6))
    if inside(f, BANG):
        if f >= BANG[0] + 2:
            k = 1 - sm(BANG[0] + 2, BANG[1], f) * 0.6
            focus_lines(ink, AW * 0.42, AH * 0.48, int(170 * k), 210, seed, width=(2, 10))
    k_ink, w_ink = ink.result()
    img = img * (1 - k_ink) + 255.0 * w_ink * (1 - k_ink)

    # onomatopee
    if inside(f, GUST) and f >= 271:
        sfx(img, "VOOOOSH...", (110, 150), 112, f, 271, 1, jitter=4.0, reveal=4)
    if inside(f, (390, 590)):
        sfx(img, "DOOM...", (90, AH - 120), 104, f, 390, 2, fill=0, jitter=1.6, reveal=6)
    if inside(f, (630, 830)):
        for i, (dx, dy) in enumerate(((0, 0), (150, 70), (300, 140))):
            if f >= 630 + i * 14:
                sfx(img, "GO", (AW - 640 + dx, 170 + dy), 120, f, 630 + i * 14, 3 + i, fill=0,
                    jitter=2.4 + 1.5 * sm(630, 830, f), reveal=0, font_path=FONT_SFX_UP)
        if f >= 680:
            sfx(img, "...", (AW - 210, 380), 90, f, 680, 9, reveal=0, pop=False)
    if inside(f, BANG) and f >= BANG[0] + 2:
        shake = 14.0 * math.exp(-(f - BANG[0]) / 9.0) + 1.2
        sfx(img, "BANG!!", (AW // 2 + 60, AH // 2 - 10), 250, f, BANG[0] + 2, 4, fill=0, stroke=16,
            jitter=shake, reveal=0, anchor="mm", font_path=FONT_SFX)
    if f <= TITLE[1]:
        title_card(img, f)

    # fotogramma d'impatto: negativo, due fotogrammi
    if f in (BANG[0], BANG[0] + 1):
        img = 255.0 - img
        ink2 = Ink()
        focus_lines(ink2, AW * 0.42, AH * 0.48, 220, 150, seed + 1, color="w", width=(2, 12))
        k2, w2 = ink2.result()
        img = img * (1 - w2) + 255.0 * w2

    # carta (solo sui bianchi) e chiusura in nero nel finale del campo lungo
    img = img * paper[BAR:BAR + AH]
    if inside(f, FALL):
        img = img * (1 - sm(FALL[1] - 14, FALL[1], f))

    # scossone 2D all'impatto
    if inside(f, (BANG[0], BANG[0] + 10)):
        rng = np.random.default_rng(f)
        a = 18 * (1 - (f - BANG[0]) / 11)
        M = np.float32([[1, 0, rng.normal(0, a)], [0, 1, rng.normal(0, a * 0.6)]])
        img = cv2.warpAffine(img, M, (AW, AH), borderMode=cv2.BORDER_REFLECT)

    full = np.zeros((H, W), np.float32)
    full[BAR:BAR + AH] = img
    out = fx.apply(full, f)
    out[:BAR] = 0
    out[BAR + AH:] = 0
    return out


def main():
    global RENDER
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", default="")
    ap.add_argument("--stills", default=str(ROOT / "test"))
    ap.add_argument("--out", default=str(ROOT / "duello_vfx.mp4"))
    ap.add_argument("--audio", default=str(ROOT / "audio" / "duello_mix.wav"))
    ap.add_argument("--crf", default="20")
    ap.add_argument("--render", default=str(RENDER))
    args = ap.parse_args()
    RENDER = Path(args.render)
    tone = Tone()
    paper = paper_texture()
    fx = FilmFX(W, H, BAR)
    if args.frames:
        out = Path(args.stills)
        out.mkdir(parents=True, exist_ok=True)
        for f in [int(x) for x in args.frames.split(",")]:
            fr = compose(f, tone, paper, fx, {})
            cv2.imwrite(str(out / f"post_{f:04d}.png"), fr)
            print("still", f, flush=True)
        return
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-"]
    if Path(args.audio).exists():
        cmd += ["-i", args.audio, "-c:a", "aac", "-b:a", "192k", "-shortest"]
    cmd += ["-c:v", "libx264", "-preset", "slow", "-tune", "grain", "-crf", args.crf, "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", args.out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(1, N + 1):
        fr = compose(f, tone, paper, fx, {})
        proc.stdin.write(fr.tobytes())
        if f % 48 == 0:
            print("post", f, flush=True)
    proc.stdin.close()
    proc.wait()
    print("master", args.out, "exit", proc.returncode, flush=True)
    sys.exit(proc.returncode)


if __name__ == "__main__":
    main()
