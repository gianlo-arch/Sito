#!/usr/bin/env python3
"""Montaggio di «Primavera di piombo» girato con Muse Video 2.0 su Higgsfield (118,833 s, 24 fps, 1920x818).
Uso: monta_muse.py cartella_clip musica_senza_voci.mp3 uscita.mp4
Primo passaggio: scrive cartella_clip/presa.mp3 (presa diretta di tutto il film). Se accanto ci sono presa_vo.mp3 e
presa_nv.mp3 (la stessa traccia divisa in voci e rumori) le voci passano SOLO dentro le battute del copione."""
import subprocess, sys, concurrent.futures as cf
from pathlib import Path
import numpy as np
C, MUS, OUT = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
F = Path(__file__).resolve().parents[3] / "backend/fonts"
T = C / "tmp"; T.mkdir(exist_ok=True)
FPS, SR, TOT = 24, 48000, 2852  # fotogrammi totali = 118,833 s
LENTO = "setpts=1.14*PTS,minterpolate=fps=24:mi_mode=mci,"
# una sola pellicola per tutte le riprese: meno arancione, ombre fredde, grana fine
PELLICOLA = "eq=saturation=0.80:contrast=1.04:gamma=1.02,colorbalance=rs=-0.02:bs=0.03:rm=-0.05:bm=0.04:rh=-0.03:bh=0.03,noise=alls=6:allf=t"
def Z(z, x=.5, y=.5): return f"crop=iw/{z}:ih/{z}:(iw-ow)*{x}:(ih-oh)*{y},"  # stringe l'inquadratura
CALDO = "colorbalance=gm=0.03:bm=-0.08:gh=0.01:bh=-0.05,"  # toglie il viola alla pelle in ombra
SENZA_VOCI = {"F1", "F2", "F3", "P1"}  # riprese mute: audio diretto, senza passare dalla separazione
# clip, inizio, durata nel film, guadagno audio dB, filtro
EDL = [
 ("S1",0,3.2,0,""),("TITOLO",0,4.3,0,""),("S1",3.25,4.0,0,""),("S1",8.96,2.42,0,LENTO),("S1",11.21,3.12,-4,LENTO),
 ("S2",0,11.18,0,""),("S2",11.18,None,0,Z(1.15,1,.4)),
 ("I1",.35,4.25,0,""),("M1",.9,2.3,8,""),("S3",5.92,1.75,0,""),("S3",8.65,1.25,0,""),("S3",10.29,None,3,""),
 ("S4",0,3.2,0,""),("S4",3.29,2.7,0,""),("S4",6.08,1.95,0,""),("G",1.25,1.6,0,""),("D",.75,1.9,3,""),("O",.5,None,3,Z(1.05)),
 ("S4",13.25,3.1,0,""),
 # triello: soltanto occhi, sempre piu' stretti e veloci
 ("E1",.1,2.7,6,""),("E2",.5,2.5,6,CALDO),("E3",.35,2.0,6,""),("E4",1.2,1.8,6,CALDO),("E1",2.7,1.35,6,Z(1.12)),("E2",3.0,1.3,6,CALDO+Z(1.08)),
 ("E3",2.4,.95,6,Z(1.12)),("E1",3.9,.7,6,Z(1.25)),("E2",4.25,.55,6,CALDO+Z(1.2)),("E3",3.6,.42,6,Z(1.25)),("E1",4.5,.3,6,Z(1.35)),("E4",4.0,None,6,CALDO+Z(1.06)),
 # "Tre.": il dito entra nella guardia
 ("F1",1.25,1.0,3,Z(1.2,.3,.6)),("F2",1.45,.85,3,Z(1.2,.3,.6)),("F3",1.4,.95,8,Z(1.2,.5,.6)),
 ("P1",.5,6.5,2,""),("NERO",0,None,0,""),
 ("S7",1.3,2.85,3,""),("C2",0,6.3,0,""),("S7",8.25,4.05,3,""),("X1",.3,None,6,""),
 ("B1",0,7.0,0,""),("S9",3.04,2.1,-13,""),("Z1",.9,None,-15,"FERMO"),
]
# indice segmento -> istante d'inizio obbligato (battute ai tempi del copione)
FISSI = {5: 17.04, 7: 31.29, 12: 43.9, 18: 56.35, 31: 75.1, 36: 86.7, 40: 103.5, len(EDL): TOT / FPS}
FERMA = 4.1  # secondi di ripresa dell'ultima inquadratura prima del fermo immagine
# suoni che partono sul nero: clip, inizio, durata, istante nel film, dB
SUONI = [("S7",0,1.3,85.4,3)]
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
    chiave = T / f"{i:02d}.key"; val = repr((EDL[i], k, PELLICOLA, FERMA))
    if o.exists() and chiave.exists() and chiave.read_text() == val: return  # già reso
    if n in ("TITOLO", "NERO"):
        vf = "noise=alls=6:allf=t"
        if n == "TITOLO":
            A = F / "Anton-Regular.ttf"
            base = f"drawtext=fontfile={A}:text='PRIMAVERA DI PIOMBO':fontsize=200:x=(w-tw)/2"
            al = "alpha='if(lt(t,.25),0,min(1,(t-.25)*8))*(1-max(0,(t-3.9)*2.5))'"
            vf = f"{base}+9:y=(h-th)/2+9:fontcolor=0x9C1C10:{al},{base}:y=(h-th)/2:fontcolor=0xFFC400:{al}," + vf
        ff("-f", "lavfi", "-i", f"color=0x070504:s=1920x818:r={FPS}", "-vf", vf, "-frames:v", k, *ENC, o)
    else:
        fermo = f == "FERMO"
        vf = ("" if fermo else f) + "crop=iw:iw/2.347,scale=1920:818:flags=lanczos,setsar=1," + PELLICOLA
        if fermo: vf = f"trim=duration={FERMA},setpts=PTS-STARTPTS,{vf}"
        ff("-ss", a, "-i", C / f"{n}.mp4", "-vf", vf + f",fps={FPS},tpad=stop_mode=clone:stop_duration=3", "-frames:v", k, *ENC, o)
    chiave.write_text(val)
def pcm(p, a=0, d=None):
    c = ["ffmpeg", "-v", "error", "-ss", str(a)] + (["-t", str(d)] if d else []) + ["-i", str(p), "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(c, capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).copy()
with cf.ThreadPoolExecutor(3) as ex: list(ex.map(seg, range(len(EDL))))
N = round(TOT / FPS * SR); presa = np.zeros((N, 2), np.float32)
def posa(clip, a, d, quando, g, r1=480, r2=480):
    x = pcm(C / f"{clip}.mp4", a, d) * 10 ** (g / 20)
    if r1: x[:r1] *= np.linspace(0, 1, r1)[:, None]
    if r2: x[-r2:] *= np.linspace(1, 0, r2)[:, None]
    p = round(quando * SR); m = min(len(x), N - p); presa[p:p + m] += x[:m]
unite = lambda i: 0 < i < len(EDL) and EDL[i][0] == EDL[i - 1][0] and abs(EDL[i - 1][1] + (pos[i - 1][1] - pos[i - 1][0]) / FPS - EDL[i][1]) < .05
for i, ((n, a, d, g, f), (s, e)) in enumerate(zip(EDL, pos)):
    if n not in ("TITOLO", "NERO"): posa(n, a, (e - s) / FPS, s / FPS, g, 0 if unite(i) else 480, 0 if unite(i + 1) else 480)
for x in SUONI: posa(*x)
diretta = presa.copy()
# battute: (clip, istante nella clip, durata, chi, testo[, istante nel film se la voce e' fuori campo])
BATT = [("S2",.26,2.95,"Zeffiro","Sai come lo chiamano il Guglielmo Tell, in America?"),("S2",3.8,.95,"Mercurio","Sentiamo."),("S2",5.5,2.0,"Zeffiro","Il Cavaliere Solitario."),
 ("S2",7.83,1.4,"Zeffiro","Solitario un corno…"),("S2",9.3,1.7,"Zeffiro","…c'aveva sempre il compare."),("S2",11.27,3.0,"Zeffiro","E il compare non lo guarda mai nessuno."),
 ("S4",.7,2.0,"Flora","Le perle ci sono tutte,"),("S4",3.45,1.95,"Flora","…ma uno di voi ha cantato."),("S4",14.2,2.0,"Zeffiro","Io canto solo sotto la doccia."),
 ("S5",3.2,.75,"Flora","Uno…",64.95),("S5",7.79,.7,"Flora","Due.",70.1),("S5",16.6,.7,"Flora","Tre.",74.55),("C2",2.45,2.3,"Sandro","Il caffè lo offre la casa."),
 ("B1",1.7,.95,"Zeffiro","Il compare."),("B1",4.8,1.4,"Mercurio","Il compare.")]
sub, duck, porta = [], np.ones(N, np.float32), np.zeros(N, np.float32)
for c, q, d, chi, txt, *fuori in BATT:
    if fuori: b = fuori[0]; posa(c, q - .08, d + .2, b - .08, 0, 960, 2400)
    else:
        i = next(i for i, x in enumerate(EDL) if x[0] == c and x[1] - .05 <= q < x[1] + (pos[i][1] - pos[i][0]) / FPS)
        b = pos[i][0] / FPS + q - EDL[i][1]
    sub.append((b, b + d, chi, txt))
    duck[int((b - .15) * SR):int((b + d + .2) * SR)] = 10 ** (-9 / 20); porta[int((b - .08) * SR):int((b + d + .15) * SR)] = 1
def liscia(x, sec):
    k = int(sec * SR); cs = np.cumsum(np.pad(x, (k // 2 + 1, k // 2), mode="edge"), dtype=np.float64); return ((cs[k:] - cs[:-k]) / k)[:N].astype(np.float32)
duck, porta = liscia(duck, .25), liscia(porta, .05)
def mp3(x, f): subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-b:a", "320k", str(f)], input=x.astype(np.float32).tobytes(), check=True)
mp3(presa * .5, C / "presa.mp3")
def lungo(f): x = pcm(f)[:N]; return np.pad(x, ((0, N - len(x)), (0, 0)))
if (C / "presa_vo.mp3").exists():
    voci, rumori = lungo(C / "presa_vo.mp3") * 2, lungo(C / "presa_nv.mp3") * 2
    voci *= porta[:, None]
    for a, b, chi, txt in sub:  # tutte le battute allo stesso livello
        x = voci[int(a * SR):int(b * SR)]; r = np.sqrt(np.mean(np.sort(np.abs(x).max(1))[len(x) // 2:] ** 2)) + 1e-6
        g = np.clip(10 ** (-15 / 20) / r, .5, 2.5); voci[int((a - .08) * SR):int((b + .15) * SR)] *= g; print(f"{txt} {20*np.log10(g):+.1f} dB")
    for (n, *_), (s0, e0) in zip(EDL, pos):
        if n in SENZA_VOCI: q = slice(round(s0 / FPS * SR), round(e0 / FPS * SR)); rumori[q] = diretta[q]
    presa = rumori + voci
mus = pcm(MUS)[:N]; mus = np.pad(mus, ((0, N - len(mus)), (0, 0)))
tt = np.arange(N) / SR
inv = np.interp(tt, [0, 74.35, 74.6, 99.6, 102.5, 104.5, 110.2, 110.6, 118.0, 118.4], [1, 1, 0, 0, .6, .4, .4, 1.15, 1.15, 0])
mix = presa * 1.0 + mus * (inv * duck * 10 ** (-3 / 20))[:, None]
(T / "mix.f32").write_bytes(mix.astype(np.float32).tobytes())
(T / "l.txt").write_text("".join(f"file '{i:02d}.mp4'\n" for i in range(len(EDL))))
cap = "Firenze, 1975."; vf = []
for k in range(1, len(cap) + 1):  # macchina da scrivere
    a = 8.3 + k * .09; b = a + .09 if k < len(cap) else 11.45
    vf.append(f"drawtext=fontfile={F/'SpecialElite-Regular.ttf'}:text='{cap[:k].replace(',', chr(92)+',')}':x=110:y=690:fontsize=54:fontcolor=0xF6E7C8:shadowcolor=black@0.7:shadowx=3:shadowy=3:enable='gte(t,{a:.2f})*lt(t,{b:.2f})'")
f0 = pos[-1][0] / FPS + FERMA + .1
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
