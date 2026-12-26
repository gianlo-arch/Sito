#!/bin/bash
# four painters. usage: dipingi.sh [shot ...]
cd "$(dirname "$0")/tempera"; . /opt/film/venv/bin/activate
export NUMBA_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MALLOC_ARENA_MAX=1 MALLOC_MMAP_THRESHOLD_=4000000000 MALLOC_TRIM_THRESHOLD_=4000000000 MALLOC_TOP_PAD_=200000000
find "$(pwd)/../frames/corto" -name "[0-9]*.jpg" | sed "s#/tempera/\.\./#/#" > ../frames/fatti.txt
for i in 0 1 2 3; do python -W ignore corto.py paint $i 4 "$@" > ../frames/painter$i.log 2>&1 & done; wait
