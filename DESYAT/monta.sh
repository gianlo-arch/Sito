#!/bin/bash
# paint with four copies, compose, assemble
cd "$(dirname "$0")"; . /opt/film/venv/bin/activate; export OMP_NUM_THREADS=1
P=(); for i in 0 1 2 3; do python dipingi.py paint $i 4 & P+=($!); done; wait "${P[@]}"; python -W ignore suona.py
ffmpeg -y -loglevel error -framerate 24 -i frames/%04d.jpg -i frames/suono.wav -c:v libx264 -preset fast -crf 24 -maxrate 11M -bufsize 16M -pix_fmt yuv420p -af "lowpass=f=14500,aresample=192000,volume=1.5dB,alimiter=limit=0.66:attack=2:release=60:level=false,aresample=48000" -c:a aac -b:a 320k -t 50 -movflags +faststart DESYAT.mp4
