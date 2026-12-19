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
from presets import public_catalog

app = FastAPI(title="Vortice Studio", version="1.0")
engine = Engine()
FRONTEND = Path(__file__).parent.parent / "frontend"
MAX_UPLOAD = 60 * 1024 * 1024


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
    if ext not in (".png", ".jpg", ".jpeg", ".webp", ".mp4"):
        raise HTTPException(400, "Formato non supportato (immagini o video di controllo .mp4)")
    data = await file.read()
    if len(data) > MAX_UPLOAD:
        raise HTTPException(413, "File troppo grande (max 60 MB)")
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
