"""Regia di Vortice: dal film esistente agli shot, e dagli shot al film montato.

- rileva_shot: tagli di un video (ffmpeg scdet), shot lunghi divisi in parti <= max_dur,
  per ogni parte il fotogramma d'inizio pronto per Wan Image→Video (con didascalie cancellate).
- Montaggio: clip generate o tratti del video sorgente in sequenza, interpolazione 16→24 fps,
  scala al formato finale, ralenti per segmento, didascalie e cartelli (font, colore, ombra)
  con dissolvenza, audio sostituito. Gira in un thread.
- battute: tempo, battiti e attacchi forti di una colonna sonora, per tagliare a ritmo.
"""
from __future__ import annotations

import json
import math
import re
import subprocess
import threading
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path

FONT_DIR = Path(__file__).parent / "fonts"


def _ff(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)


def font_path(nome: str | None) -> str:
    """Un font di backend/fonts per nome (es. "Anton"), o il primo disponibile."""
    if nome:
        for f in FONT_DIR.glob("*.ttf"):
            if f.stem.lower().startswith(nome.lower()):
                return str(f)
    return str(next(iter(sorted(FONT_DIR.glob("SpecialElite*.ttf"))), None)
               or next(FONT_DIR.glob("*.ttf"), "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"))


def battute(audio: Path, sr: int = 22050, hop: int = 512) -> dict:
    """Tempo (BPM), battiti e attacchi forti di una traccia: flusso spettrale + autocorrelazione."""
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(audio), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    y = np.frombuffer(raw, np.float32)
    n_fft = 2048
    if len(y) < n_fft * 4:
        return {"tempo": 0.0, "beats": [], "onsets": [], "duration": len(y) / sr}
    frames = np.lib.stride_tricks.sliding_window_view(y, n_fft)[::hop] * np.hanning(n_fft)
    mag = np.log1p(10 * np.abs(np.fft.rfft(frames, axis=1)))
    flux = np.maximum(0, np.diff(mag, axis=0)).sum(axis=1)
    flux = flux - np.convolve(flux, np.ones(16) / 16, "same")
    flux = np.maximum(flux, 0) / (flux.max() + 1e-9)
    fps = sr / hop
    # tempo: picco dell'autocorrelazione tra 70 e 180 BPM
    ac = np.correlate(flux, flux, "full")[len(flux) - 1:]
    lo, hi = int(fps * 60 / 180), int(fps * 60 / 70)
    lag = lo + int(np.argmax(ac[lo:hi]))
    half = lag // 2  # errore d'ottava: preferisci il tempo doppio se quasi altrettanto forte
    period = half if half >= int(fps * 60 / 200) and ac[half] > 0.5 * ac[lag] else lag
    # battiti: programmazione dinamica semplice (fase migliore, poi aggancio locale)
    phase = int(np.argmax([flux[p::period].sum() for p in range(period)]))
    beats, t = [], phase
    while t < len(flux):
        w = flux[max(0, t - 3):t + 4]
        t2 = max(0, t - 3) + int(np.argmax(w)) if len(w) else t
        beats.append(t2)
        t = t2 + period
    # attacchi forti: massimi locali sopra soglia adattiva, distanza minima 0.25 s
    thr = np.convolve(flux, np.ones(64) / 64, "same") * 1.5 + 0.12
    gap, last, ons = int(0.25 * fps), -10**9, []
    for i in range(1, len(flux) - 1):
        if flux[i] > thr[i] and flux[i] >= flux[i - 1] and flux[i] >= flux[i + 1] and i - last >= gap:
            ons.append(i); last = i
    off = n_fft / 2 / sr
    return {"tempo": round(60 * fps / period, 1), "duration": round(len(y) / sr, 3),
            "beats": [round(b / fps + off, 3) for b in beats], "onsets": [round(o / fps + off, 3) for o in ons]}


def aggancia(tempi: list[float], punti: list[float], tolleranza: float = 0.35) -> list[float]:
    """Sposta ogni taglio sul battito/attacco più vicino entro la tolleranza (montaggio a ritmo)."""
    out = []
    for t in tempi:
        v = min(punti, key=lambda p: abs(p - t)) if punti else t
        out.append(round(v if abs(v - t) <= tolleranza else t, 3))
    return out


def durata(video: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def tagli(video: Path, soglia: float = 10.0, min_shot: float = 0.6) -> list[float]:
    """Istanti dei tagli secondo scdet (punteggio di cambio scena 0-100)."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-an", "-vf",
                        f"scale=320:-2,scdet=threshold={soglia}:sc_pass=1,metadata=print:file=-", "-f", "null", "-"],
                       capture_output=True, text=True)
    out = []
    for t in sorted(float(x) for x in re.findall(r"lavfi\.scd\.time=([0-9.]+)", r.stdout)):
        if t >= min_shot and (not out or t - out[-1] >= min_shot):
            out.append(t)
    return out


def _cancella(img_path: Path, boxes: list[list[int]]):
    """Cancella testo chiaro (didascalie) nei riquadri [x, y, w, h] con inpainting."""
    import cv2
    import numpy as np

    im = cv2.imread(str(img_path))
    m = np.zeros(im.shape[:2], np.uint8)
    for x, y, w, h in boxes:
        m[y:y + h, x:x + w] = 255
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    # testo = più chiaro dello sfondo locale (funziona anche con didascalie non bianche)
    txt = (((g.astype(int) - cv2.medianBlur(g, 31).astype(int)) > 25) & (m > 0)).astype(np.uint8) * 255
    if txt.any():
        im = cv2.inpaint(im, cv2.dilate(txt, np.ones((7, 7), np.uint8)), 9, cv2.INPAINT_TELEA)
        cv2.imwrite(str(img_path), im)


def rileva_shot(video: Path, out_dir: Path, soglia: float = 10.0, max_dur: float = 5.0,
                width: int = 1280, height: int = 544, cancella: list[dict] | None = None) -> list[dict]:
    """Shot del video con fotogramma d'inizio (width x height, ritaglio centrale) per ciascuna parte.

    cancella: [{"start": s, "end": e, "box": [x, y, w, h]}] in pixel del video sorgente.
    """
    tot = durata(video)
    bordi = [0.0, *tagli(video, soglia), tot]
    shots, tag = [], uuid.uuid4().hex[:6]
    for n in range(len(bordi) - 1):
        a, b = bordi[n], bordi[n + 1]
        k = max(1, math.ceil((b - a) / max_dur - 1e-6))
        for j in range(k):
            s, e = a + (b - a) * j / k, a + (b - a) * (j + 1) / k
            name = f"shot_{tag}_{len(shots):03d}.png"
            p, src = out_dir / name, out_dir / f"src_{name}"
            _ff("-ss", f"{s + 0.03:.3f}", "-i", str(video), "-frames:v", "1", str(src))
            boxes = [c["box"] for c in (cancella or []) if c["start"] <= s + 0.03 <= c["end"]]
            if boxes:
                _cancella(src, boxes)
            _ff("-i", str(src), "-vf", f"scale={width}:{height}:force_original_aspect_ratio=increase:flags=lanczos,"
                f"crop={width}:{height}", "-frames:v", "1", str(p))
            src.unlink()
            shots.append(dict(index=len(shots), shot=n, part=j, start=round(s, 3), dur=round(e - s, 3),
                              frames=max(33, min(81, 4 * math.ceil((e - s) * 16 / 4) + 1)), image=name))
    return shots


@dataclass
class Montaggio:
    segments: list  # [{"video": percorso, "start": 0, "dur": s, "interp": bool}]
    width: int = 1920
    height: int = 1080
    fps: int = 24
    audio: str | None = None  # percorso di un file con la traccia audio finale
    captions: list = field(default_factory=list)  # [{"text","start","end","x","y","size","font","color","shadow"}]
    font: str | None = None
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    status: str = "queued"
    progress: float = 0.0
    error: str | None = None
    video: str | None = None
    created: float = field(default_factory=time.time)


def _esc(t: str) -> str:
    return t.replace("\\", "\\\\").replace(":", r"\:").replace("'", r"\'").replace(",", r"\,")


def esegui_montaggio(m: Montaggio, out_dir: Path):
    tmp = out_dir / f"mont_{m.id}"
    tmp.mkdir(exist_ok=True)
    try:
        m.status = "running"
        scale = f"scale={m.width}:{m.height}:flags=lanczos,setsar=1,format=yuv420p"
        parts, t_fine = [], 0.0
        for i, s in enumerate(m.segments):
            # arrotondamento cumulativo: nessuna deriva tra immagine e audio lungo il film
            n_frames = round((t_fine + s["dur"]) * m.fps) - round(t_fine * m.fps)
            t_fine += s["dur"]
            o = tmp / f"{i:03d}.mp4"
            speed = s.get("speed") or 1.0  # < 1 = ralenti
            vf = (f"minterpolate=fps={m.fps}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1" if s.get("interp")
                  else f"fps={m.fps}")
            if speed != 1.0:
                vf = f"setpts={1 / speed:.4f}*PTS,{vf}"
            _ff("-ss", str(s.get("start", 0)), "-i", s["video"], "-vf",
                f"{vf},{scale},tpad=stop_mode=clone:stop_duration=1", "-an",
                "-frames:v", str(n_frames), "-c:v", "libx264", "-crf", "15", "-preset", "medium", str(o))
            parts.append(o)
            m.progress = 0.9 * (i + 1) / len(m.segments)
        (tmp / "lista.txt").write_text("".join(f"file '{p}'\n" for p in parts))
        vf = []
        for c in m.captions:
            a, b, f = c["start"], c["end"], 0.5
            alpha = f"if(lt(t,{a}),0,if(lt(t,{a + f}),(t-{a})/{f},if(lt(t,{b - f}),1,if(lt(t,{b}),({b}-t)/{f},0))))"
            font = font_path(c.get("font") or m.font)
            ombra = ":shadowcolor=black@0.6:shadowx=3:shadowy=3" if c.get("shadow") else ""
            vf.append(f"drawtext=fontfile={font}:text='{_esc(c['text'])}':x={c.get('x', 100)}:y={c.get('y', 'h-120')}:"
                      f"fontsize={c.get('size', 44)}:fontcolor={c.get('color') or '0xF3EADB'}{ombra}:alpha='{alpha}'")
        name = f"montaggio_{m.id}.mp4"
        cmd = ["-f", "concat", "-safe", "0", "-i", str(tmp / "lista.txt")]
        if m.audio:
            cmd += ["-i", m.audio, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "256k", "-shortest"]
        if vf:
            cmd += ["-vf", ",".join(vf)]
        _ff(*cmd, "-c:v", "libx264", "-crf", "17", "-preset", "slow", "-movflags", "+faststart", str(out_dir / name))
        m.video, m.status, m.progress = name, "done", 1.0
    except Exception as e:  # noqa: BLE001
        m.status, m.error = "error", str(e)[-500:]
    finally:
        for p in tmp.glob("*"):
            p.unlink()
        tmp.rmdir()


class Regia:
    def __init__(self, out_dir: Path):
        self.out_dir = out_dir
        self.montaggi: dict[str, Montaggio] = {}

    def monta(self, m: Montaggio) -> Montaggio:
        self.montaggi[m.id] = m
        threading.Thread(target=esegui_montaggio, args=(m, self.out_dir), daemon=True).start()
        return m

    def get(self, mid: str) -> Montaggio | None:
        return self.montaggi.get(mid)


if __name__ == "__main__":  # prova rapida: python regia.py video.mp4
    import sys
    print(json.dumps(tagli(Path(sys.argv[1])), indent=0))
