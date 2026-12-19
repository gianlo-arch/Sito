#!/bin/bash
# Pipeline completa sul box GPU: profondità Blender in 3 processi paralleli,
# generazione Wan VACE mano a mano che le profondità sono pronte, poi musica e montaggio.
cd "$(dirname "$0")/.."
L=/workspace/logs
CTRL=$(python3 -c "import json;print(' '.join(s['id'] for s in json.load(open('shots.json'))['shots'] if s['kind']=='gen' and s['control']))")
NOCTRL=$(python3 -c "import json;print(','.join(s['id'] for s in json.load(open('shots.json'))['shots'] if s['kind']=='gen' and not s['control']))")
G=("" "" ""); i=0
for s in $CTRL; do G[$((i%3))]="${G[$((i%3))]},$s"; i=$((i+1)); done
[ -z "$NO_BLENDER" ] && for k in 0 1 2; do
  nohup /workspace/bvenv/bin/python blender_scene.py --depth-only --samples 1 --res 640x360 --gpu --shots "${G[$k]#,}" > $L/blender$k.log 2>&1 &
done
python3 -u produci.py --solo "$NOCTRL"
ready() { python3 - <<'P'
import json, os
from shots import frames_needed
sb = json.load(open('shots.json'))
out = []
for s in sb['shots']:
    if s['kind'] != 'gen' or not s['control'] or os.path.exists(f"clips/{s['id']}.mp4"):
        continue
    d = f"previs/{s['id']}"
    if os.path.isdir(d) and len([f for f in os.listdir(d) if f.startswith('d_')]) >= frames_needed(s):
        out.append(s['id'])
print(','.join(out))
P
}
while true; do
  R=$(ready)
  if [ -n "$R" ]; then python3 -u produci.py --solo "$R"; fi
  if ! pgrep -f blender_scene.py >/dev/null && [ -z "$(ready)" ]; then break; fi
  sleep 15
done
python3 -u produci.py
echo FINE_PRODUZIONE
python3 colonna_sonora.py && python3 montaggio.py --web
ls -la primavera_di_piombo*.mp4
echo FINE_MONTAGGIO
