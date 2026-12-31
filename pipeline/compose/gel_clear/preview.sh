#!/bin/bash
set -eu
M=${1:?absolute path to film}
cd "$(dirname "$0")"
# 60 Hz master, 30 Hz animation. E starts at 3080 and F starts at 3472.
ffmpeg -v error -y -threads 1 -ss 55.5 -t 4 -i "$M" \
  -threads 1 -framerate 30 -start_number 176 -i 'final-1080/%03d.png' \
  -filter_complex_threads 1 -filter_complex '[0:v]scale=480:854:flags=lanczos,setsar=1[base];[1:v]scale=480:854:flags=lanczos,setsar=1,fps=60,setpts=PTS+102[gel];[base][gel]overlay=eof_action=pass:enable=between(n\,102\,183),format=yuv420p[v]' \
  -map '[v]' -map 0:a -t 4 -threads 2 -c:v libx264 -crf 14 -preset veryfast -c:a aac -b:a 192k -movflags +faststart gel-480p.mp4
