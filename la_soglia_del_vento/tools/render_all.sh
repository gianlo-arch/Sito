#!/usr/bin/env bash
# Render completo on ones (2880 frame) in passate interlacciate: 1, 3, 2, 4 ogni 4 frame.
# Dopo la prima passata il film è già montabile (fill_sequence tiene il frame precedente);
# ogni passata successiva ne raddoppia la fluidità. Riprendibile: i frame esistenti si saltano.
#   nohup setsid tools/render_all.sh > logs/render_all.log 2>&1 &
set -u
cd "$(dirname "$0")/.."
export EGL_PLATFORM=surfaceless
END=$(python3 -c "import json;print(json.load(open('config/production.json'))['format']['frame_end'])")
for off in 1 3 2 4; do
  for a in $(seq "$off" 720 "$END"); do
    b=$(( a + 719 )); [ "$b" -gt "$END" ] && b=$END
    echo "$(date +%H:%M:%S) passata $a-$b passo 4"
    .venv/bin/python 04_render_and_master.py --pass "$a,$b,4" 2>&1 | grep -E "Error|Traceback" || true
    ls render/frames/*.png 2>/dev/null | wc -l | xargs echo "  frame su disco:"
  done
done
echo "$(date +%H:%M:%S) FINE"
