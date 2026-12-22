#!/usr/bin/env python3
"""Primavera di piombo, versione di novembre corretta: montaggio video.

Ricalca al fotogramma (24 fps, 2877 fotogrammi) il primo montaggio di novembre.
Uso: monta_video.py CARTELLA   (che contiene up/*.mp4, i materiali a 1080p)
"""
import subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

R = Path(sys.argv[1]).resolve(); U = R / "up"; T = R / "seg"; T.mkdir(exist_ok=True)
FONT = Path(__file__).resolve().parents[3] / "backend" / "fonts"
W, H = 2520, 1080
# pellicola: meno arancio di novembre, neri profondi, grana fine
BASE = ("eq=contrast=1.07:saturation=0.90:gamma=0.97,"
        "colorbalance=rs=-0.02:bs=0.02:rm=-0.035:bm=0.03:rh=-0.02:bh=0.02")
MUSE = ("eq=contrast=1.12:saturation=0.92:gamma=0.95,"
        "colorbalance=rs=-0.03:gs=0.01:bs=0.00:rm=-0.04:gm=0.01:bm=0.01:rh=-0.02:bh=0.01")
FINALE = "vignette=angle=PI/7:mode=forward,noise=alls=5:allf=t"

# rullo C (riprese corrette): fotogramma iniziale di ogni pezzo
C = dict(alto=0, largo=70, tre=174, sorriso=208, caffe=252, banco=391, sandro=455, auto=551)
B = dict(zef=0, mer=48, flora=95, dita=95, petali=246, vetro=310, uscita=403, occhiali=502, compare=600)

def crop(z, cx, cy):
    return f"crop=iw/{z}:ih/{z}:(iw-iw/{z})*{cx}:(ih-ih/{z})*{cy},scale={W}:{H}:flags=lanczos,"

# (nome, sorgente, primo fotogramma, quanti, filtro in piu')
EDL = [
    ("disco", "86457dbf", 0, 82, ""),
    ("titolo", "TITOLO", 0, 102, ""),
    ("bar", "86457dbf", 83, 243, "DIDA"),
    ("tell", "911a7d98", 0, 361, ""),
    ("entrata", "A", 0, 289, "LENTE"),
    ("perle", "a3820e81", 0, 361, ""),
    # triello: posizioni, occhi
    ("alto", "C", C["alto"], 66, ""),
    ("occhi_zef", "B", B["zef"], 48, ""),
    ("occhi_mer", "B", B["mer"], 46, ""),
    ("occhi_san", "C", C["sandro"], 50, ""),
    ("uno_due", "B", B["flora"], 78, ""),
    # solo occhi, sempre piu' stretti
    ("o1", "B", B["zef"] + 20, 8, crop(1.35, .5, .45)),
    ("o2", "B", B["mer"] + 20, 8, crop(1.35, .5, .3)),
    ("o3", "C", C["sandro"] + 70, 8, crop(1.35, .5, .4)),
    ("o4", "B", B["zef"] + 34, 6, crop(2.3, .92, .42)),
    ("o5", "B", B["mer"] + 32, 6, crop(2.3, .12, .42)),
    ("o6", "C", C["sandro"] + 84, 6, crop(2.3, .88, .4)),
    ("goccia", "B", B["dita"] + 131, 20, ""),
    ("tre", "C", C["tre"], 28, ""),
    # il dito sul grilletto arriva solo adesso
    ("d1", "B", B["dita"] + 80, 8, ""),
    ("d2", "B", B["dita"] + 90, 6, ""),
    ("d3", "B", B["dita"] + 100, 6, ""),
    ("petali", "C", C["largo"] + 3, 97, ""),
    ("increduli", "B", B["petali"], 62, ""),
    ("sorriso", "C", C["sorriso"] + 6, 35, ""),
    ("nero1", "NERO", 0, 10, ""),
    ("vetro", "B", B["vetro"], 93, ""),
    ("caffe", "C", C["caffe"], 117, "CAFFE"),
    ("banco", "C", C["banco"] + 4, 52, ""),
    ("uscita", "B", B["uscita"], 99, ""),
    ("alfa", "C", C["auto"], 144, ""),
    ("compare", "B", B["compare"], 119, "crop=iw*0.865:ih*0.865:0:ih*0.12,scale=%d:%d:flags=lanczos," % (W, H)),
    ("occhiali", "B", B["occhiali"], 98, ""),
    ("fine", "FINE", 0, 101, ""),
    ("nero2", "NERO", 0, 14, ""),
]
assert sum(e[3] for e in EDL) == 2877, sum(e[3] for e in EDL)

def testo(righe, nome, ombra=0):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for txt, font, corpo, x, y, passo, col, ancora in righe:
        f = ImageFont.truetype(str(FONT / font), corpo)
        larg = sum(f.getlength(c) for c in txt) + passo * (len(txt) - 1)
        px = x - larg / 2 if ancora == "c" else x
        for c in txt:
            if ombra: d.text((px + ombra, y + ombra), c, font=f, fill=(0, 0, 0, 200))
            d.text((px, y), c, font=f, fill=col); px += f.getlength(c) + passo
    im.save(R / f"{nome}.png")

def font(nome):
    return next(p.name for p in FONT.iterdir() if p.name.lower().startswith(nome))

ORO = (244, 197, 0, 255)
A, S = font("anton"), font("specialelite")
testo([("PRIMAVERA", A, 326, W / 2, 205, 22, ORO, "c"), ("DI PIOMBO", A, 160, W / 2, 655, 46, ORO, "c")], "titolo")
testo([("Firenze, 1975.", S, 74, 140, 900, 1, (240, 228, 200, 255), "s")], "dida", 3)
testo([("FINE", A, 330, W * .80, 560, 16, ORO, "c")], "fine", 7)

ENC = ["-an", "-r", "24", "-c:v", "libx264", "-crf", "11", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-threads", "1"]

def fai(i):
    nome, src, da, n, extra = EDL[i]; out = T / f"{i:02d}.mp4"; key = T / f"{i:02d}.key"
    val = repr((EDL[i], BASE, MUSE, FINALE, W))
    if out.exists() and key.exists() and key.read_text() == val: return
    dur = n / 24; cmd = ["ffmpeg", "-v", "error", "-y"]
    if src == "NERO":
        cmd += ["-f", "lavfi", "-i", f"color=black:s={W}x{H}:r=24:d={dur}"]; fc = "[0]null[v]"
    elif src == "TITOLO":
        cmd += ["-f", "lavfi", "-i", f"color=black:s={W}x{H}:r=24:d={dur}", "-loop", "1", "-framerate", "24", "-i", str(R / "titolo.png")]
        fc = f"[1]format=rgba,fade=in:st=0.10:d=0.25:alpha=1[t];[0][t]overlay=shortest=1,noise=alls=4:allf=t[v]"
    else:
        grado = MUSE if src == "C" else BASE
        if src == "FINE":
            f = R / "ultimo.png"
            if not f.exists():
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(U / "B.mp4"), "-vf", f"select='eq(n,{B['occhiali'] + 97})'", "-frames:v", "1", str(f)], check=True)
            cmd += ["-loop", "1", "-framerate", "24", "-i", str(f), "-loop", "1", "-framerate", "24", "-i", str(R / "fine.png")]
            fc = (f"[0]scale={W}:{H}:flags=lanczos,setsar=1,{grado},{FINALE}[b];[1]format=rgba,fade=in:st=0.35:d=0.5:alpha=1,"
                  f"fade=out:st={dur - .45}:d=0.4:alpha=1[t];[b][t]overlay=shortest=1,fade=out:st={dur - .35}:d=0.33[v]")
        else:
            cmd += ["-i", str(U / f"{src}.mp4")]
            sel = f"trim=start_frame={da}:end_frame={da + n},setpts=PTS-STARTPTS,"
            if extra == "CAFFE":
                fr = ([round(k * 59 / 45) for k in range(45)] + list(range(59, 90)) + [90 + round(k * 21 / 13) for k in range(13)] + list(range(111, 139)))
                assert len(fr) == n
                sel = "select='" + "+".join(f"eq(n,{da + x})" for x in fr) + "',setpts=N/24/TB,"; extra = ""
            if extra == "LENTE":  # il fotogramma 160 ha ancora il marchio sulla lente: si ripete il 159
                sel = "loop=loop=1:size=1:start=159,select='not(eq(n,161))',setpts=N/24/TB,"; extra = ""
            dida = extra == "DIDA"; extra = "" if dida else extra
            fc = f"[0]{sel}{extra}scale={W}:{H}:flags=lanczos,setsar=1,{grado},{FINALE}[b]"
            if dida:
                cmd += ["-loop", "1", "-framerate", "24", "-i", str(R / "dida.png")]
                fc += ";[1]format=rgba,fade=in:st=0.7:d=0.5:alpha=1,fade=out:st=3.7:d=0.5:alpha=1[t];[b][t]overlay=shortest=1[v]"
            else: fc = fc[:-3] + "[v]"
    subprocess.run(cmd + ["-filter_complex", fc, "-map", "[v]", "-frames:v", str(n)] + ENC + [str(out)], check=True)
    key.write_text(val)

solo = sys.argv[2:]  # nomi dei soli pezzi da rifare (per le prove)
idx = [i for i, e in enumerate(EDL) if not solo or e[0] in solo]
with ThreadPoolExecutor(4) as ex: list(ex.map(fai, idx))
if not solo:
    (T / "l.txt").write_text("".join(f"file '{i:02d}.mp4'\n" for i in range(len(EDL))))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(T / "l.txt"), "-c", "copy", str(R / "video.mp4")], check=True)
t = 0
for i, e in enumerate(EDL): print(f"{i:02d} {e[0]:10s} {t:5d} {t / 24:8.3f}"); t += e[3]
