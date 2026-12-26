#!/bin/bash
# frames + sound -> E_FINITA/E_FINITA.mp4 (under 100 MB), with an Italian subtitle track that starts switched off
cd "$(dirname "$0")/tempera"; . /opt/film/venv/bin/activate; set -e
python -W ignore suono.py ../frames/suono.wav; python corto.py srt ../sottotitoli.srt; python corto.py fila > ../frames/fila.txt
G="volume=1.62,alimiter=limit=0.89:attack=4:release=60:level=disabled"
xargs -a ../frames/fila.txt cat | ffmpeg -y -loglevel error -f image2pipe -framerate 24 -c:v mjpeg -i - -an -c:v libx264 -preset medium -b:v 1950k -pass 1 -passlogfile ../frames/p -pix_fmt yuv420p -f null /dev/null
xargs -a ../frames/fila.txt cat | ffmpeg -y -loglevel error -f image2pipe -framerate 24 -c:v mjpeg -i - -i ../frames/suono.wav -i ../sottotitoli.srt -map 0:v -map 1:a -map 2:s -c:v libx264 -preset medium -b:v 1950k -pass 2 -passlogfile ../frames/p -pix_fmt yuv420p -af "$G" -c:a aac -b:a 192k -c:s mov_text -metadata:s:s:0 language=ita -disposition:s:0 0 -metadata title="È finita" -movflags +faststart ../E_FINITA.mp4
ls -la ../E_FINITA.mp4; ffprobe -v error -show_entries stream=codec_type,width,height,nb_frames,duration -of csv=p=0 ../E_FINITA.mp4
