#!/usr/bin/env bash
# Prepara una GPU noleggiata per produrre «Primavera di piombo» con Vortice Studio.
# Tutto finisce in /workspace (persistente): modelli, ambiente Blender, clip.
set -euo pipefail
cd /workspace/vortice
log() { echo "[$(date +%H:%M:%S)] $*"; }

log "dipendenze Python"
pip install -q -U "diffusers>=0.35" transformers accelerate peft ftfy sentencepiece imageio imageio-ffmpeg \
  fastapi uvicorn python-multipart scipy pillow hf_transfer huggingface_hub uv 2>&1 | grep -v "notice" || true

if ! command -v ffprobe >/dev/null; then
  log "ffmpeg"
  (apt-get update -qq && apt-get install -y -qq ffmpeg >/dev/null) || true
fi
command -v ffprobe >/dev/null || { log "ERRORE: ffmpeg non disponibile"; exit 1; }
apt-get install -y -qq libsm6 libxext6 libxrender1 libxi6 libxkbcommon0 libgl1 libxxf86vm1 libxfixes3 >/dev/null 2>&1 || true

if [ ! -x /workspace/bvenv/bin/python ]; then
  log "Blender (bpy 4.5, Python 3.11)"
  uv venv -q -p 3.11 /workspace/bvenv
  VIRTUAL_ENV=/workspace/bvenv uv pip install -q "bpy==4.5.*" numpy pillow
fi

export HF_HUB_ENABLE_HF_TRANSFER=1
if [ ! -f /workspace/models/vace/model_index.json ]; then
  log "Wan 2.1 VACE 14B (Apache 2.0)"
  hf download Wan-AI/Wan2.1-VACE-14B-diffusers --local-dir /workspace/models/vace >/dev/null
fi
if [ ! -d /workspace/models/kijai/Lightx2v ]; then
  log "LoRA lightx2v (Apache 2.0)"
  hf download Kijai/WanVideo_comfy --include "Lightx2v/lightx2v_T2V_14B_cfg_step_distill_v2_lora_rank64_bf16.safetensors" \
    --local-dir /workspace/models/kijai >/dev/null
fi
if [ ! -f /workspace/models/qwen-image/model_index.json ]; then
  log "Qwen-Image 20B (Apache 2.0)"
  hf download Qwen/Qwen-Image --local-dir /workspace/models/qwen-image >/dev/null
fi
if [ ! -f /workspace/models/qwen-image-edit/model_index.json ]; then
  log "Qwen-Image-Edit 2509 (Apache 2.0)"
  hf download Qwen/Qwen-Image-Edit-2509 --local-dir /workspace/models/qwen-image-edit >/dev/null
fi
if [ "${WAN22:-0}" = "1" ] && [ ! -f /workspace/models/wan22-i2v/model_index.json ]; then
  log "Wan 2.2 I2V A14B (Apache 2.0)"
  hf download Wan-AI/Wan2.2-I2V-A14B-Diffusers --local-dir /workspace/models/wan22-i2v >/dev/null
fi
du -sh /workspace/models/*
log "PRONTO"
