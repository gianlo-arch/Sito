#!/usr/bin/env python3
"""Monta «Primavera di piombo» dalle clip Wan 2.2 (clips/) seguendo piano.json.

Titoli e neri vengono dal montaggio rivisto; le clip a 16 fps sono interpolate a 24 fps
e portate a 1920x822. Didascalia «Firenze, 1975.» e audio con le voci sopra.
Uso: python monta.py rivisto.mp4 audio_con_voci.mp4 font.ttf uscita.mp4
"""
import json, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).parent
riv, aud, font, out = sys.argv[1:5]
tmp = Path(tempfile.mkdtemp())
V = "scale=1920:822:flags=lanczos,setsar=1,format=yuv420p"
ENC = ["-c:v", "libx264", "-crf", "15", "-preset", "medium", "-an"]
parts = []
for s in json.loads((HERE / "piano.json").read_text()):
    o = tmp / f"{s['id']}.mp4"
    if s["orig"]:
        cmd = ["-ss", str(s["start"]), "-i", riv, "-t", str(s["dur"]), "-vf", f"fps=24,{V}"]
    else:
        cmd = ["-i", str(HERE / "clips" / f"{s['id']}.mp4"), "-vf",
               f"minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,{V},tpad=stop_mode=clone:stop_duration=1",
               "-t", str(s["dur"])]
    subprocess.run(["ffmpeg", "-v", "error", "-y", *cmd, *ENC, "-frames:v", str(round(s["dur"] * 24)), str(o)], check=True)
    parts.append(o)
(tmp / "lista.txt").write_text("".join(f"file '{p}'\n" for p in parts))
cap = (f"drawtext=fontfile={font}:text='Firenze, 1975.':x=108:y=688:fontsize=44:fontcolor=0xF3EADB:"
       f"alpha='if(lt(t,9),0,if(lt(t,9.5),(t-9)*2,if(lt(t,12.7),1,if(lt(t,13.2),(13.2-t)*2,0))))'")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(tmp / "lista.txt"), "-i", aud,
                "-filter_complex", f"[0:v]{cap}[v]", "-map", "[v]", "-map", "1:a", "-c:v", "libx264", "-crf", "17",
                "-preset", "slow", "-c:a", "copy", "-t", "118.833", "-movflags", "+faststart", out], check=True)
print("montato:", out)
