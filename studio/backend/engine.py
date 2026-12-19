"""Motore di generazione video basato esclusivamente sui modelli open source Wan.

- Backend reale: Hugging Face Diffusers (WanPipeline / WanImageToVideoPipeline).
- Modalità demo (VORTICE_MOCK=1 o nessuna GPU/diffusers): genera clip segnaposto
  animate così che l'interfaccia sia utilizzabile anche senza GPU.
"""
from __future__ import annotations

import gc
import json
import os
import queue
import threading
import time
import traceback
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image

from presets import DEFAULT_NEGATIVE, MODELS, build_prompt, frames_for, resolution

OUTPUT_DIR = Path(os.environ.get("VORTICE_OUTPUTS", Path(__file__).parent.parent / "outputs"))
UPLOAD_DIR = OUTPUT_DIR / "uploads"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
DB_FILE = OUTPUT_DIR / "jobs.json"


def _torch_available() -> bool:
    try:
        import torch  # noqa: F401
        import diffusers  # noqa: F401

        return torch.cuda.is_available()
    except Exception:
        return False


MOCK = os.environ.get("VORTICE_MOCK") == "1" or not _torch_available()


@dataclass
class Job:
    prompt: str
    model: str = "wan2.1-t2v-1.3b"
    camera: str = "static"
    style: str = "none"
    aspect: str = "16:9"
    seconds: float = 5.0
    steps: int = 30
    guidance: float = 5.0
    seed: int | None = None
    negative: str = ""
    image: str | None = None  # nome file in uploads/
    lora: str | None = None  # repo HF o percorso locale di una LoRA Wan
    lora_scale: float = 1.0
    # --- VACE: controllo da Blender e coerenza dei personaggi ---
    control: str | None = None   # video di controllo (profondità/pose) in uploads/
    refs: list = field(default_factory=list)  # immagini di riferimento in uploads/
    conditioning_scale: float = 1.0
    fast: bool = False           # LoRA lightx2v: 8 step, guidance 1
    num_frames: int | None = None  # forza il numero di frame (4k+1); 1 = immagine
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    status: str = "queued"  # queued | running | done | error
    progress: float = 0.0
    error: str | None = None
    video: str | None = None
    thumb: str | None = None
    created: float = field(default_factory=time.time)
    finished: float | None = None
    final_prompt: str = ""
    width: int = 0
    height: int = 0
    frames: int = 0
    fps: int = 16


class Engine:
    def __init__(self) -> None:
        self.jobs: dict[str, Job] = {}
        self.q: queue.Queue[str] = queue.Queue()
        self.lock = threading.Lock()
        self._pipe = None
        self._pipe_key: tuple | None = None
        self._adapters: list[str] = []
        self._load_db()
        threading.Thread(target=self._worker, daemon=True).start()

    # ---------- persistenza ----------
    def _load_db(self) -> None:
        if DB_FILE.exists():
            try:
                for d in json.loads(DB_FILE.read_text()):
                    job = Job(**d)
                    if job.status in ("queued", "running"):
                        job.status, job.error = "error", "Interrotto dal riavvio del server"
                    self.jobs[job.id] = job
            except Exception:
                traceback.print_exc()

    def _save_db(self) -> None:
        with self.lock:
            data = [asdict(j) for j in self.jobs.values()]
        tmp = DB_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=1))
        tmp.replace(DB_FILE)

    # ---------- API ----------
    def submit(self, job: Job) -> Job:
        if job.model not in MODELS:
            raise ValueError(f"Modello sconosciuto: {job.model}")
        spec = MODELS[job.model]
        if spec["mode"] in ("i2v", "edit") and not job.image:
            raise ValueError("Questo modello richiede un'immagine iniziale")
        job.fps = spec["fps"]
        job.width, job.height = resolution(job.model, job.aspect)
        job.frames = 1 if spec["mode"] in ("t2i", "edit") else (job.num_frames or frames_for(job.seconds, job.fps))
        if (job.frames - 1) % 4:
            raise ValueError("num_frames deve essere 4k+1")
        job.final_prompt = build_prompt(job.prompt, job.camera, job.style)
        if job.seed is None:
            job.seed = int.from_bytes(os.urandom(4), "little")
        with self.lock:
            self.jobs[job.id] = job
        self._save_db()
        self.q.put(job.id)
        return job

    def list(self) -> list[Job]:
        with self.lock:
            return sorted(self.jobs.values(), key=lambda j: j.created, reverse=True)

    def get(self, job_id: str) -> Job | None:
        return self.jobs.get(job_id)

    def delete(self, job_id: str) -> bool:
        with self.lock:
            job = self.jobs.pop(job_id, None)
        if not job:
            return False
        for name in (job.video, job.thumb):
            if name:
                (OUTPUT_DIR / name).unlink(missing_ok=True)
        self._save_db()
        return True

    def queue_position(self, job_id: str) -> int:
        queued = [j for j in self.list()[::-1] if j.status == "queued"]
        ids = [j.id for j in queued]
        return ids.index(job_id) + 1 if job_id in ids else 0

    # ---------- worker ----------
    def _worker(self) -> None:
        while True:
            job_id = self.q.get()
            job = self.jobs.get(job_id)
            if not job:
                continue
            job.status = "running"
            self._save_db()
            try:
                frames = self._mock(job) if MOCK else self._generate(job)
                self._export(job, frames)
                job.status, job.progress = "done", 1.0
            except Exception as e:  # noqa: BLE001
                traceback.print_exc()
                job.status, job.error = "error", str(e)
            job.finished = time.time()
            self._save_db()

    def _export(self, job: Job, frames: list[np.ndarray]) -> None:
        if len(frames) == 1:  # immagine (es. ritratto di riferimento)
            video_name = f"{job.id}.png"
            Image.fromarray(frames[0]).save(OUTPUT_DIR / video_name)
        else:
            video_name = f"{job.id}.mp4"
            _write_mp4(OUTPUT_DIR / video_name, frames, job.fps)
        thumb_name = f"{job.id}.jpg"
        Image.fromarray(frames[len(frames) // 2]).save(OUTPUT_DIR / thumb_name, quality=85)
        job.video, job.thumb = video_name, thumb_name

    # ---------- Wan reale ----------
    def _load_pipeline(self, job: Job):
        import torch
        from diffusers import AutoencoderKLWan, WanImageToVideoPipeline, WanPipeline

        spec = MODELS[job.model]
        use_i2v = spec["mode"] == "i2v" or (spec["mode"] == "ti2v" and job.image)
        key = (job.model, use_i2v, job.lora, job.fast)
        if self._pipe_key == key:
            return self._pipe

        # libera la VRAM del modello precedente
        self._pipe = None
        gc.collect()
        torch.cuda.empty_cache()

        repo = spec["repo"]
        if spec["mode"] in ("t2i", "edit"):
            from diffusers import DiffusionPipeline

            pipe = DiffusionPipeline.from_pretrained(repo, torch_dtype=torch.bfloat16)
            if os.environ.get("VORTICE_OFFLOAD") == "1":
                pipe.enable_model_cpu_offload()
            else:
                pipe.to("cuda")
            self._adapters = []
            self._pipe, self._pipe_key = pipe, key
            return pipe
        vae = AutoencoderKLWan.from_pretrained(repo, subfolder="vae", torch_dtype=torch.float32)
        if spec["mode"] == "vace":
            from diffusers import UniPCMultistepScheduler, WanVACEPipeline

            pipe = WanVACEPipeline.from_pretrained(repo, vae=vae, torch_dtype=torch.bfloat16)
            pipe.scheduler = UniPCMultistepScheduler.from_config(pipe.scheduler.config, flow_shift=5.0)
        elif use_i2v:
            kwargs = {}
            if spec["mode"] == "i2v" and job.model.startswith("wan2.1"):
                from transformers import CLIPVisionModel

                kwargs["image_encoder"] = CLIPVisionModel.from_pretrained(
                    repo, subfolder="image_encoder", torch_dtype=torch.float32
                )
            pipe = WanImageToVideoPipeline.from_pretrained(repo, vae=vae, torch_dtype=torch.bfloat16, **kwargs)
        else:
            pipe = WanPipeline.from_pretrained(repo, vae=vae, torch_dtype=torch.bfloat16)

        adapters = []
        if job.fast and getattr(pipe, "transformer_2", None) is not None:
            # Wan 2.2 MoE: LoRA Lightning distinte per l'esperto ad alto e a basso rumore
            pipe.load_lora_weights(W22_LIGHTNING_DIR, weight_name="high_noise_model.safetensors", adapter_name="lightx2v")
            pipe.load_lora_weights(W22_LIGHTNING_DIR, weight_name="low_noise_model.safetensors",
                                   adapter_name="lightx2v_2", load_into_transformer_2=True)
            adapters += ["lightx2v", "lightx2v_2"]
        elif job.fast:
            pipe.load_lora_weights(LIGHTX2V_REPO, weight_name=LIGHTX2V_FILE, adapter_name="lightx2v")
            adapters.append("lightx2v")
        if job.lora:
            pipe.load_lora_weights(job.lora, adapter_name="effect")
            adapters.append("effect")
        self._adapters = adapters

        if os.environ.get("VORTICE_OFFLOAD") == "1":
            pipe.enable_model_cpu_offload()
        else:
            pipe.to("cuda")

        self._pipe, self._pipe_key = pipe, key
        return pipe

    def _generate(self, job: Job) -> list[np.ndarray]:
        import torch

        pipe = self._load_pipeline(job)
        if self._adapters:
            weights = [1.0 if a.startswith("lightx2v") else job.lora_scale for a in self._adapters]
            pipe.set_adapters(self._adapters, adapter_weights=weights)
        if job.fast and MODELS[job.model]["mode"] not in ("t2i", "edit"):
            job.steps, job.guidance = min(job.steps, 8), 1.0
        two_experts = getattr(pipe, "transformer_2", None) is not None

        def on_step(_pipe, step, _t, kwargs):
            job.progress = (step + 1) / job.steps
            return kwargs

        mode = MODELS[job.model]["mode"]
        if mode in ("t2i", "edit"):
            extra = {}
            if mode == "edit":
                imgs = [Image.open(UPLOAD_DIR / job.image).convert("RGB")]
                imgs += [Image.open(UPLOAD_DIR / r).convert("RGB") for r in job.refs]
                extra["image"] = imgs
            img = pipe(
                **extra,
                prompt=job.final_prompt,
                negative_prompt=job.negative or DEFAULT_NEGATIVE,
                height=job.height,
                width=job.width,
                num_inference_steps=job.steps,
                true_cfg_scale=job.guidance,
                generator=torch.Generator("cuda").manual_seed(job.seed),
                callback_on_step_end=on_step,
                output_type="np",
            ).images[0]
            return [(np.clip(img, 0, 1) * 255).astype(np.uint8)]

        args = dict(
            prompt=job.final_prompt,
            negative_prompt=job.negative or DEFAULT_NEGATIVE,
            height=job.height,
            width=job.width,
            num_frames=job.frames,
            num_inference_steps=job.steps,
            guidance_scale=job.guidance,
            generator=torch.Generator("cuda").manual_seed(job.seed),
            callback_on_step_end=on_step,
            output_type="np",
        )
        if two_experts:
            args["guidance_scale_2"] = job.guidance
        if job.image:
            img = Image.open(UPLOAD_DIR / job.image).convert("RGB")
            args["image"] = _fit(img, job.width, job.height)
        if MODELS[job.model]["mode"] == "vace":
            if job.control:
                ctrl = _read_video(UPLOAD_DIR / job.control, job.frames)
                args["video"] = [_fit(f, job.width, job.height) for f in ctrl]
                args["conditioning_scale"] = job.conditioning_scale
            if job.refs:
                args["reference_images"] = [Image.open(UPLOAD_DIR / r).convert("RGB") for r in job.refs]

        out = pipe(**args).frames[0]  # (F, H, W, 3) float in [0, 1]
        return [(np.clip(f, 0, 1) * 255).astype(np.uint8) for f in out]

    # ---------- demo senza GPU ----------
    def _mock(self, job: Job) -> list[np.ndarray]:
        w, h = job.width // 2, job.height // 2  # più leggero in demo
        rng = np.random.default_rng(job.seed)
        base = rng.uniform(0, 1, 3)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        src = None
        if job.image:
            src = np.asarray(_fit(Image.open(UPLOAD_DIR / job.image).convert("RGB"), w, h), dtype=np.float32)
        frames = []
        for i in range(job.frames):
            t = i / max(1, job.frames - 1)
            zoom = 1 + 0.25 * t if job.camera in ("dolly_in", "crash_zoom") else 1.0
            shift = 40 * t if job.camera in ("pan_left", "pan_right", "tracking", "orbit") else 0
            if job.camera == "pan_left":
                shift = -shift
            cx, cy = w / 2 + shift, h / 2
            if src is not None:
                sx = np.clip(((xx - w / 2) / zoom + cx), 0, w - 1).astype(int)
                sy = np.clip(((yy - h / 2) / zoom + cy), 0, h - 1).astype(int)
                frame = src[sy, sx]
            else:
                d = np.sqrt(((xx - cx) / zoom) ** 2 + ((yy - cy) / zoom) ** 2) / max(w, h)
                wave = 0.5 + 0.5 * np.sin(d * 18 - t * 6.28 * 2)
                frame = np.stack([wave * base[c] + (1 - wave) * (1 - base[c]) for c in range(3)], -1) * 255
            frames.append(frame.astype(np.uint8))
            job.progress = (i + 1) / job.frames
            time.sleep(0.02)
        return frames


def _fit(img: Image.Image, w: int, h: int) -> Image.Image:
    """Ritaglio centrale + resize alle dimensioni target."""
    r = max(w / img.width, h / img.height)
    img = img.resize((round(img.width * r), round(img.height * r)), Image.LANCZOS)
    left, top = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((left, top, left + w, top + h))


LIGHTX2V_REPO = os.environ.get("VORTICE_LIGHTX2V_REPO", "Kijai/WanVideo_comfy")
LIGHTX2V_FILE = os.environ.get(
    "VORTICE_LIGHTX2V_FILE", "Lightx2v/lightx2v_T2V_14B_cfg_step_distill_v2_lora_rank64_bf16.safetensors")
W22_LIGHTNING_DIR = os.environ.get("VORTICE_W22_LIGHTNING", "lightx2v/Wan2.2-Lightning/Wan2.2-I2V-A14B-4steps-lora-rank64-Seko-V1")


def _read_video(path: Path, n: int) -> list[Image.Image]:
    """Legge n frame da un video di controllo (ripete l'ultimo se è più corto)."""
    import imageio

    frames = [Image.fromarray(f).convert("RGB") for f in imageio.get_reader(path)]
    if not frames:
        raise ValueError("Video di controllo vuoto")
    return (frames + [frames[-1]] * n)[:n]


def _write_mp4(path: Path, frames: list[np.ndarray], fps: int) -> None:
    import imageio

    with imageio.get_writer(path, fps=fps, codec="libx264", quality=8, macro_block_size=16,
                            pixelformat="yuv420p", ffmpeg_params=["-movflags", "+faststart"]) as w:
        for f in frames:
            w.append_data(f)
