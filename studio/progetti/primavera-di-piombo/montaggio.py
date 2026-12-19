#!/usr/bin/env python3
"""Montaggio finale di «Primavera di piombo».

Prende clips/<id>.mp4 (Wan, 16 fps), li porta a 30 fps con interpolazione di movimento,
li taglia ai tempi esatti della sceneggiatura, applica il formato cinemascope 2,35:1
(area immagine 1920×818 in 1920×1080), il titolo giallo grindhouse, il flash bianco, i neri,
il look pellicola (grana, flicker, halation, vignettatura, tremolio del quadro),
la didascalia a macchina da scrivere, i sottotitoli in serif corsivo e la colonna sonora.
Durata finale esatta: 118,8 s (3564 fotogrammi a 30 fps).

Uso:  python montaggio.py [--finto] [--web]
  --finto  crea clip segnaposto per le inquadrature mancanti (prova del montaggio)
  --web    esporta anche una versione leggera 1280×720 per l'anteprima web
"""
import argparse
import json
import shutil
import subprocess
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).parent
SB = json.loads((HERE / "shots.json").read_text())
FPS = 30
W, H, IH = 1920, 1080, 818          # quadro, altezza area immagine 2,35:1
WORK = HERE / "montaggio_tmp"
FONTS = HERE / "fonts"
FONT_URLS = {  # caratteri open (OFL/Apache) dal repository google/fonts
    "Anton-Regular.ttf": "https://raw.githubusercontent.com/google/fonts/main/ofl/anton/Anton-Regular.ttf",
    "PlayfairDisplay-Italic.ttf":
        "https://raw.githubusercontent.com/google/fonts/main/ofl/playfairdisplay/PlayfairDisplay-Italic%5Bwght%5D.ttf",
    "SpecialElite-Regular.ttf":
        "https://raw.githubusercontent.com/google/fonts/main/apache/specialelite/SpecialElite-Regular.ttf",
}


def sh(*cmd):
    subprocess.run([str(c) for c in cmd], check=True)


def ff(*args):
    sh("ffmpeg", "-loglevel", "error", "-y", *args)


def probe_dur(p):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def fonts():
    FONTS.mkdir(exist_ok=True)
    for name, url in FONT_URLS.items():
        if not (FONTS / name).exists():
            urllib.request.urlretrieve(url, FONTS / name)
    return {k.split("-")[0]: str(FONTS / k) for k in FONT_URLS}


ENC = ["-c:v", "libx264", "-preset", "medium", "-crf", "14", "-pix_fmt", "yuv420p", "-r", str(FPS)]


def fake_clip(shot, n):
    """Clip segnaposto (solo per provare il montaggio)."""
    out = HERE / "clips" / f"{shot['id']}.mp4"
    out.parent.mkdir(exist_ok=True)
    ff("-f", "lavfi", "-i", f"testsrc2=s=1280x720:r=16:d={n / 16}", "-vf",
       f"drawtext=text='{shot['id']}':fontsize=120:fontcolor=white:x=(w-tw)/2:y=(h-th)/2",
       "-frames:v", n, "-c:v", "libx264", "-pix_fmt", "yuv420p", out)


INTERP = "blend"


def seg_from_clip(src, offset, dur, out, freeze_last=0.0):
    """Clip Wan → 30 fps interpolati, ritaglio 2,35:1, 1920×818."""
    clip_d = probe_dur(src)
    use = dur - freeze_last
    stretch = max(1.0, use / max(0.1, clip_d - offset))     # se la clip è corta la rallenta un poco
    vf = (f"trim=start={offset:.3f},setpts=(PTS-STARTPTS)*{stretch:.4f},"
          + (f"minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1," if INTERP == "mci"
             else f"framerate=fps={FPS}:interp_start=0:interp_end=255:scene=100,") +
          f"crop=iw:iw/2.35,scale={W}:{IH}:flags=lanczos,setsar=1")
    if freeze_last:
        vf += f",tpad=stop_mode=clone:stop_duration={freeze_last + 0.2:.3f}"
    ff("-i", src, "-vf", vf, "-t", f"{dur:.3f}", *ENC, "-an", out)


def seg_color(color, dur, out):
    ff("-f", "lavfi", "-i", f"color=c={color}:s={W}x{IH}:r={FPS}:d={dur:.3f}", *ENC, out)


def seg_title(dur, out, fnt):
    """PRIMAVERA DI PIOMBO: giallo vivo, ombra, dissolvenza in entrata, flicker e grana."""
    frames = WORK / "title"
    frames.mkdir(exist_ok=True)
    font = ImageFont.truetype(fnt["Anton"], 190)
    base = Image.new("RGBA", (W, IH), (0, 0, 0, 0))
    d = ImageDraw.Draw(base)
    text = "PRIMAVERA DI PIOMBO"
    tw, th = d.textbbox((0, 0), text, font=font)[2:]
    x, y = (W - tw) // 2, (IH - th) // 2 - 30
    shadow = Image.new("RGBA", (W, IH), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).text((x + 12, y + 14), text, font=font, fill=(120, 20, 0, 255))
    shadow = shadow.filter(ImageFilter.GaussianBlur(2))
    d.text((x, y), text, font=font, fill=(255, 214, 0, 255), stroke_width=3, stroke_fill=(200, 60, 0, 255))
    glow = base.filter(ImageFilter.GaussianBlur(18))
    import random
    rnd = random.Random(3)
    n = int(round(dur * FPS))
    for i in range(n):
        a = min(1.0, i / (0.9 * FPS)) * (0.92 + 0.08 * rnd.random())
        im = Image.new("RGB", (W, IH), (6, 4, 3))
        for layer, k in ((glow, 0.7), (shadow, 1.0), (base, 1.0)):
            lay = layer.copy()
            lay.putalpha(lay.getchannel("A").point(lambda v, a=a * k: int(v * a)))
            im.paste(lay, (rnd.randint(-2, 2), rnd.randint(-2, 2)), lay)
        im.save(frames / f"t_{i:04d}.png")
    ff("-framerate", FPS, "-i", frames / "t_%04d.png", "-vf", "noise=alls=18:allf=t", *ENC, out)


def ass_time(t):
    h, m = int(t // 3600), int(t % 3600 // 60)
    return f"{h}:{m:02d}:{t % 60:05.2f}"


def subtitles(path):
    """Battute in serif corsivo nella banda nera bassa + didascalia a macchina da scrivere."""
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Battuta,Playfair Display,60,&H00F2F2F0,&H000000FF,&H00101010,&H64000000,0,1,0,0,100,100,0.5,0,1,1.6,1.2,2,120,120,62,1
Style: Chi,Playfair Display,30,&H0000C8FF,&H000000FF,&H00101010,&H64000000,0,1,0,0,100,100,3,0,1,1,1,2,120,120,124,1
Style: Macchina,Special Elite,58,&H00E6F0F5,&H000000FF,&H00000000,&H64000000,0,0,0,0,100,100,2,0,1,1.4,1.5,1,140,120,{H - IH + (H - IH) // 2 + 40},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    for t0, t1, who, text in SB["lines"]:
        ev.append(f"Dialogue: 0,{ass_time(t0)},{ass_time(t1)},Battuta,,0,0,0,,{{\\fad(120,160)}}{text}")
    cap = "Firenze, 1975."
    t = 7.4
    for i in range(1, len(cap) + 1):
        t_next = t + 0.09
        end = t_next if i < len(cap) else 10.0
        ev.append(f"Dialogue: 0,{ass_time(t)},{ass_time(end)},Macchina,,0,0,0,,{cap[:i]}")
        t = t_next
    path.write_text(head + "\n".join(ev) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--finto", action="store_true")
    ap.add_argument("--web", action="store_true")
    ap.add_argument("--riusa", action="store_true", help="riusa i segmenti già montati, rifà solo look/sottotitoli/audio")
    ap.add_argument("--interp", choices=["blend", "mci"], default="blend",
                    help="16→30 fps: blend (veloce) o mci (interpolazione di movimento, molto più lenta)")
    a = ap.parse_args()
    global INTERP
    INTERP = a.interp
    fnt = fonts()
    if not (a.riusa and (WORK / "grezzo.mp4").exists()):
        shutil.rmtree(WORK, ignore_errors=True)
        WORK.mkdir()
        build_segments(a, fnt)
    finish(a)


def build_segments(a, fnt):
    segs = []
    for k, s in enumerate(SB["shots"]):
        dur = round(s["t1"] - s["t0"], 3)
        out = WORK / f"seg_{k:02d}_{s['id']}.mp4"
        if s["kind"] == "gen":
            src = HERE / "clips" / f"{s['id']}.mp4"
            if not src.exists():
                if not a.finto:
                    raise SystemExit(f"Manca la clip {src}")
                n = min(81, ((max(17, round(dur * 16) + 1) + 2) // 4) * 4 + 1)
                fake_clip(s, n)
            seg_from_clip(src, 0.0, dur, out, freeze_last=0.6 if s["id"] == "s45" else 0.0)
        elif s["kind"] == "reuse":
            src_id, _ = s["src"]
            src = HERE / "clips" / f"{src_id}.mp4"
            seg_from_clip(src, max(0.0, probe_dur(src) - dur - 0.1), dur, out)   # coda della stessa ripresa
        elif s["kind"] == "title":
            seg_title(dur, out, fnt)
        elif s["kind"] == "flash":
            seg_color("white", dur, out)
        else:
            seg_color("black", dur, out)
        got = probe_dur(out)
        print(f"{s['id']:7s} {s['t0']:6.1f}-{s['t1']:6.1f}  {got:.3f}s", flush=True)
        segs.append(out)

    lst = WORK / "lista.txt"
    lst.write_text("".join(f"file '{p.name}'\n" for p in segs))
    ff("-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", WORK / "grezzo.mp4")


def finish(a):

    subtitles(WORK / "sottotitoli.ass")
    audio = HERE / "audio.wav"
    if not audio.exists():
        sh("python3", HERE / "colonna_sonora.py", "--out", audio)
    look = (
        # tremolio del quadro (±2 px), flicker di esposizione, halation sulle luci (in RGB),
        # grana 35 mm solo sulla luminanza, vignettatura
        f"crop={W - 8}:{IH - 6}:4+2*sin(n*1.7):3+1.5*sin(n*2.3),scale={W}:{IH},"
        "eq=brightness='0.012*sin(n*0.9)+0.008*sin(n*2.7)':eval=frame,format=gbrp,"
        "split[a][b];[b]curves=all='0/0 0.72/0 1/1',gblur=sigma=22[h];[a][h]blend=all_mode=screen:all_opacity=0.35,"
        "format=yuv420p,noise=c0s=10:c0f=t+u,vignette=angle=PI/4.6,"
        f"pad={W}:{H}:0:{(H - IH) // 2}:black,"
        f"subtitles={WORK / 'sottotitoli.ass'}:fontsdir={FONTS}"
    )
    final = HERE / "primavera_di_piombo.mp4"
    ff("-i", WORK / "grezzo.mp4", "-i", audio, "-filter_complex", f"[0:v]{look}[v]", "-map", "[v]", "-map", "1:a",
       "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", "-r", FPS,
       "-c:a", "aac", "-b:a", "192k", "-t", "118.8", "-movflags", "+faststart", final)
    print(f"\n{final}: {probe_dur(final):.3f} s")
    if a.web:
        web = HERE / "primavera_di_piombo_web.mp4"
        ff("-i", final, "-vf", "scale=1280:720:flags=lanczos", "-c:v", "libx264", "-preset", "slow", "-crf", "24",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-t", "118.8", "-movflags", "+faststart", web)
        print(f"{web}: {probe_dur(web):.3f} s, {web.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
