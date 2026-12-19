#!/usr/bin/env bash
# Rigenera «Primavera di piombo» con Wan 2.2 A14B I2V a partire dagli shot del montaggio rivisto.
set -euo pipefail
cd /workspace/vortice
log() { echo "[$(date +%H:%M:%S)] $*"; }
export HF_HUB_ENABLE_HF_TRANSFER=1
pip install -q opencv-python-headless 2>&1 | grep -v notice || true
if [ ! -f /workspace/models/wan22-i2v/model_index.json ]; then
  log "Wan 2.2 I2V A14B (Apache 2.0)"
  hf download Wan-AI/Wan2.2-I2V-A14B-Diffusers --local-dir /workspace/models/wan22-i2v >/dev/null
fi
L=/workspace/models/w22lightning
if [ ! -f $L/Wan2.2-I2V-A14B-4steps-lora-rank64-Seko-V1/low_noise_model.safetensors ]; then
  log "LoRA Wan2.2-Lightning I2V (Apache 2.0)"
  hf download lightx2v/Wan2.2-Lightning --include "Wan2.2-I2V-A14B-4steps-lora-rank64-Seko-V1/*" --local-dir $L >/dev/null
fi
W=studio/progetti/primavera-di-piombo/wan22
[ -f /workspace/rivisto.mp4 ] || curl -sfo /workspace/rivisto.mp4 "$RIVISTO_URL"
python3 $W/prepara.py /workspace/rivisto.mp4
export VORTICE_W22_LIGHTNING=$L/Wan2.2-I2V-A14B-4steps-lora-rank64-Seko-V1
bash studio/progetti/primavera-di-piombo/gpu/avvia_vortice.sh
until curl -sf localhost:7860/api/catalog >/dev/null; do sleep 3; done
log "genero"
python3 -u $W/genera.py --passi "${PASSI:-6}"
log "FATTO"
