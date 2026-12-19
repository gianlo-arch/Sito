#!/usr/bin/env bash
# Avvia Vortice Studio sulla GPU con i modelli in /workspace.
cd /workspace/vortice/studio/backend
export VORTICE_OUTPUTS=/workspace/vortice/outputs
export VORTICE_VACE_PATH=/workspace/models/vace
export VORTICE_LIGHTX2V_REPO=/workspace/models/kijai
export VORTICE_QWEN_IMAGE_PATH=/workspace/models/qwen-image
export PORT=7860
nohup python3 app.py > /workspace/logs/vortice.log 2>&1 &
echo "Vortice avviato (pid $!), log in /workspace/logs/vortice.log"
