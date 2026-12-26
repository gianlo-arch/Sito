#!/bin/bash
# the whole film, small and on twos, with subtitles: E_FINITA/BOZZA.mp4
cd "$(dirname "$0")/tempera"; . /opt/film/venv/bin/activate
export NUMBA_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MALLOC_ARENA_MAX=1
while pgrep -f "corto.py paint" >/dev/null; do sleep 5; done
P=(); for i in 0 1 2 3; do python -W ignore corto.py bozza $i 4 > ../frames/bozza$i.log 2>&1 & P+=($!); done; wait "${P[@]}"
python -W ignore corto.py srt ../sottotitoli.srt; python -W ignore suono.py ../frames/suono.wav > ../frames/suono.log 2>&1
ffmpeg -y -loglevel error -framerate 12 -i ../frames/bozza/%05d.jpg -i ../frames/suono.wav -vf "subtitles=../sottotitoli.srt:force_style='FontName=Liberation Serif,FontSize=17,PrimaryColour=&H00DCF2F8,OutlineColour=&H90000000,Outline=1.4,Shadow=0,MarginV=14'" -c:v libx264 -crf 21 -preset medium -pix_fmt yuv420p -c:a aac -b:a 160k -shortest -movflags +faststart ../BOZZA.mp4
ls -la ../BOZZA.mp4
