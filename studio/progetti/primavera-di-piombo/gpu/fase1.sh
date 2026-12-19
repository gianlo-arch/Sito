#!/bin/bash
# Fase 1: fotogrammi chiave da approvare (Blender → Qwen-Image-Edit).
cd "$(dirname "$0")/.."
/workspace/bvenv/bin/python blender_scene.py --chiavi --samples 32 --res 1280x720 --gpu --save "" > /workspace/logs/chiavi_blender.log 2>&1
ls chiavi | wc -l
python3 -u chiavi.py
tar cf /workspace/fotogrammi_web.tar fotogrammi_web
echo FINE_FASE1
