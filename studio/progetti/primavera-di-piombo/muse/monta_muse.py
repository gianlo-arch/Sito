#!/usr/bin/env python3
"""Montaggio di «Primavera di piombo» girato con Muse Video 2.0 su Higgsfield (118,833 s, 24 fps, 1920x818).
Uso: monta_muse.py cartella_clip musica.mp4 uscita.mp4"""
import subprocess, sys, concurrent.futures as cf
from pathlib import Path
import numpy as np
C, MUS, OUT = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
F = Path(__file__).resolve().parents[3] / "backend/fonts"
T = C / "tmp"; T.mkdir(exist_ok=True)
FPS, SR, TOT = 24, 48000, 2852  # fotogrammi totali = 118,833 s
ZEN = "rotate='(-2+4*t/4.5)*PI/180':ow=iw:oh=ih,crop=iw*0.92:ih*0.92,eq=contrast=1.12:saturation=1.12:gamma=0.92,"
LENTO = "setpts=1.14*PTS,minterpolate=fps=24:mi_mode=mci,"
# clip, inizio, durata nel film, guadagno audio dB, filtro
EDL = [
 ("S1",0,3.2,0,""),("TITOLO",0,4.3,0,""),("S1",3.25,4.0,0,""),("S1",8.96,2.42,0,LENTO),("S1",11.21,3.12,-4,LENTO),
 ("S2",0,14.25,0,""),
 ("S3",0,3.46,0,""),("S3",3.5,2.1,0,""),("S3",5.88,1.8,0,""),("S3",8.0,1.95,-3,""),("S3",10.29,None,3,""),
 ("S4",0,3.2,0,""),("S4",3.25,2.7,0,""),("S4",6.08,2.0,0,""),("G",1.25,1.55,0,""),
 ("D",.6,None,3,""),("S4",13.4,3.1,0,""),("O",.2,None,3,ZEN),
 ("S5",3.16,1.85,0,""),("S5",5.08,1.18,0,""),("S5",6.33,1.38,0,""),("S5",9.9,1.28,0,""),("S5",7.79,2.05,0,""),
 ("S5",11.23,.86,0,""),("S5",12.3,None,0,""),("S5",15.75,None,3,""),
 ("S6",0,9.7,0,""),("NERO",0,None,0,""),
 ("S7",0,None,3,""),("C",.4,5.3,0,""),("S7",8.25,3.9,3,""),("S7",12.67,None,3,""),
 ("S8",.5,7.35,3,""),("S9",0,2.2,-9,""),("S9",3.04,2.4,-13,""),("S9",8.25,None,-5,"FERMO"),
]
# indice segmento -> istante d'inizio obbligato (battute ai tempi del copione)
FISSI = {5: 17.04, 11: 43.9, 16: 56.5, 18: 64.1, 25: 74.0, 26: 75.72, 28: 86.0, 29: 89.9, 32: 103.4, len(EDL): TOT / FPS}
pos, t = [], 0.0
for i, (n, a, d, g, f) in enumerate(EDL):
    if i in FISSI: t = FISSI[i]
    s = round(t * FPS); e = round((FISSI[i + 1] if d is None else t + d) * FPS)
    if i + 1 in FISSI: e = round(FISSI[i + 1] * FPS)
    pos.append((s, e)); t = e / FPS
assert pos[-1][1] == TOT and all(p[1] == q[0] for p, q in zip(pos, pos[1:])), pos
def ff(*a): subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, a)], check=True)
ENC = ["-an", "-c:v", "libx264", "-crf", "14", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-threads", "2"]
def seg(i):
    n, a, d, g, f = EDL[i]; k = pos[i][1] - pos[i][0]; o = T / f"{i:02d}.mp4"
    chiave = T / f"{i:02d}.key"; val = repr((EDL[i], k))
    if o.exists() and chiave.exists() and chiave.read_text() == val: return  # già reso
    if n in ("TITOLO", "NERO"):
        vf = "noise=alls=9:allf=t"
        if n == "TITOLO":
            A = F / "Anton-Regular.ttf"
            base = f"drawtext=fontfile={A}:text='PRIMAVERA DI PIOMBO':fontsize=200:x=(w-tw)/2"
            al = "alpha='if(lt(t,.25),0,min(1,(t-.25)*8))*(1-max(0,(t-3.9)*2.5))'"
            vf = f"{base}+9:y=(h-th)/2+9:fontcolor=0x9C1C10:{al},{base}:y=(h-th)/2:fontcolor=0xFFC400:{al}," + vf
        ff("-f", "lavfi", "-i", f"color=0x070504:s=1920x818:r={FPS}", "-vf", vf, "-frames:v", k, *ENC, o)
    else:
        fermo = f == "FERMO"
        vf = ("" if fermo else f) + "crop=iw:iw/2.347,scale=1920:818:flags=lanczos,setsar=1,unsharp=5:5:0.35"
        if fermo: vf = f"trim=duration=2.6,setpts=PTS-STARTPTS,{vf}"
        ff("-ss", a, "-i", C / f"{n}.mp4", "-vf", vf + f",fps={FPS},tpad=stop_mode=clone:stop_duration=3", "-frames:v", k, *ENC, o)
    chiave.write_text(val)
def pcm(p, a=0, d=None):
    c = ["ffmpeg", "-v", "error", "-ss", str(a)] + (["-t", str(d)] if d else []) + ["-i", str(p), "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(c, capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).copy()
with cf.ThreadPoolExecutor(3) as ex: list(ex.map(seg, range(len(EDL))))
N = round(TOT / FPS * SR); presa = np.zeros((N, 2), np.float32)
for (n, a, d, g, f), (s, e) in zip(EDL, pos):
    if n in ("TITOLO", "NERO"): continue
    x = pcm(C / f"{n}.mp4", a, (e - s) / FPS) * 10 ** (g / 20); r = 480
    x[:r] *= np.linspace(0, 1, r)[:, None]; x[-r:] *= np.linspace(1, 0, r)[:, None]
    p = round(s / FPS * SR); m = min(len(x), N - p); presa[p:p + m] += x[:m]
# inizio di ogni battuta nel film: (clip, istante nella clip, durata, chi, testo)
BATT = [("S2",.26,2.95,"Zeffiro","Sai come lo chiamano il Guglielmo Tell, in America?"),("S2",3.8,.95,"Mercurio","Sentiamo."),("S2",5.5,2.0,"Zeffiro","Il Cavaliere Solitario."),
 ("S2",7.83,1.4,"Zeffiro","Solitario un corno…"),("S2",9.3,1.7,"Zeffiro","…c'aveva sempre il compare."),("S2",11.27,3.0,"Zeffiro","E il compare non lo guarda mai nessuno."),
 ("S4",.7,2.0,"Flora","Le perle ci sono tutte,"),("S4",3.45,1.95,"Flora","…ma uno di voi ha cantato."),("S4",14.2,2.0,"Zeffiro","Io canto solo sotto la doccia."),
 ("S5",3.2,.75,"Flora","Uno…"),("S5",7.79,.7,"Flora","Due."),("S5",16.6,.7,"Flora","Tre."),("C",2.9,2.3,"Sandro","Il caffè lo offre la casa."),
 ("S8",2.6,1.0,"Zeffiro","Il compare."),("S8",5.75,1.0,"Mercurio","Il compare.")]
sub, duck = [], np.ones(N, np.float32)
for c, q, d, chi, txt in BATT:
    i = next(i for i, x in enumerate(EDL) if x[0] == c and x[1] - .05 <= q < x[1] + (pos[i][1] - pos[i][0]) / FPS)
    b = pos[i][0] / FPS + q - EDL[i][1]; sub.append((b, b + d, chi, txt))
    duck[int((b - .15) * SR):int((b + d + .2) * SR)] = 10 ** (-9 / 20)
ker = int(.25 * SR); cs = np.cumsum(np.pad(duck, (ker // 2 + 1, ker // 2), mode="edge")); duck = ((cs[ker:] - cs[:-ker]) / ker)[:N]
mus = pcm(MUS)[:N]; mus = np.pad(mus, ((0, N - len(mus)), (0, 0)))
tt = np.arange(N) / SR
inv = np.interp(tt, [0, 75.95, 76.25, 99.6, 103.8, 110.4, 110.8, 118.0, 118.4], [1, 1, 0, 0, .5, .5, 1.15, 1.15, 0])
mix = presa * 1.0 + mus * (inv * duck * 10 ** (-3 / 20))[:, None]
(T / "mix.f32").write_bytes(mix.astype(np.float32).tobytes())
(T / "l.txt").write_text("".join(f"file '{i:02d}.mp4'\n" for i in range(len(EDL))))
cap = "Firenze, 1975."; vf = []
for k in range(1, len(cap) + 1):  # macchina da scrivere
    a = 8.3 + k * .09; b = a + .09 if k < len(cap) else 11.45
    vf.append(f"drawtext=fontfile={F/'SpecialElite-Regular.ttf'}:text='{cap[:k].replace(',', chr(92)+',')}':x=110:y=690:fontsize=54:fontcolor=0xF6E7C8:shadowcolor=black@0.7:shadowx=3:shadowy=3:enable='gte(t,{a:.2f})*lt(t,{b:.2f})'")
f0 = pos[-1][0] / FPS + 1.75
for dx, col in ((7, "0x9C1C10"), (0, "0xFFC400")):
    vf.append(f"drawtext=fontfile={F/'Anton-Regular.ttf'}:text='FINE':fontsize=230:x=w-tw-150+{dx}:y=(h-th)/2+{dx}:fontcolor={col}:enable='between(t,{f0:.2f},118.3)'")
vf.append("drawbox=t=fill:color=black:enable='gte(t,118.3)'")
PF = F / "PlayfairDisplay-Italic.ttf"
for i, (a, b, _, x) in enumerate(sub):  # sottotitoli incisi, serif corsivo
    (T / f"s{i}.txt").write_text(x); b = max(b, a + 1.1)
    if i + 1 < len(sub): b = min(b, sub[i + 1][0] - .04)
    al = f"min(1,(t-{a:.2f})*8)*min(1,({b:.2f}-t)*8)"
    vf.append(f"drawtext=fontfile={PF}:textfile={T}/s{i}.txt:fontsize=50:x=(w-tw)/2:y=h-108-ascent+40:fontcolor=0xFFF4DC:borderw=2:bordercolor=black@0.55:shadowcolor=black@0.7:shadowx=2:shadowy=3:alpha='{al}':enable='between(t,{a:.2f},{b:.2f})'")
ff("-f", "concat", "-i", T / "l.txt", "-f", "f32le", "-ar", SR, "-ac", "2", "-i", T / "mix.f32", "-vf", ",".join(vf),
   "-af", "loudnorm=I=-16:TP=-1.5:LRA=14,aresample=48000", "-c:v", "libx264", "-crf", "17", "-preset", "veryfast", "-pix_fmt", "yuv420p",
   "-c:a", "aac", "-b:a", "256k", "-frames:v", TOT, "-movflags", "+faststart", OUT)
ts = lambda x: f"{int(x//3600):02d}:{int(x//60)%60:02d}:{x%60:06.3f}"
Path(OUT).with_suffix(".vtt").write_text("WEBVTT\n\n" + "\n".join(f"{ts(a)} --> {ts(b)}\n<v {c}>{x}\n" for a, b, c, x in sub))
for i, p in enumerate(pos): print(i, EDL[i][0], round(p[0] / FPS, 2), round(p[1] / FPS, 2), end=" | ")
