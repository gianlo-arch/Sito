#!/usr/bin/env python3
"""Primavera di piombo per Instagram: Reel verticale 1080x1920 con sottotitoli incisi, e copertina.

Il film resta intero, senza tagli; titolo e sottotitoli stanno fuori dalle zone coperte dai pulsanti di Instagram.
La copertina apre il video per mezzo secondo: Instagram prende il primo fotogramma e non serve impostarla a mano.
Uso: instagram.py CARTELLA [--unisci, per rifare solo l'inizio e l'unione]
"""
import re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

R = Path(sys.argv[1]).resolve(); QUI = Path(__file__).resolve().parent; FONT = QUI.parents[2] / "backend" / "fonts"
W, H, FH, FY = 1080, 1920, 462, 660
ORO, CARTA = (244, 197, 0, 255), (243, 234, 219, 255)
OUT = R / "insta"; OUT.mkdir(exist_ok=True)

def riga(d, txt, font, corpo, y, passo, col, ombra=0):
    f = ImageFont.truetype(str(FONT / font), corpo); x = W / 2 - (sum(f.getlength(c) for c in txt) + passo * (len(txt) - 1)) / 2
    for c in txt:
        if ombra: d.text((x + ombra, y + ombra), c, font=f, fill=(0, 0, 0, 215))
        d.text((x, y), c, font=f, fill=col); x += f.getlength(c) + passo

t = Image.new("RGBA", (W, 150), (0, 0, 0, 0)); d = ImageDraw.Draw(t)
riga(d, "PRIMAVERA DI PIOMBO", "Anton-Regular.ttf", 92, 10, 5, ORO)
t.save(OUT / "titolo.png")

# sottotitoli: un'immagine per battuta, spezzata in righe equilibrate
def sec(s): h, m, x = s.split(":"); return int(h) * 3600 + int(m) * 60 + float(x)
sub = [(sec(a), sec(b), c) for a, b, c in re.findall(r"(\S+) --> (\S+)\n<v \w+>(.+)", (QUI / "sottotitoli.vtt").read_text())]
f = ImageFont.truetype(str(FONT / "SpecialElite-Regular.ttf"), 60)
def spezza(s):
    if f.getlength(s) <= 900: return [s]
    p = s.split(); return min(([" ".join(p[:i]), " ".join(p[i:])] for i in range(1, len(p))), key=lambda r: max(map(f.getlength, r)))
for i, (a, b, s) in enumerate(sub):
    im = Image.new("RGBA", (W, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k, r in enumerate(spezza(s)): riga(d, r, "SpecialElite-Regular.ttf", 60, 10 + 82 * k, 0, CARTA)
    im.save(OUT / f"s{i:02d}.png")

# copertina: Flora sulla porta, titolo nella parte che si vede anche nella griglia del profilo
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "35.5", "-i", str(R / "video.mp4"), "-frames:v", "1", str(OUT / "c.png")], check=True)
c = Image.open(OUT / "c.png").convert("RGB"); x = 830; c = c.crop((x, 0, x + 607, 1080)).resize((W, H), Image.LANCZOS)
ombra = Image.linear_gradient("L").resize((W, 800)); n = Image.new("RGB", (W, 800), (8, 5, 3)); c.paste(n, (0, H - 800), ombra)
d = ImageDraw.Draw(c); riga(d, "PRIMAVERA", "Anton-Regular.ttf", 222, 1220, 8, ORO, 5); riga(d, "DI PIOMBO", "Anton-Regular.ttf", 122, 1495, 24, ORO, 4)
c.save(OUT / "copertina.jpg", quality=93)

# quattro parti codificate insieme, ognuna con le sole scritte che le servono; poi unite senza ricodifica
TOT, PARTI = 2877, [0, 720, 1440, 2160, 2877]
def parte(k):
    f0, f1 = PARTI[k], PARTI[k + 1]; t0, dur = f0 / 24, (f1 - f0) / 24
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{t0:.6f}", "-i", str(R / "video.mp4")]
    fc = f"[0]scale={W}:{FH}:flags=lanczos,unsharp=3:3:0.35:3:3:0,pad={W}:{H}:0:{FY}:black,setsar=1[x0];"
    # (immagine, y, da, a): il titolo in alto lascia il posto ai titoli del film
    scritte = [("titolo", 490, 0, 3.4), ("titolo", 490, 7.7, 119.4)] + [(f"s{i:02d}", FY + FH + 40, a, b) for i, (a, b, _) in enumerate(sub)]
    n = 0
    for img, y, a, b in scritte:
        a, b = a - t0, b - t0
        if b <= 0 or a >= dur: continue
        n += 1; cmd += ["-loop", "1", "-framerate", "24", "-t", f"{dur:.6f}", "-i", str(OUT / f"{img}.png")]
        fc += f"[{n}]format=rgba,fade=in:st={a:.3f}:d=0.15:alpha=1,fade=out:st={b - .15:.3f}:d=0.15:alpha=1[t{n}];[x{n - 1}][t{n}]overlay=0:{y}:enable='between(t,{a:.3f},{b:.3f})'[x{n}];" if a > 0 else \
              f"[{n}]format=rgba,fade=out:st={b - .15:.3f}:d=0.15:alpha=1[t{n}];[x{n - 1}][t{n}]overlay=0:{y}:enable='lt(t,{b:.3f})'[x{n}];"
    out = OUT / f"p{k}.mp4"
    subprocess.run(cmd + ["-filter_complex", fc + f"[x{n}]format=yuv420p[out]", "-map", "[out]", "-frames:v", str(f1 - f0), "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
        "-maxrate", "12M", "-bufsize", "24M", "-g", "48", "-profile:v", "high", "-r", "24", "-threads", "1", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", str(out)], check=True)
if "--unisci" not in sys.argv:
    with ThreadPoolExecutor(4) as ex: list(ex.map(parte, range(4)))
# mezzo secondo di copertina in testa, con gli stessi parametri delle altre parti
subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", "24", "-i", str(OUT / "copertina.jpg"), "-vf",
    "scale=in_color_matrix=bt601:out_color_matrix=bt709:in_range=pc:out_range=tv,format=yuv420p,setsar=1", "-frames:v", "12", "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
    "-maxrate", "12M", "-bufsize", "24M", "-g", "48", "-profile:v", "high", "-r", "24", "-threads", "1", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", str(OUT / "inizio.mp4")], check=True)
(OUT / "l.txt").write_text("".join(f"file '{n}.mp4'\n" for n in ["inizio", "p0", "p1", "p2", "p3"]))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(OUT / "l.txt"), "-i", str(R / "finale.wav"), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
    "-af", "adelay=500:all=1,volume=1.5dB,alimiter=limit=0.70:level=false:attack=3:release=60,aresample=48000", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart",
    "-metadata", "title=Primavera di piombo", str(OUT / "primavera_di_piombo_reel_con_copertina.mp4")], check=True)
