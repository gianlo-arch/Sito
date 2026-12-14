#!/bin/bash
# Render completo e ripristinabile di «Il duello del vento» (VFX).
#   ./render.sh            costruisce duello.blend (se manca) e renderizza i fotogrammi mancanti
#   PCT=100 SPP=8 ./render.sh   qualità piena
set -u
cd "$(dirname "$0")"
PY=${BLENDER_PY:-../la_soglia_del_vento/.venv/bin/python}
PCT=${PCT:-75}; SPP=${SPP:-4}; CHUNK=${CHUNK:-36}; MAXRSS_KB=${MAXRSS_KB:-12500000}
export EGL_PLATFORM=surfaceless
mkdir -p render logs
[ -f duello.blend ] || $PY build_scene.py > logs/build.log 2>&1 || { echo "build fallita"; exit 1; }
# ultimo fotogramma 3D e lampo (solo post), dal modulo dei tempi
read LAST FL0 FL1 < <(cd "$(dirname "$0")" && python3 -c "import timeline as T; print(T.R['S8'][1], *T.R['S6'])")
for ((a=1; a<=LAST; a+=CHUNK)); do
  b=$((a+CHUNK-1)); [ $b -gt $LAST ] && b=$LAST
  for try in 1 2 3; do
    $PY render_chunk.py "$PWD/duello.blend" $a $b $PCT $SPP >> logs/render.log 2>&1 &
    pid=$!
    while kill -0 $pid 2>/dev/null; do
      rss=$(ps -o rss= -p $pid 2>/dev/null | tr -d ' '); rss=${rss:-0}
      if [ "$rss" -gt "$MAXRSS_KB" ]; then kill -9 $pid; echo "memoria: riavvio blocco $a-$b" >> logs/render.log; fi
      sleep 2
    done
    rm -f render/_tmp_*.png
    missing=0
    for ((f=a; f<=b; f++)); do
      [ $f -ge $FL0 ] && [ $f -le $FL1 ] && continue
      [ -s render/$(printf %04d $f).png ] || missing=$((missing+1))
    done
    [ $missing -eq 0 ] && break
  done
  echo "BLOCCO $a-$b mancanti=$missing $(date +%T)" >> logs/render.log
done
echo "RENDER FINITO $(date +%T)" >> logs/render.log
