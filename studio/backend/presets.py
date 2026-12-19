"""Preset di camera, stile e formato per Vortice Studio.

I movimenti di camera sono resi come istruzioni testuali aggiunte al prompt:
i modelli Wan rispondono bene a descrizioni cinematografiche esplicite.
"""
import os

# Modelli open source Wan (Apache 2.0) nel formato Diffusers su Hugging Face.
MODELS = {
    "wan2.1-t2v-1.3b": {
        "repo": "Wan-AI/Wan2.1-T2V-1.3B-Diffusers",
        "mode": "t2v",
        "label": "Wan 2.1 · 1.3B (veloce, ~8 GB VRAM)",
        "fps": 16,
        "base": 480,
    },
    "wan2.1-t2v-14b": {
        "repo": "Wan-AI/Wan2.1-T2V-14B-Diffusers",
        "mode": "t2v",
        "label": "Wan 2.1 · 14B (qualità)",
        "fps": 16,
        "base": 720,
    },
    "wan2.1-i2v-14b-480p": {
        "repo": "Wan-AI/Wan2.1-I2V-14B-480P-Diffusers",
        "mode": "i2v",
        "label": "Wan 2.1 · Image→Video 480p",
        "fps": 16,
        "base": 480,
    },
    "wan2.2-ti2v-5b": {
        "repo": "Wan-AI/Wan2.2-TI2V-5B-Diffusers",
        "mode": "ti2v",
        "label": "Wan 2.2 · 5B Text+Image→Video (24 fps)",
        "fps": 24,
        "base": 704,
    },
    "wan2.2-t2v-a14b": {
        "repo": "Wan-AI/Wan2.2-T2V-A14B-Diffusers",
        "mode": "t2v",
        "label": "Wan 2.2 · A14B MoE (top qualità)",
        "fps": 16,
        "base": 720,
    },
    "wan2.1-vace-14b": {
        "repo": os.environ.get("VORTICE_VACE_PATH", "Wan-AI/Wan2.1-VACE-14B-diffusers"),
        "mode": "vace",
        "label": "Wan 2.1 · VACE 14B (controllo da Blender + riferimenti personaggio)",
        "fps": 16,
        "base": 720,
    },
    "qwen-image": {
        "repo": os.environ.get("VORTICE_QWEN_IMAGE_PATH", "Qwen/Qwen-Image"),
        "mode": "t2i",
        "label": "Qwen-Image 20B · Text→Image (Apache 2.0, fotorealistico)",
        "fps": 1,
        "base": 1328,
    },
    "qwen-image-edit": {
        "repo": os.environ.get("VORTICE_QWEN_EDIT_PATH", "Qwen/Qwen-Image-Edit-2509"),
        "mode": "edit",
        "label": "Qwen-Image-Edit 2509 · modifica e composizione da più immagini (Apache 2.0)",
        "fps": 1,
        "base": 1328,
    },
    "wan2.2-i2v-a14b": {
        "repo": os.environ.get("VORTICE_WAN22_I2V_PATH", "Wan-AI/Wan2.2-I2V-A14B-Diffusers"),
        "mode": "i2v",
        "label": "Wan 2.2 · A14B Image→Video",
        "fps": 16,
        "base": 720,
    },
}

CAMERA_MOTIONS = {
    "static": {"label": "Statica", "text": ""},
    "dolly_in": {"label": "Dolly in", "text": "slow dolly-in camera move pushing toward the subject"},
    "dolly_out": {"label": "Dolly out", "text": "smooth dolly-out camera pulling away to reveal the scene"},
    "orbit": {"label": "Orbita 360", "text": "camera orbits around the subject in a smooth circular arc"},
    "crane_up": {"label": "Gru in alto", "text": "crane shot rising upward, revealing the environment from above"},
    "crane_down": {"label": "Gru in basso", "text": "crane shot descending smoothly toward the subject"},
    "pan_left": {"label": "Pan sinistra", "text": "steady horizontal pan to the left"},
    "pan_right": {"label": "Pan destra", "text": "steady horizontal pan to the right"},
    "tilt_up": {"label": "Tilt su", "text": "camera tilts upward slowly"},
    "handheld": {"label": "A mano", "text": "handheld camera with subtle natural shake, documentary feel"},
    "fpv": {"label": "Drone FPV", "text": "fast FPV drone flight swooping through the scene, dynamic banking"},
    "crash_zoom": {"label": "Crash zoom", "text": "sudden fast crash zoom into the subject"},
    "bullet_time": {"label": "Bullet time", "text": "frozen bullet-time moment, camera sweeps around the subject in slow motion"},
    "dutch": {"label": "Dutch angle", "text": "tilted dutch angle shot, tense atmosphere"},
    "tracking": {"label": "Tracking", "text": "tracking shot following the subject from the side at matching speed"},
    "low_angle": {"label": "Low angle", "text": "low angle hero shot looking up at the subject"},
}

STYLES = {
    "none": {"label": "Nessuno", "text": ""},
    "cinematic": {"label": "Cinematico", "text": "cinematic film still, anamorphic lens, shallow depth of field, color graded, 35mm film grain"},
    "anime": {"label": "Anime", "text": "hand-drawn anime style, cel shading, vibrant colors"},
    "noir": {"label": "Noir", "text": "black and white film noir, high contrast, dramatic shadows"},
    "documentary": {"label": "Documentario", "text": "natural light documentary footage, realistic, observational"},
    "vhs": {"label": "VHS anni '90", "text": "1990s VHS camcorder footage, scanlines, color bleed, timestamp aesthetic"},
    "claymation": {"label": "Claymation", "text": "stop-motion claymation, handmade textures, slight frame jitter"},
    "neon": {"label": "Neon notturno", "text": "neon-lit night scene, wet reflective streets, magenta and cyan glow"},
    "golden_hour": {"label": "Golden hour", "text": "warm golden hour sunlight, long soft shadows, lens flare"},
    "commercial": {"label": "Spot pubblicitario", "text": "high-end commercial product shot, studio lighting, crisp detail"},
}

# Dimensioni divisibili per 16 (richiesto dal VAE di Wan).
ASPECTS = {
    480: {"16:9": (832, 480), "9:16": (480, 832), "1:1": (624, 624), "4:3": (640, 480)},
    704: {"16:9": (1280, 704), "9:16": (704, 1280), "1:1": (960, 960), "4:3": (960, 704)},
    1328: {"16:9": (1664, 928), "9:16": (928, 1664), "1:1": (1328, 1328), "4:3": (1472, 1104)},
    720: {"16:9": (1280, 720), "9:16": (720, 1280), "1:1": (960, 960), "4:3": (960, 720), "2.35:1": (1280, 544)},
}

DEFAULT_NEGATIVE = (
    "blurry, low quality, worst quality, jpeg artifacts, static frame, overexposed, "
    "subtitles, watermark, text, deformed hands, extra fingers, disfigured, "
    "messy background, walking backwards, still picture"
)


def build_prompt(prompt: str, camera: str, style: str) -> str:
    parts = [prompt.strip()]
    cam = CAMERA_MOTIONS.get(camera, {}).get("text")
    sty = STYLES.get(style, {}).get("text")
    if cam:
        parts.append(cam)
    if sty:
        parts.append(sty)
    return ", ".join(p for p in parts if p)


def resolution(model_key: str, aspect: str) -> tuple[int, int]:
    base = MODELS[model_key]["base"]
    return ASPECTS[base].get(aspect, ASPECTS[base]["16:9"])


def frames_for(seconds: float, fps: int) -> int:
    """Wan richiede num_frames = 4k + 1."""
    n = max(1, round(seconds * fps / 4))
    return min(4 * n + 1, 121)


def public_catalog() -> dict:
    return {
        "models": {k: {"label": v["label"], "mode": v["mode"], "fps": v["fps"]} for k, v in MODELS.items()},
        "cameras": {k: v["label"] for k, v in CAMERA_MOTIONS.items()},
        "styles": {k: v["label"] for k, v in STYLES.items()},
        "aspects": list(ASPECTS[480].keys()),
    }
