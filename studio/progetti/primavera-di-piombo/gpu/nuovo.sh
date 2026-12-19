#!/usr/bin/env bash
# Nuovo film Wan 2.2 A14B I2V: fotogrammi d'inizio già preparati (in/n*.png, tar da $IN_URL), piano nuovo.json.
set -euo pipefail
cd /workspace/vortice
log() { echo "[$(date +%H:%M:%S)] $*"; }
python3 -c "import cv2, diffusers" 2>/dev/null || pip install -q -r studio/backend/requirements.txt 2>&1 | grep -v notice || true
W=studio/progetti/primavera-di-piombo/wan22
mkdir -p $W/in && curl -sf "$IN_URL" | tar x -C $W
L=/workspace/models/w22lightning
export VORTICE_W22_LIGHTNING=$L/Wan2.2-I2V-A14B-4steps-lora-rank64-Seko-V1
curl -sf localhost:7860/api/catalog >/dev/null || bash studio/progetti/primavera-di-piombo/gpu/avvia_vortice.sh
until curl -sf localhost:7860/api/catalog >/dev/null; do sleep 3; done
log "genero"
SEED=${SEED:-2026} python3 -u $W/genera.py --piano nuovo.json --passi "${PASSI:-6}"
log "FATTO"
