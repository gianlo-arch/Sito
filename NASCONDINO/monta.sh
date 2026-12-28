#!/bin/bash
# paint four reels if missing, play the score, join
cd "$(dirname "$0")"; . /opt/film/venv/bin/activate; export OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1; P=()
for i in 0 1 2 3; do [ -s r0$i.mp4 ] || { python -W ignore dipingi.py reel $i 4 & P+=($!); }; done; [ ${#P[@]} = 0 ] || wait "${P[@]}"
[ -s suono.wav ] || python -W ignore suona.py; for i in 0 1 2 3; do echo "file r0$i.mp4"; done > r.txt
ffmpeg -y -loglevel error -f concat -i r.txt -i suono.wav -map 0:v -map 1:a -c:v copy -af "aresample=192000,volume=-2.5dB,alimiter=limit=0.72:attack=3:release=80:level=false,aresample=48000" -c:a aac -b:a 320k -t 50 -movflags +faststart NASCONDINO.mp4
