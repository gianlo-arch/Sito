#!/bin/bash
# «Il duello del vento» (VFX): dalla scena al video finito, senza interventi.
#   bash run_all.sh                 tutto: scena -> controllo -> render -> audio -> post -> verifica
#   STOP_AFTER_QA=1 bash run_all.sh si ferma dopo i 6 fotogrammi di controllo (qa/foglio_qa.png)
#   PCT=100 SPP=8 bash run_all.sh   qualità piena (più lento); default 75% e 4 campioni
# Si può interrompere e rilanciare: riprende dai fotogrammi mancanti.
set -euo pipefail
cd "$(dirname "$0")"
export EGL_PLATFORM=${EGL_PLATFORM:-surfaceless}
export BLENDER_PY=${BLENDER_PY:-../la_soglia_del_vento/.venv/bin/python}
export PCT=${PCT:-75} SPP=${SPP:-4}
PYP=.venv/bin/python
OUT=${OUT:-Il_duello_del_vento_VFX.mp4}
QA_FRAMES="300 470 1250 1550 1765 1950"
mkdir -p logs render qa
t0=$(date +%s)
step() { printf '\n== [%s] %s\n' "$(date +%T)" "$*"; }

step "1/6 costruzione della scena (duello.blend)"
if [ ! -f duello.blend ]; then
  "$BLENDER_PY" build_scene.py > logs/build.log 2>&1 || { tail -30 logs/build.log; echo "ERRORE nella costruzione"; exit 1; }
fi
grep -h "salvato\|recitazione" logs/build.log | tail -2 || true

step "2/6 fotogrammi di controllo ($QA_FRAMES) -> qa/"
for f in $QA_FRAMES; do
  "$BLENDER_PY" render_chunk.py "$PWD/duello.blend" "$f" "$f" "$PCT" "$SPP" >> logs/render.log 2>&1
  [ -s "render/$(printf %04d "$f").png" ] || { echo "ERRORE: fotogramma $f non renderizzato (vedi logs/render.log)"; exit 1; }
done
$PYP post.py --frames "$(echo $QA_FRAMES | tr ' ' ',')" --stills qa > logs/qa.log 2>&1
$PYP - <<'PY'
import cv2, numpy as np, glob
ims = [cv2.resize(cv2.imread(p)[132:948], (640, 272), interpolation=cv2.INTER_AREA) for p in sorted(glob.glob("qa/post_*.png"))]
while len(ims) % 3:
    ims.append(np.zeros_like(ims[0]))
cv2.imwrite("qa/foglio_qa.png", np.vstack([np.hstack(ims[i:i + 3]) for i in range(0, len(ims), 3)]))
print("qa/foglio_qa.png pronto")
PY
if [ "${STOP_AFTER_QA:-0}" = 1 ]; then echo "STOP_AFTER_QA: guarda qa/foglio_qa.png e rilancia senza la variabile"; exit 0; fi

step "3/6 render di tutti i fotogrammi (a blocchi, ripristinabile) — è la parte lunga"
bash render.sh
read LAST FL0 FL1 NTOT < <(python3 -c "import timeline as T; print(T.R['S8'][1], *T.R['S6'], T.N_FRAMES)")
missing=$(for f in $(seq 1 "$LAST"); do [ "$f" -ge "$FL0" ] && [ "$f" -le "$FL1" ] && continue; [ -s "render/$(printf %04d "$f").png" ] || echo "$f"; done | wc -l)
[ "$missing" -eq 0 ] || { echo "ERRORE: $missing fotogrammi mancanti, rilancia run_all.sh"; exit 1; }

step "4/6 colonna sonora (audio/duello_mix.wav)"
$PYP audio.py > logs/audio.log 2>&1 || { tail -20 logs/audio.log; exit 1; }
tail -1 logs/audio.log

step "5/6 post-produzione manga + pellicola + montaggio con l'audio -> $OUT"
$PYP post.py --out "$OUT" > logs/post.log 2>&1 || { tail -20 logs/post.log; exit 1; }

step "6/6 verifica del master"
ffprobe -v error -count_frames -select_streams v:0 \
  -show_entries stream=codec_name,width,height,r_frame_rate,nb_read_frames -of default=nw=1 "$OUT" | tee logs/verifica.txt
ffprobe -v error -show_entries format=duration,size -of default=nw=1 "$OUT" | tee -a logs/verifica.txt
ffmpeg -hide_banner -nostats -i "$OUT" -af ebur128=peak=true -f null - 2>&1 | grep -E "I:|Peak:" | tail -2 | tee -a logs/verifica.txt
frames=$(grep nb_read_frames logs/verifica.txt | cut -d= -f2)
[ "$frames" = "$NTOT" ] || { echo "ATTENZIONE: attesi $NTOT fotogrammi, trovati $frames"; exit 1; }
echo
echo "FATTO in $(( ($(date +%s) - t0) / 60 )) minuti: $(pwd)/$OUT"
