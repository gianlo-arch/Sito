"""Vortice Studio — server FastAPI per generazione video con modelli Wan open source."""
from __future__ import annotations

import os
import uuid
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from engine import MOCK, OUTPUT_DIR, UPLOAD_DIR, Engine, Job
from presets import MODELS, public_catalog
from regia import FONT_DIR, Montaggio, Regia, aggancia, battute, rileva_shot

app = FastAPI(title="Vortice Studio", version="1.0")
engine = Engine()
regia = Regia(OUTPUT_DIR)
FRONTEND = Path(__file__).parent.parent / "frontend"
MAX_UPLOAD = 60 * 1024 * 1024
MAX_VIDEO = 1024 * 1024 * 1024  # film sorgente e tracce audio


class GenerateRequest(BaseModel):
    prompt: str = Field(min_length=3, max_length=2000)
    model: str = "wan2.1-t2v-1.3b"
    camera: str = "static"
    style: str = "none"
    aspect: str = "16:9"
    seconds: float = Field(5.0, ge=1, le=7.5)
    steps: int = Field(30, ge=4, le=60)
    guidance: float = Field(5.0, ge=1, le=12)
    seed: int | None = Field(None, ge=0, le=2**32 - 1)
    negative: str = Field("", max_length=1000)
    image: str | None = None
    lora: str | None = None
    lora_scale: float = Field(1.0, ge=0, le=2)
    control: str | None = None
    refs: list[str] = Field(default_factory=list, max_length=4)
    conditioning_scale: float = Field(1.0, ge=0, le=2)
    fast: bool = False
    num_frames: int | None = Field(None, ge=1, le=81)


def _public(job: Job) -> dict:
    d = job.__dict__.copy()
    d["queue_position"] = engine.queue_position(job.id) if job.status == "queued" else 0
    d["video_url"] = f"/media/{job.video}" if job.video else None
    d["thumb_url"] = f"/media/{job.thumb}" if job.thumb else None
    d["image_url"] = f"/media/uploads/{job.image}" if job.image else None
    return d


@app.get("/api/catalog")
def catalog():
    return {**public_catalog(), "mock": MOCK}


@app.post("/api/upload")
async def upload(file: UploadFile = File(...)):
    ext = Path(file.filename or "").suffix.lower()
    if ext not in (".png", ".jpg", ".jpeg", ".webp", ".mp4", ".mov", ".mp3", ".wav", ".m4a"):
        raise HTTPException(400, "Formato non supportato (immagini, video .mp4/.mov, audio .mp3/.wav/.m4a)")
    data = await file.read()
    limit = MAX_UPLOAD if ext in (".png", ".jpg", ".jpeg", ".webp") else MAX_VIDEO
    if len(data) > limit:
        raise HTTPException(413, f"File troppo grande (max {limit // 2**20} MB)")
    name = f"{uuid.uuid4().hex[:12]}{ext}"
    (UPLOAD_DIR / name).write_bytes(data)
    return {"image": name, "url": f"/media/uploads/{name}"}


@app.post("/api/generate")
def generate(req: GenerateRequest):
    for name in [req.image, req.control, *req.refs]:
        if name and (Path(name).name != name or not (UPLOAD_DIR / name).exists()):
            raise HTTPException(400, f"File caricato non trovato: {name}")
    try:
        job = engine.submit(Job(**req.model_dump()))
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    return _public(job)


@app.get("/api/jobs")
def jobs():
    return [_public(j) for j in engine.list()]


@app.get("/api/jobs/{job_id}")
def job(job_id: str):
    j = engine.get(job_id)
    if not j:
        raise HTTPException(404, "Job non trovato")
    return _public(j)


@app.delete("/api/jobs/{job_id}")
def delete(job_id: str):
    if not engine.delete(job_id):
        raise HTTPException(404, "Job non trovato")
    return {"ok": True}


def _upload_path(name: str) -> Path:
    if not name or Path(name).name != name or not (UPLOAD_DIR / name).is_file():
        raise HTTPException(400, f"File caricato non trovato: {name}")
    return UPLOAD_DIR / name


class ShotsRequest(BaseModel):
    video: str
    threshold: float = Field(10.0, ge=1, le=60)
    max_dur: float = Field(5.0, ge=1, le=7.5)
    width: int = Field(1280, ge=256, le=1920)
    height: int = Field(544, ge=256, le=1920)
    erase: list[dict] = Field(default_factory=list, max_length=20)  # {"start","end","box":[x,y,w,h]}


@app.post("/api/shots")
def shots(req: ShotsRequest):
    """Spezza un film in shot: per ognuno il fotogramma d'inizio da animare con Wan Image→Video."""
    if req.width % 16 or req.height % 16:
        raise HTTPException(400, "Larghezza e altezza devono essere multipli di 16")
    out = rileva_shot(_upload_path(req.video), UPLOAD_DIR, req.threshold, req.max_dur, req.width, req.height, req.erase)
    for s in out:
        s["image_url"] = f"/media/uploads/{s['image']}"
    return {"shots": out}


class BeatsRequest(BaseModel):
    audio: str                       # upload con la colonna sonora
    cuts: list[float] = Field(default_factory=list, max_length=500)  # tagli da agganciare al ritmo
    tolerance: float = Field(0.35, ge=0, le=2)


@app.post("/api/beats")
def beats(req: BeatsRequest):
    """Tempo, battiti e attacchi forti della musica; i tagli proposti agganciati al ritmo."""
    b = battute(_upload_path(req.audio))
    if req.cuts:
        b["cuts"] = aggancia(req.cuts, sorted(set(b["onsets"]) | set(b["beats"])), req.tolerance)
    return b


@app.get("/api/fonts")
def fonts():
    return {"fonts": sorted(f.stem.split("-")[0] for f in FONT_DIR.glob("*.ttf"))}


class Segment(BaseModel):
    job: str | None = None      # clip generata da Vortice
    upload: str | None = None   # oppure tratto di un video caricato
    start: float = Field(0, ge=0)
    dur: float = Field(gt=0, le=600)
    interp: bool | None = None  # interpola al fps finale (predefinito: sì per le clip Wan a 16 fps)
    speed: float = Field(1.0, ge=0.25, le=4)  # < 1 = ralenti


class Caption(BaseModel):
    text: str = Field(min_length=1, max_length=200)
    start: float = Field(ge=0)
    end: float = Field(gt=0)
    x: int | str = 100
    y: int | str = "h-120"
    size: int = Field(44, ge=8, le=200)
    font: str | None = Field(None, max_length=40, pattern=r"^[A-Za-z0-9_-]+$")  # font di backend/fonts
    color: str | None = Field(None, max_length=20, pattern=r"^(0x[0-9A-Fa-f]{6,8}|[a-z]+)$")
    shadow: bool = False


class MontageRequest(BaseModel):
    segments: list[Segment] = Field(min_length=1, max_length=500)
    audio: str | None = None    # upload con la colonna sonora finale (voci, musica)
    captions: list[Caption] = Field(default_factory=list, max_length=50)
    width: int = Field(1920, ge=256, le=3840)
    height: int = Field(1080, ge=256, le=2160)
    fps: int = Field(24, ge=8, le=60)


@app.post("/api/montage")
def montage(req: MontageRequest):
    """Monta clip generate e tratti di video caricati in un unico film, con audio e didascalie."""
    segs = []
    for s in req.segments:
        if s.job:
            j = engine.get(s.job)
            if not j or j.status != "done" or not j.video:
                raise HTTPException(400, f"Clip non pronta: {s.job}")
            src, interp = OUTPUT_DIR / j.video, MODELS[j.model]["fps"] < req.fps
        elif s.upload:
            src, interp = _upload_path(s.upload), False
        else:
            raise HTTPException(400, "Ogni segmento richiede job o upload")
        segs.append({"video": str(src), "start": s.start, "dur": s.dur,
                     "interp": interp if s.interp is None else s.interp, "speed": s.speed})
    audio = str(_upload_path(req.audio)) if req.audio else None
    m = regia.monta(Montaggio(segs, req.width - req.width % 2, req.height - req.height % 2, req.fps, audio,
                              [c.model_dump() for c in req.captions]))
    return _montage_public(m)


def _montage_public(m: Montaggio) -> dict:
    d = {k: v for k, v in m.__dict__.items() if k not in ("segments", "audio", "font")}
    d["video_url"] = f"/media/{m.video}" if m.video else None
    return d


@app.get("/api/montage/{mid}")
def montage_status(mid: str):
    m = regia.get(mid)
    if not m:
        raise HTTPException(404, "Montaggio non trovato")
    return _montage_public(m)


@app.get("/media/{path:path}")
def media(path: str):
    full = (OUTPUT_DIR / path).resolve()
    if not full.is_relative_to(OUTPUT_DIR.resolve()) or not full.is_file() or full.name == "jobs.json":
        raise HTTPException(404)
    return FileResponse(full)


app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="frontend")

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=os.environ.get("HOST", "0.0.0.0"), port=int(os.environ.get("PORT", 7860)))
