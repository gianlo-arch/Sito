#!/usr/bin/env bash
# Avvia Vortice Studio sulla GPU con i modelli in /workspace.
cd /workspace/vortice/studio/backend
export VORTICE_OUTPUTS=/workspace/vortice/outputs
export VORTICE_VACE_PATH=/workspace/models/vace
export VORTICE_LIGHTX2V_REPO=/workspace/models/kijai
export VORTICE_QWEN_IMAGE_PATH=/workspace/models/qwen-image
export VORTICE_QWEN_EDIT_PATH=/workspace/models/qwen-image-edit
export VORTICE_WAN22_I2V_PATH=/workspace/models/wan22-i2v
export VORTICE_W22_LIGHTNING=${VORTICE_W22_LIGHTNING:-/workspace/models/w22lightning/Wan2.2-I2V-A14B-4steps-lora-rank64-Seko-V1}
export PORT=7860
nohup python3 app.py > /workspace/logs/vortice.log 2>&1 &
echo "Vortice avviato (pid $!), log in /workspace/logs/vortice.log"
